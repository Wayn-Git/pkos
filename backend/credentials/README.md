# Configuration Files

This directory holds credential and OAuth files that should **not** be
committed to version control.

## Expected files

| File | Purpose |
|------|---------|
| `client_secret.json` | Google OAuth client credentials (from Google Cloud Console) |
| `gmail_token.json` | Persisted Gmail OAuth refresh token (auto-generated) |

## Setup

1. Download your OAuth `credentials.json` from the Google Cloud Console.
2. Rename it to `client_secret.json` and place it in this directory.
3. On first Gmail authentication, `gmail_token.json` will be created
   automatically.
