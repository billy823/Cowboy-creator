"""
Run this script once to authorize YouTube access and save the token file.
Usage: python -m app.auth.youtube_auth
"""
from app.services.youtube_service import _get_credentials

if __name__ == "__main__":
    creds = _get_credentials()
    print("YouTube authorization successful. Token saved.")
    print(f"Token file: {creds.token}")
