from memory.memory_store import read_json_file, write_json_file

def get_profile() -> dict:
    return read_json_file("profile.json")

def get_preferences() -> dict:
    return read_json_file("preferences.json")

def get_facts() -> dict:
    return read_json_file("facts.json")

def get_summaries() -> dict:
    return read_json_file("summaries.json")

def save_profile(data: dict) -> bool:
    return write_json_file("profile.json", data)

def save_preferences(data: dict) -> bool:
    return write_json_file("preferences.json", data)

def save_facts(data: dict) -> bool:
    return write_json_file("facts.json", data)

def save_summaries(data: dict) -> bool:
    return write_json_file("summaries.json", data)
