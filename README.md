# ordo-platform

The services that every Ordo component shares: object storage today, identity and access decisions next. They live here, in a project of their own, so that each component can run with the platform alone. A client can run the HR workspace without the Streamhouse, or both, on the same platform.

## What is in it

| Service | State | What it is for |
|---|---|---|
| SeaweedFS (`ordo-seaweedfs`) | running | The one object store. One identity per consumer, each limited to its own buckets. |
| Keycloak, realm `ordo` | planned | The one identity provider for people, services and agents. A client's own single sign-on or directory is attached here. |
| Open Policy Agent | planned | The one place that decides access. The service runs here; each component brings its own rules and data. |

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
| `hr-streamhouse` | The HR Streamhouse: Apache Fluss, Flink and a Paimon lake, with HR master data, events and agents | Object storage: bucket `hrsh-fluss`, identity `hrsh`, and the role that issues temporary credentials to its Flink jobs. Later login and access decisions. | Nothing |
| DocStudio (product OrdoPeople) | The one user interface: documents, cases, review, chat | Object storage: buckets `hr-documents`, `hr-reports`, `hr-interviews`, identity `docstudio`. Later login and access decisions. | Nothing |
| `lean-hr-iks` (product OrdoProof) | Formal HR rules and controls | Later login and access decisions | Nothing |
| `hr-semantic-model` | The shared HR model (OWL and SHACL): Noventis as the default blueprint, clients as deltas | Nothing | Nothing. The roles in the realm will follow the model's HR roles. |
| Noventis data and documents | The synthetic model company all components are populated with. Not a repo and not in this one. | Nothing | Nothing. This repo holds no HR data at all. |

Rules that follow from this:

- This repo depends on none of the others. It can always start first and alone.
- A consumer never holds another consumer's key, and never a root key.
- The contract between `hr-streamhouse` and DocStudio (who is master of which data, events, replication) is kept in `hr-streamhouse` under `docs/integration/`, not here.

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

A consumer joins the network `ordo-platform` as an external network in its own compose file, and reads its secret from `infra/docker/.env` of this repo (`S3_SECRET_<CONSUMER>`). Its access key is its name.

Stop with `docker compose down`. Add `-v` only to delete all stored objects of all consumers.

## Consumers of the object store

| Consumer | Access key | Buckets | Temporary credentials |
|---|---|---|---|
| HR Streamhouse | `hrsh` | `hrsh-fluss` | Role `hrsh`, only for the identity `hrsh`, limited to its bucket |
| DocStudio | `docstudio` | `hr-documents`, `hr-reports`, `hr-interviews` | none |

Tested (`test/test_object_store.py`): each consumer reads and writes its own buckets, is refused on every other bucket, cannot create buckets, and only `hrsh` can take the role `hrsh`.

To add a consumer: an identity block in `infra/docker/seaweedfs/start.sh`, its buckets in `seaweedfs-init` in the compose file, its secret in `.env.example` and `scripts/init-env.sh`, and a line in the test.

## Versioning

The same rules as in the other repos: `MAJOR.MINOR.PATCH` in `VERSION`, released as tag `v<VERSION>`. Patch is a fix, minor adds something, major changes or removes something a consumer relies on and is announced one minor version ahead. Each consumer states which platform version it is tested with.

## Not here yet

- Keycloak and Open Policy Agent.
- Kubernetes manifests. The dev setup is Docker Compose only.
- Public access to any bucket: there is none, by design. Files are handed out by signed links.
