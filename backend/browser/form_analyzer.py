"""
Form Intelligence & Semantic Mapping Engine for Dhana AI.
Extracts form structures, normalizes labels, semantically maps fields to Super Brain
memory or synthetic test data, resolves dropdown options, and validates states.
"""

import re
import string
import logging
from typing import Dict, Any, List, Optional, Tuple

logger = logging.getLogger("FormAnalyzer")

# Common CAPTCHA signatures
CAPTCHA_SELECTORS = [
    "iframe[src*='recaptcha']",
    "iframe[src*='hcaptcha']",
    "iframe[src*='challenges.cloudflare.com']",
    ".g-recaptcha",
    ".h-captcha",
    ".cf-turnstile",
    "#captcha",
    "[id*='captcha']",
    "[class*='captcha']"
]

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
PHONE_REGEX = re.compile(r"^\+?[0-9\s\-()]{7,20}$")

# Clearly synthetic test data for explicit random-data requests
SYNTHETIC_TEST_DATA = {
    "name": "Alex Kumar",
    "full_name": "Alex Kumar",
    "first_name": "Alex",
    "last_name": "Kumar",
    "email": "alex.kumar@example.com",
    "phone": "+91 90000 00000",
    "roll_number": "TEST-CM-001",
    "department": "Computer Engineering",
    "college": "SMT. B. Seetha Polytechnic",
    "message": "Interested in collaborating, participating in technical workshops, and building projects.",
    "address": "Campus Road, Bhimavaram, AP",
    "subject": "Club Membership / General Inquiry"
}


def normalize_label(text: str) -> str:
    """
    Normalizes a form label or attribute string:
    - Lowercases text
    - Replaces '/' with space
    - Strips asterisks, colons, punctuation
    - Normalizes abbreviations (e-mail -> email, no -> number)
    - Collapses whitespace
    """
    if not text:
        return ""

    s = text.lower()
    # Replace slashes and hyphens with space
    s = s.replace("/", " ").replace("\\", " ").replace("-", " ")
    # Remove punctuation like *, :, ., etc.
    s = re.sub(r"[\*\:\.\,\(\)\[\]\{\}\#\_\'\"\`\?]", " ", s)
    # Common abbreviation expansions
    s = re.sub(r"\bno\b", "number", s)
    s = re.sub(r"\be\s*mail\b", "email", s)
    s = re.sub(r"\btel\b", "phone", s)
    # Collapse multiple whitespaces
    s = re.sub(r"\s+", " ", s).strip()
    return s


def detect_captcha(page) -> Dict[str, Any]:
    """Inspects the page for presence of CAPTCHA challenges."""
    for sel in CAPTCHA_SELECTORS:
        try:
            loc = page.locator(sel).first
            if loc.count() > 0 and loc.is_visible():
                return {
                    "captcha_present": True,
                    "type": sel,
                    "message": "CAPTCHA challenge detected on the page. Human interaction required."
                }
        except Exception:
            continue

    return {"captcha_present": False, "type": None, "message": "No CAPTCHA detected."}


