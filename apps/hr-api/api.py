"""
NovaLab HR API: a resource server protected with OAuth 2.0 access tokens from Entra ID.
Every request must carry a valid access token, issued for this API,
with the Employees.Read scope, for a user in an allowed group.
"""
import os
from pathlib import Path

import jwt
import yaml
from flask import Flask, jsonify, request

TENANT_ID = os.environ["NOVALAB_TENANT_ID"]
API_CLIENT_ID = os.environ["HR_API_CLIENT_ID"]
ALLOWED_GROUPS = set(os.environ["HR_ALLOWED_GROUP_IDS"].split(","))
REQUIRED_SCOPE = "Employees.Read"

ISSUER = f"https://login.microsoftonline.com/{TENANT_ID}/v2.0"
JWKS_URL = f"https://login.microsoftonline.com/{TENANT_ID}/discovery/v2.0/keys"
USERS_FILE = Path(__file__).resolve().parents[2] / "entra" / "users.yaml"

app = Flask(__name__)
jwks_client = jwt.PyJWKClient(JWKS_URL)


def deny(status, reason):
    print(f"-> {status}: {reason}")
    return jsonify(error=reason), status


def check_token():
    """Return (claims, None) if the request is allowed, or (None, error_response)."""
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None, deny(401, "missing bearer token")
    token = auth[len("Bearer "):]

    # 401 checks: is this a genuine token, issued for this API?
    try:
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=API_CLIENT_ID,
            issuer=ISSUER,
        )
    except jwt.InvalidAudienceError:
        return None, deny(401, "token was issued for a different audience (aud)")
    except jwt.InvalidIssuerError:
        return None, deny(401, "token was issued by an unexpected issuer (iss)")
    except jwt.ExpiredSignatureError:
        return None, deny(401, "token has expired (exp)")
    except jwt.PyJWTError as error:
        return None, deny(401, f"invalid token: {error}")

    # 403 checks: a genuine token, but is the caller allowed?
    scopes = claims.get("scp", "").split()
    if REQUIRED_SCOPE not in scopes:
        return None, deny(403, f"missing scope {REQUIRED_SCOPE}")
    if not ALLOWED_GROUPS & set(claims.get("groups", [])):
        return None, deny(403, "user is not in an allowed group (HR or IT)")

    return claims, None


@app.get("/employees")
def employees():
    claims, error = check_token()
    if error:
        return error

    print(f"-> 200: {claims.get('preferred_username')}")
    data = yaml.safe_load(USERS_FILE.read_text())
    people = [
        {
            "username": username,
            "name": details["display_name"],
            "department": details["department"],
            "title": details["job_title"],
            "enabled": details.get("enabled", True),
        }
        for username, details in data["users"].items()
    ]
    return jsonify(requested_by=claims.get("preferred_username"), employees=people)


if __name__ == "__main__":
    app.run(port=5001)