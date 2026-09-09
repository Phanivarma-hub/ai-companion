"""
Public Browser Tools Interface for Dhana AI.
Exposes high-level, safe browser automation functions integrated with
Super Brain memory, page inspection, and form intelligence.
"""

import json
import logging
from typing import Dict, Any, Optional, List

from browser.browser_manager import get_browser_manager
from browser.security import validate_url, mask_sensitive_value
from browser.page_inspector import inspect_page, extract_page_text
from browser.element_resolver import resolve_locator
from browser.action_executor import (
    navigate as exec_navigate,
    click as exec_click,
    fill_and_verify as exec_fill,
    type_text as exec_type,
    select_option as exec_select,
    check as exec_check,
    uncheck as exec_uncheck,
    scroll as exec_scroll,
    press_key as exec_press,
    go_back as exec_back,
    wait_for_element
)
from browser.form_analyzer import (
    detect_captcha,
    map_form_to_user_data,
    validate_form_state,
    inspect_form_state,
    SYNTHETIC_TEST_DATA
)
from browser.error_recovery import (
    dismiss_cookie_banner,
    dismiss_blocking_popups,
    wait_for_page_stable
)
from browser.vision_fallback import identify_element_visually

logger = logging.getLogger("BrowserTools")


def _get_user_profile_data(allow_synthetic: bool = False) -> Dict[str, Any]:
    """Retrieves user identity, contact details, and preferences from Super Brain DB."""
    user_data = {
        "name": "",
        "full_name": "",
        "first_name": "",
        "last_name": "",
        "email": "",
        "phone": "",
        "mobile": "",
        "roll_number": "",
        "pin": "",
        "department": "",
        "branch": "",
        "college": "",
        "organization": "",
        "address": ""
    }
    try:
        from brain.brain_db import get_db
        db = get_db()
        conn = db.get_connection()
        cur = conn.cursor()

        cur.execute("""
            SELECT category, key, value
            FROM memories
            WHERE category IN ('identity', 'profile', 'contact', 'preference', 'education', 'project') OR importance >= 4
            ORDER BY importance DESC
        """)
        rows = cur.fetchall()
        for r in rows:
            k = (r["key"] or "").lower().strip()
            v = (r["value"] or "").strip()

            if any(term in k for term in ["full_name", "user_name", "name"]) and not user_data["name"]:
                user_data["name"] = v
                user_data["full_name"] = v
            elif "first_name" in k and not user_data["first_name"]:
                user_data["first_name"] = v
            elif "last_name" in k and not user_data["last_name"]:
                user_data["last_name"] = v
            elif "email" in k and not user_data["email"]:
                user_data["email"] = v
            elif any(term in k for term in ["phone", "mobile", "contact"]) and not user_data["phone"]:
                user_data["phone"] = v
                user_data["mobile"] = v
            elif any(term in k for term in ["roll_number", "roll_no", "pin", "student_id"]) and not user_data["roll_number"]:
                user_data["roll_number"] = v
                user_data["pin"] = v
            elif any(term in k for term in ["department", "branch", "course"]) and not user_data["department"]:
                user_data["department"] = v
                user_data["branch"] = v
            elif any(term in k for term in ["college", "university", "institute", "school", "polytechnic"]) and not user_data["college"]:
                user_data["college"] = v
                user_data["organization"] = v
            elif "address" in k and not user_data["address"]:
                user_data["address"] = v

    except Exception as e:
        logger.warning(f"Could not load user profile from Super Brain: {e}")

    # If synthetic / random data mode is explicitly enabled, populate empty slots with test data
    if allow_synthetic:
        for k, synth_v in SYNTHETIC_TEST_DATA.items():
            if not user_data.get(k):
                user_data[k] = synth_v

    return user_data


def browser_open(headless: Optional[bool] = None) -> Dict[str, Any]:
    """
    Launches or activates the Playwright Chromium browser.
    """
    try:
        mgr = get_browser_manager()
        return mgr.launch(headless=headless)
    except Exception as e:
        return {"success": False, "message": f"Failed to launch browser: {str(e)}", "data": {}}


