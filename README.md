# ordo-platform

The services that every Ordo component shares: object storage and identity today, access decisions next. They live here, in a project of their own, so that each component can run with the platform alone. A client can run the HR workspace without the Streamhouse, or both, on the same platform.

## What is in it

| Service | State | What it is for |
|---|---|---|
| SeaweedFS (`ordo-seaweedfs`) | running | The one object store. One identity per consumer, each limited to its own buckets. |
| Keycloak (`ordo-keycloak`), realm `ordo` | running | The one identity provider for people, services and agents. A client's own single sign-on or directory is attached here. |
| Open Policy Agent (`ordo-opa`) | running | The one place that decides access. The service runs here; each component brings its own rules and data as a bundle. |

## How the repos depend on each other

```
                        hr-semantic-model  (what the data means; pinned by tag in every repo)
                                |
        +-----------------------+------------------------+
        |                       |                        |
   DocStudio              hr-streamhouse            lean-hr-iks
   (OrdoPeople:           (HR Streamhouse:          (OrdoProof:
    the user interface,    HR master data,           rules and
    documents, cases)      events, agents)           controls)
        |                       |                        |
        +-----------------------+------------------------+
                                |
                          ordo-platform  (this repo: storage, identity, access decisions)
```

| Repo | What it is | Depends on this repo for | This repo depends on it for |
|---|---|---|---|
| `hr-streamhouse` | The HR Streamhouse: Apache Fluss, Flink and a Paimon lake, with HR master data, events and agents | Object storage: bucket `hrsh-fluss`, identity `hrsh`, and the role that issues temporary credentials to its Flink jobs. Identity: the clients `hrsh-workbench`, `hrsh-mcp`, `hrsh-sync`, `hrsh-agent-ticket-triage`, `hrsh-provision`. Later access decisions. | Nothing |
| DocStudio (product OrdoPeople) | The one user interface: documents, cases, review, chat | Object storage: buckets `hr-documents`, `hr-reports`, `hr-interviews`, `hr-email-inbox`, `hr-email-archive`, identity `docstudio`. Identity: the clients `docstudio-frontend`, `docstudio-api`, `docstudio-sync`. Later access decisions. | Nothing |
| `lean-hr-iks` (product OrdoProof) | Formal HR rules and controls | Object storage: identity `iks`, which only publishes its rules to `ordo-policy/iks/`. Identity: the client `iks-api`. Access decisions with its bundle `iks`. Later login. | Nothing |
| `hr-semantic-model` | The shared HR model (OWL and SHACL): Noventis as the default blueprint, clients as deltas | Nothing | Nothing. The HR data roles in the realm follow the HR roles the access rules use. |
| Noventis data and documents | The synthetic model company all components are populated with. Not a repo and not in this one. | Nothing | Nothing. This repo holds no HR data at all. |

Rules that follow from this:

- This repo depends on none of the others. It can always start first and alone.
- A consumer never holds another consumer's key, and never a root key.
- The contract between `hr-streamhouse` and DocStudio (who is master of which data, events, replication) is kept in `hr-streamhouse` under `docs/integration/`, not here.

## Access decisions

Decided on 2026-12-19, running here since 0.3.0.

| Point | Rule |
|---|---|
| Service | One OPA here (`ordo-opa`, dev port 29181). Its own rules are only the token check and the masking of tokens in its decision log. |
| Delivery | Each component publishes a bundle, its rules plus its policy data, to its own prefix in one policy bucket of the object store. OPA reads the bundles it is configured for and polls for new ones. |
| Where a bundle goes | Bucket `ordo-policy`, object `<root>/bundle.tar.gz` (`hrsh/`, `docstudio/`, `iks/`). The bundle's `.manifest` names its root: `{"roots": ["hrsh"]}`. A new upload decides within 20 seconds. |
| Token check | `data.ordo.token.claims[<audience>]` holds the verified claims of `input.token`, once per audience the token names. A component reads its own, for example `data.ordo.token.claims["hrsh-mcp"]`. No valid token: nothing is defined. |
| Asking | `POST http://ordo-opa:8181/v1/data/<root>/...` with `{"input": {...}}`. The decision paths belong to the component. |
| No connection back | This repo never connects to a component. |
| Separation | One package root per component: `hrsh` (`hr-streamhouse`), `docstudio` (DocStudio), `iks` (`lean-hr-iks`). A component's storage identity writes its own prefix only, and the policy service's identity (`opa`) only reads. OPA refuses a bundle whose root overlaps one that is already loaded. |
| Callers | Every component asks this OPA. No answer means no. |

