---
title: Authentication
group: Access and safety
order: 10
---
Dharana is a protected MCP resource. Obtain a bearer access token through your configured identity provider. Keep it out of memory content, screenshots, URLs and public assets.

## Resource discovery

For a running development gateway, inspect the protected resource metadata.

```sh
curl -i http://127.0.0.1:8000/.well-known/oauth-protected-resource
```

Check the resource identifier, authorization server and supported scopes. Local clients must still present an access token whose audience includes `https://dharana.niteshagrawal.net/mcp`. A token for a different service will fail.

## Scopes

- `dharana:read` permits search, timeline and episode lookups.
- `dharana:write` permits recording memories and invalidating facts.

Ask for both only for workflows that read and write. The gateway uses the verified subject to select the owner. Never send tenant identifiers as tool arguments.

## Diagnose a rejection

An HTTP 401 calls for checking token validity, issuer, expiry and audience. With HTTP 403 or a FORBIDDEN result, compare granted permissions to the tool scope. Renew the grant through the identity provider. Do not change the expected resource to accommodate an unrelated token.
