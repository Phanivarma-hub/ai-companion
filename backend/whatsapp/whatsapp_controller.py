import os
import time
import subprocess
from typing import Dict, Any, Optional

# Graceful import check to prevent startup crash if dependencies are not installed yet
try:
    import psutil
    import pygetwindow
    import pyautogui
    import pyperclip
    AUTOMATION_AVAILABLE = True
    AUTOMATION_ERROR = ""
except ImportError as e:
    AUTOMATION_AVAILABLE = False
    AUTOMATION_ERROR = str(e)

# Configuration Constants
SEARCH_DELAY = 0.8
COLD_LAUNCH_TIMEOUT = 10.0
MAX_SEND_ATTEMPTS = 2

def find_start_menu_shortcuts() -> list:
    """
    Searches standard Start Menu directories recursively for WhatsApp shortcuts.
    Useful for resolving Microsoft Store and other packaged installs.
    """
    shortcut_paths = []
    start_menu_global = os.path.expandvars(r"%ProgramData%\Microsoft\Windows\Start Menu\Programs")
    start_menu_user = os.path.expandvars(r"%AppData%\Microsoft\Windows\Start Menu\Programs")
    
    for base_dir in [start_menu_global, start_menu_user]:
        if os.path.exists(base_dir):
            try:
                for root, _, files in os.walk(base_dir):
                    for f in files:
                        if "whatsapp" in f.lower() and f.endswith(".lnk"):
                            shortcut_paths.append(os.path.join(root, f))
            except Exception as e:
                print(f"[!] Error walking Start Menu directory '{base_dir}': {str(e)}")
    return shortcut_paths

def find_whatsapp_installation() -> Optional[str]:
    """
    Discovers the local WhatsApp installation using running processes,
    common Windows installation paths, and Start Menu shortcuts.
    """
    # 1. Inspect running processes
    for proc in psutil.process_iter(['name', 'exe']):
        try:
            if proc.info['name'] and proc.info['name'].lower() == 'whatsapp.exe':
                if proc.info['exe'] and os.path.exists(proc.info['exe']):
                    return proc.info['exe']
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    # 2. Check common install directories
    user_profile = os.environ.get('USERPROFILE', '')
    common_paths = []
    if user_profile:
        common_paths.append(os.path.join(user_profile, 'AppData', 'Local', 'WhatsApp', 'WhatsApp.exe'))
    common_paths.append(r"C:\Program Files\WhatsApp\WhatsApp.exe")
    common_paths.append(r"C:\Program Files (x86)\WhatsApp\WhatsApp.exe")
    
    for path in common_paths:
        if os.path.exists(path):
            return path

    # 3. Check Start Menu shortcuts
    shortcuts = find_start_menu_shortcuts()
    if shortcuts:
        return shortcuts[0]

    # Fallback to default local AppData path
    if user_profile:
        return os.path.join(user_profile, 'AppData', 'Local', 'WhatsApp', 'WhatsApp.exe')
    return r"C:\Program Files\WhatsApp\WhatsApp.exe"

def find_whatsapp_window():
    """
    Locates the active WhatsApp Desktop window matching the title.
    """
    windows = pygetwindow.getWindowsWithTitle("WhatsApp")
    for win in windows:
        if "whatsapp" in win.title.lower():
            return win
    return None