def classify_field_semantic_type(field: Dict[str, Any]) -> str:
    """
    Multi-signal semantic classifier:
    Inspects normalized label, placeholder, name attribute, id, autocomplete,
    surrounding text, and HTML input type.
    """
    f_type = (field.get("type") or "").lower()
    tag = (field.get("tag") or "").lower()

    norm_label = normalize_label(field.get("label") or "")
    norm_name = normalize_label(field.get("name") or "")
    norm_placeholder = normalize_label(field.get("placeholder") or "")
    norm_surrounding = normalize_label(field.get("surrounding_text") or "")
    norm_autocomplete = normalize_label(field.get("autocomplete") or "")
    norm_id = normalize_label(field.get("id") or "")

    # Combine signals with prioritization
    primary_signal = f"{norm_label} {norm_placeholder}"
    secondary_signal = f"{norm_name} {norm_id} {norm_autocomplete} {norm_surrounding}"
    all_signals = f"{primary_signal} {secondary_signal}"

    # 1. Email
    if f_type == "email" or "email" in norm_autocomplete or any(k in all_signals for k in ["email", "email address", "mail address", "contact email"]):
        return "email"

    # 2. Phone
    if f_type in ("tel", "phone") or "tel" in norm_autocomplete or any(k in all_signals for k in ["phone", "phone number", "mobile", "mobile number", "telephone", "contact number", "cell number"]):
        return "phone"

    # 3. Roll number / PIN
    if any(k in all_signals for k in [
        "pin roll number", "roll number", "roll no", "roll", "pin number", "pin",
        "student number", "student id", "registration number", "reg number",
        "enrollment number", "hall ticket", "hall ticket number", "matriculation"
    ]):
        return "roll_number"

    # 4. Department / Branch
    if any(k in all_signals for k in [
        "department branch", "department", "branch", "course", "stream",
        "specialization", "program", "faculty", "major", "field of study"
    ]):
        return "department"

    # 5. Name (Check full name before first/last name)
    if "name" in norm_autocomplete and "family" not in norm_autocomplete and "given" not in norm_autocomplete:
        return "name"
    if any(k in all_signals for k in ["full name", "fullname", "your name", "applicant name", "student name", "candidate name", "first and last name"]):
        return "name"
    if any(k in all_signals for k in ["first name", "firstname", "given name"]):
        return "first_name"
    if any(k in all_signals for k in ["last name", "lastname", "surname", "family name"]):
        return "last_name"
    # General 'name' when not roll_number or file name
    if "name" in primary_signal and not any(x in primary_signal for x in ["user", "host", "file"]):
        return "name"
    if "name" in norm_name and norm_name in ("name", "fullname", "full_name", "applicant_name", "user_name"):
        return "name"

    # 6. Message / Statement / Interests
    if tag == "textarea" or any(k in all_signals for k in [
        "statement interests", "statement", "interests", "message", "comments",
        "enquiry", "inquiry", "description", "remarks", "additional information",
        "about yourself", "why do you want", "feedback", "query", "body"
    ]):
        return "message"

    # 7. College / Organization / Institution
    if any(k in all_signals for k in ["college", "university", "institute", "institution", "school", "polytechnic", "organization", "company"]):
        return "college"

    # 8. Address
    if any(k in all_signals for k in ["street address", "address", "residence", "residential"]):
        return "address"
    if any(k in all_signals for k in ["city", "town", "district"]):
        return "city"
    if any(k in all_signals for k in ["state", "province", "region"]):
        return "state"
    if any(k in all_signals for k in ["zip code", "zip", "pincode", "pin code", "postal code", "postal"]):
        return "zip_code"

    # 9. Subject / Purpose
    if any(k in all_signals for k in ["subject", "purpose", "regarding", "topic"]):
        return "subject"

    # 10. Terms / Consent
    if any(k in all_signals for k in ["terms", "privacy", "agree", "consent", "accept", "conditions"]):
        return "terms_consent"

    return "unknown"


def match_select_option(options: List[Dict[str, Any]], target_value: str, allow_synthetic: bool = False) -> Optional[Dict[str, Any]]:
    """
    Finds the best matching `<option>` in a `<select>` element.
    Handles exact match, lowercase match, substring match, and acronym match.
    """
    if not options:
        return None

    # Filter out empty placeholder options like "Select Department..."
    real_options = [
        o for o in options
        if o.get("value") and o.get("text") and not any(k in o["text"].lower() for k in ["select", "choose", "--", "none"])
    ]
    if not real_options:
        real_options = [o for o in options if o.get("value") != ""]

    if not target_value:
        return real_options[0] if (allow_synthetic and real_options) else None

    norm_target = normalize_label(target_value)

    # 1. Exact or case-insensitive text match
    for o in real_options:
        norm_o_text = normalize_label(o.get("text", ""))
        norm_o_val = normalize_label(o.get("value", ""))
        if norm_target == norm_o_text or norm_target == norm_o_val:
            return o

    # 2. Substring containment match (e.g. 'computer engineering' in 'computer engineering cme')
    for o in real_options:
        norm_o_text = normalize_label(o.get("text", ""))
        if norm_target in norm_o_text or norm_o_text in norm_target:
            return o

    # 3. Word overlap match (e.g. 'computer' or 'mechanical')
    target_words = set(norm_target.split())
    best_match = None
    best_overlap = 0

    for o in real_options:
        o_words = set(normalize_label(o.get("text", "")).split())
        overlap = len(target_words.intersection(o_words))
        if overlap > best_overlap:
            best_overlap = overlap
            best_match = o

    if best_match and best_overlap > 0:
        return best_match

    # 4. Fallback if synthetic data mode enabled
    if allow_synthetic and real_options:
        return real_options[0]

    return None


