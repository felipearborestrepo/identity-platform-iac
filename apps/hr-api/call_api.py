"""
Client for the NovaLab HR API.
Signs a user in to the Employee Portal, gets a token, and calls the API.

  python3 call_api.py           sends the ACCESS token (correct)
  python3 call_api.py idtoken   sends the ID token instead (a common mistake)
"""
import base64
import json
import os
import sys

import msal
import requests

CLIENT_ID = os.environ["NOVALAB_CLIENT_ID"]
TENANT_ID = os.environ["NOVALAB_TENANT_ID"]
HR_API_CLIENT_ID = os.environ["HR_API_CLIENT_ID"]

AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"
SCOPE = f"api://{HR_API_CLIENT_ID}/Employees.Read"
API_URL = "http://localhost:5001/employees"
MODE = sys.argv[1] if len(sys.argv) > 1 else "access"


def payload(token):
    """Decode a JWT's payload without verifying it (for display only)."""
    part = token.split(".")[1]
    part += "=" * (-len(part) % 4)
    return json.loads(base64.urlsafe_b64decode(part))


app = msal.PublicClientApplication(CLIENT_ID, authority=AUTHORITY)
result = app.acquire_token_interactive(scopes=[SCOPE], prompt="select_account")

if "error" in result:
    print("Sign-in failed:", result["error"], "-", result.get("error_description"))
    raise SystemExit(1)

if MODE == "idtoken":
    token, label = result["id_token"], "ID token (wrong for an API)"
else:
    token, label = result["access_token"], "Access token"

claims = payload(token)
print(f"\n=== Sending: {label} ===")
print("User:     ", claims.get("preferred_username"))
print("Audience: ", claims.get("aud"))
print("Scopes:   ", claims.get("scp"))
print("Groups:   ", claims.get("groups"))

response = requests.get(API_URL, headers={"Authorization": f"Bearer {token}"})
print(f"\n=== API response: {response.status_code} ===")
print(json.dumps(response.json(), indent=2))