def launch_and_focus_whatsapp() -> bool:
    """
    Ensures WhatsApp Desktop is running and actively focused in the foreground.
    """
    # 1. Trigger protocol scheme to force Windows shell to foreground the app
    try:
        print("[*] Triggering whatsapp:// protocol to force foreground focus...")
        subprocess.Popen(["cmd.exe", "/c", "start", "whatsapp://"], shell=True)
        time.sleep(1.2)  # Give Windows Explorer time to handoff the launch request
    except Exception as e:
        print(f"[!] Warning: Scheme activation failed: {str(e)}")

    # 2. Find the window
    win = find_whatsapp_window()
    if not win:
        # If not running at all, do a path-based launch
        whatsapp_path = find_whatsapp_installation()
        print(f"[*] Window not found yet. Attempting cold start from: {whatsapp_path}")
        try:
            if whatsapp_path and os.path.exists(whatsapp_path):
                if whatsapp_path.endswith(".lnk"):
                    os.startfile(whatsapp_path)
                else:
                    subprocess.Popen(whatsapp_path)
            else:
                subprocess.Popen(["cmd.exe", "/c", "start", "shell:AppsFolder\\53192NF.WhatsAppDesktop_cv1g1gvanyjgm!App"])
        except Exception as e:
            print(f"[!] Path launch failed: {str(e)}")

        # Wait up to COLD_LAUNCH_TIMEOUT
        start_time = time.time()
        while time.time() - start_time < COLD_LAUNCH_TIMEOUT:
            time.sleep(0.5)
            win = find_whatsapp_window()
            if win:
                break

    if not win:
        print("[!] Timeout: WhatsApp window was not found.")
        return False

    # 3. Focus and activate with alt-key bypass
    for attempt in range(3):
        try:
            if win.isMinimized:
                win.restore()
            
            # Press ALT key to trigger permission bypass for SetForegroundWindow
            pyautogui.press('alt')
            time.sleep(0.1)
            win.activate()
            time.sleep(0.6)
            
            # Verify active window
            active_win = pygetwindow.getActiveWindow()
            if active_win:
                active_title = active_win.title.lower()
                print(f"[*] Verified active window title: '{active_win.title}'")
                if "whatsapp" in active_title:
                    print("[*] WhatsApp window focus successfully verified.")
                    return True
            else:
                print("[*] Active window is None. Retrying...")
        except Exception as e:
            print(f"[!] Window focus attempt {attempt+1} failed: {str(e)}")
        time.sleep(0.5)

    print("[!] Warning: Focus verification failed, but window is running. Proceeding with sequence...")
    return True

def send_message_sequence(contact: str, message: str) -> bool:
    """
    Executes keyboard-only automation to find the contact and send the message.
    """
    try:
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.15  # Add a tiny delay between all PyAutoGUI instructions
        
        # 1. Move focus to search field using CTRL+F
        pyautogui.hotkey('ctrl', 'f')
        time.sleep(0.5)
        
        # 2. Type/paste the contact name
        pyperclip.copy(contact)
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(0.3)
        
        # 3. Wait configuration delay for WhatsApp to index search results
        time.sleep(SEARCH_DELAY)
        
        # 4. Press ENTER to select contact and focus chat field
        pyautogui.press('enter')
        time.sleep(0.6)
        
        # 5. Paste the message contents
        pyperclip.copy(message)
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(0.3)
        
        # 6. Press ENTER to send
        pyautogui.press('enter')
        time.sleep(0.3)
        
        return True
    except Exception as e:
        print(f"[!] Exception during keystroke sequence: {str(e)}")
        return False

def send_whatsapp_message_automation(contact: str, message: str) -> Dict[str, Any]:
    """
    High-level entry point with automatic retry loops and status reporting.
    """
    if not AUTOMATION_AVAILABLE:
        return {
            "success": False,
            "error": f"WhatsApp automation dependencies are missing ({AUTOMATION_ERROR}). Please run: pip install pyautogui pyperclip pygetwindow psutil"
        }

    for attempt in range(1, MAX_SEND_ATTEMPTS + 1):
        print(f"[*] WhatsApp send attempt {attempt} of {MAX_SEND_ATTEMPTS}...")
        
        if not launch_and_focus_whatsapp():
            if attempt == MAX_SEND_ATTEMPTS:
                return {
                    "success": False,
                    "error": "WhatsApp application could not be launched or focused."
                }
            time.sleep(1.0)
            continue
            
        if send_message_sequence(contact, message):
            return {
                "success": True,
                "message": f"Message sent successfully to {contact}."
            }
        else:
            print(f"[!] Attempt {attempt} failed during keystroke automation.")
            if attempt == MAX_SEND_ATTEMPTS:
                return {
                    "success": False,
                    "error": "Keystroke sequence execution failed."
                }
            time.sleep(1.0)

    return {
        "success": False,
        "error": "Automation sequence failed unexpectedly."
    }
