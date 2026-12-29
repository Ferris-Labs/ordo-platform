"""The realm "ordo": who gets a token, and what is in it.

Needs the running platform: ORDO_E2E=1. Standard library only.
"""
import base64
import hashlib
import html
import http.cookiejar
import json
import os
import pathlib
import re
import secrets
import subprocess
import unittest
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
SERVICES = {"hrsh-sync": "service:hrsh-sync", "docstudio-sync": "service:docstudio-sync",
            "hrsh-agent-ticket-triage": "agent:ticket-triage", "hrsh-provision": "service:hrsh-provision"}
REDIRECT = "http://127.0.0.1:28090/oauth2/callback"


def env_file():
    with open(ROOT / "infra/docker/.env") as lines:
        return dict(line.strip().split("=", 1) for line in lines if "=" in line and not line.startswith("#"))


ENV = env_file() if (ROOT / "infra/docker/.env").exists() else {}
REALM = ENV.get("ORDO_KEYCLOAK_URL", "") + "/realms/ordo"
ADMIN = ENV.get("ORDO_KEYCLOAK_URL", "") + "/admin/realms/ordo"


def secret_of(client):
    return ENV["KC_SECRET_" + client.upper().replace("-", "_")]


def call(url, form=None, token=None, method=None, body=None):
    """Returns (status, parsed JSON or text, headers)."""
    data = urllib.parse.urlencode(form).encode() if form else json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method)
    if body is not None:
        request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            text, status, headers = response.read().decode(), response.status, response.headers
    except urllib.error.HTTPError as error:
        text, status, headers = error.read().decode(), error.code, error.headers
    try:
        return status, json.loads(text), headers
    except ValueError:
        return status, text, headers


def service_token(client, secret=None):
    return call(REALM + "/protocol/openid-connect/token",
                {"grant_type": "client_credentials", "client_id": client, "client_secret": secret or secret_of(client)})


def claims(token):
    payload = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))


def login(username, password):
    """A person's login at the client hrsh-workbench, the way a browser does it. Returns the token answer."""
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()

    class Stop(urllib.request.HTTPRedirectHandler):  # the last redirect goes to the workbench, which need not run
        def redirect_request(self, request, fp, code, msg, headers, newurl):
            return None if newurl.startswith(REDIRECT) else super().redirect_request(request, fp, code, msg, headers, newurl)

    jar = http.cookiejar.CookieJar()
    browser = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), Stop())
    query = urllib.parse.urlencode({"client_id": "hrsh-workbench", "response_type": "code", "scope": "openid", "redirect_uri": REDIRECT,
                                    "code_challenge": challenge, "code_challenge_method": "S256"})
    page = browser.open(REALM + "/protocol/openid-connect/auth?" + query, timeout=30).read().decode()
    for cookie in jar:  # Keycloak marks its cookies secure; a browser sends them to http://localhost, this client would not
        cookie.secure = False
    action = html.unescape(re.search(r'<form[^>]*action="([^"]+)"', page).group(1))
    try:
        browser.open(action, urllib.parse.urlencode({"username": username, "password": password}).encode(), timeout=30)
        raise AssertionError("login did not end in a redirect to the client")
    except urllib.error.HTTPError as redirect:
        answer = urllib.parse.parse_qs(urllib.parse.urlparse(redirect.headers["Location"] or "").query)
        assert "code" in answer, f"no code: {redirect.code} {redirect.headers.get('Location')} {answer}"
        code = answer["code"][0]
    return call(REALM + "/protocol/openid-connect/token",
                {"grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT, "code_verifier": verifier,
                 "client_id": "hrsh-workbench", "client_secret": secret_of("hrsh-workbench")})


