# Project Graph Report - AI Companion (Electron Desktop Edition)

## Implementation Summary
The project has been migrated from a browser-based web application to a standalone **Electron Desktop Application**. It bundles the **Meiko Real-time Multimodal Frontend** with a self-managing **FastAPI Python Backend** into a single native runtime. Developers and users can launch the entire system using a single unified command (`npm start` or the future `Meiko.exe`), which starts the backend, handles health-check synchronization, registers system tray menus, exposes native OS capabilities securely, and manages the lifecycle of all services.

A **Persistent Memory, Notes, and Gmail Reading/Summarization System** has been fully integrated into the backend and frontend.

A **Production-Quality Web Research Engine** powered by Gemini Live, Scrapling, Serper API, local file caching, persistent Memory, and Notes integration has been successfully implemented.

A **Fully Dynamic Personality System** has been implemented, eliminating hardcoded system instructions and rules constants. It loads characters dynamically from JSON files, supports built-in (Meiko, Alfred) and custom user-defined personalities, updates active voices automatically, exposes personality-management REST endpoints, compiles dynamic prompt instructions at runtime, and exposes a Developer HUD within the logs panel.

---

### Desktop Architecture & Electron Components:
* **`electron/main.js` [UPDATED]**: Main process entry point. Creates the application window, launches a beautiful glassmorphic splash/loading screen, handles tray events, manages global shortcuts (`Ctrl+Shift+Q`), sets up system auto-start parameters, uses a request timeout during health-check polling to prevent indefinite startup hangs, and registers an IPC listener for `log-renderer` to forward logs to terminal and append to `logs/app.log`.
* **`electron/preload.js` [UPDATED]**: Preload script exposing desktop APIs and the `logRenderer` method to renderer context safely.
* **`electron/backend-manager.js` [UPDATED]**: Autostart utility that automatically detects local virtual environments, tests the viability of global python commands (`python`, `py`, `python3`) using `execSync` to prevent launching missing commands, starts the FastAPI backend, redirects child streams to the parent terminal for live logging, and automatically finds and terminates any process blocking port 8000 on startup to prevent port conflicts.

---

### Research Engine Components [NEW]:
* **`backend/config.py`**: Secure config parser that loads `SERPER_API_KEY` and `GEMINI_API_KEY` from `backend/.env`.
* **`backend/research/search_provider.py`**: Primary web search provider using Google Serper API.
* **`backend/research/scrapling_engine.py`**: Core page extraction crawler supporting static `Fetcher` and dynamic `DynamicFetcher` (headless browser) fallback.
* **`backend/research/content_cleaner.py`**: Content boiler-plate stripper using `readability-lxml` and custom BeautifulSoup heuristics. Limits content to 10k characters.
* **`backend/research/source_ranker.py`**: Prioritizes governmental, educational, and reputable news outlets while penalizing domain repetition.
* **`backend/research/cache_manager.py`**: Local query cache manager (6h for research topics, 1h for news digests).
* **`backend/research/report_generator.py`**: Structures markdown reports and spoken summaries using user interests memory context. Logs query history in `backend/data/research_history.json`. Corrected import paths of `research_manager`.
* **`backend/research/news_digest_engine.py`**: Pulls, deduplicates, and curates news digests. Corrected import paths of `research_manager` and defined missing `DATA_DIR` module-level variable to prevent NameError.
* **`backend/research/research_manager.py`**: Central research engine coordinator exposing thread-safe status updates. Hardened status printing with an ASCII-safe fallback to prevent `UnicodeEncodeError` on Windows when printing emoji characters.
* **`backend/tools/scrape_url.py`**: Webpage scraper tool wrapper.
* **`backend/tools/summarize_website.py`**: Webpage summarizer tool wrapper.
* **`backend/tools/research_topic.py`**: Structured web research tool wrapper.
* **`backend/tools/news_digest.py`**: News digest generator tool wrapper.
* **`backend/tools/multi_page_research.py`**: Deep multi-page research tool wrapper.

---

