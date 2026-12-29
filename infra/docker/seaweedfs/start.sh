#!/bin/sh
# Writes the identity and role files from the environment, so no secret lives in the repo, then starts SeaweedFS.
# One block per consumer: its name is its access key, and it may only touch its own buckets.
# In the bucket ordo-policy a consumer writes its own prefix only; the policy service (opa) reads all of it.
publish() { printf ',"Read:ordo-policy/%s/*","Write:ordo-policy/%s/*"' "$1" "$1"; }
own() { for bucket in "$@"; do printf '"Read:%s","Write:%s","List:%s","Tagging:%s",' "$bucket" "$bucket" "$bucket" "$bucket"; done | sed 's/,$//'; }
cat > /tmp/s3.json <<JSON
{"identities": [
  {"name": "hrsh", "credentials": [{"accessKey": "hrsh", "secretKey": "$S3_SECRET_HRSH"}],
   "actions": [$(own hrsh-fluss)$(publish hrsh)]},
  {"name": "docstudio", "credentials": [{"accessKey": "docstudio", "secretKey": "$S3_SECRET_DOCSTUDIO"}],
   "actions": [$(own hr-documents hr-reports hr-interviews hr-email-inbox hr-email-archive)$(publish docstudio)]},
  {"name": "iks", "credentials": [{"accessKey": "iks", "secretKey": "$S3_SECRET_IKS"}],
   "actions": [$(publish iks | sed 's/^,//')]},
  {"name": "opa", "credentials": [{"accessKey": "opa", "secretKey": "$S3_SECRET_OPA"}],
   "actions": ["Read:ordo-policy","List:ordo-policy"]}
]}
JSON
sed "s|@@S3_STS_SIGNING_KEY@@|$S3_STS_SIGNING_KEY|" /etc/ordo/iam.json.tmpl > /tmp/iam.json
exec /entrypoint.sh server -dir=/data -ip=ordo-seaweedfs -ip.bind=0.0.0.0 -master.volumeSizeLimitMB=256 \
  -s3 -s3.port=8333 -s3.config=/tmp/s3.json -s3.iam.config=/tmp/iam.json