def browser_navigate(url: str) -> Dict[str, Any]:
    """
    Navigates to a website URL, dismisses cookie banners, and returns a high-level page overview.
    """
    try:
        mgr = get_browser_manager()

        def _nav_task(page):
            res = exec_navigate(page, url)
            if not res.get("success"):
                return res

            dismiss_cookie_banner(page)
            inspection = inspect_page(page)

            return {
                "success": True,
                "message": f"Navigated to {page.url} ({page.title()}). Found {inspection.get('total_elements', 0)} interactive elements and {len(inspection.get('forms', []))} forms.",
                "data": {
                    "url": page.url,
                    "title": page.title(),
                    "links": inspection.get("links", [])[:15],
                    "forms": inspection.get("forms", []),
                    "content_summary": inspection.get("content_snippet", "")[:1000]
                }
            }

        return mgr.execute_on_page(_nav_task)

    except Exception as e:
        return {"success": False, "message": f"Browser navigation error: {str(e)}", "data": {}}


def browser_inspect(filter_role: Optional[str] = None) -> Dict[str, Any]:
    """
    Inspects the current page structure, returning interactive elements, forms, and navigable links.
    """
    try:
        mgr = get_browser_manager()
        return mgr.execute_on_page(lambda page: inspect_page(page, filter_role=filter_role))
    except Exception as e:
        return {"success": False, "message": f"Page inspection error: {str(e)}", "data": {}}


def browser_find(description: str) -> Dict[str, Any]:
    """
    Finds a specific UI element using DOM semantic resolution, falling back to Vision AI if needed.
    """
    try:
        mgr = get_browser_manager()

        def _find_task(page):
            locator = resolve_locator(page, description)
            if locator and locator.count() > 0 and locator.is_visible():
                return {
                    "success": True,
                    "found": True,
                    "strategy": "dom_first",
                    "target": description,
                    "message": f"Found element matching '{description}' via DOM semantic resolution."
                }

            vision_res = identify_element_visually(page, description)
            if vision_res.get("success"):
                return {
                    "success": True,
                    "found": True,
                    "strategy": "visual_fallback",
                    "target": vision_res.get("target_text"),
                    "details": vision_res.get("visual_analysis"),
                    "message": f"Found element matching '{description}' via Vision AI fallback."
                }

            return {
                "success": False,
                "found": False,
                "message": f"Element '{description}' could not be found via DOM or Vision inspection."
            }

        return mgr.execute_on_page(_find_task)
    except Exception as e:
        return {"success": False, "message": f"Element search error: {str(e)}", "data": {}}


def browser_click(target: str, role: Optional[str] = None) -> Dict[str, Any]:
    """
    Clicks an element (button, link, tab, item) on the active page.
    """
    try:
        mgr = get_browser_manager()

        def _click_task(page):
            res = exec_click(page, target, role=role)
            if not res.get("success"):
                if dismiss_blocking_popups(page):
                    res = exec_click(page, target, role=role)
            return res

        return mgr.execute_on_page(_click_task)
    except Exception as e:
        return {"success": False, "message": f"Click error: {str(e)}", "data": {}}


def browser_fill(target: str, value: str) -> Dict[str, Any]:
    """
    Fills a text input, textarea, or input field with the provided value and verifies it.
    """
    try:
        mgr = get_browser_manager()
        return mgr.execute_on_page(lambda page: exec_fill(page, target, value))
    except Exception as e:
        return {"success": False, "message": f"Fill error: {str(e)}", "data": {}}


def browser_type(target: str, text: str) -> Dict[str, Any]:
    """
    Types text into an element with realistic keystrokes.
    """
    try:
        mgr = get_browser_manager()
        return mgr.execute_on_page(lambda page: exec_type(page, target, text))
    except Exception as e:
        return {"success": False, "message": f"Type error: {str(e)}", "data": {}}


