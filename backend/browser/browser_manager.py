"""
Playwright Browser Lifecycle & Context Manager for Dhana AI.
Maintains a dedicated thread-safe browser session, manages tabs/contexts,
tracks internal browser state, and provides screenshot capabilities.
"""

import os
import time
import base64
import queue
import threading
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path

from config import config_manager
from browser.security import validate_url

logger = logging.getLogger("BrowserManager")

# Storage directories
import sys
# Ensure backend directory is in sys.path to import config.path_utils
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.append(backend_dir)

from path_utils import get_data_dir, get_browser_data_dir, get_bundled_chromium_path

DATA_DIR = get_data_dir()
BROWSER_DATA_DIR = get_browser_data_dir()
SCREENSHOTS_DIR = DATA_DIR / "browser_screenshots"
DOWNLOADS_DIR = DATA_DIR / "downloads"


SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)


class BrowserWorkerThread(threading.Thread):
    """
    Dedicated worker thread for Playwright sync API.
    Guarantees all Playwright calls execute on the exact thread where Playwright was started.
    """

    def __init__(self):
        super().__init__(name="PlaywrightWorker", daemon=True)
        self.work_queue = queue.Queue()
        self.result_events = {}
        self.results = {}
        self.errors = {}
        self.playwright = None
        self.browser = None
        self.context = None
        self.active_page = None
        self.pages: List[Any] = []
        self.running = True
        self.state: Dict[str, Any] = {
            "is_open": False,
            "current_url": "about:blank",
            "title": "",
            "tabs": 0,
            "active_tab_index": 0,
            "task_step": 0,
            "task_goal": ""
        }

    def run(self):
        """Initializes Playwright inside this worker thread and processes tasks."""
        try:
            from playwright.sync_api import sync_playwright
            self.playwright_context_manager = sync_playwright()
            self.playwright = self.playwright_context_manager.__enter__()
            logger.info("Playwright sync engine initialized successfully on worker thread.")
        except Exception as e:
            logger.error(f"Failed to start Playwright on worker thread: {e}")
            self.playwright = None

        while self.running:
            try:
                task = self.work_queue.get(timeout=0.5)
            except queue.Empty:
                continue

            if task is None:
                # Poison pill to shutdown
                break

            task_id, func, args, kwargs = task
            try:
                result = func(*args, **kwargs)
                self.results[task_id] = result
            except Exception as ex:
                logger.error(f"Error executing browser task {func.__name__}: {ex}")
                self.errors[task_id] = ex
            finally:
                if task_id in self.result_events:
                    self.result_events[task_id].set()
                self.work_queue.task_done()

        # Teardown
        self._cleanup()

    def execute(self, func, *args, timeout: float = 60.0, **kwargs):
        """Dispatches a function to run on the browser worker thread and awaits result."""
        task_id = f"task_{time.time()}_{id(func)}"
        event = threading.Event()
        self.result_events[task_id] = event

        self.work_queue.put((task_id, func, args, kwargs))

        finished = event.wait(timeout=timeout)
        self.result_events.pop(task_id, None)

        if not finished:
            raise TimeoutError(f"Browser operation '{func.__name__}' timed out after {timeout} seconds.")

        if task_id in self.errors:
            err = self.errors.pop(task_id)
            raise err

        return self.results.pop(task_id, None)

    def _cleanup(self):
        """Cleans up browser contexts and closes Playwright."""
        try:
            if self.context:
                self.context.close()
                self.context = None
            if self.browser:
                try:
                    self.browser.close()
                except Exception:
                    pass
                self.browser = None
            if hasattr(self, "playwright_context_manager") and self.playwright_context_manager:
                self.playwright_context_manager.__exit__(None, None, None)
        except Exception as e:
            logger.warning(f"Error during browser worker cleanup: {e}")
        finally:
            self.state["is_open"] = False
            self.state["current_url"] = "about:blank"
            self.state["title"] = ""
            self.state["tabs"] = 0


