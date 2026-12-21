"""Validate bearer tokens against a configured issuer and cached signing keys."""

import asyncio
from dataclasses import dataclass
from time import monotonic

import httpx
import jwt

from dharana.auth.metadata import RESOURCE
from dharana.config import GatewaySettings


@dataclass(frozen=True)
class Principal:
    owner_id: str
    client_id: str
    scopes: frozenset[str]


class Verifier:
    def __init__(self, settings: GatewaySettings, client: httpx.AsyncClient):
        self.settings = settings
        self.client = client
        self.keys: dict[str, jwt.PyJWK] = {}
        self.expires = 0.0
        self.next_refresh = 0.0
        self.lock = asyncio.Lock()

    async def _key(self, kid: str) -> jwt.PyJWK:
        async with self.lock:
            now = monotonic()
            expired = now >= self.expires
            if expired or (kid not in self.keys and now >= self.next_refresh):
                if not expired:
                    self.next_refresh = now + 10
                response = await self.client.get(self.settings.jwks_url)
                response.raise_for_status()
                keys = jwt.PyJWKSet.from_dict(response.json()).keys
                self.keys = {
                    k.key_id: k
                    for k in keys
                    if k.key_id and k.public_key_use in (None, "sig")
                }
                self.expires = now + 600
            return self.keys[kid]

    async def verify(self, authorization: str) -> Principal | None:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token or len(token) > 16384:
            return None
        try:
            header = jwt.get_unverified_header(token)
            kid = header["kid"]
            alg = header["alg"]
            if not isinstance(kid, str) or not kid or alg not in ("RS256", "ES256"):
                return None
            key = await self._key(kid)
            if key.algorithm_name != alg:
                return None
            claims = jwt.decode(
                token,
                key,
                algorithms=["RS256", "ES256"],
                audience=RESOURCE,
                issuer=self.settings.issuer,
                options={"require": ["exp", "sub", "iss", "aud"]},
            )
            sub = claims["sub"]
            client = claims.get("client_id", "unknown")
            scope = claims.get("scope", "")
            if (
                not isinstance(sub, str)
                or not sub.strip()
                or not isinstance(scope, str)
                or any(c.isspace() and c != " " for c in scope)
                or not isinstance(client, str)
                or not client.strip()
            ):
                return None
            return Principal(sub, client, frozenset(scope.split()))
        except (
            jwt.PyJWTError,
            KeyError,
            TypeError,
            ValueError,
            OverflowError,
            AttributeError,
            RecursionError,
            httpx.HTTPError,
        ):
            return None
