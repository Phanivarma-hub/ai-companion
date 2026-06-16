import os
import json
from typing import Dict, Any, Optional

class ContactStore:
    def __init__(self, data_path: Optional[str] = None):
        if data_path is None:
            # Resolve default path relative to this file: backend/data/contacts.json
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.data_path = os.path.join(base_dir, "data", "contacts.json")
        else:
            self.data_path = data_path
        
        self.contacts = {}
        self.load_contacts()

    def load_contacts(self) -> None:
        """Loads contacts from contacts.json if it exists."""
        if os.path.exists(self.data_path):
            try:
                with open(self.data_path, "r", encoding="utf-8") as f:
                    self.contacts = json.load(f)
            except Exception as e:
                print(f"[!] Error loading contacts.json: {str(e)}")
                self.contacts = {}
        else:
            # Create a default file if missing
            self.contacts = {
                "mom": {"display_name": "Mom"},
                "dad": {"display_name": "Dad"},
                "rahul": {"display_name": "Rahul"}
            }
            self.save_contacts()

    def save_contacts(self) -> None:
        """Saves current contacts dict to contacts.json."""
        try:
            os.makedirs(os.path.dirname(self.data_path), exist_ok=True)
            with open(self.data_path, "w", encoding="utf-8") as f:
                json.dump(self.contacts, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[!] Error saving contacts.json: {str(e)}")

    def get_contact_display_name(self, query: str) -> str:
        """
        Resolves a search query/alias to a display name.
        If a direct alias matches (case-insensitive key), returns display_name.
        Otherwise, returns the normalized query.
        """
        if not query:
            return ""
        
        normalized_query = query.strip().lower()
        
        # 1. Exact alias match (e.g. 'mom')
        if normalized_query in self.contacts:
            return self.contacts[normalized_query].get("display_name", query)
            
        # 2. Case-insensitive search on display name values or other aliases
        for key, info in self.contacts.items():
            disp = info.get("display_name", "")
            if disp.lower() == normalized_query:
                return disp
                
        # 3. Fallback: Return query capitalized or as is
        return query