def browser_select(target: str, value: str) -> Dict[str, Any]:
    """
    Selects a dropdown option by visible text or value.
    """
    try:
        mgr = get_browser_manager()
        return mgr.execute_on_page(lambda page: exec_select(page, target, value))
    except Exception as e:
        return {"success": False, "message": f"Select error: {str(e)}", "data": {}}


def browser_check(target: str) -> Dict[str, Any]:
    """
    Checks a checkbox or radio button.
    """
    try:
        mgr = get_browser_manager()
        return mgr.execute_on_page(lambda page: exec_check(page, target))
    except Exception as e:
        return {"success": False, "message": f"Check error: {str(e)}", "data": {}}


def browser_uncheck(target: str) -> Dict[str, Any]:
    """
    Unchecks a checkbox.
    """
    try:
        mgr = get_browser_manager()
        return mgr.execute_on_page(lambda page: exec_uncheck(page, target))
    except Exception as e:
        return {"success": False, "message": f"Uncheck error: {str(e)}", "data": {}}


def browser_scroll(direction: str = "down", amount: int = 500) -> Dict[str, Any]:
    """
    Scrolls the page (direction: down, up, top, bottom).
    """
    try:
        mgr = get_browser_manager()
        return mgr.execute_on_page(lambda page: exec_scroll(page, direction, amount))
    except Exception as e:
        return {"success": False, "message": f"Scroll error: {str(e)}", "data": {}}


def browser_press(key: str) -> Dict[str, Any]:
    """
    Presses a keyboard key (Enter, Escape, Tab, etc.).
    """
    try:
        mgr = get_browser_manager()
        return mgr.execute_on_page(lambda page: exec_press(page, key))
    except Exception as e:
        return {"success": False, "message": f"Key press error: {str(e)}", "data": {}}


def browser_screenshot(filename: Optional[str] = None, full_page: bool = False) -> Dict[str, Any]:
    """
    Captures a screenshot of the active browser page.
    """
    try:
        mgr = get_browser_manager()
        res = mgr.take_screenshot(filename=filename, full_page=full_page)
        clean_res = dict(res)
        if "base64" in clean_res:
            clean_res["has_base64"] = True
            clean_res.pop("base64", None)
        return {"success": True, "message": f"Screenshot saved to {res.get('filepath')}.", "data": clean_res}
    except Exception as e:
        return {"success": False, "message": f"Screenshot failed: {str(e)}", "data": {}}


def browser_extract(selector: Optional[str] = None) -> Dict[str, Any]:
    """
    Extracts text content from the current webpage or a specific CSS selector.
    """
    try:
        mgr = get_browser_manager()
        return mgr.execute_on_page(lambda page: extract_page_text(page, selector))
    except Exception as e:
        return {"success": False, "message": f"Extract error: {str(e)}", "data": {}}


def browser_back() -> Dict[str, Any]:
    """
    Navigates back in browser history.
    """
    try:
        mgr = get_browser_manager()
        return mgr.execute_on_page(lambda page: exec_back(page))
    except Exception as e:
        return {"success": False, "message": f"Back error: {str(e)}", "data": {}}


