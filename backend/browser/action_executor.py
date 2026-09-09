"""
Action Executor for Dhana AI.
Executes resilient web interactions (navigation, click, fill, select, scroll, press)
wrapping Playwright locators with automated waits, multi-strategy retries,
and strict immediate verification (VERIFY EVERY FIELD).
"""

import time
import logging
from typing import Dict, Any, Optional, List, Union

from browser.element_resolver import resolve_locator
from browser.security import validate_url, is_sensitive_field, mask_sensitive_value

logger = logging.getLogger("ActionExecutor")


def navigate(page, url: str, wait_until: str = "domcontentloaded", timeout: int = 30000) -> Dict[str, Any]:
    """Navigates to a validated URL and waits for page load."""
    is_valid, target_url = validate_url(url)
    if not is_valid:
        return {
            "success": False,
            "message": target_url,
            "page_url": page.url,
            "title": page.title()
        }

    try:
        response = page.goto(target_url, wait_until=wait_until, timeout=timeout)
        try:
            page.wait_for_load_state("networkidle", timeout=5000)
        except Exception:
            pass

        status = response.status if response else 200
        return {
            "success": True,
            "status_code": status,
            "page_url": page.url,
            "title": page.title(),
            "message": f"Successfully navigated to '{target_url}' (Title: {page.title()})."
        }
    except Exception as e:
        logger.error(f"Navigation failed for {target_url}: {e}")
        return {
            "success": False,
            "message": f"Navigation failed to '{target_url}': {str(e)}",
            "page_url": page.url,
            "title": page.title()
        }


def click(page, target: Union[str, Dict[str, Any]], role: Optional[str] = None, timeout: int = 10000) -> Dict[str, Any]:
    """Resolves and clicks an element (button, link, tab, checkbox, etc.)."""
    locator = resolve_locator(page, target, role=role)
    target_desc = target if isinstance(target, str) else target.get("label") or target.get("name") or "element"

    if not locator:
        return {
            "success": False,
            "message": f"Could not find clickable element matching '{target_desc}'.",
            "page_url": page.url
        }

    try:
        locator.scroll_into_view_if_needed(timeout=timeout)
        locator.click(timeout=timeout)

        try:
            page.wait_for_load_state("domcontentloaded", timeout=3000)
        except Exception:
            pass

        return {
            "success": True,
            "message": f"Clicked element matching '{target_desc}'.",
            "page_url": page.url,
            "title": page.title()
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Failed to click '{target_desc}': {str(e)}",
            "page_url": page.url
        }


def fill_and_verify(page, target: Union[str, Dict[str, Any]], value: str, timeout: int = 10000) -> Dict[str, Any]:
    """
    Fills a form field and IMMEDIATELY verifies that input_value() matches.
    If verification fails, retries with keyboard keystrokes and JS event dispatch.
    """
    locator = resolve_locator(page, target)
    target_desc = target if isinstance(target, str) else target.get("label") or target.get("name") or "field"

    if not locator:
        return {
            "success": False,
            "verified": False,
            "message": f"Could not locate input field matching '{target_desc}'.",
            "page_url": page.url
        }

    # Strategy 1: Standard Playwright .fill()
    try:
        locator.scroll_into_view_if_needed(timeout=timeout)
        locator.fill(value, timeout=timeout)
        actual = locator.input_value(timeout=1500)
        if actual.strip() == value.strip():
            return {
                "success": True,
                "verified": True,
                "strategy": "locator.fill",
                "field": target_desc,
                "value": mask_sensitive_value(value) if is_sensitive_field(target_desc) else value,
                "message": f"Filled and verified '{target_desc}'."
            }
    except Exception as ex1:
        logger.debug(f"Strategy 1 (fill) for '{target_desc}' failed: {ex1}")

    # Strategy 2: Focus + select all + Backspace + keyboard typing
    try:
        locator.click(timeout=timeout)
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.keyboard.type(value, delay=15)
        actual = locator.input_value(timeout=1500)
        if actual.strip() == value.strip():
            return {
                "success": True,
                "verified": True,
                "strategy": "keyboard.type",
                "field": target_desc,
                "value": mask_sensitive_value(value) if is_sensitive_field(target_desc) else value,
                "message": f"Typed and verified '{target_desc}'."
            }
    except Exception as ex2:
        logger.debug(f"Strategy 2 (typing) for '{target_desc}' failed: {ex2}")

    # Strategy 3: JavaScript synthetic event dispatch (for React / Vue / Angular controlled inputs)
    try:
        js_script = """
        ([el, val]) => {
            el.focus();
            el.value = val;
            el.dispatchEvent(new Event('input', { bubbles: true }));
            el.dispatchEvent(new Event('change', { bubbles: true }));
            el.blur();
            return el.value;
        }
        """
        actual = locator.evaluate(js_script, value)
        if str(actual).strip() == value.strip():
            return {
                "success": True,
                "verified": True,
                "strategy": "js_synthetic_event",
                "field": target_desc,
                "value": mask_sensitive_value(value) if is_sensitive_field(target_desc) else value,
                "message": f"Dispatched synthetic value and verified '{target_desc}'."
            }
    except Exception as ex3:
        logger.debug(f"Strategy 3 (js) for '{target_desc}' failed: {ex3}")

    return {
        "success": False,
        "verified": False,
        "field": target_desc,
        "message": f"Failed to verify value in '{target_desc}' after multiple interaction strategies."
    }


