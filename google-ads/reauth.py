#!/usr/bin/env python3
"""Re-authenticate Google Ads MCP by refreshing the OAuth refresh_token.

Reads client_id/client_secret from google-ads.yaml, runs the OAuth consent
flow with the adwords scope, then writes the new refresh_token back into
google-ads.yaml. Backs up the previous yaml to google-ads-old.yaml.

Usage:
    ./.venv/bin/python reauth.py
"""

import os
import shutil

import yaml
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/adwords"]

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "google-ads.yaml")
BACKUP_PATH = os.path.join(os.path.dirname(__file__), "google-ads-old.yaml")


def main():
    with open(CONFIG_PATH) as f:
        config = yaml.safe_load(f)

    client_config = {
        "installed": {
            "client_id": config["client_id"],
            "client_secret": config["client_secret"],
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost"],
        }
    }

    print(f"Config: {CONFIG_PATH}")
    print(f"Scopes: {SCOPES}")
    print()
    print("A browser window will open for Google OAuth consent.")
    print("Grant access to Google Ads (adwords scope).")
    print()

    flow = InstalledAppFlow.from_client_config(client_config, scopes=SCOPES)
    credentials = flow.run_local_server(port=0)

    if not credentials.refresh_token:
        raise SystemExit(
            "No refresh_token returned. Revoke the app in your Google account "
            "and re-run so consent prompts for offline access."
        )

    shutil.copy2(CONFIG_PATH, BACKUP_PATH)
    config["refresh_token"] = credentials.refresh_token

    with open(CONFIG_PATH, "w") as f:
        yaml.safe_dump(config, f, default_flow_style=False, sort_keys=False)

    print()
    print(f"Previous config backed up to {BACKUP_PATH}")
    print(f"New refresh_token written to {CONFIG_PATH}")
    print("Restart the google-ads MCP server to pick up the new token.")


if __name__ == "__main__":
    main()
