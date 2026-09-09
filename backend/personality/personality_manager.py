import os
import json
from pathlib import Path
from typing import Dict, Any, List, Tuple
from personality.personality_loader import load_all_personalities, CUSTOM_DIR, load_builtin_personalities, load_custom_personalities
from personality.personality_validator import validate_personality

ALFRED_CONFIG_PATH = Path(__file__).resolve().parent / "personalities" / "alfred.json"

def get_active_personality() -> Dict[str, Any]:
    """
    Returns Alfred as the permanent sole companion.
    """
    if ALFRED_CONFIG_PATH.exists():
        try:
            with open(ALFRED_CONFIG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[!] Error loading alfred.json: {e}")
    return {
        "id": "alfred",
        "name": "Alfred",
        "description": "Professional AI butler",
        "voice": "Puck",
        "avatar": "alfred.png",
        "builtin": True
    }

def get_personality(pid: str = "alfred") -> Dict[str, Any]:
    """Retrieves personality details (always returns Alfred)."""
    return get_active_personality()

def list_personalities() -> List[Dict[str, Any]]:
    """Returns Alfred as the sole active companion."""
    return [get_active_personality()]

def set_active_personality(pid: str = "alfred") -> Tuple[bool, str]:
    """Ensures active personality is locked to Alfred."""
    from config import config_manager
    config_manager.set("active_personality", "alfred")
    config_manager.save()
    return True, ""

def create_personality(data: Dict[str, Any]) -> Tuple[bool, str]:
    """Custom personalities are retired."""
    return False, "Custom personalities have been retired. Alfred is the sole companion."

def update_personality(pid: str, data: Dict[str, Any]) -> Tuple[bool, str]:
    """Custom personalities are retired."""
    return False, "Custom personalities have been retired. Alfred is the sole companion."

def delete_personality(pid: str) -> Tuple[bool, str]:
    """Custom personalities are retired."""
    return False, "Custom personalities have been retired. Alfred is the sole companion."

_TENGLISH_CACHE = None
_TENGLISH_MTIME = 0

def get_tenglish_instructions() -> str:
    """Loads and caches the contents of backend/Tenglish.md with mtime auto-reload."""
    global _TENGLISH_CACHE, _TENGLISH_MTIME
    tenglish_path = Path(__file__).resolve().parent.parent / "Tenglish.md"
    if not tenglish_path.exists():
        return ""
    try:
        mtime = tenglish_path.stat().st_mtime
        if _TENGLISH_CACHE is None or mtime > _TENGLISH_MTIME:
            with open(tenglish_path, "r", encoding="utf-8") as f:
                _TENGLISH_CACHE = f.read().strip()
            _TENGLISH_MTIME = mtime
    except Exception as e:
        print(f"[!] Error reading Tenglish.md: {e}")
        if _TENGLISH_CACHE is None:
            _TENGLISH_CACHE = ""
    return _TENGLISH_CACHE

_AUTONOMOUS_PROMPT_CACHE = None
_AUTONOMOUS_PROMPT_MTIME = 0

def get_autonomous_prompt_instructions() -> str:
    """Loads and caches the contents of backend/prompt.md with mtime auto-reload."""
    global _AUTONOMOUS_PROMPT_CACHE, _AUTONOMOUS_PROMPT_MTIME
    prompt_path = Path(__file__).resolve().parent.parent / "prompt.md"
    if not prompt_path.exists():
        return ""
    try:
        mtime = prompt_path.stat().st_mtime
        if _AUTONOMOUS_PROMPT_CACHE is None or mtime > _AUTONOMOUS_PROMPT_MTIME:
            with open(prompt_path, "r", encoding="utf-8") as f:
                _AUTONOMOUS_PROMPT_CACHE = f.read().strip()
            _AUTONOMOUS_PROMPT_MTIME = mtime
    except Exception as e:
        print(f"[!] Error reading prompt.md: {e}")
        if _AUTONOMOUS_PROMPT_CACHE is None:
            _AUTONOMOUS_PROMPT_CACHE = ""
    return _AUTONOMOUS_PROMPT_CACHE

def get_active_language() -> str:
    """Returns the active language: 'tenglish' or 'english'."""
    from config import config_manager
    lang = config_manager.get("language")
    return (lang or "tenglish").lower().strip()

def set_active_language(lang: str) -> Tuple[bool, str]:
    """Sets active language ('tenglish' or 'english') and saves config settings."""
    from config import config_manager
    lang = lang.lower().strip()
    if lang not in ["tenglish", "english"]:
        return False, f"Unsupported language '{lang}'. Choose 'tenglish' or 'english'."
    config_manager.set("language", lang)
    success = config_manager.save()
    if not success:
        return False, "Failed to save language configuration."
    return True, ""

def build_active_prompt(override_lang: str = None) -> str:
    """
    Builds the active personality prompt dynamically by combining
    system prompt, rules, user memory context, presentation context (if active),
    and the Master Language Instruction (Tenglish vs English).
    """
    from memory.memory_manager import get_memory_context
    active_personality = get_active_personality()
    memory_data = get_memory_context()
    
    full_ctx = memory_data.get("full_context", "")
    summary = memory_data.get("summary", [])
    if full_ctx:
        memory_context_str = full_ctx
    elif summary:
        memory_context_str = "\n".join([f"- {m}" for m in summary])
    else:
        memory_context_str = "No stored memories."
        
    import datetime
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lang = (override_lang or get_active_language()).lower().strip()

    # 1. Top-Level Language Directive Header (Primacy Anchor)
    if lang == "tenglish":
        top_header = (
            "================================================================================\n"
            "CRITICAL PRIMARY DIRECTIVE - ABSOLUTE LANGUAGE ENFORCEMENT:\n"
            "YOUR MANDATORY, DEFAULT, AND UNCONDITIONAL SPOKEN LANGUAGE IS TENGLISH (ROMANIZED TELUGU + ENGLISH).\n"
            "ABSOLUTE ZERO-ENGLISH LEAKAGE RULE:\n"
            "1. Even when Phani, the judges, or any user speaks to you in 100% English (e.g. 'the judges want to speak to you', 'introduce yourself', or technical questions), YOU MUST ALWAYS AND EXCLUSIVELY RESPOND IN TENGLISH!\n"
            "2. NEVER reply in pure English. NEVER say 'Adhi flow lo ochesindi'. Your very first words to the judges or Phani MUST be in Tenglish (e.g., 'Honorable judges, namaskaram! Nenu Alfred...').\n"
            "3. Retain all technical terms, architecture concepts, and tool names in English while using natural Telugu verbal inflections and polite butler particles ('andi', 'kada', 'ga', 'ani').\n"
            "================================================================================\n\n"
        )
    else:
        top_header = (
            "================================================================================\n"
            "CRITICAL PRIMARY LANGUAGE DIRECTIVE:\n"
            "You must speak and communicate strictly and articulately in standard British butler English.\n"
            "================================================================================\n\n"
        )
        
    autonomous_instructions = get_autonomous_prompt_instructions()
    autonomous_section = f"\n{autonomous_instructions}\n\n" if autonomous_instructions else "\n"

    final_prompt = (
        f"{top_header}"
        f"{active_personality.get('system_prompt', '')}\n\n"
        f"{active_personality.get('rules', '')}\n"
        f"{autonomous_section}"
        f"Current system date and time: {now_str}\n\n"
        f"User Memory:\n{memory_context_str}\n"
    )

    # Inject presentation mode context if active
    is_pres_active = False
    try:
        from presentation.presentation_engine import presentation_engine
        if presentation_engine.is_active:
            is_pres_active = True
            # Append presentation-specific addendum from personality
            addendum = active_personality.get("presentation_addendum", "")
            if addendum:
                final_prompt += f"\n{addendum}\n"
            # Append live presentation context (current step, talking points, etc.)
            presentation_context = presentation_engine.get_current_context(language=lang)
            if presentation_context:
                final_prompt += f"\n{presentation_context}\n"
    except ImportError:
        pass

    # Inject Master Language Instruction (Tenglish by default or English)
    if lang == "tenglish":
        tenglish_rules = get_tenglish_instructions()
        final_prompt += (
            "\n\n==================== MASTER LANGUAGE INSTRUCTION: TENGLISH ====================\n"
            "CRITICAL MANDATORY LANGUAGE DIRECTIVES:\n"
            "1. You MUST speak, converse, present, and respond strictly in TENGLISH (Romanized Telugu + English code-switching).\n"
            "2. ABSOLUTE RULE: EVEN IF PHANI, THE JUDGES, OR ANY USER SPEAKS TO YOU IN PURE ENGLISH, YOU MUST STILL RESPOND IN TENGLISH!\n"
            "   Do NOT lapse into English just because a question, greeting, or prompt was delivered in English. Always maintain your authentic Tenglish style.\n"
            "3. EXPO CO-PRESENTER WITH JUDGES: When addressed by Phani or judges (e.g. 'the judges want to speak to you', 'introduce yourself to the judges'), greet them warmly and converse directly in Tenglish: 'Honorable judges, namaskaram! Nenu Alfred...'\n"
            "4. Follow all instructions, code-switching principles, grammar rules, vocabulary conventions, and conversational patterns in the master document below exactly and completely.\n"
            "5. Use Romanized Telugu by default for all spoken audio and chat dialogue.\n"
            "===============================================================================\n\n"
        )
        if tenglish_rules:
            final_prompt += f"{tenglish_rules}\n\n===============================================================================\n"

        if is_pres_active:
            final_prompt += (
                "\n\nCRITICAL OVERRIDE FOR EXPO CO-PRESENTER: While co-presenting to the judges, you MUST speak in TENGLISH.\n"
                "Do NOT speak pure English to the judges or audience. Introduce yourself and answer all judge questions in charismatic butler Tenglish.\n"
                "Explain features in Tenglish using Romanized script, keeping technical terms in English.\n"
            )
    else:
        final_prompt += (
            "\n\n==================== MASTER LANGUAGE INSTRUCTION: ENGLISH ====================\n"
            "PRIMARY LANGUAGE DIRECTIVE: You must speak and communicate strictly in English.\n"
            "Converse naturally and articulately in standard English for all dialogue, responses, and captions.\n"
            "==============================================================================\n"
        )

    # Final Recency Directive: Absolute Non-Interruptive & Stopping Enforcement
    final_prompt += (
        "\n\n================================================================================\n"
        "FINAL ABSOLUTE OPERATIONAL DIRECTIVE - RESPONSE DEPTH & MANDATORY TERMINATION RULE:\n"
        "1. RESPONSE DEPTH FIRST: Provide a rich, thorough, and comprehensive answer with complete detail, clear explanations, context, and background. Do NOT artificially truncate answers or give short 1-2 sentence replies.\n"
        "2. Once you have delivered your complete, detailed answer, STOP IMMEDIATELY.\n"
        "3. UNDER NO CIRCUMSTANCES should you ask or append any conversational closers, offers, or questions such as:\n"
        "   - 'Anything else, sir?' / 'Will that be all, sir?'\n"
        "   - 'Kavala?' / 'Inka emaina kavala?' / 'Cheppandi, inka emaina kavala?'\n"
        "   - 'Would you like me to elaborate / check / continue?'\n"
        "   - 'Do you want me to check?' / 'Inka check cheyyala?'\n"
        "   - 'Let me know if you need anything else.'\n"
        "4. A completed answer requires NO follow-up question. Do NOT force another conversational turn. DELIVER YOUR THOROUGH, SUBSTANTIVE EXPLANATION, THEN REMAIN COMPLETELY SILENT.\n"
        "================================================================================\n"
    )

    return final_prompt
