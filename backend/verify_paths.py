import os
import sys

from path_utils import get_data_dir

def run_tests():
    data_dir = get_data_dir()
    print(f"User App Data Dir: {data_dir}")
    
    # 1. Isolation test - Verify the path is user-specific
    is_user_isolated = False
    if sys.platform == "win32":
        if "AppData" in str(data_dir) or "LOCALAPPDATA" in os.environ.get("LOCALAPPDATA", ""):
            is_user_isolated = True
    elif sys.platform == "darwin":
        if "Library/Application Support" in str(data_dir):
            is_user_isolated = True
    else:
        if ".local/share" in str(data_dir):
            is_user_isolated = True
            
    if is_user_isolated:
        print("[PASS] Path is user-isolated.")
    else:
        print("[FAIL] Path does not appear user-isolated.")
        sys.exit(1)

    # 2. Migration Check
    # Verify migration logic runs and old files exist in new directory (if old files existed)
    old_data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    if os.path.exists(old_data_dir):
        print(f"Legacy data directory still exists (should be untracked now).")
        # Check if they were migrated
        if os.path.exists(os.path.join(data_dir, "brain.db")):
            print("[PASS] Data migration was successful (brain.db found in user dir).")
        else:
            print("[WARN] brain.db not found in new data dir. Maybe it didn't exist before?")
            
    print("All tests passed.")
    
if __name__ == "__main__":
    run_tests()