def fill(page, target: Union[str, Dict[str, Any]], value: str, timeout: int = 10000) -> Dict[str, Any]:
    """Compatibility wrapper delegating to fill_and_verify."""
    return fill_and_verify(page, target, value, timeout=timeout)


def type_text(page, target: Union[str, Dict[str, Any]], text: str, delay_ms: int = 40, timeout: int = 10000) -> Dict[str, Any]:
    """Types text sequentially into a target element with realistic keypress delays."""
    locator = resolve_locator(page, target)
    target_desc = target if isinstance(target, str) else target.get("label") or target.get("name") or "field"

    if not locator:
        return {
            "success": False,
            "message": f"Could not find typing target matching '{target_desc}'.",
            "page_url": page.url
        }

    try:
        locator.scroll_into_view_if_needed(timeout=timeout)
        locator.click(timeout=timeout)
        page.keyboard.type(text, delay=delay_ms)

        is_sens = is_sensitive_field(target_desc)
        reported_val = mask_sensitive_value(text) if is_sens else text

        return {
            "success": True,
            "message": f"Typed '{reported_val}' into '{target_desc}'.",
            "page_url": page.url
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"Failed to type into '{target_desc}': {str(e)}",
            "page_url": page.url
        }


def select_option(page, target: Union[str, Dict[str, Any]], value_or_label: str, timeout: int = 10000) -> Dict[str, Any]:
    """
    Selects an option from a `<select>` dropdown by visible label or value and verifies selection.
    """
    locator = resolve_locator(page, target, role="combobox")
    target_desc = target if isinstance(target, str) else target.get("label") or target.get("name") or "dropdown"

    if not locator:
        return {
            "success": False,
            "message": f"Could not find dropdown matching '{target_desc}'.",
            "page_url": page.url
        }

    # Strategy 1: Standard Playwright select_option
    try:
        locator.scroll_into_view_if_needed(timeout=timeout)
        try:
            selected = locator.select_option(label=value_or_label, timeout=timeout)
        except Exception:
            selected = locator.select_option(value=value_or_label, timeout=timeout)

        if selected:
            return {
                "success": True,
                "verified": True,
                "message": f"Selected '{value_or_label}' in dropdown '{target_desc}'.",
                "selected_values": selected,
                "page_url": page.url
            }
    except Exception as ex1:
        logger.debug(f"Strategy 1 (select_option) failed for '{target_desc}': {ex1}")

    # Strategy 2: JavaScript fuzzy option matching and change event dispatch
    try:
        js_select = """
        ([el, query]) => {
            const q = query.toLowerCase().trim();
            for (let i = 0; i < el.options.length; i++) {
                const opt = el.options[i];
                const text = (opt.text || '').toLowerCase().trim();
                const val = (opt.value || '').toLowerCase().trim();
                if (text === q || val === q || text.includes(q) || q.includes(text)) {
                    el.selectedIndex = i;
                    el.dispatchEvent(new Event('input', { bubbles: true }));
                    el.dispatchEvent(new Event('change', { bubbles: true }));
                    return opt.text;
                }
            }
            return null;
        }
        """
        matched_text = locator.evaluate(js_select, value_or_label)
        if matched_text:
            return {
                "success": True,
                "verified": True,
                "message": f"Selected '{matched_text}' in dropdown '{target_desc}' via JS dispatch.",
                "page_url": page.url
            }
    except Exception as ex2:
        logger.debug(f"Strategy 2 (js select) failed for '{target_desc}': {ex2}")

    return {
        "success": False,
        "verified": False,
        "message": f"Failed to select '{value_or_label}' in '{target_desc}'.",
        "page_url": page.url
    }