def map_form_to_user_data(
    form_fields: List[Dict[str, Any]],
    user_data: Dict[str, Any],
    allow_synthetic: bool = False
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Produces an actionable fill plan by matching form fields with user data or synthetic fallbacks.
    Returns: (fill_plan: List[Dict], debug_log: List[Dict])
    """
    fill_plan = []
    debug_log = []

    for field in form_fields:
        tag = field.get("tag", "input").lower()
        f_type = field.get("type", "text").lower()

        if f_type in ("hidden", "submit", "button"):
            continue

        semantic_type = classify_field_semantic_type(field)
        is_required = field.get("required", False)

        # Stable target reference hierarchy for locator resolution
        target_ref = {
            "name": field.get("name") or "",
            "id": field.get("id") or "",
            "label": field.get("label") or "",
            "placeholder": field.get("placeholder") or "",
            "type": f_type,
            "tag": tag,
            "field_id": field.get("field_id") or ""
        }

        matched_value = None

        # Resolve value from user memory
        if semantic_type == "name":
            matched_value = user_data.get("name") or user_data.get("full_name")
        elif semantic_type == "first_name":
            name = user_data.get("name", "")
            matched_value = user_data.get("first_name") or (name.split()[0] if name else "")
        elif semantic_type == "last_name":
            name = user_data.get("name", "")
            matched_value = user_data.get("last_name") or (" ".join(name.split()[1:]) if len(name.split()) > 1 else "")
        elif semantic_type == "email":
            matched_value = user_data.get("email")
        elif semantic_type == "phone":
            matched_value = user_data.get("phone") or user_data.get("mobile")
        elif semantic_type == "roll_number":
            matched_value = user_data.get("roll_number") or user_data.get("pin") or user_data.get("student_id")
        elif semantic_type == "department":
            matched_value = user_data.get("department") or user_data.get("branch")
        elif semantic_type == "college":
            matched_value = user_data.get("college") or user_data.get("organization") or user_data.get("university")
        elif semantic_type == "address":
            matched_value = user_data.get("address")
        elif semantic_type == "city":
            matched_value = user_data.get("city")
        elif semantic_type == "state":
            matched_value = user_data.get("state")
        elif semantic_type == "zip_code":
            matched_value = user_data.get("zip_code") or user_data.get("pincode")
        elif semantic_type == "subject":
            matched_value = user_data.get("subject") or "Membership Inquiry"
        elif semantic_type == "message":
            matched_value = user_data.get("message") or "I am interested in learning more and collaborating on upcoming projects."
        elif semantic_type == "terms_consent":
            fill_plan.append({
                "target": target_ref,
                "action": "check",
                "semantic_type": semantic_type,
                "required": is_required
            })
            debug_log.append({
                "field": field.get("label") or field.get("name"),
                "type": f_type,
                "semantic_type": semantic_type,
                "action": "check",
                "required": is_required
            })
            continue

        # If user data lacked this field and synthetic fallback is authorized
        if not matched_value and allow_synthetic:
            matched_value = SYNTHETIC_TEST_DATA.get(semantic_type)
            logger.info(f"Using synthetic test data for '{semantic_type}': {matched_value}")

        # Dropdown / Select element handling
        if tag == "select":
            options = field.get("options", [])
            chosen_option = match_select_option(options, matched_value or "", allow_synthetic=allow_synthetic)
            if chosen_option:
                fill_plan.append({
                    "target": target_ref,
                    "action": "select",
                    "value": chosen_option.get("value") or chosen_option.get("text"),
                    "label": chosen_option.get("text"),
                    "semantic_type": semantic_type,
                    "required": is_required
                })
                debug_log.append({
                    "field": field.get("label") or field.get("name"),
                    "type": "select",
                    "semantic_type": semantic_type,
                    "selected_value": chosen_option.get("text"),
                    "required": is_required
                })
            elif is_required:
                fill_plan.append({
                    "target": target_ref,
                    "action": "missing_required",
                    "semantic_type": semantic_type,
                    "label": field.get("label") or field.get("name"),
                    "required": True
                })
            continue

        # Text input / textarea handling
        if matched_value:
            fill_plan.append({
                "target": target_ref,
                "action": "fill",
                "value": str(matched_value),
                "semantic_type": semantic_type,
                "required": is_required
            })
            debug_log.append({
                "field": field.get("label") or field.get("name"),
                "type": f_type,
                "semantic_type": semantic_type,
                "mapped_value": str(matched_value),
                "required": is_required
            })
        elif is_required:
            fill_plan.append({
                "target": target_ref,
                "action": "missing_required",
                "semantic_type": semantic_type,
                "label": field.get("label") or field.get("name"),
                "required": True
            })
            debug_log.append({
                "field": field.get("label") or field.get("name"),
                "type": f_type,
                "semantic_type": semantic_type,
                "status": "MISSING_REQUIRED",
                "required": True
            })

    return fill_plan, debug_log


def inspect_form_state(page, form_selector: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Constructs FORM_STATE representation of all fields on the page.
    Returns: List of { "field": str, "type": str, "required": bool, "value": str, "valid": bool, "error": str }
    """
    script = """
    (selector) => {
        const root = selector ? document.querySelector(selector) : document;
        if (!root) return [];
        
        const state = [];
        root.querySelectorAll('input, select, textarea').forEach(el => {
            const style = window.getComputedStyle(el);
            if (style.display === 'none' || style.visibility === 'hidden') return;
            
            const tag = el.tagName.toLowerCase();
            const type = (el.getAttribute('type') || (tag === 'textarea' ? 'textarea' : tag === 'select' ? 'select' : 'text')).toLowerCase();
            if (type === 'hidden' || type === 'submit' || type === 'button') return;

            const name = el.getAttribute('name') || el.id || el.getAttribute('placeholder') || 'unnamed_field';
            const val = tag === 'select' ? (el.options[el.selectedIndex] ? el.options[el.selectedIndex].text : '') : (el.value || '');
            const required = el.required || el.getAttribute('aria-required') === 'true';
            
            let isValid = true;
            let error = '';

            if (required && !val.trim() && type !== 'checkbox') {
                isValid = false;
                error = 'Required field is empty.';
            } else if (required && type === 'checkbox' && !el.checked) {
                isValid = false;
                error = 'Required checkbox is not checked.';
            } else if (type === 'email' && val.trim() && !/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(val.trim())) {
                isValid = false;
                error = 'Invalid email address format.';
            }

            state.push({
                field: name,
                type: type,
                required: required,
                value: val.trim(),
                valid: isValid,
                error: error
            });
        });
        return state;
    }
    """
    try:
        return page.evaluate(script, form_selector)
    except Exception as e:
        logger.warning(f"Error inspecting form state: {e}")
        return []


def validate_form_state(page, form_selector: Optional[str] = None) -> Tuple[bool, List[str]]:
    """
    Validates form fields for missing required values, email formats, and CAPTCHA.
    Returns: (is_valid: bool, error_messages: List[str])
    """
    errors = []

    # 1. Check for CAPTCHA
    captcha_res = detect_captcha(page)
    if captcha_res["captcha_present"]:
        errors.append("Form submission blocked: CAPTCHA challenge is active on the page.")

    # 2. Check DOM form field states
    field_states = inspect_form_state(page, form_selector)
    for f in field_states:
        if not f.get("valid"):
            errors.append(f"Field '{f.get('field')}': {f.get('error')}")

    return (len(errors) == 0, errors)