### Memory, Notes & Gmail Components:
* **`backend/memory/memory_store.py`**: Handles reading/writing persistent memory JSON files under `backend/data/memory/`.
* **`backend/memory/memory_classifier.py` [UPDATED]**: Hardened `call_gemini_api` by updating the model from retired `gemini-1.5-flash` to active `gemini-2.5-flash` to resolve the REST API 404 error, and added cleaning of whitespace/quotes from the API key, request URL logging with a masked key, and detailed HTTPError handling to print Google's REST API response body to logs.
* **`backend/memory/profile_manager.py`**: Profile accessor module.
* **`backend/memory/memory_manager.py`**: Orchestrates core memory operations, including compiling dynamic context.
* **`backend/notes/note_manager.py` [UPDATED]**: Added note updating, deletion, and full content reading functions.
* **`backend/notes/reminder_manager.py` [NEW]**: Persistent reminders JSON manager, storing reminders in `backend/data/reminders.json`.
* **`backend/notes/reminder_tools.py` [NEW]**: Exposes reminder tools (`schedule_reminder`, `get_reminders`, `delete_reminder`) to the AI session.
* **`backend/notes/save_note.py`**: Wrapper for note saving.
* **`backend/notes/read_notes.py`**: Wrapper for note reading and searching.
* **`backend/gmail/read_emails.py`**: Reads Gmail inbox messages.
* **`backend/gmail/summarize_emails.py`**: Fetches and digests unread Gmail messages.

---

### Personality System Components [NEW]:
* **`backend/personality/personalities/meiko.json`**: Built-in waifu anime companion behavior details.
* **`backend/personality/personalities/alfred.json`**: Built-in professional butler advisor behavior details.
* **`backend/personality/personality_validator.py`**: Schema check utility validating id, name, prompts, and voices without crashing.
* **`backend/personality/personality_loader.py`**: Discovers, parses, and merges built-in and custom personality JSON files.
* **`backend/personality/personality_manager.py` [UPDATED]**: Orchestrates list/get/save/delete operations and builds dynamic prompts compiling instructions, memory context, and injecting the local system time dynamically.
* **`data/personalities/custom/`**: Destination directory for custom user-created characters.

---

### Web Components (Client-side):
* **`renderer/index.html` [UPDATED]**: Refactored the main panel into a tabbed layout (Chat vs Notes & Reminders), added UI fields for listing, searching, creating, editing notes, scheduling reminders manually, and custom triggered alert modals.
* **`renderer/css/style.css` [UPDATED]**: Added premium dark glassmorphic styling for the new tab headers, notes grid columns, note cards, reminder schedules, form inputs, modals, and bouncing animations.
* **`renderer/config/settings.js` [UPDATED]**: Set `DEFAULT_MODEL` to `'models/gemini-live-2.5-flash-native-audio'` (the active, supported stable Live API model).
* **`renderer/app.js` [UPDATED]**: Synchronized settings dynamically using backend `/settings` REST calls. Built tab switching, notes CRUD AJAX calls, reminder scheduling forms, 5-second checking interval loop, triggered modals, audio beep synth fallback, standard browser SpeechSynthesis vocalization, and registered reminder tool labels.
* **`renderer/ui/status_indicator.js` [UPDATED]**: Added status mappings and icon assets for the new reminder tools.
* **`renderer/ai/gemini-client.js` [UPDATED]**: Updated the connection fallback logic to cycle between `'models/gemini-live-2.5-flash-native-audio'` and `'models/gemini-3.1-flash-live-preview'`, standardized all parameter types in `TOOL_DECLARATIONS` to lowercase to satisfy API schema validation checks, fixed a session teardown race condition in the WebSocket close fallback logic, and updated the WebSocket audio chunk structure from the deprecated `mediaChunks` array to the new `audio` object inside `realtimeInput` to resolve WebSocket connection error 1007.
* **`renderer/ai/personality.js` [UPDATED]**: Replaced 9KB of hardcoded prompts and rules with a clean, minimal fallback instructions string.
* **`renderer/ai/chat_manager.js` [UPDATED]**: Added a defensive `audioManager` safety check inside the `onStatusChange` connected callback to prevent runtime TypeError during async reconnection/fallback.
* **`renderer/ai/tool_dispatcher.js` [UPDATED]**: Removed redundant headers key injection logic (`X-Gemini-API-Key`).
* **`renderer/ai/conversation_manager.js` [UPDATED]**: Removed redundant headers key injection logic (`X-Gemini-API-Key`).
* **`renderer/ui/status_indicator.js`**: Maps active research sub-phase status strings to icons and labels.

---

