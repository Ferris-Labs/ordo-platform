package ordo.token_test

import data.ordo.token

test_no_token if count(token.claims) == 0

test_nonsense_token if count(token.claims) == 0 with input as {"token": "nonsense"}

# says audience hrsh-mcp, signed by nobody: without the realm's keys nothing verifies
test_unsigned_token if {
	part := [base64url.encode_no_pad(json.marshal(p)) | some p in [{"alg": "none"}, {"aud": "hrsh-mcp", "principal": "HR-002"}]]
	count(token.claims) == 0 with input as {"token": sprintf("%s.%s.", part)}
}

test_log_masks_token if "/input/token" in data.system.log.mask
