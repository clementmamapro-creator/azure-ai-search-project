"""
Who is the user, and which Entra ID groups do they belong to?

Two modes, chosen with AUTH_MODE in .env:

- AUTH_MODE=entra (production)
  The caller sends an Entra ID access token: `Authorization: Bearer <token>`.
  The token is validated (signature, issuer, audience, expiry) with the
  tenant's public keys, then the `groups` claim is read.
  In the app registration, set "groupMembershipClaims": "SecurityGroup".

- AUTH_MODE=demo (local practice, no Entra ID needed)
  Users and their groups come from security/demo_users.json.
  Pick a user by opening the site with ?as=<name>, e.g. /?as=alice.

Deux modes : `entra` lit les groupes dans le jeton Entra ID ; `demo` lit des
utilisateurs fictifs pour s'entraîner sans Azure.
"""
import json
import os
from pathlib import Path

from flask import request, session

AUTH_MODE = os.getenv("AUTH_MODE", "demo").lower()
TENANT_ID = os.getenv("ENTRA_TENANT_ID")
API_AUDIENCE = os.getenv("ENTRA_API_AUDIENCE")  # e.g. api://<client-id> or the client ID

_DEMO_FILE = Path(__file__).with_name("demo_users.json")


class AuthError(Exception):
    pass


def _demo_user():
    users = json.loads(_DEMO_FILE.read_text(encoding="utf-8"))
    chosen = request.args.get("as")
    if chosen:
        session["demo_user"] = chosen
    name = session.get("demo_user") or os.getenv("DEMO_USER", "alice")
    if name not in users:
        raise AuthError(f"Unknown demo user '{name}'. Known: {', '.join(users)}")
    return name, users[name]["groups"]


_jwks_client = None


def _entra_user():
    global _jwks_client
    import jwt  # PyJWT[crypto]

    if not TENANT_ID or not API_AUDIENCE:
        raise AuthError("ENTRA_TENANT_ID and ENTRA_API_AUDIENCE must be set in .env")

    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise AuthError("Missing bearer token")
    token = header.split(" ", 1)[1]

    if _jwks_client is None:
        _jwks_client = jwt.PyJWKClient(
            f"https://login.microsoftonline.com/{TENANT_ID}/discovery/v2.0/keys"
        )
    key = _jwks_client.get_signing_key_from_jwt(token).key
    try:
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            audience=API_AUDIENCE,
            issuer=f"https://login.microsoftonline.com/{TENANT_ID}/v2.0",
        )
    except jwt.PyJWTError as ex:
        raise AuthError(f"Invalid token: {ex}")

    user = claims.get("preferred_username") or claims.get("oid", "unknown")

    # Group overage: above 200 groups, Entra ID puts a pointer instead of the
    # list. The groups must then be read from Microsoft Graph
    # (GET /me/transitiveMemberOf). Until that is wired, we refuse: fail closed.
    if "_claim_names" in claims and "groups" in claims.get("_claim_names", {}):
        raise AuthError("Group overage: read groups from Microsoft Graph (not implemented)")

    return user, claims.get("groups", [])


def get_current_user():
    """Return (user_name, [group_ids]). Raises AuthError if the user cannot be identified."""
    if AUTH_MODE == "entra":
        return _entra_user()
    return _demo_user()