### Backend Components (Python - FastAPI):
* **`backend/config/config_manager.py` [UPDATED]**: Centralized cross-platform configuration manager that loads defaults, handles settings upgrades, automates migrations from development `.env` files, manages atomic writes using temporary files and backups, and supports future hooks for key encryption. Added safety fallback for `active_personality`.
* **`backend/config/defaults.json` [UPDATED]**: Declares default variables and configuration schemas. Added `active_personality` default mapping key.
* **`backend/config.py` [UPDATED]**: Refactored to act as a backward-compatible wrapper for the singleton instance of `ConfigManager`. Appends `backend/config/` to `sys.path` to resolve name clashes with `config.py` module namespace.
* **`backend/main.py` [UPDATED]**: Cleaned up headers key middleware and dynamic key injection. Exposes new endpoints: `GET /settings` (masked secrets), `GET /settings/raw-keys` (unmasked secrets for local client consumption), `POST /settings/update` (atomic bulk updates), and `POST /settings/test` (real API connectivity testing for Gemini and Serper). Added REST endpoints for listing, getting, activating, creating, updating, and deleting custom personalities, and compiling dynamic prompt configurations.
* **`backend/memory/memory_classifier.py` [UPDATED]**: Reads `gemini_api_key` directly from `ConfigManager` instead of `os.getenv`. Modified import path to avoid package naming clashes.
* **`backend/tools/google_search.py` & `backend/tools/get_weather.py` [UPDATED]**: Retrieve Serper and OpenWeather API keys via `ConfigManager` instead of `os.getenv`. Modified import path to avoid package naming clashes.
* **`backend/tool_registry.py` [UPDATED]**: Registered and mapped the 5 new research tools, and standardized all parameter types in `GEMINI_TOOL_SCHEMAS` to lowercase to satisfy Live API schema validation checks.
* **`backend/security.py` [UPDATED]**: Disabled the filesystem sandboxing constraint by removing the `commonpath` check. Changed `SAFE_ROOT` to resolve relative paths against the user's home directory (`Path.home()`), and limited the security safety blocklist strictly to `"system32"`.
* **`backend/tools/read_file.py` [UPDATED]**: Increased maximum file size limit for text reads from 1MB to 10MB, and updated docstrings to reflect host system access.
* **`backend/tools/write_file.py` [UPDATED]**: Updated docstrings to reflect host system write access.
* **`backend/tools/read_directory.py` [UPDATED]**: Updated docstrings to reflect system-wide listing relative to the home directory.

---

## System Data Flow & Lifecycle:
1. **Launch**: Running `npm start` executes the Electron Main process.
2. **Splash Screen**: A frameless loading screen is displayed.
3. **Backend Spawning**: `BackendManager` starts the FastAPI backend.
4. **Health Check Polling**: Electron verification queries `/health`. Once ready, main window loads.
5. **Startup Memory & Prompt Injection**: The frontend queries `GET /personalities/active/prompt` to retrieve the dynamically compiled instructions (System Prompt + Rules + User Memory context summary bullet points) and passes it directly to the Live session, updating Developer HUD stats simultaneously.
6. **Active Session & Tool Calls**: When the user requests a research task (e.g. "Research ransomware trends"), Gemini issues a tool call (e.g., `research_topic`).
7. **Status Polling**: The frontend enters the research state and polls `GET /research/status` every 500ms (via correct `toolDispatcher.backendUrl`) to show the current phase (🔍, 🌐, 🧹, 🧠) on the status bar.
8. **Pipeline Execution**: The backend executes the workflow, checking cache, ranking sources, scraping pages, cleaning clutter, using Gemini to generate a dual output (spoken summary + markdown report), saving files, and automatically registering reports in the Notes system.
9. **Display**: The tool returns the JSON result. Gemini speaks the summary, and the frontend prints a Research Card offering modal viewing, file opening, or clipboard copy.

---

### Rebranding to Meiko [UPDATED]:
* **`package.json`**: Changed author field to "Meiko Team".
* **`renderer/ai/personality.js`**: Renamed primary companion identity in minimal fallback instructions to Meiko.
* **`backend/tools/draft_email.py`**: Updated fallback email subject line prefix.
* **`backend/personality/personalities/meiko.json`**: Changed author field to Meiko.
* **`backend/personality/personalities/alfred.json`**: Changed author field to Meiko.
* **`backend/main.py`**: Renamed branding strings in Gmail authentication callback response UI.
* **`backend/config/config_manager.py`**: Renamed configuration folders/keys and updated production environment variable to `MEIKO_PROD`.
* **`electron/backend-manager.js`**: Switched backend production environment variable setting to `MEIKO_PROD`.
* **`PRODUCTION_AUDIT_REPORT.md`**: Cleaned up historical brand references.

