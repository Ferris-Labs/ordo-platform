"""The central object store: every consumer reaches its own buckets and nothing else.

Needs the running platform: ORDO_E2E=1. Uses the AWS CLI image on the platform network.
"""
import os
import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
BUCKETS = {"hrsh": ["hrsh-fluss"], "docstudio": ["hr-documents", "hr-reports", "hr-interviews", "hr-email-inbox", "hr-email-archive"],
           "iks": []}  # iks owns no bucket: it only publishes to its prefix in ordo-policy (test_policy_service.py)


def env_file():
    with open(ROOT / "infra/docker/.env") as lines:
        return dict(line.strip().split("=", 1) for line in lines if "=" in line and not line.startswith("#"))


def aws(consumer, *args, secret=None):
    """Runs the AWS CLI as a consumer; returns (exit code, output)."""
    secret = secret or env_file()["S3_SECRET_" + consumer.upper()]
    command = ["docker", "run", "--rm", "--network", "ordo-platform",
               "-e", f"AWS_ACCESS_KEY_ID={consumer}", "-e", f"AWS_SECRET_ACCESS_KEY={secret}", "-e", "AWS_DEFAULT_REGION=us-east-1"]
    done = subprocess.run(command + ["amazon/aws-cli:2.22.35", "--endpoint-url", "http://ordo-seaweedfs:8333", *args],
                          capture_output=True, text=True, timeout=120)
    return done.returncode, done.stdout + done.stderr


@unittest.skipUnless(os.environ.get("ORDO_E2E") == "1", "needs the running platform: set ORDO_E2E=1")
class ObjectStore(unittest.TestCase):
    def test_consumer_reads_and_writes_its_own_buckets(self):
        for consumer, buckets in BUCKETS.items():
            for bucket in buckets:
                key = f"s3://{bucket}/ordo-test/probe.txt"
                code, out = aws(consumer, "s3api", "put-object", "--bucket", bucket, "--key", "ordo-test/probe.txt")
                self.assertEqual(code, 0, f"{consumer} cannot write {bucket}: {out}")
                self.assertEqual(aws(consumer, "s3", "ls", f"s3://{bucket}/ordo-test/")[0], 0)
                self.assertEqual(aws(consumer, "s3", "rm", key)[0], 0)  # leave no test data behind

    def test_consumer_is_refused_on_foreign_buckets(self):
        for consumer in BUCKETS:
            for other, buckets in BUCKETS.items():
                if other != consumer:
                    for bucket in buckets:
                        self.assertNotEqual(aws(consumer, "s3", "ls", f"s3://{bucket}/")[0], 0, f"{consumer} lists {bucket}")
                        code, _ = aws(consumer, "s3api", "put-object", "--bucket", bucket, "--key", "ordo-test/intruder.txt")
                        self.assertNotEqual(code, 0, f"{consumer} writes {bucket}")

    def test_wrong_secret_and_no_bucket_creation(self):
        self.assertNotEqual(aws("hrsh", "s3", "ls", "s3://hrsh-fluss/", secret="wrong")[0], 0)
        self.assertNotEqual(aws("docstudio", "s3", "mb", "s3://ordo-test-new")[0], 0)

    def test_only_hrsh_gets_temporary_credentials_for_its_bucket(self):
        role = ["sts", "assume-role", "--role-arn", "arn:aws:iam::role/hrsh", "--role-session-name", "ordo-test"]
        self.assertEqual(aws("hrsh", *role)[0], 0)
        self.assertNotEqual(aws("docstudio", *role)[0], 0, "docstudio can take the hrsh role")


if __name__ == "__main__":
    unittest.main()