def browser_auto_fill_form(form_selector: Optional[str] = None, allow_synthetic: bool = False) -> Dict[str, Any]:
    """
    Autonomously inspects a form, normalizes field labels, retrieves user details from
    Super Brain (or uses synthetic test data if authorized), fills every field,
    and performs immediate post-fill verification (VERIFY EVERY FIELD).
    """
    try:
        mgr = get_browser_manager()

        def _auto_fill_task(page):
            # 1. Discover all forms on page
            page_data = inspect_page(page)
            forms = page_data.get("forms", [])

            if not forms:
                return {"success": False, "message": "No forms detected on the current page."}

            target_form = forms[0]
            if form_selector:
                for f in forms:
                    if f.get("id") == form_selector or f.get("name") == form_selector:
                        target_form = f
                        break

            # 2. Retrieve user details from Super Brain (with synthetic fallback if authorized)
            user_profile = _get_user_profile_data(allow_synthetic=allow_synthetic)

            # 3. Create semantic mapping plan and debug log
            fill_plan, debug_log = map_form_to_user_data(
                target_form.get("fields", []),
                user_profile,
                allow_synthetic=allow_synthetic
            )

            logger.info(f"Form Fill Plan for {target_form.get('id')}: {json.dumps(debug_log, indent=2)}")

            filled_items = []
            failed_items = []
            missing_required = []

            # 4. Execute fill plan with immediate field verification
            for item in fill_plan:
                action = item.get("action")
                target = item.get("target")
                label_name = target.get("label") or target.get("name") or target.get("placeholder") or "field"

                if action == "fill":
                    res = exec_fill(page, target, item.get("value"))
                    if res.get("verified"):
                        filled_items.append(f"{label_name}: '{item.get('value')}' (verified)")
                    else:
                        failed_items.append(f"{label_name}: verification failed")

                elif action == "select":
                    res = exec_select(page, target, item.get("value"))
                    if res.get("verified"):
                        filled_items.append(f"{label_name}: selected '{item.get('label') or item.get('value')}' (verified)")
                    else:
                        failed_items.append(f"{label_name}: select failed")

                elif action == "check":
                    res = exec_check(page, target)
                    if res.get("verified"):
                        filled_items.append(f"{label_name}: checked (verified)")

                elif action == "missing_required":
                    missing_required.append(item.get("label") or label_name)

            # 5. Form State Verification (FORM_STATE)
            form_states = inspect_form_state(page, target_form.get("id"))
            unfilled_required = [f["field"] for f in form_states if f.get("required") and not f.get("valid")]

            can_submit = (len(unfilled_required) == 0) and (len(missing_required) == 0)

            # Build diagnosis summary
            if can_submit:
                status_msg = f"Form successfully filled and verified ({len(filled_items)} fields ready). All required fields are valid and ready for submission."
            else:
                needed = list(set(unfilled_required + missing_required))
                status_msg = (
                    f"Form partially filled ({len(filled_items)} fields verified), but required fields remain empty: {', '.join(needed)}. "
                    "If you would like to proceed with test data, instruct me to 'fill with random details'."
                )

            return {
                "success": can_submit,
                "message": status_msg,
                "data": {
                    "filled_fields": filled_items,
                    "failed_fields": failed_items,
                    "missing_required": list(set(unfilled_required + missing_required)),
                    "form_state": form_states,
                    "debug_log": debug_log,
                    "can_submit": can_submit
                }
            }

        return mgr.execute_on_page(_auto_fill_task)

    except Exception as e:
        return {"success": False, "message": f"Auto-fill form error: {str(e)}", "data": {}}


