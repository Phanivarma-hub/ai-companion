import base64
from email.mime.text import MIMEText
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from gmail.token_manager import load_token, save_token

class GmailClientError(Exception):
    pass

class GmailAuthRequiredError(GmailClientError):
    pass

def get_service():
    """
    Builds and returns the Gmail API service client.
    Auto-refreshes credentials if expired.
    Raises GmailAuthRequiredError if credentials are not found.
    """
    creds = load_token()
    if not creds:
        raise GmailAuthRequiredError("Gmail integration not connected. Please login through Google Settings.")
    
    if creds.expired:
        if creds.refresh_token:
            try:
                creds.refresh(Request())
                save_token(creds)
            except Exception as e:
                raise GmailAuthRequiredError(f"Failed to refresh session: {str(e)}")
        else:
            raise GmailAuthRequiredError("Gmail session expired and no refresh token available. Please re-authenticate.")
            
    try:
        service = build('gmail', 'v1', credentials=creds)
        return service
    except Exception as e:
        raise GmailClientError(f"Failed to build Gmail service client: {str(e)}")

def parse_message_details(msg_detail):
    """Helper to parse headers and decode the body content of a Gmail message resource."""
    payload = msg_detail.get('payload', {})
    headers = payload.get('headers', [])
    
    subject = "No Subject"
    sender = "Unknown Sender"
    date = ""
    message_id_header = ""
    references_header = ""
    
    for h in headers:
        name = h.get('name', '').lower()
        if name == 'subject':
            subject = h.get('value')
        elif name == 'from':
            sender = h.get('value')
        elif name == 'date':
            date = h.get('value')
        elif name == 'message-id':
            message_id_header = h.get('value')
        elif name == 'references':
            references_header = h.get('value')
            
    # Extract body text (prefer text/plain)
    body = ""
    def extract_body(part):
        body_text = ""
        mime_type = part.get('mimeType', '')
        body_data = part.get('body', {}).get('data', '')
        
        if mime_type == 'text/plain' and body_data:
            try:
                body_text = base64.urlsafe_b64decode(body_data).decode('utf-8', errors='ignore')
            except Exception:
                pass
        elif 'parts' in part:
            for subpart in part['parts']:
                sub_body = extract_body(subpart)
                if sub_body:
                    body_text += "\n" + sub_body
        return body_text

    body = extract_body(payload)
    if not body.strip():
        # Fallback if no parts found
        body_data = payload.get('body', {}).get('data', '')
        if body_data:
            try:
                body = base64.urlsafe_b64decode(body_data).decode('utf-8', errors='ignore')
            except Exception:
                pass
                
    return {
        "id": msg_detail.get('id'),
        "threadId": msg_detail.get('threadId'),
        "subject": subject,
        "sender": sender,
        "date": date,
        "message_id_header": message_id_header,
        "references_header": references_header,
        "body": body.strip()
    }

def send_message(recipient: str, subject: str, body: str) -> dict:
    """Sends a new email message via the Gmail API."""
    service = get_service()
    
    message = MIMEText(body)
    message['to'] = recipient
    message['subject'] = subject
    
    # URL safe base64 encoding of raw MIME message bytes
    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
    
    try:
        sent_msg = service.users().messages().send(
            userId='me',
            body={'raw': raw_message}
        ).execute()
        return {
            "success": True,
            "message_id": sent_msg.get('id'),
            "recipient": recipient
        }
    except Exception as e:
        raise GmailClientError(f"Gmail API send failed: {str(e)}")

def list_messages(query: str, max_results: int = 10) -> list:
    """Lists and searches messages in the Gmail inbox."""
    service = get_service()
    try:
        results = service.users().messages().list(
            userId='me',
            q=query,
            maxResults=max_results
        ).execute()
        
        messages = results.get('messages', [])
        summaries = []
        
        for m in messages:
            try:
                msg_detail = service.users().messages().get(
                    userId='me',
                    id=m['id'],
                    format='metadata',
                    metadataHeaders=['From', 'Subject', 'Date']
                ).execute()
                
                # Simple extraction for quick list response
                headers = msg_detail.get('payload', {}).get('headers', [])
                subject = "No Subject"
                sender = "Unknown Sender"
                date = ""
                for h in headers:
                    name = h.get('name', '').lower()
                    if name == 'subject':
                        subject = h.get('value')
                    elif name == 'from':
                        sender = h.get('value')
                    elif name == 'date':
                        date = h.get('value')
                
                summaries.append({
                    "message_id": m['id'],
                    "sender": sender,
                    "subject": subject,
                    "date": date
                })
            except Exception as e:
                print(f"[!] Error fetching metadata for message {m['id']}: {str(e)}")
                
        return summaries
    except Exception as e:
        raise GmailClientError(f"Gmail API search failed: {str(e)}")

def get_message(message_id: str) -> dict:
    """Retrieves full details of a specific message by its ID."""
    service = get_service()
    try:
        msg_detail = service.users().messages().get(
            userId='me',
            id=message_id,
            format='full'
        ).execute()
        return parse_message_details(msg_detail)
    except Exception as e:
        raise GmailClientError(f"Gmail API get message failed: {str(e)}")

def reply_to_message(message_id: str, reply_text: str) -> dict:
    """Sends a reply to an existing email thread using Gmail threading."""
    service = get_service()
    try:
        # Retrieve the original message
        original = get_message(message_id)
        
        thread_id = original['threadId']
        orig_msg_id = original['message_id_header']
        orig_subject = original['subject']
        orig_sender = original['sender']
        
        # Determine recipient of the reply (original sender)
        recipient = orig_sender
        # Clean up recipient format, extracting email from "Name <email@domain.com>"
        if '<' in recipient and '>' in recipient:
            recipient = recipient.split('<')[1].split('>')[0]
            
        # Ensure subject starts with "Re:"
        subject = orig_subject
        if not subject.lower().startswith('re:'):
            subject = f"Re: {subject}"
            
        # Create MIME message
        message = MIMEText(reply_text)
        message['to'] = recipient
        message['subject'] = subject
        
        # Threading headers
        if orig_msg_id:
            message['In-Reply-To'] = orig_msg_id
            
            # Combine references if they exist
            orig_references = original.get('references_header', '')
            if orig_references:
                message['References'] = f"{orig_references} {orig_msg_id}"
            else:
                message['References'] = orig_msg_id

        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
        
        sent_msg = service.users().messages().send(
            userId='me',
            body={
                'raw': raw_message,
                'threadId': thread_id
            }
        ).execute()
        
        return {
            "success": True,
            "message_id": sent_msg.get('id'),
            "recipient": recipient
        }
        
    except Exception as e:
        raise GmailClientError(f"Gmail API reply failed: {str(e)}")