@unittest.skipUnless(os.environ.get("ORDO_E2E") == "1", "needs the running platform: set ORDO_E2E=1")
class Identity(unittest.TestCase):
    def test_every_service_gets_a_token_that_names_it_and_the_ordo_apis(self):
        for client, principal in SERVICES.items():
            status, answer, _ = service_token(client)
            self.assertEqual(status, 200, f"{client}: {answer}")
            token = claims(answer["access_token"])
            self.assertEqual(token["principal"], principal)
            self.assertEqual(token["iss"], REALM)
            self.assertLessEqual({"hrsh-mcp", "docstudio-api", "iks-api"}, set(token["aud"]))
            self.assertFalse([r for r in token.get("realm_access", {}).get("roles", []) if r.startswith("hrdata-")], "a service holds no HR data role")

    def test_a_wrong_secret_gets_no_token(self):
        self.assertEqual(service_token("hrsh-sync", "wrong")[0], 401)

    def test_clients_without_a_password_grant_refuse_it(self):
        status, _, _ = call(REALM + "/protocol/openid-connect/token",
                            {"grant_type": "password", "client_id": "docstudio-frontend", "username": "x", "password": "x"})
        self.assertIn(status, (400, 401))

    def test_a_container_sees_the_same_issuer_and_reaches_the_keys_by_container_name(self):
        script = ("import json,urllib.request as u;d=json.load(u.urlopen('http://ordo-keycloak:8080/realms/ordo/.well-known/openid-configuration'));"
                  "print(d['issuer'], d['jwks_uri'], len(json.load(u.urlopen(d['jwks_uri']))['keys']) > 0)")
        done = subprocess.run(["docker", "run", "--rm", "--network", "ordo-platform", "python:3.12-alpine", "python", "-c", script],
                              capture_output=True, text=True, timeout=120)
        self.assertEqual(done.stdout.split(), [REALM, "http://ordo-keycloak:8080/realms/ordo/protocol/openid-connect/certs", "True"], done.stderr)

    def test_the_provisioning_service_manages_users_reads_roles_and_nothing_else(self):
        token = service_token("hrsh-provision")[1]["access_token"]
        self.assertEqual(call(ADMIN + "/users?max=1", token=token)[0], 200)
        self.assertEqual(call(ADMIN + "/roles/hrsh-operator", token=token)[0], 200)
        self.assertEqual(call(ADMIN + "/clients", token=token)[0], 403)
        self.assertIn(call(ADMIN + "/users?max=1", token=service_token("hrsh-sync")[1]["access_token"])[0], (401, 403))

    def test_the_login_page_wears_the_design_system(self):
        query = urllib.parse.urlencode({"client_id": "hrsh-workbench", "response_type": "code", "scope": "openid", "redirect_uri": REDIRECT,
                                        "code_challenge": "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM", "code_challenge_method": "S256"})
        page = urllib.request.urlopen(REALM + "/protocol/openid-connect/auth?" + query, timeout=30).read().decode()
        theme = re.search(r'href="([^"]+/login/ordo)/css/ordo\.css"', page)
        self.assertTrue(theme, "the login page does not load the theme ordo")
        self.assertIn("kc-logo-text", page)
        origin = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(REALM))
        for file in ("ds/tokens.css", "ds/fonts/Geist-Variable.woff2", "ds/logos/ordo.svg", "ds/logos/ordo-on-dark.svg"):
            self.assertEqual(urllib.request.urlopen(origin + theme.group(1) + "/" + file, timeout=30).status, 200, file)

    def test_a_person_logs_in_and_the_token_carries_principal_person_and_legal_entities(self):
        admin = service_token("hrsh-provision")[1]["access_token"]
        password = secrets.token_urlsafe(16)
        user = {"username": "ordo-test-person", "enabled": True,
                "attributes": {"principal_id": ["T-1"], "person_key": ["pn:T-1"], "legal_entities": ["LE-A", "LE-B"]},
                "credentials": [{"type": "password", "value": password, "temporary": False}]}
        status, answer, headers = call(ADMIN + "/users", token=admin, body=user)
        self.assertEqual(status, 201, answer)
        try:
            status, answer, _ = login("ordo-test-person", password)
            self.assertEqual(status, 200, answer)
            token = claims(answer["access_token"])
            self.assertEqual((token["principal"], token["person_key"], token["legal_entities"]), ("T-1", "pn:T-1", ["LE-A", "LE-B"]))
            self.assertLessEqual({"hrsh-mcp", "docstudio-api", "iks-api"}, set(token["aud"]))
            self.assertNotIn("hrdata-employee", token.get("realm_access", {}).get("roles", []))
            # roles: the token of a client carries only the roles mapped to that client
            given = [call(f"{ADMIN}/roles/{name}", token=admin)[1] for name in ("hrdata-employee", "hrdata-payroll", "hr_manager")]
            self.assertEqual(call(headers["Location"] + "/role-mappings/realm", token=admin, body=given)[0], 204)
            roles = claims(login("ordo-test-person", password)[1]["access_token"])["realm_access"]["roles"]
            self.assertLessEqual({"hrdata-employee", "hrdata-payroll"}, set(roles))
            self.assertNotIn("hr_manager", roles, "an app role of DocStudio in a token of the workbench")
        finally:  # leave no test data behind
            self.assertEqual(call(headers["Location"], token=admin, method="DELETE")[0], 204)


if __name__ == "__main__":
    unittest.main()
