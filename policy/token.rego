# Who is calling? The caller's access token, checked against the keys of the realm "ordo".
# input.token: the token (JWT) or null.
# claims[audience]: the token's claims, once per audience the token names and verifies for.
# A component reads its own, e.g. data.ordo.token.claims["hrsh-mcp"]; no valid token means nothing is defined.
# Settings come from the environment of the policy service: ORDO_JWKS_URL (the realm's keys, reached inside
# the Docker network) and ORDO_ISSUER (the issuer every token names).
package ordo.token

# The environment is read in place, never as a rule: a rule is readable through the data API, and the
# environment holds the storage secret.
# shortcut: keys are cached for five minutes, so a key Keycloak rotates in is trusted up to five minutes late.
keys := http.send({
	"method": "GET", "url": opa.runtime().env.ORDO_JWKS_URL, "raise_error": false,
	"force_cache": true, "force_cache_duration_seconds": 300,
}).raw_body

# what the token says about its audience, before anything is verified
named := io.jwt.decode(input.token)[1].aud

audiences contains named if is_string(named)

audiences contains audience if {
	is_array(named)
	some audience in named
}

claims[audience] := verified[2] if {
	some audience in audiences
	verified := io.jwt.decode_verify(input.token, {"cert": keys, "alg": "RS256", "iss": opa.runtime().env.ORDO_ISSUER, "aud": audience})
	verified[0]
}
