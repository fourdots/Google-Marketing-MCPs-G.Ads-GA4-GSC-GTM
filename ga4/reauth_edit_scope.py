#!/usr/bin/env python3
"""Re-authenticate Application Default Credentials with analytics.edit scope.

This bypasses gcloud CLI (which may be broken) and writes ADC credentials
directly to ~/.config/gcloud/application_default_credentials.json.

Usage:
    python3 reauth_edit_scope.py
"""

import json
import os

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/analytics.edit",
    "https://www.googleapis.com/auth/analytics.readonly",
    "https://www.googleapis.com/auth/cloud-platform",
]

CLIENT_SECRETS_FILE = os.path.join(os.path.dirname(__file__), "client_secrets.json")
ADC_PATH = os.path.expanduser("~/.config/gcloud/application_default_credentials.json")


def main():
    print(f"Client secrets: {CLIENT_SECRETS_FILE}")
    print(f"Scopes: {SCOPES}")
    print(f"Output: {ADC_PATH}")
    print()
    print("A browser window will open for Google OAuth consent.")
    print("Grant access to Google Analytics (edit + readonly) and Cloud Platform.")
    print()

    flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS_FILE, scopes=SCOPES)
    credentials = flow.run_local_server(port=0)

    # Read client_id and client_secret from the secrets file
    with open(CLIENT_SECRETS_FILE) as f:
        client_config = json.load(f)["installed"]

    adc = {
        "account": "",
        "client_id": client_config["client_id"],
        "client_secret": client_config["client_secret"],
        "refresh_token": credentials.refresh_token,
        "type": "authorized_user",
        "universe_domain": "googleapis.com",
    }

    os.makedirs(os.path.dirname(ADC_PATH), exist_ok=True)
    with open(ADC_PATH, "w") as f:
        json.dump(adc, f, indent=2)

    print()
    print(f"Credentials saved to {ADC_PATH}")
    print("Scopes granted: analytics.edit + analytics.readonly + cloud-platform")
    print("You can now restart your MCP servers.")


if __name__ == "__main__":
    main()
