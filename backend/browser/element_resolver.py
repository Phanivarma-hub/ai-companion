"""
DOM-First Element Resolver for Dhana AI.
Resolves UI elements using accessible roles, labels, placeholders, text content,
name/id attributes, and container heuristics rather than brittle coordinates.
"""

import re
import logging
from typing import Dict, Any, Optional, List, Union

logger = logging.getLogger("ElementResolver")

# Session cache of discovered elements per page URL: element_id -> metadata
ELEMENT_REGISTRY: Dict[str, Dict[str, Any]] = {}
PAGE_URL_FOR_REGISTRY: str = ""


def update_element_registry(page_url: str, elements: List[Dict[str, Any]]):
    """Caches discovered elements for the active page to allow ID-based referencing."""
    global ELEMENT_REGISTRY, PAGE_URL_FOR_REGISTRY
    PAGE_URL_FOR_REGISTRY = page_url
    ELEMENT_REGISTRY.clear()
    for el in elements:
        el_id = el.get("id")
        if el_id:
            ELEMENT_REGISTRY[el_id] = el


def clear_element_registry():
    """Clears the element cache."""
    global ELEMENT_REGISTRY, PAGE_URL_FOR_REGISTRY
    ELEMENT_REGISTRY.clear()
    PAGE_URL_FOR_REGISTRY = ""


