from gmail.gmail_client import list_messages, get_message, GmailAuthRequiredError, GmailClientError
from memory.memory_classifier import call_gemini_api

def summarize_emails(limit: int = 10) -> dict:
    """Fetches unread inbox emails, extracts content, and generates a digest using Gemini."""
    try:
        # Retrieve unread messages
        emails_list = list_messages(query="is:unread label:INBOX", max_results=limit)
        if not emails_list:
            return {
                "success": True,
                "message": "No unread emails found.",
                "data": {
                    "summary": "You have no unread emails.",
                    "emails_count": 0
                }
            }
            
        # Retrieve content for each email
        detailed_emails = []
        for m in emails_list:
            try:
                detail = get_message(m["message_id"])
                detailed_emails.append(detail)
            except Exception as ex:
                print(f"[!] Error fetching detail for email {m['message_id']}: {str(ex)}")
                
        if not detailed_emails:
            return {
                "success": True,
                "message": "Could not fetch details for any unread emails.",
                "data": {
                    "summary": "Failed to retrieve email content for summarization.",
                    "emails_count": len(emails_list)
                }
            }
            
        # Construct summary prompt for Gemini
        email_data_str = ""
        for i, email in enumerate(detailed_emails, 1):
            email_data_str += f"\n--- Email {i} ---\n"
            email_data_str += f"Sender: {email.get('sender', 'Unknown')}\n"
            email_data_str += f"Subject: {email.get('subject', 'No Subject')}\n"
            email_data_str += f"Date: {email.get('date', '')}\n"
            email_data_str += f"Content: {email.get('body', '')[:1000]}\n" # Limit body to 1000 chars to avoid prompt bloat
            
        system_instruction = (
            "You are a helpful inbox assistant. Summarize the user's unread emails into a concise, readable digest. "
            "Group or list them clearly by sender, and provide a 1-2 sentence description of each email's key information."
        )
        
        prompt = f"Please summarize the following unread emails:\n{email_data_str}"
        
        summary_text = call_gemini_api(prompt, system_instruction=system_instruction)
        
        return {
            "success": True,
            "message": f"Summarized {len(detailed_emails)} unread email(s).",
            "data": {
                "summary": summary_text,
                "emails_count": len(detailed_emails),
                "emails": [
                    {
                        "message_id": e["id"],
                        "sender": e["sender"],
                        "subject": e["subject"],
                        "date": e["date"]
                    } for e in detailed_emails
                ]
            }
        }
        
    except GmailAuthRequiredError as ae:
        return {
            "success": False,
            "auth_required": True,
            "message": str(ae),
            "data": {}
        }
    except GmailClientError as ce:
        return {
            "success": False,
            "message": str(ce),
            "data": {}
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Unexpected error during email summarization: {str(e)}",
            "data": {}
        }
