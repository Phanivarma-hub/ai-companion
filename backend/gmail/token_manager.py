import os
from google.oauth2.credentials import Credentials

CREDENTIALS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "credentials")
TOKEN_PATH = os.path.join(CREDENTIALS_DIR, "token.json")

def load_token() -> Credentials | None:
    """Loads Google OAuth2 credentials from token.json if it exists."""
    if os.path.exists(TOKEN_PATH):
        try:
            # Load credentials from the serialized file
            return Credentials.from_authorized_user_file(TOKEN_PATH)
        except Exception as e:
            print(f"[!] Error loading token.json: {str(e)}")
            return None
    return None

def save_token(creds: Credentials) -> None:
    """Saves Google OAuth2 credentials to token.json."""
    os.makedirs(CREDENTIALS_DIR, exist_ok=True)
    try:
        with open(TOKEN_PATH, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
        print(f"[*] Credentials saved to {TOKEN_PATH}")
    except Exception as e:
        print(f"[!] Error writing to token.json: {str(e)}")

def delete_token() -> bool:
    """Removes token.json to disconnect the Gmail account."""
    if os.path.exists(TOKEN_PATH):
        try:
            os.remove(TOKEN_PATH)
            print("[*] Credentials token.json deleted successfully.")
            return True
        except Exception as e:
            print(f"[!] Error deleting token.json: {str(e)}")
            return False
    return False