def resolve_locator(
    page,
    target: Union[str, Dict[str, Any]],
    role: Optional[str] = None,
    label: Optional[str] = None,
    placeholder: Optional[str] = None,
    exact: bool = False
):
    """
    DOM-First locator resolution hierarchy:
    1. If target is a structured field dictionary (from form analysis)
       - Match by name attribute
       - Match by id attribute
       - Match by get_by_label
       - Match by get_by_placeholder
       - Match by container / label text
    2. If target is a cached element ID (e.g. 'elem_1') -> use cached metadata
    3. Explicit get_by_label
    4. Explicit get_by_role
    5. Explicit get_by_placeholder
    6. Exact/partial name or id attribute
    7. Container text heuristic (parent div containing label text)
    8. Visible text match
    9. CSS / XPath fallback
    """
    # ─── Case A: Structured Field Dictionary ───────────────────────────────
    if isinstance(target, dict):
        f_name = target.get("name", "").strip()
        f_id = target.get("id", "").strip()
        f_label = target.get("label", "").strip()
        f_ph = target.get("placeholder", "").strip()
        f_type = target.get("type", "").strip()
        f_tag = target.get("tag", "").strip() or "input"

        # 1. Direct name attribute match
        if f_name:
            try:
                loc = page.locator(f"{f_tag}[name='{f_name}'], [name='{f_name}']").first
                if loc.count() > 0:
                    return loc
            except Exception:
                pass

        # 2. Direct ID match
        if f_id:
            try:
                loc = page.locator(f"#{f_id}").first
                if loc.count() > 0:
                    return loc
            except Exception:
                pass

        # 3. get_by_label with clean label (strip asterisks)
        if f_label:
            clean_lbl = re.sub(r"[\*\:\.\,\#]", "", f_label).strip()
            for lbl_query in [f_label, clean_lbl]:
                if not lbl_query:
                    continue
                try:
                    loc = page.get_by_label(lbl_query, exact=False).first
                    if loc.count() > 0:
                        return loc
                except Exception:
                    pass

        # 4. get_by_placeholder
        if f_ph:
            try:
                loc = page.get_by_placeholder(f_ph, exact=False).first
                if loc.count() > 0:
                    return loc
            except Exception:
                pass

        # 5. Sibling / Parent container heuristic
        # e.g. <div><label>FULL NAME</label><input ... /></div>
        if f_label:
            clean_lbl = re.sub(r"[\*\:\.\,\#]", "", f_label).strip()
            escaped = clean_lbl.replace("'", "\\'")
            container_selectors = [
                f"div:has-text('{escaped}') > {f_tag}",
                f"div:has-text('{escaped}') {f_tag}",
                f"label:has-text('{escaped}') + {f_tag}",
                f":text('{escaped}') ~ {f_tag}"
            ]
            for sel in container_selectors:
                try:
                    loc = page.locator(sel).first
                    if loc.count() > 0:
                        return loc
                except Exception:
                    pass

        return None

    # ─── Case B: String Target ─────────────────────────────────────────────
    target_clean = (target or "").strip()
    if not target_clean:
        return None

    # 1. Cached Element ID lookup
    if target_clean in ELEMENT_REGISTRY:
        el_info = ELEMENT_REGISTRY[target_clean]
        c_name = el_info.get("name")
        c_id = el_info.get("id")
        c_role = el_info.get("role")
        c_label = el_info.get("label") or el_info.get("text")
        c_ph = el_info.get("placeholder")

        if c_name:
            try:
                loc = page.locator(f"[name='{c_name}']").first
                if loc.count() > 0:
                    return loc
            except Exception:
                pass

        if c_id and not c_id.startswith("elem_"):
            try:
                loc = page.locator(f"#{c_id}").first
                if loc.count() > 0:
                    return loc
            except Exception:
                pass

        if c_label:
            try:
                loc = page.get_by_label(c_label, exact=False).first
                if loc.count() > 0:
                    return loc
            except Exception:
                pass

        if c_ph:
            try:
                loc = page.get_by_placeholder(c_ph, exact=False).first
                if loc.count() > 0:
                    return loc
            except Exception:
                pass

    # 2. Priority 1: get_by_label
    search_label = label or target_clean
    clean_search = re.sub(r"[\*\:\.\,\#]", "", search_label).strip()
    for l_text in [search_label, clean_search]:
        if not l_text:
            continue
        try:
            loc = page.get_by_label(l_text, exact=exact).first
            if loc.count() > 0:
                return loc
        except Exception:
            pass

    # 3. Priority 2: get_by_role
    if role:
        try:
            loc = page.get_by_role(role, name=target_clean, exact=exact).first
            if loc.count() > 0:
                return loc
        except Exception:
            pass

    # 4. Priority 3: get_by_placeholder
    search_ph = placeholder or target_clean
    try:
        loc = page.get_by_placeholder(search_ph, exact=exact).first
        if loc.count() > 0:
            return loc
    except Exception:
        pass

    # 5. Stable name or id attribute
    escaped_val = target_clean.replace("'", "\\'")
    attr_selectors = [
        f"[name='{escaped_val}']",
        f"[id='{escaped_val}']",
        f"[name*='{escaped_val}']",
        f"[id*='{escaped_val}']",
        f"[aria-label*='{escaped_val}']"
    ]
    for sel in attr_selectors:
        try:
            loc = page.locator(sel).first
            if loc.count() > 0:
                return loc
        except Exception:
            pass

    # 6. Container heuristic: Parent div containing text and an input/select/textarea
    try:
        loc = page.locator(f"div:has-text('{escaped_val}') input, div:has-text('{escaped_val}') textarea, div:has-text('{escaped_val}') select").first
        if loc.count() > 0:
            return loc
    except Exception:
        pass

    # 7. Button / Link / Tab by role
    common_roles = ["button", "link", "combobox", "checkbox", "radio", "tab"]
    for r in common_roles:
        try:
            loc = page.get_by_role(r, name=target_clean, exact=exact).first
            if loc.count() > 0 and loc.is_visible():
                return loc
        except Exception:
            pass

    # 8. Visible text contains
    try:
        loc = page.get_by_text(target_clean, exact=exact).first
        if loc.count() > 0 and loc.is_visible():
            return loc
    except Exception:
        pass

    # 9. Fallback CSS or XPath if target looks like a selector
    if target_clean.startswith(("#", ".", "[", "button", "input", "a", "select", "textarea", "//", "xpath=")):
        try:
            loc = page.locator(target_clean).first
            if loc.count() > 0:
                return loc
        except Exception:
            pass

    return None
