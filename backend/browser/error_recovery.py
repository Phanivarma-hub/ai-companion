"""
Error Recovery & Resilient Handling for Dhana AI.
Handles cookie banners, modal popups, dynamic page stabilization,
retry orchestration, and frame switching.
"""

import time
import logging
from typing import Callable, Any, Optional

logger = logging.getLogger("ErrorRecovery")

# Common cookie banner accept/dismiss selectors
COOKIE_BUTTON_SELECTORS = [
    "#onetrust-accept-btn-handler",
    "button[id*='accept']",
    "button[class*='accept']",
    "button:has-text('Accept All')",
    "button:has-text('Accept all cookies')",
    "button:has-text('Accept Cookies')",
    "button:has-text('I Accept')",
    "button:has-text('I Agree')",
    "button:has-text('Agree & Proceed')",
    "button:has-text('Allow all')",
    "button:has-text('Got it')",
    "button:has-text('Dismiss')",
    "button[aria-label*='Accept']",
    "[data-testid*='cookie-accept']"
]

# Common popup/modal close selectors
POPUP_CLOSE_SELECTORS = [
    "button[aria-label='Close']",
    "button[aria-label='close']",
    ".modal-close",
    ".popup-close",
    "button:has-text('Close')",
    "button:has-text('Dismiss')",
    "button:has-text('×')",
    "button:has-text('&times;')"
]


def dismiss_cookie_banner(page) -> bool:
    """Attempts to automatically dismiss prominent cookie / GDPR banners."""
    for sel in COOKIE_BUTTON_SELECTORS:
        try:
            loc = page.locator(sel).first
            if loc.count() > 0 and loc.is_visible():
                loc.click(timeout=1500)
                logger.info(f"Automatically dismissed cookie banner using: {sel}")
                time.sleep(0.3)
                return True
        except Exception:
            continue
    return False


def dismiss_blocking_popups(page) -> bool:
    """Attempts to dismiss any non-essential overlay modals or marketing popups."""
    dismissed = False
    for sel in POPUP_CLOSE_SELECTORS:
        try:
            loc = page.locator(sel).first
            if loc.count() > 0 and loc.is_visible():
                loc.click(timeout=1500)
                logger.info(f"Dismissed blocking popup using: {sel}")
                dismissed = True
                time.sleep(0.3)
        except Exception:
            continue

    # Try escape key if popup still visible
    if not dismissed:
        try:
            page.keyboard.press("Escape")
        except Exception:
            pass

    return dismissed


def wait_for_page_stable(page, timeout_ms: int = 5000) -> bool:
    """Waits for network idle or DOM stabilization on heavily animated or dynamic JavaScript pages."""
    try:
        page.wait_for_load_state("networkidle", timeout=timeout_ms)
        return True
    except Exception:
        try:
            page.wait_for_load_state("domcontentloaded", timeout=timeout_ms)
            return True
        except Exception:
            return False


def retry_action(action_fn: Callable[[], Any], max_retries: int = 3, retry_delay: float = 1.0) -> Any:
    """Executes an action with exponential backoff on transient errors."""
    last_err = None
    delay = retry_delay

    for attempt in range(1, max_retries + 1):
        try:
            return action_fn()
        except Exception as ex:
            last_err = ex
            logger.warning(f"Browser action attempt {attempt}/{max_retries} failed: {ex}")
            if attempt < max_retries:
                time.sleep(delay)
                delay *= 1.5

    raise last_err or RuntimeError("Browser action failed after maximum retries.")


def find_in_frames(page, selector: str):
    """Searches child iframes for a target selector if not found on main frame."""
    for frame in page.frames:
        try:
            loc = frame.locator(selector).first
            if loc.count() > 0 and loc.is_visible():
                return loc, frame
        except Exception:
            continue
    return None, None
