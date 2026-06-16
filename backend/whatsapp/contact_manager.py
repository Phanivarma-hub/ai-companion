from whatsapp.contact_store import ContactStore

_store = ContactStore()

def resolve_contact(query: str) -> str:
    """
    Given a contact query/alias, returns the resolved display name.
    """
    return _store.get_contact_display_name(query)