def browser_submit(form_selector: Optional[str] = None, submit_button: Optional[str] = None) -> Dict[str, Any]:
    """
    Submits a completed web form after strict pre-submission validation.
    Verifies actual submission outcome (CLICKED vs SUBMITTED vs CONFIRMED_SUCCESS).
    """
    try:
        mgr = get_browser_manager()

        def _submit_task(page):
            # 1. Check CAPTCHA
            captcha_res = detect_captcha(page)
            if captcha_res.get("captcha_present"):
                return {
                    "success": False,
                    "message": "Submission blocked: A CAPTCHA challenge is present. Please solve it in the browser window before submitting.",
                    "requires_human": True
                }

            # 2. Form state pre-check: verify all required fields are filled
            form_states = inspect_form_state(page, form_selector)
            unfilled_required = [f["field"] for f in form_states if f.get("required") and not f.get("valid")]
            if unfilled_required:
                return {
                    "success": False,
                    "message": f"Submission blocked: Required fields remain empty or invalid: {', '.join(unfilled_required)}. Please fill all required fields before submitting.",
                    "validation_errors": unfilled_required
                }

            # 3. Locate and click submit button
            submit_loc = None
            button_label = submit_button

            # Priority A: Explicit button selector/text
            if submit_button:
                submit_loc = resolve_locator(page, submit_button)

            # Priority B: Look for form submitButtons from inspection
            if not submit_loc or submit_loc.count() == 0:
                inspection = inspect_page(page)
                forms = inspection.get("forms", [])
                for f in forms:
                    btns = f.get("submitButtons", [])
                    if btns:
                        button_label = btns[0].get("text")
                        submit_loc = page.locator(f"button:has-text('{button_label}'), input[value*='{button_label}']").first
                        if submit_loc.count() > 0:
                            break

            # Priority C: Semantic button text (e.g. TRANSMIT, SUBMIT, SEND, APPLY)
            if not submit_loc or submit_loc.count() == 0:
                common_submit_labels = [
                    "transmit", "submit", "send", "apply", "register", "join",
                    "proceed", "continue", "sign up", "confirm"
                ]
                for lbl in common_submit_labels:
                    try:
                        btn = page.locator(f"button:has-text('{lbl}'), input[type='submit'][value*='{lbl}']").first
                        if btn.count() > 0 and btn.is_visible():
                            submit_loc = btn
                            button_label = lbl
                            break
                    except Exception:
                        continue

            # Priority D: Any button with type=submit
            if not submit_loc or submit_loc.count() == 0:
                try:
                    fallback_btn = page.locator("button[type='submit'], input[type='submit']").first
                    if fallback_btn.count() > 0:
                        submit_loc = fallback_btn
                        button_label = "Submit"
                except Exception:
                    pass

            if not submit_loc or submit_loc.count() == 0:
                return {"success": False, "message": "Could not locate a valid submit button on the form."}

            initial_url = page.url
            submit_loc.scroll_into_view_if_needed(timeout=5000)
            submit_loc.click(timeout=8000)
            logger.info(f"Clicked submit control '{button_label}'.")

            # 4. Wait for potential response or navigation
            time.sleep(1.5)
            try:
                page.wait_for_load_state("networkidle", timeout=6000)
            except Exception:
                pass

            new_url = page.url
            new_title = page.title()

            # 5. Outcome Verification: Distinguish CLICKED vs SUBMITTED vs CONFIRMED_SUCCESS
            body_text = page.locator("body").inner_text().lower()

            success_keywords = [
                "thank you", "successfully submitted", "submission received",
                "payload transmitted", "message sent", "response recorded",
                "application submitted", "success!", "we will get back to you",
                "registration complete", "welcome to"
            ]
            error_keywords = [
                "error", "failed", "please fill out", "invalid", "required field"
            ]

            is_confirmed_success = (new_url != initial_url) or any(k in body_text for k in success_keywords)
            has_error = any(k in body_text for k in error_keywords) and not is_confirmed_success

            if has_error:
                return {
                    "success": False,
                    "status": "VALIDATION_ERROR_AFTER_SUBMIT",
                    "message": f"Form submitted, but page returned validation errors. Current URL: {new_url}.",
                    "page_url": new_url
                }

            if is_confirmed_success:
                return {
                    "success": True,
                    "status": "CONFIRMED_SUCCESS",
                    "message": f"Form successfully submitted and confirmed! Result page: {new_title} ({new_url}).",
                    "page_url": new_url,
                    "title": new_title
                }

            return {
                "success": True,
                "status": "SUBMITTED",
                "message": f"Submit clicked and request dispatched. Current page: {new_title} ({new_url}).",
                "page_url": new_url,
                "title": new_title
            }

        return mgr.execute_on_page(_submit_task)

    except Exception as e:
        return {"success": False, "message": f"Submit error: {str(e)}", "data": {}}


def browser_close() -> Dict[str, Any]:
    """
    Closes the browser session.
    """
    try:
        mgr = get_browser_manager()
        return mgr.close()
    except Exception as e:
        return {"success": False, "message": f"Close error: {str(e)}", "data": {}}