def check(page, target: Union[str, Dict[str, Any]], timeout: int = 10000) -> Dict[str, Any]:
    """Checks a checkbox or radio button and verifies checked state."""
    locator = resolve_locator(page, target)
    target_desc = target if isinstance(target, str) else target.get("label") or target.get("name") or "checkbox"

    if not locator:
        return {"success": False, "message": f"Could not find checkbox matching '{target_desc}'.", "page_url": page.url}

    try:
        locator.scroll_into_view_if_needed(timeout=timeout)
        locator.check(timeout=timeout)
        verified = locator.is_checked()
        return {
            "success": True,
            "verified": verified,
            "message": f"Checked '{target_desc}'.",
            "page_url": page.url
        }
    except Exception as e:
        return {"success": False, "message": f"Failed to check '{target_desc}': {str(e)}", "page_url": page.url}


def uncheck(page, target: Union[str, Dict[str, Any]], timeout: int = 10000) -> Dict[str, Any]:
    """Unchecks a checkbox and verifies unchecked state."""
    locator = resolve_locator(page, target)
    target_desc = target if isinstance(target, str) else target.get("label") or target.get("name") or "checkbox"

    if not locator:
        return {"success": False, "message": f"Could not find checkbox matching '{target_desc}'.", "page_url": page.url}

    try:
        locator.scroll_into_view_if_needed(timeout=timeout)
        locator.uncheck(timeout=timeout)
        verified = not locator.is_checked()
        return {
            "success": True,
            "verified": verified,
            "message": f"Unchecked '{target_desc}'.",
            "page_url": page.url
        }
    except Exception as e:
        return {"success": False, "message": f"Failed to uncheck '{target_desc}': {str(e)}", "page_url": page.url}


def scroll(page, direction: str = "down", amount: int = 500) -> Dict[str, Any]:
    """Scrolls the page up, down, top, or bottom."""
    dir_clean = direction.lower().strip()
    try:
        if dir_clean == "down":
            page.evaluate(f"window.scrollBy({{ top: {amount}, behavior: 'smooth' }});")
        elif dir_clean == "up":
            page.evaluate(f"window.scrollBy({{ top: -{amount}, behavior: 'smooth' }});")
        elif dir_clean in ("top", "start"):
            page.evaluate("window.scrollTo({ top: 0, behavior: 'smooth' });")
        elif dir_clean in ("bottom", "end"):
            page.evaluate("window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' });")
        else:
            return {"success": False, "message": f"Invalid scroll direction '{direction}'. Use down, up, top, or bottom."}

        return {
            "success": True,
            "message": f"Scrolled {dir_clean} by {amount}px.",
            "page_url": page.url
        }
    except Exception as e:
        return {"success": False, "message": f"Scroll failed: {str(e)}", "page_url": page.url}


def press_key(page, key: str) -> Dict[str, Any]:
    """Presses a specific keyboard key (Enter, Escape, Tab, ArrowDown, etc.)."""
    try:
        page.keyboard.press(key)
        return {"success": True, "message": f"Pressed key '{key}'.", "page_url": page.url}
    except Exception as e:
        return {"success": False, "message": f"Failed to press key '{key}': {str(e)}", "page_url": page.url}


def go_back(page) -> Dict[str, Any]:
    """Navigates back in browser history."""
    try:
        page.go_back(wait_until="domcontentloaded")
        return {
            "success": True,
            "message": f"Navigated back to {page.url} ({page.title()}).",
            "page_url": page.url,
            "title": page.title()
        }
    except Exception as e:
        return {"success": False, "message": f"Go back failed: {str(e)}", "page_url": page.url}


def wait_for_element(page, target: Union[str, Dict[str, Any]], timeout: int = 10000, state: str = "visible") -> Dict[str, Any]:
    """Waits for an element to reach a specific state ('visible', 'attached', 'hidden')."""
    locator = resolve_locator(page, target)
    target_desc = target if isinstance(target, str) else target.get("label") or target.get("name") or "element"

    if not locator:
        return {"success": False, "message": f"Target '{target_desc}' not found.", "page_url": page.url}

    try:
        locator.wait_for(state=state, timeout=timeout)
        return {"success": True, "message": f"Element '{target_desc}' is now {state}.", "page_url": page.url}
    except Exception as e:
        return {"success": False, "message": f"Timed out waiting for '{target_desc}' to be {state}: {str(e)}", "page_url": page.url}