The full text is in `hr-streamhouse`, `docs/integration/docstudio.md`, section 8a.

Limits today:
- `lean-hr-iks` has no login client yet. Its endpoint `iks-api` is reached with the token of a person logged in through DocStudio.
- A bundle that is not published yet shows as "Bundle load failed: Not Found" in the log of `ordo-opa` at every poll. That is expected.
- Bundles are not signed. The storage identity is what keeps a component out of another's rules.
- OPA's own API has no login. It is reachable on the platform network and on 127.0.0.1 only.

## Run locally

```shell
scripts/init-env.sh                # once: writes infra/docker/.env with generated secrets
cd infra/docker
docker compose up -d
ORDO_E2E=1 python3 -m unittest discover -s ../../test -v
```

| What | Address |
|---|---|
| SeaweedFS S3, from this machine | http://localhost:29333 |
| SeaweedFS S3, from a consumer's container | http://ordo-seaweedfs:8333 on the Docker network `ordo-platform` |
| Keycloak, from this machine (login pages, admin console with the user `admin`; the dev default password is `Admin123@`, `KEYCLOAK_ADMIN_PASSWORD` in `.env`) | http://localhost:29080 |
| Keycloak, from a consumer's container | http://ordo-keycloak:8080 on the Docker network `ordo-platform` |
| Policy service, from this machine | http://localhost:29181 |
| Policy service, from a consumer's container | http://ordo-opa:8181 on the Docker network `ordo-platform` |

A consumer joins the network `ordo-platform` as an external network in its own compose file, and reads its secret from `infra/docker/.env` of this repo (`S3_SECRET_<CONSUMER>`). Its access key is its name.

## Identity: the realm `ordo`

The realm is code: `infra/docker/keycloak/ordo-realm.json`. The container `ordo-keycloak-realm` applies it on every start, so a change to the file reaches a running realm with `docker compose up -d`. Settings made by hand in the admin console are overwritten for everything the file names.

| Client | Who logs in | How |
|---|---|---|
| `docstudio-frontend` | People, in DocStudio | Browser login with PKCE, no secret |
| `hrsh-workbench` | Operators, in the Streamhouse workbench | Browser login with PKCE and a secret |
| `docstudio-sync`, `hrsh-sync` | The two replication services | As themselves, with a secret |
| `hrsh-agent-ticket-triage` | The triage agent (one client per agent) | As itself, with a secret |
| `hrsh-provision` | The Streamhouse step that loads the users of its model company | As itself, with a secret. May manage users and read the realm's roles, nothing else. |
| `docstudio-api`, `hrsh-mcp`, `iks-api` | Nobody: they are the audiences of tokens | - |

What every access token carries (client scope `ordo`):

| Claim | Content |
|---|---|
| `principal` | For a person the principal id (user attribute `principal_id`). For a service `service:<client>`, for an agent `agent:<name>`. |
| `person_key` | The person the user is, where the user is a person |
| `legal_entities` | List of legal entity keys the user works for; `*` alone means all |
| `aud` | `hrsh-mcp`, `docstudio-api` and `iks-api` |
| `iss` | `http://localhost:29080/realms/ordo` (`ORDO_KEYCLOAK_URL` plus `/realms/ordo`), also when a container asked at `http://ordo-keycloak:8080` |

A consumer checks a token with the keys at `http://ordo-keycloak:8080/realms/ordo/protocol/openid-connect/certs` and compares `iss` and `aud`.