class BrowserManager:
    """
    Singleton Manager for Playwright Chromium browser.
    Exposes thread-safe APIs for browser launching, context management,
    tab switching, and screenshot captures.
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._init_manager()
            return cls._instance

    def _init_manager(self):
        self.worker = BrowserWorkerThread()
        self.worker.start()
        # Ensure cleanup on process exit
        import atexit
        atexit.register(self.shutdown)

    def _internal_launch(self, headless: Optional[bool] = None) -> Dict[str, Any]:
        """Internal runner executed on worker thread."""
        is_running = False
        try:
            if self.worker.context:
                pages = getattr(self.worker.context, "pages", [])
                if pages and self.worker.active_page and not self.worker.active_page.is_closed():
                    is_running = True
        except Exception:
            is_running = False

        if is_running:
            return {
                "success": True,
                "message": "Browser is already running.",
                "state": self.get_state()
            }

        # Resolve headless configuration (defaulting to False for visible headed mode)
        if headless is None:
            config_val = config_manager.get("browser_headless")
            headless = bool(config_val) if config_val is not None else False

        viewport_w = int(config_manager.get("browser_viewport_width") or 1280)
        viewport_h = int(config_manager.get("browser_viewport_height") or 720)
        default_timeout = int(config_manager.get("browser_timeout") or 30000)

        # Check for bundled Chromium executable
        bundled_chromium = get_bundled_chromium_path()
        launch_kwargs = {
            "headless": headless,
            "args": [
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-infobars"
            ]
        }
        if bundled_chromium:
            logger.info(f"Using bundled Chromium executable: {bundled_chromium}")
            launch_kwargs["executable_path"] = str(bundled_chromium)

        # Launch Chromium with persistent browser context for persistent logins, cookies & sessions
        self.worker.context = self.worker.playwright.chromium.launch_persistent_context(
            user_data_dir=str(BROWSER_DATA_DIR),
            viewport={"width": viewport_w, "height": viewport_h},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            ignore_https_errors=True,
            accept_downloads=True,
            **launch_kwargs
        )
        self.worker.browser = getattr(self.worker.context, "browser", None)
        self.worker.context.set_default_timeout(default_timeout)

        # Tab handling listener
        def on_page_created(page):
            if page not in self.worker.pages:
                self.worker.pages.append(page)
                self.worker.state["tabs"] = len(self.worker.pages)
                logger.info(f"New browser tab opened: {page.url}")

        self.worker.context.on("page", on_page_created)

        # Attach to primary tab
        if self.worker.context.pages:
            self.worker.active_page = self.worker.context.pages[0]
            self.worker.pages = list(self.worker.context.pages)
        else:
            self.worker.active_page = self.worker.context.new_page()
            self.worker.pages = [self.worker.active_page]

        self.worker.state["is_open"] = True
        self.worker.state["current_url"] = self.worker.active_page.url or "about:blank"
        self.worker.state["title"] = "New Tab"
        self.worker.state["tabs"] = len(self.worker.pages)
        self.worker.state["active_tab_index"] = 0

        return {
            "success": True,
            "message": f"Browser launched successfully (mode: {'headless' if headless else 'visible'}).",
            "state": self.get_state()
        }

    def launch(self, headless: Optional[bool] = None) -> Dict[str, Any]:
        """Launches the browser instance on the worker thread."""
        return self.worker.execute(self._internal_launch, headless)

    def _internal_get_page(self):
        """Ensures an active page exists on the worker thread."""
        is_alive = False
        try:
            if self.worker.context:
                is_alive = len(self.worker.context.pages) > 0
        except Exception:
            is_alive = False

        if not is_alive or not self.worker.active_page or self.worker.active_page.is_closed():
            self._internal_launch()

        if not self.worker.active_page or self.worker.active_page.is_closed():
            # Filter out closed pages
            self.worker.pages = [p for p in self.worker.pages if not p.is_closed()]
            if self.worker.pages:
                self.worker.active_page = self.worker.pages[0]
            else:
                self.worker.active_page = self.worker.context.new_page()
                self.worker.pages = [self.worker.active_page]

        # Update state
        try:
            self.worker.state["current_url"] = self.worker.active_page.url
            self.worker.state["title"] = self.worker.active_page.title()
            self.worker.state["tabs"] = len(self.worker.pages)
        except Exception:
            pass

        return self.worker.active_page

    def get_active_page(self):
        """Returns the active Playwright page on worker thread."""
        return self.worker.execute(self._internal_get_page)

    def execute_on_page(self, func, *args, **kwargs):
        """
        Executes a callable that takes `(page, *args, **kwargs)` directly on the worker thread.
        Automatically supplies the active page.
        """
        def _wrapper():
            page = self._internal_get_page()
            result = func(page, *args, **kwargs)
            # Sync state after action
            try:
                self.worker.state["current_url"] = page.url
                self.worker.state["title"] = page.title()
                self.worker.state["tabs"] = len([p for p in self.worker.pages if not p.is_closed()])
            except Exception:
                pass
            return result

        return self.worker.execute(_wrapper)

    def get_state(self) -> Dict[str, Any]:
        """Returns the current structured browser state snapshot."""
        state = dict(self.worker.state)
        # Check if browser is genuinely connected
        if not self.worker.browser or not self.worker.browser.is_connected():
            state["is_open"] = False
        return state

    def set_task_state(self, step: int, goal: str):
        """Sets internal tracking of multi-step task progress."""
        self.worker.state["task_step"] = step
        self.worker.state["task_goal"] = goal

    def _internal_close(self) -> Dict[str, Any]:
        """Closes the browser session on the worker thread."""
        try:
            if self.worker.context:
                self.worker.context.close()
                self.worker.context = None
            if self.worker.browser:
                self.worker.browser.close()
                self.worker.browser = None
            self.worker.active_page = None
            self.worker.pages = []
            self.worker.state["is_open"] = False
            self.worker.state["current_url"] = "about:blank"
            self.worker.state["title"] = ""
            self.worker.state["tabs"] = 0
            return {"success": True, "message": "Browser closed successfully."}
        except Exception as e:
            return {"success": False, "message": f"Error closing browser: {str(e)}"}

    def close(self) -> Dict[str, Any]:
        """Closes the active browser session."""
        if not self.worker.browser:
            return {"success": True, "message": "Browser is not open."}
        return self.worker.execute(self._internal_close)

    def _internal_screenshot(self, filename: Optional[str] = None, full_page: bool = False) -> Dict[str, Any]:
        """Captures a screenshot of the active page."""
        page = self._internal_get_page()
        if not filename:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"browser_snap_{timestamp}.png"

        filepath = SCREENSHOTS_DIR / filename
        page.screenshot(path=str(filepath), full_page=full_page)

        # Read as base64 for vision/API consumption
        with open(filepath, "rb") as f:
            b64_data = base64.b64encode(f.read()).decode("utf-8")

        # Cleanup old screenshots (retain last 50)
        try:
            files = sorted(SCREENSHOTS_DIR.glob("browser_snap_*.png"), key=os.path.getmtime)
            if len(files) > 50:
                for old_f in files[:-50]:
                    old_f.unlink(missing_ok=True)
        except Exception:
            pass

        return {
            "success": True,
            "filepath": str(filepath),
            "filename": filename,
            "base64": b64_data,
            "url": page.url,
            "title": page.title()
        }

    def take_screenshot(self, filename: Optional[str] = None, full_page: bool = False) -> Dict[str, Any]:
        """Captures and returns screenshot metadata and base64 encoding."""
        return self.worker.execute(self._internal_screenshot, filename, full_page)

    def shutdown(self):
        """Clean termination of worker thread and browser resources."""
        if self.worker.is_alive():
            self.worker.running = False
            self.worker.work_queue.put(None)
            self.worker.join(timeout=3.0)


# Module-level accessor singleton
_browser_manager_instance = None


def get_browser_manager() -> BrowserManager:
    """Returns the singleton BrowserManager instance."""
    global _browser_manager_instance
    if _browser_manager_instance is None:
        _browser_manager_instance = BrowserManager()
    return _browser_manager_instance
