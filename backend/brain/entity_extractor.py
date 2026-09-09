import json
from typing import Dict, Any, List
from memory.memory_classifier import call_gemini_api

ENTITY_TYPES = ["person", "project", "technology", "topic", "concept", "organization", "location"]
RELATION_TYPES = ["works_on", "uses", "knows", "related_to", "part_of", "depends_on"]

EXTRACTION_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "entities": {
            "type": "ARRAY",
            "description": "List of key named entities detected in the text.",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "name": {
                        "type": "STRING",
                        "description": "Canonical name of the entity, title-cased or standard naming (e.g. 'FastAPI', 'Python', 'John Doe', 'Meiko')"
                    },
                    "type": {
                        "type": "STRING",
                        "enum": ENTITY_TYPES,
                        "description": "Category of entity."
                    },
                    "description": {
                        "type": "STRING",
                        "description": "Brief description of what this entity is or role it plays."
                    },
                    "aliases": {
                        "type": "ARRAY",
                        "items": {"type": "STRING"},
                        "description": "Alternative names or shorthand used."
                    }
                },
                "required": ["name", "type"]
            }
        },
        "relations": {
            "type": "ARRAY",
            "description": "Explicit or strongly implied relationships between detected entities or between the user and an entity.",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "source": {
                        "type": "STRING",
                        "description": "Name of the source entity (or 'User' if referring to the user)."
                    },
                    "target": {
                        "type": "STRING",
                        "description": "Name of the target entity."
                    },
                    "type": {
                        "type": "STRING",
                        "enum": RELATION_TYPES,
                        "description": "The relationship type."
                    },
                    "context": {
                        "type": "STRING",
                        "description": "Brief explanation of how they are connected."
                    }
                },
                "required": ["source", "target", "type"]
            }
        }
    },
    "required": ["entities", "relations"]
}

EXTRACTION_SYSTEM_INSTRUCTION = (
    "You are an expert Knowledge Graph Entity Extractor for an intelligent personal companion.\n"
    "Your mission is to analyze the input text and extract:\n"
    "1. High-value Named Entities: People, projects, software tools/languages, technical topics, core concepts, companies/orgs, and locations.\n"
    "2. Meaningful Relationships between these entities (or between 'User' and an entity).\n\n"
    "Guidelines:\n"
    "- Ignore trivial conversational pleasantries, transient thoughts, or generic filler words.\n"
    "- Canonicalize names cleanly (e.g., 'fastapi' -> 'FastAPI', 'react.js' -> 'React').\n"
    "- If no distinct entities or relationships exist, return empty arrays.\n"
    "- Always adhere strictly to the JSON schema."
)

def extract_entities_and_relations(text: str) -> Dict[str, Any]:
    """
    Extracts structured entities and relationship edges from unstructured text.
    """
    if not text or len(text.strip()) < 5:
        return {"entities": [], "relations": []}
        
    prompt = f"Text to extract knowledge from:\n\"\"\"\n{text.strip()}\n\"\"\""
    
    try:
        raw_res = call_gemini_api(
            prompt=prompt,
            system_instruction=EXTRACTION_SYSTEM_INSTRUCTION,
            response_schema=EXTRACTION_SCHEMA
        )
        data = json.loads(raw_res)
        return {
            "entities": data.get("entities", []),
            "relations": data.get("relations", [])
        }
    except Exception as e:
        print(f"[!] Knowledge extraction error: {e}")
        return {"entities": [], "relations": []}