- **Users** are not in the file and not in this repo. They come from a client's directory (attached in Keycloak as an identity provider) or, for the demo, from the consumer that holds the model company.
- **Roles**: two kinds, kept apart, in the claim `realm_access.roles`. A role reaches a token only through a scope mapping in the file, because no client has the full scope.

| Kind | Roles | Decides | In tokens of |
|---|---|---|---|
| HR data access | `hrdata-employee`, `hrdata-line-manager`, `hrdata-hrbp`, `hrdata-administration`, `hrdata-payroll`, `hrdata-time` | Which kind of HR data a person may reach. Which persons it covers is decided by the policy service. | `docstudio-frontend`, `hrsh-workbench` |
| App functions | `admin`, `hr_manager`, `auditor`, `agent` | Which screens and actions DocStudio offers. Nothing about HR data. | `docstudio-frontend` |
| Operator | `hrsh-operator` | Who may use the Streamhouse workbench. | `hrsh-workbench` |

The file defines the roles; who holds one comes from a directory or a consumer (the Streamhouse's `hrsh-realm-users` for the demo company). Services and agents hold none.
- **Passwords cannot be sent to the token endpoint**: no client allows the password grant. People log in on Keycloak's page.
- **Secrets**: one per client in `infra/docker/.env` (`KC_SECRET_<CLIENT>`). A consumer copies only its own. After an upgrade run `scripts/init-env.sh` again: it adds the entries a new version needs and keeps the rest.
- **Dev limits**: Keycloak runs in dev mode on its own file database and plain http. In the cluster it runs on Postgres behind TLS. Safari does not send Keycloak's cookies to `http://localhost`; use Chrome or Firefox for the dev login.

Stop with `docker compose down`. Add `-v` only to delete all stored objects of all consumers and all users of the realm.

## Consumers of the object store

| Consumer | Access key | Buckets | Temporary credentials |
|---|---|---|---|
| HR Streamhouse | `hrsh` | `hrsh-fluss` | Role `hrsh`, only for the identity `hrsh`, limited to its bucket |
| DocStudio | `docstudio` | `hr-documents`, `hr-reports`, `hr-interviews`, `hr-email-inbox`, `hr-email-archive` | none |
| OrdoProof | `iks` | none: it only writes its prefix `iks/` in `ordo-policy` | none |

Tested (`test/test_object_store.py`): each consumer reads and writes its own buckets, is refused on every other bucket, cannot create buckets, and only `hrsh` can take the role `hrsh`.

To add a consumer: an identity block in `infra/docker/seaweedfs/start.sh`, its buckets in `seaweedfs-init` in the compose file, its secret in `.env.example` and `scripts/init-env.sh`, and a line in the test.

## Design system

The Noventis design system lives in `design-system/`: colours, type, spacing, 21 components as plain CSS, the Geist fonts, the Lucide icons and the logo family (OrdoPeople, OrdoProof, Noventis). Every screen of the family uses it, the login page of this repo included. A repo copies the folder of a released version; the rules are in `docs/design-system.md`, and `design-system/preview.html` shows everything on one page.

The login page of the realm `ordo` is the first user: the theme `infra/docker/keycloak/themes/ordo` maps Keycloak's page to the tokens and shows the `ordo` logo; the compose file mounts `design-system/` into it, so nothing is copied. It follows the light or dark setting of the operating system.

After a change to `design-system/tokens.json` run `python3 scripts/design_tokens.py`. Tested (`test/test_design_system.py`): the stylesheet matches the tokens, and every text and control colour reaches its contrast floor in both themes.

## Versioning

The same rules as in the other repos: `MAJOR.MINOR.PATCH` in `VERSION`, released as tag `v<VERSION>`. Patch is a fix, minor adds something, major changes or removes something a consumer relies on and is announced one minor version ahead. Each consumer states which platform version it is tested with.

## Not here yet

- Kubernetes manifests. The dev setup is Docker Compose only.
- Public access to any bucket: there is none, by design. Files are handed out by signed links.
