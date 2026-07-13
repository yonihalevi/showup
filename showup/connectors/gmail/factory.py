"""Gmail connector factory — builds connectors for all configured accounts from env."""

import os

from showup.connectors.gmail.connector import GmailConnector, GmailCredentials


def get_gmail_connectors() -> list[GmailConnector]:
    """Return a GmailConnector for each account whose refresh token is set in env.

    Reads:
      GMAIL_CLIENT_ID           — OAuth app credentials (shared across accounts)
      GMAIL_CLIENT_SECRET
      GMAIL_PERSONAL_REFRESH_TOKEN  → connector_type 'gmail_personal'
      GMAIL_WORK_REFRESH_TOKEN      → connector_type 'gmail_work'

    Returns an empty list if no accounts are configured.
    """
    client_id = os.environ.get("GMAIL_CLIENT_ID", "")
    client_secret = os.environ.get("GMAIL_CLIENT_SECRET", "")

    if not client_id or not client_secret:
        return []

    connectors: list[GmailConnector] = []

    accounts = [
        ("GMAIL_PERSONAL_REFRESH_TOKEN", "gmail_personal"),
        ("GMAIL_WORK_REFRESH_TOKEN", "gmail_work"),
    ]
    for env_var, connector_type in accounts:
        refresh_token = os.environ.get(env_var, "")
        if refresh_token:
            connectors.append(
                GmailConnector(
                    connector_type=connector_type,
                    credentials=GmailCredentials(
                        client_id=client_id,
                        client_secret=client_secret,
                        refresh_token=refresh_token,
                    ),
                )
            )

    return connectors
