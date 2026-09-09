import os
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from gmail.token_manager import save_token, load_token

# Set in-secure transport environment variable to allow local HTTP testing
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

SCOPES = [
    'https://www.googleapis.com/auth/gmail.send',
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/calendar'
]

from config import config_manager

CREDENTIALS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "credentials",
    "credentials.json"
)

REDIRECT_URI = "http://127.0.0.1:8000/auth/callback"

# Temporary in-memory store for PKCE state validation
oauth_session_store = {}

def get_flow(redirect_uri: str = REDIRECT_URI) -> Flow:
    """Creates a Google OAuth Flow using settings.json config or falling back to credentials.json."""
    client_id = config_manager.get("google_client_id")
    client_secret = config_manager.get("google_client_secret")
    
    if client_id and client_secret:
        # Build client secrets config dynamically from settings.json
        client_config = {
            "web": {
                "client_id": client_id.strip(),
                "client_secret": client_secret.strip(),
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs"
            }
        }
        return Flow.from_client_config(
            client_config,
            scopes=SCOPES,
            redirect_uri=redirect_uri
        )
        
    # Fallback to local credentials.json
    if os.path.exists(CREDENTIALS_PATH):
        return Flow.from_client_secrets_file(
            CREDENTIALS_PATH,
            scopes=SCOPES,
            redirect_uri=redirect_uri
        )
        
    raise FileNotFoundError("Google OAuth Client ID & Secret are not configured in settings and credentials.json is missing.")


def get_login_url(redirect_uri: str = REDIRECT_URI) -> str:
    """Generates the authorization URL to redirect users for Google Login."""
    flow = get_flow(redirect_uri)
    # access_type='offline' and prompt='consent' are crucial to receive a refresh token.
    auth_url, state = flow.authorization_url(
        access_type='offline',
        prompt='consent'
    )
    # Save code_verifier mapped by state for token exchange step
    oauth_session_store[state] = flow.code_verifier
    return auth_url

def handle_callback_code(code: str, state: str, redirect_uri: str = REDIRECT_URI) -> bool:
    """Exchanges an OAuth code for tokens and saves them to token.json."""
    try:
        # Retrieve the code_verifier generated during initial authorization link step
        code_verifier = oauth_session_store.pop(state, None)
        if not code_verifier:
            print("[!] Warning: No code verifier found for this OAuth state.")
            
        flow = get_flow(redirect_uri)
        flow.fetch_token(code=code, code_verifier=code_verifier)
        creds = flow.credentials
        save_token(creds)
        return True
    except Exception as e:
        print(f"[!] Error in handle_callback_code: {str(e)}")
        return False

def get_connected_email(creds) -> str | None:
    """Fetches the connected email address using the Gmail API users.getProfile method."""
    try:
        # Check if expired and refresh if a refresh token is present
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            save_token(creds)
            
        # Build user profile client using credentials
        service = build('gmail', 'v1', credentials=creds)
        profile = service.users().getProfile(userId='me').execute()
        return profile.get('emailAddress')
    except Exception as e:
        print(f"[!] Error fetching Gmail profile details: {str(e)}")
        return None
