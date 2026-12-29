"""The policy service: it verifies tokens of the realm, keeps its secrets, and decides with a component's bundle.

Needs the running platform: ORDO_E2E=1.
"""
import io
import json
import os
import subprocess
import tarfile
import tempfile
import time
import unittest

from test_identity import ENV, call, service_token
from test_object_store import aws

OPA = "http://localhost:" + ENV.get("ORDO_OPA_PORT", "")


def ask(path, **given):
    return call(f"{OPA}/v1/data/{path}", body={"input": given})[1].get("result")


@unittest.skipUnless(os.environ.get("ORDO_E2E") == "1", "needs the running platform: set ORDO_E2E=1")
class PolicyService(unittest.TestCase):
    def test_a_token_of_the_realm_verifies_once_per_audience(self):
        token = service_token("hrsh-sync")[1]["access_token"]
        verified = ask("ordo/token/claims", token=token)
        self.assertEqual(set(verified), {"hrsh-mcp", "docstudio-api", "iks-api"})
        self.assertEqual(verified["hrsh-mcp"]["principal"], "service:hrsh-sync")
        head, payload, signature = token.split(".")
        for bad in (None, "nonsense", f"{head}.{payload}.", f"{head}.{payload}.{signature[:-8]}AAAAAAAA"):
            self.assertEqual(ask("ordo/token/claims", token=bad), {}, bad)
        logs = subprocess.run(["docker", "logs", "--since", "2m", "ordo-opa"], capture_output=True, text=True)
        self.assertNotIn(token, logs.stdout + logs.stderr)  # the decision log holds no token

    def test_the_data_api_holds_no_secret(self):
        everything = json.dumps(call(OPA + "/v1/data", body={"input": {}})[1])
        for name, value in ENV.items():
            if "SECRET" in name or "PASSWORD" in name or "KEY" in name:
                self.assertNotIn(value, everything, name)

    def test_storage_a_component_writes_its_own_prefix_only_and_the_service_only_reads(self):
        put = lambda who, key: aws(who, "s3api", "put-object", "--bucket", "ordo-policy", "--key", key)[0]  # noqa: E731
        for who, other in (("hrsh", "docstudio"), ("docstudio", "hrsh"), ("iks", "hrsh")):
            self.assertEqual(put(who, f"{who}/ordo-test.txt"), 0)
            self.assertEqual(aws("opa", "s3api", "head-object", "--bucket", "ordo-policy", "--key", f"{who}/ordo-test.txt")[0], 0)
            self.assertNotEqual(put(who, f"{other}/ordo-test.txt"), 0, f"{who} writes the prefix of {other}")
            self.assertNotEqual(put(who, "ordo-test.txt"), 0, f"{who} writes outside its prefix")
            self.assertEqual(aws(who, "s3", "rm", f"s3://ordo-policy/{who}/ordo-test.txt")[0], 0)  # leave no test data behind
        self.assertNotEqual(put("opa", "hrsh/ordo-test.txt"), 0, "the policy service writes")
        self.assertNotEqual(aws("opa", "s3", "ls", "s3://hrsh-fluss/")[0], 0, "the policy service reads another bucket")

    def test_a_published_bundle_decides(self):
        key = ["--bucket", "ordo-policy", "--key", "docstudio/bundle.tar.gz"]
        if aws("docstudio", "s3api", "head-object", *key)[0] == 0:
            self.skipTest("DocStudio has published its own bundle; this test would replace it")
        files = {".manifest": json.dumps({"roots": ["docstudio"]}),
                 "probe.rego": "package docstudio.ordo_test\n\nallow if input.answer == 42\n"}
        with tempfile.TemporaryDirectory(dir=os.path.expanduser("~")) as folder:  # a folder Docker may mount
            with tarfile.open(folder + "/bundle.tar.gz", "w:gz") as bundle:
                for name, text in files.items():
                    info = tarfile.TarInfo(name)
                    info.size = len(text.encode())
                    bundle.addfile(info, io.BytesIO(text.encode()))
            done = subprocess.run(["docker", "run", "--rm", "--network", "ordo-platform", "-v", folder + ":/in:ro",
                                   "-e", "AWS_ACCESS_KEY_ID=docstudio", "-e", "AWS_SECRET_ACCESS_KEY=" + ENV["S3_SECRET_DOCSTUDIO"],
                                   "-e", "AWS_DEFAULT_REGION=us-east-1", "amazon/aws-cli:2.22.35", "--endpoint-url", "http://ordo-seaweedfs:8333",
                                   "s3", "cp", "/in/bundle.tar.gz", "s3://ordo-policy/docstudio/bundle.tar.gz"], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
        try:
            deadline = time.time() + 90
            while ask("docstudio/ordo_test/allow", answer=42) is not True:
                self.assertLess(time.time(), deadline, "the bundle was not loaded")
                time.sleep(3)
            self.assertIsNone(ask("docstudio/ordo_test/allow", answer=41))  # no answer means no
        finally:
            aws("docstudio", "s3api", "delete-object", *key)
            subprocess.run(["docker", "restart", "ordo-opa"], capture_output=True)  # it forgets the test bundle
            for _ in range(30):
                try:
                    if call(OPA + "/health")[0] == 200:
                        break
                except OSError:
                    time.sleep(1)


if __name__ == "__main__":
    unittest.main()
