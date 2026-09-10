import os
import sys
import json
import shutil
import threading

class ConfigManager:
    """
    Centralized configuration manager for Meiko.
    Handles defaults, cross-platform settings paths, atomic writes, backup, 
    and automatic migration from development .env files.
    """
    def __init__(self):
        self.lock = threading.Lock()
        self.defaults = {}
        self.settings = {}
        self._load_defaults()
        
        self.config_dir = self._determine_config_dir()
        self.config_path = os.path.join(self.config_dir, "settings.json")
        self.backup_path = os.path.join(self.config_dir, "settings.backup.json")
        
        self.reload()

    def _load_defaults(self):
        if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
            base_path = sys._MEIPASS
            defaults_path = os.path.join(base_path, "config", "defaults.json")
        else:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            defaults_path = os.path.join(current_dir, "defaults.json")
            
        if os.path.exists(defaults_path):
            try:
                with open(defaults_path, "r", encoding="utf-8") as f:
                    self.defaults = json.load(f)
            except Exception as e:
                print(f"[!] ConfigManager: Error loading defaults.json: {e}")
                
        if not self.defaults:
            # Hardcoded safety fallback defaults
            self.defaults = {
                "config_version": 1,
                "gemini_api_key": "",
                "serper_api_key": "",
                "google_client_id": "",
                "google_client_secret": "",
                "voice_enabled": True,
                "developer_mode": False,
                "research_enabled": True,
                "theme": "dark",
                "active_personality": "alfred",
                "language": "tenglish",
                "proactive_enabled": True,
                "proactive_idle_minutes": 45,
                "proactive_cooldown_minutes": 60
            }

    def _determine_config_dir(self):
        is_prod = os.environ.get("MEIKO_PROD") == "1"
        if is_prod:
            if sys.platform.startswith("win"):
                appdata = os.environ.get("APPDATA")
                if not appdata:
                    appdata = os.path.expanduser("~\\AppData\\Roaming")
                return os.path.join(appdata, "Meiko")
            elif sys.platform == "darwin":
                return os.path.expanduser("~/Library/Application Support/Meiko")
            else:
                return os.path.expanduser("~/.config/Meiko")
        else:
            # Development: backend/config/
            return os.path.dirname(os.path.abspath(__file__))

    def reload(self):
        with self.lock:
            # Ensure config directory exists
            os.makedirs(self.config_dir, exist_ok=True)
            
            if not os.path.exists(self.config_path):
                print(f"[*] ConfigManager: No settings.json found at {self.config_path}. Starting migration/default setup...")
                env_settings = self._migrate_from_env()
                self.settings = {**self.defaults, **env_settings}
                # Save initial values atomically
                self._save_unlocked()
            else:
                try:
                    with open(self.config_path, "r", encoding="utf-8") as f:
                        loaded = json.load(f)
                    
                    loaded_version = loaded.get("config_version", 0)
                    default_version = self.defaults.get("config_version", 1)
                    
                    if loaded_version < default_version:
                        print(f"[*] ConfigManager: Upgrading settings from v{loaded_version} to v{default_version}...")
                        self._create_backup_unlocked()
                        # Future-proofing schema updates: merge defaults and loaded settings
                        loaded["config_version"] = default_version
                        self.settings = {**self.defaults, **loaded}
                        self._save_unlocked()
                    else:
                        # Direct load, ensuring all required default keys are present
                        self.settings = {**self.defaults, **loaded}
                except Exception as e:
                    print(f"[!] ConfigManager: Error parsing settings.json, falling back to defaults: {e}")
                    self.settings = dict(self.defaults)

    def _migrate_from_env(self):
        env_settings = {}
        # Traverse up from backend/config/ to backend/
        backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        env_path = os.path.join(backend_dir, ".env")
        
        if os.path.exists(env_path):
            print(f"[*] ConfigManager: Found developer .env file at {env_path}. Migrating values...")
            try:
                # Create a backup of the .env file in the config folder
                env_backup_path = os.path.join(self.config_dir, ".env.backup")
                shutil.copy2(env_path, env_backup_path)
                
                with open(env_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            parts = line.split("=", 1)
                            k = parts[0].strip().lower()
                            v = parts[1].strip().strip('"').strip("'")
                            
                            if k == "gemini_api_key":
                                env_settings["gemini_api_key"] = v
                            elif k == "serper_api_key":
                                env_settings["serper_api_key"] = v
                            elif k == "google_client_id":
                                env_settings["google_client_id"] = v
                            elif k == "google_client_secret":
                                env_settings["google_client_secret"] = v
                            elif k == "open_weather_api_key":
                                env_settings["open_weather_api_key"] = v
                            elif k == "dev_reload":
                                env_settings["developer_mode"] = v.lower() == "true"
                print(f"[*] ConfigManager: Migrated keys: {list(env_settings.keys())}")
            except Exception as e:
                print(f"[!] ConfigManager: Error migrating .env file: {e}")
        return env_settings

    def _create_backup_unlocked(self):
        if os.path.exists(self.config_path):
            try:
                shutil.copy2(self.config_path, self.backup_path)
                print(f"[*] ConfigManager: Settings backup created at {self.backup_path}")
            except Exception as e:
                print(f"[!] ConfigManager: Backup creation failed: {e}")

    def _save_unlocked(self):
        tmp_path = self.config_path + ".tmp"
        try:
            # Backup current config first if it exists
            if os.path.exists(self.config_path):
                shutil.copy2(self.config_path, self.backup_path)
                
            # Write atomically to temporary file
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=2)
                
            # Validate JSON parses correctly before overwriting settings.json
            with open(tmp_path, "r", encoding="utf-8") as f:
                json.load(f)
                
            # Replace file atomically
            if os.path.exists(self.config_path):
                os.remove(self.config_path)
            os.rename(tmp_path, self.config_path)
            return True
        except Exception as e:
            print(f"[!] ConfigManager: Atomic write failed: {e}")
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except:
                    pass
            return False

    def save(self):
        with self.lock:
            is_prod = os.environ.get("MEIKO_PROD") == "1"
            if is_prod:
                # In production, sensitive keys are managed by Electron's safeStorage
                sensitive_keys = ["gemini_api_key", "serper_api_key", "google_client_id", "google_client_secret", "open_weather_api_key"]
                original_settings = dict(self.settings)
                
                for k in sensitive_keys:
                    if k in self.settings:
                        del self.settings[k]
                
                result = self._save_unlocked()
                self.settings = original_settings
                return result
            else:
                return self._save_unlocked()

    def get(self, key):
        # 1. Prioritize Environment Variables (Secure production flow passed by Electron)
        env_val = os.environ.get(key.upper())
        if env_val:
            return env_val
        return self.settings.get(key, self.defaults.get(key))

    def set(self, key, value):
        # Future Hook: Encryption hook can be injected here for security phase
        self.settings[key] = value

    def validate(self):
        # Simple schema structure validation
        required_keys = set(self.defaults.keys())
        missing_keys = required_keys - set(self.settings.keys())
        if missing_keys:
            return {"valid": False, "error": f"Missing configuration keys: {missing_keys}"}
        return {"valid": True, "error": None}

# Instantiate global singleton
config_manager = ConfigManager()
