"""One-time OAuth flow to get a Gmail refresh token.

Run once per Gmail account. Adds the refresh token to your .env file.

Usage:
    uv run python scripts/gmail_auth.py

Requires in .env (or environment):
    GMAIL_CLIENT_ID
    GMAIL_CLIENT_SECRET

After running, add the printed REFRESH_TOKEN to .env as:
    GMAIL_PERSONAL_REFRESH_TOKEN=<token>   (for your personal account)
    GMAIL_WORK_REFRESH_TOKEN=<token>       (for your work account)
"""

import os
import sys

from dotenv import load_dotenv
from google_auth_oauthlib.flow import InstalledAppFlow

load_dotenv()

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
]


def main() -> None:
    client_id = os.environ.get("GMAIL_CLIENT_ID", "")
    client_secret = os.environ.get("GMAIL_CLIENT_SECRET", "")

    if not client_id or not client_secret:
        print("ERROR: GMAIL_CLIENT_ID and GMAIL_CLIENT_SECRET must be set in .env")
        print()
        print("Steps:")
        print("  1. Go to https://console.cloud.google.com/")
        print("  2. Create a project (or select existing)")
        print("  3. Enable the Gmail API")
        print("  4. Create OAuth 2.0 credentials (Desktop app)")
        print("  5. Copy Client ID and Client Secret to .env")
        sys.exit(1)

    client_config = {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uris": ["urn:ietf:wg:oauth:2.0:oob", "http://localhost"],
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    }

    flow = InstalledAppFlow.from_client_config(client_config, scopes=SCOPES)
    creds = flow.run_local_server(port=0)

    print()
    print("=" * 60)
    print("SUCCESS — add this to your .env file:")
    print("=" * 60)
    print()
    print(f"GMAIL_PERSONAL_REFRESH_TOKEN={creds.refresh_token}")
    print()
    print("(Use GMAIL_WORK_REFRESH_TOKEN= instead if this is a work account)")
    print()


if __name__ == "__main__":
    main()
