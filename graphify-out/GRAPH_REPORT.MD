# Project Graph Report - AI Companion (Electron Desktop Edition)

## Implementation Summary
The project has been migrated from a browser-based web application to a standalone **Electron Desktop Application**. It bundles the **Meiko Real-time Multimodal Frontend** with a self-managing **FastAPI Python Backend** into a single native runtime. Developers and users can launch the entire system using a single unified command (`npm start` or the future `Meiko.exe`), which starts the backend, handles health-check synchronization, registers system tray menus, exposes native OS capabilities securely, and manages the lifecycle of all services.

A **Persistent Memory, Notes, and Gmail Reading/Summarization System** has been fully integrated into the backend and frontend.

A **Production-Quality Web Research Engine** powered by Gemini Live, Scrapling, Serper API, local file caching, persistent Memory, and Notes integration has been successfully implemented.

A **Fully Dynamic Personality System** has been implemented, eliminating hardcoded system instructions and rules constants. It loads characters dynamically from JSON files, supports built-in (Meiko, Alfred) and custom user-defined personalities, updates active voices automatically, exposes personality-management REST endpoints, compiles dynamic prompt instructions at runtime, and exposes a Developer HUD within the logs panel.

A **Hands-Free AI Co-Presenter Mode** has been fully integrated for project expos and demonstrations. It eliminates manual slide clickers and rigid cue words, transforming Alfred into an attentive, natural AI co-presenter with dry British butler wit. Alfred listens continuously over the microphone, chimes in naturally with concise comedic and technical remarks (1–3 sentences), and autonomously triggers live feature demonstrations (such as web research and persistent memory) upon voice request.

A **Master Tenglish Language Engine & Dynamic Language Switcher** has been fully integrated. Tenglish (`"tenglish"`) is now the primary conversational language of the companion, strictly and completely following the 1,116-line master instruction in `backend/Tenglish.md` (natural Telugu-English code-switching, Romanized script, retained English technical nouns, and Telugu verb/noun inflections). Users can toggle between Tenglish and English seamlessly at any time via a 1-click header pill, the Settings sidebar, presentation controls, or mid-session zero-drop conversational directives over the live WebSocket.

---

### Tenglish Language & Switching Components [NEW / UPDATED]:
* **`backend/config/defaults.json` & `backend/config/settings.json` [UPDATED]**: Added default configuration `"language": "tenglish"`.
* **`backend/config/config_manager.py` [UPDATED]**: Added `language` to default schemas and safety fallback defaults.
* **`backend/personality/personality_manager.py` [UPDATED]**: Cached reader for `backend/Tenglish.md`, added `get_active_language()`, `set_active_language()`, and updated `build_active_prompt()` to dynamically inject master Tenglish guidelines or English directives into active session instructions.
* **`backend/main.py` [UPDATED]**: Added `language` field to `SettingsUpdateRequest`, exposed `language` in `GET /settings`, created `POST /settings/language` endpoint, and updated `GET /personalities/active/prompt` to accept `?language=` override query parameter.
* **`renderer/index.html` [UPDATED]**: Added segmented header language toggle (`🌐 TENGLISH / ENG`), Language mode selector in the Settings sidebar, and presentation language toggle button with a showcase pill (`pill-language`).
* **`renderer/css/style.css` [UPDATED]**: Styled header language toggle pill, segmented buttons, active states, and presentation mode controls with dark-neon cyberpunk accents.
* **`renderer/ai/chat_manager.js` [UPDATED]**: Added `sendLanguageSwitchDirective()` for zero-drop direct conversational injection over the active Gemini Live WebSocket.
* **`renderer/app.js` [UPDATED]**: Integrated language state synchronization, UI button listeners, dynamic prompt querying with `?language=`, direct injection on live toggle, and presentation mode language controls.

---

### Presentation Mode Components [UPDATED]:
* **`backend/personality/personalities/alfred.json` [UPDATED]**: Overhauled base `system_prompt`, `rules`, and `presentation_addendum` into an authentic Tenglish AI Butler persona. Eliminated English-only examples and "avoids slang" bias; added rich bilingual butler response patterns and exact few-shot dialogue training for judge interactions (*"Alfred, the judges want to speak to you. Personally."* -> *"Honorable judges, namaskaram! Nenu eppudu mee service lo untanu..."*).
* **`backend/personality/personality_manager.py` [UPDATED]**: Implemented a Top-Level Language Directive Header at Line 1 of `build_active_prompt()` providing a strong primacy anchor for Gemini Live audio-to-audio decoding, forbidding English slipups or "flow lo ochesindi" apologies, and bookending the prompt with a closing reinforcement.
* **`backend/presentation/presentation_engine.py` [UPDATED]**: Dynamic prompt context generator supplying Alfred with an Expo Co-Presenter briefing and direct in-character introduction tailored dynamically to the active language (`tenglish` vs `english`).
* **`renderer/app.js` [UPDATED]**: Dispatches real-time Tenglish co-presenter cues over the active WebSocket upon entering presentation mode and during mid-session language toggles, priming immediate Tenglish judge greetings.
* **`renderer/index.html` [UPDATED]**: Minimalist **Hands-Free Co-Presenter HUD** displaying live audio state, active feature showcase pills, live demo status banners, and a single exit button.
* **`renderer/css/style.css` [UPDATED]**: Modern cyberpunk styles for the hands-free HUD, glowing status cards, pulsing live indicators, and active feature showcase pills.
* **`renderer/ai/chat_manager.js` [UPDATED]**: Added `onToolStart` and `onToolEnd` lifecycle hooks to pipe real-time tool execution state directly into HUD visual updates, along with `sendPresentationCue()`.

---

### Desktop Architecture & Electron Components:
* **`electron/main.js` [UPDATED]**: Main process entry point. Creates the application window, launches splash screen, handles tray events, registers global shortcuts (`Ctrl+Shift+Q`), sets auto-start, registers `setDisplayMediaRequestHandler` and `setPermissionRequestHandler` to enable seamless screen/window capture via `getDisplayMedia()`, and exposes `get-desktop-sources` IPC handler via `desktopCapturer`.
* **`electron/preload.js` [UPDATED]**: Preload script exposing desktop APIs, `logRenderer`, and `getDesktopSources` method to renderer context safely.
* **`electron/backend-manager.js` [UPDATED]**: Autostart utility that automatically detects local virtual environments, tests the viability of global python commands (`python`, `py`, `python3`) using `execSync` to prevent launching missing commands, starts the FastAPI backend, redirects child streams to the parent terminal for live logging, and automatically finds and terminates any process blocking port 8000 on startup to prevent port conflicts.

---

### Research Engine Components [NEW]:
* **`backend/config.py`**: Secure config parser that loads `SERPER_API_KEY` and `GEMINI_API_KEY` from `backend/.env`.
* **`backend/research/search_provider.py`**: Primary web search provider using Google Serper API.
* **`backend/research/scrapling_engine.py`**: Core page extraction crawler supporting static `Fetcher` and dynamic `DynamicFetcher` (headless browser) fallback.
* **`backend/research/content_cleaner.py`**: Content boiler-plate stripper using `readability-lxml` and custom BeautifulSoup heuristics. Limits content to 10k characters.
* **`backend/research/source_ranker.py`**: Prioritizes governmental, educational, and reputable news outlets while penalizing domain repetition.
* **`backend/research/cache_manager.py` [UPDATED]**: Added result validation guards to `get_cached_research` and `save_cached_research` to reject failed reports containing "Unable to generate report" or `success: False`, and purged corrupt error entries from `research_cache.json`.
* **`backend/research/report_generator.py` [UPDATED]**: Added `is_error` status tracking; avoids registering failed or quota-exhausted reports into the user's persistent Notes system, suppresses writing broken report files, and returns `success: False` gracefully.
* **`backend/research/news_digest_engine.py`**: Pulls, deduplicates, and curates news digests. Corrected import paths of `research_manager` and defined missing `DATA_DIR` module-level variable to prevent NameError.
* **`backend/research/research_manager.py` [UPDATED]**: Central research engine coordinator exposing thread-safe status updates. Hardened status printing with an ASCII-safe fallback to prevent `UnicodeEncodeError` on Windows when printing emoji characters. Updated workflow to only cache research when report generation succeeds without error stubs.
* **`backend/tools/scrape_url.py`**: Webpage scraper tool wrapper.
* **`backend/tools/summarize_website.py`**: Webpage summarizer tool wrapper.
* **`backend/tools/research_topic.py`**: Structured web research tool wrapper.
* **`backend/tools/news_digest.py`**: News digest generator tool wrapper.
* **`backend/tools/multi_page_research.py`**: Deep multi-page research tool wrapper.

---

### Memory, Notes & Gmail Components:
* **`backend/memory/memory_classifier.py` [UPDATED]**: Hardened `call_gemini_api` with an automated multi-model fallback chain (`FALLBACK_MODELS = ["gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash"]`). Replaced deprecated Gemini 2.0 models with Google's active generation models (`gemini-3.6-flash` and `gemini-3.5-flash-lite`). Automatically intercepts HTTP 429 (Resource Exhausted / Free Tier quota limits), HTTP 404 (model deprecation), and HTTP 500/503 (server overload) to gracefully fail over to high-allowance production models without breaking active research or memory classification workflows. Increased request timeout to 30s.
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

### Companion Identity Components (Alfred Hardwired & Autonomous Non-Interruptive Execution):
* **`backend/personality/personalities/alfred.json` [UPDATED]**: Added strict Absolute Termination Directives and Prohibition on Obvious Next-Step Inquiries into core rules, barring 'Anything else, sir?', 'Will that be all, sir?', 'Kavala?', 'Inka emaina kavala?', and conversational closers.
* **`backend/personality/personality_manager.py` [UPDATED]**: Added `get_autonomous_prompt_instructions()` with timestamp-based mtime caching to load `backend/prompt.md`. Updated `build_active_prompt()` to inject the **Autonomous Execution & Response Depth** protocol into the main instructions, and appended a **Final Recency Directive (Mandatory Termination Rule)** at the absolute end of the compiled prompt to override model recency bias.
* **`backend/prompt.md` [UPDATED]**: Overhauled with the comprehensive 13-section `# CORE BEHAVIOR: AUTONOMOUS, NON-INTERRUPTIVE ASSISTANT` protocol forbidding artificial conversation prompts, requiring immediate autonomous multi-step execution, and strictly banning conversational closers in English and Tenglish.
* **`backend/tool_dispatcher.py` [UPDATED]**: Appended non-interruptive completion directives (`_instruction`) directly to successful tool response payloads, reinforcing immediate answer delivery without follow-up questions at the tool consumption stage.
* **`backend/research/research_manager.py`, `report_generator.py`, `news_digest_engine.py` [UPDATED]**: Hardened spoken summary generators to strictly output factual findings without conversational closers or questions.
* **`backend/personality/personalities/meiko.json` [DELETED]**: Fully removed as the multi-personality system was retired.
* **`renderer/index.html` [UPDATED]**: Removed the Personalities section, "+ Create Personality" button, and character editor modal from the settings drawer, keeping Settings cleanly focused on API keys, Voice selection (defaulted to Puck), Language mode, and App toggles.
* **`renderer/app.js` [UPDATED]**: Removed all personality manager functions (`renderPersonalitiesList`, `openPersonalityModal`, `savePersonality`, etc.) and hardwired companion identity to Alfred.

---

### Web & Multimodal Vision Components (Client-side):
* **`renderer/video/vision_capture.js` [NEW]**: Real-time webcam and screen-share frame extractor. Runs at 1 FPS, captures video stream, resizes maintaining aspect ratio to a 768x768 envelope, encodes frames to base64 JPEG at 0.6 quality, and dispatches to Gemini Live API.
* **`renderer/index.html` [UPDATED]**: Added webcam and screen-sharing toggle control buttons in the footer controls bar, header vision status indicator badge with pulse dot, and a floating Picture-in-Picture (PiP) live video preview container.
* **`renderer/css/style.css` [UPDATED]**: Added button active state styles with cyan and purple neon glows, and dark glassmorphic styling for the floating Vision PiP preview card.
* **`renderer/config/settings.js` [UPDATED]**: Set `DEFAULT_MODEL` to `'models/gemini-live-2.5-flash-native-audio'` (the active, supported stable Live API model).
* **`renderer/app.js` [UPDATED]**: Wired webcam and screen-share buttons, floating PiP preview element, track teardown on close/session stop, header vision badge, and developer log events.
* **`renderer/ui/status_indicator.js` [UPDATED]**: Added status mappings for `'vision_webcam'` (`📷 Webcam Streaming`) and `'vision_screen'` (`🖥️ Screen Sharing`).
* **`renderer/ai/gemini-client.js` [UPDATED]**: Added `sendVideoFrame()` transmitting JPEG frames via `realtimeInput.video` directly over the active WebSocket, and rate-limited developer logging.
* **`renderer/ai/chat_manager.js` [UPDATED]**: Integrated `VisionCapture` instance, exposed `toggleVision(mode)` method, piped video frames to `geminiClient.sendVideoFrame()`, and ensured clean stream teardown when the session stops.
* **`renderer/audio/recorder.js` [UPDATED]**: Added chunk buffering to accumulate PCM samples into ~32ms (512 samples) buffers to prevent network contention from excessive 8ms WebSocket frames, with buffer flushing on `stop()`.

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

---

### Memory Reset [UPDATED]:
* **`backend/data/memory/facts.json`**: Reset all stored facts to empty list (`{"facts": []}`).
* **`backend/data/memory/preferences.json`**: Reset all user preferences to empty object (`{}`).
* **`backend/data/memory/summaries.json`**: Reset all conversation/fact summaries to empty list (`{"summaries": []}`).

---

### Hands-Free Co-Presenter Lifecycle & Data Flow [UPDATED]:
1. **Activation**: The presenter clicks the **Presentation Mode** button in the footer once.
2. **Autonomous Bootstrapping**: `app.js` calls `POST /presentation/start` and automatically starts the Gemini Live native audio session with Alfred's Expo Co-Presenter persona.
3. **Showcase HUD**: The UI expands the workspace, elevates the Alfred orb with enhanced ambient glow, and displays the minimalist **Co-Presenter Showcase HUD** showing live listening status and capability pills.
4. **Opening Greeting**: Alfred automatically greets the judges and audience with British butler wit, introduces himself, and sets the stage for the demo.
5. **Hands-Free Pitch & Natural Banter**:
   - The presenter speaks directly to the judges. Alfred listens via the open microphone and participates naturally.
   - When the presenter mentions features, praises or banters with Alfred, or pauses, Alfred chimes in with concise (1–3 sentences) witty commentary and technical insights.
   - No robotic keywords or manual clicks required.
6. **Voice-Triggered Live Demonstrations**:
   - When asked to demonstrate web research (e.g. *"Alfred, show the judges how you research"*), Alfred immediately calls `research_topic`, narrating with humor while the live research card opens automatically on screen.
   - When asked to recall or save a memory, Alfred executes memory tools and confirms with charming loyalty.
   - When vision is enabled, Alfred explains what he sees through the webcam/screen.
7. **Hands-Free Q&A**: When judges or attendees ask questions, Alfred answers their technical or architectural questions directly in real time.
8. **Exit**: Clicking **⏹ Exit** or pressing `Escape` returns to normal companion mode.

---

### MCP (Model Context Protocol) & Component Registry Integration [NEW]:
* **`components.json` [NEW]**: Configured shadcn registry mapping, aliases (`@/components`, `@/lib/utils`, `@/components/ui`), style definitions (`new-york`), and external component registries (`@acme: "https://acme.com/r/{name}.json"`).
* **`.vscode/mcp.json` [NEW]**: Configured VS Code / GitHub Copilot MCP server entry for shadcn (`npx shadcn@latest mcp`).
* **`.cursor/mcp.json` [NEW]**: Configured Cursor IDE MCP server entry for shadcn (`npx shadcn@latest mcp`).
* **`.mcp.json` [NEW]**: Configured standard Claude Code / root MCP client entry for shadcn (`npx shadcn@latest mcp`).

---

### Complete UI Redesign — Quiet Luxury Dark & Chat-First Layout [NEW]:
* **`tailwind.config.js` [UPDATED]**: Configured modern typography scale (`Sora` display headlines, `Inter` body/sans, `Space Grotesk` technical/monospace) and added direct luxury dark tokens (`navy-950`, `navy-900: #0B0D17`, `navy-800: #12142B`, `indigo-brand: #818CF8`, `violet-brand: #C084FC`).
* **`renderer/css/style.css` [OVERHAULED]**: Completely redesigned the CSS architecture with 1,948 lines of unified, production-grade styling adhering to the "Quiet Luxury Dark" aesthetic:
  - Replaced cyberpunk neon glow and scanline grids with restrained radial ambient gradients.
  - Upgraded color tokens to `#0B0D17` (Deep Navy), `#12142B` (Surface Card), `#818CF8` (Indigo Primary), and `#C084FC` (Violet Secondary).
  - Maintained backward-compatible aliases for `--accent-cyan` and `--accent-purple` pointing to the new luxury palette.
  - Enforced WCAG AAA/AA text contrast ratios (`#F1F5F9` on `#0B0D17` > 14:1, `#94A3B8` > 6.5:1).
  - Implemented responsive, centered single-column chat-first layout with smooth custom scrollbars.
  - Included comprehensive `@media (prefers-reduced-motion: reduce)` accessibility overrides.
* **`renderer/index.html` [OVERHAULED]**:
  - Migrated from fixed 2-column split (hero orb vs chat) to a centered, chat-first single column (`max-width: 1040px`).
  - Transformed the orb container into a sleek ambient companion visualizer bar (`.orb-workspace`) at the top of the chat area.
  - Replaced all raw emojis with crisp, lightweight Lucide SVG icons (globe, microphone, keyboard, webcam, screen share, settings, warning alert, clock/bell).
  - Connected modern Google Fonts CDN links for `Inter`, `Sora`, and `Space Grotesk`.
  - Preserved 100% of DOM element IDs and data attributes to prevent JavaScript regressions.
* **`renderer/loading.html` [UPDATED]**: Redesigned splash screen with matching Quiet Luxury Dark theme, `Sora` and `Inter` typography, and refined Indigo/Violet ambient orb loader.
* **`renderer/ui/chat_panel.js` [UPDATED]**: Replaced raw emoji icons for message source indicators (`🎤` / `⌨️`) with inline Lucide SVG icons for voice and text messages.
* **`renderer/app.js` [UPDATED]**: Modernized DOM inline styling assignments to reference the design system's CSS variables (`var(--accent-primary)`, `var(--accent-secondary)`) across custom modal titles, tabs, and vision badges.

---

### Response Depth & Substantive Output Expansion [NEW / UPDATED]:
* **`backend/personality/personalities/alfred.json` [UPDATED]**: Removed the rigid `1 to 3 sentences` brevity constraint from core rules and presentation addendum. Replaced with explicit instructions to provide thorough, substantive, and detailed responses with rich context and explanations.
* **`backend/prompt.md` [UPDATED]**: Overhauled Section 8 (`DEFAULT TO COMPREHENSIVE, DETAILED ANSWERS & SUBSTANTIVE LENGTH`) to eliminate the "be concise" bias, instructing the model to provide multi-paragraph explanations, in-depth technical breakdowns, and comprehensive context instead of terse summaries.
* **`backend/personality/personality_manager.py` [UPDATED]**: Updated the final recency directive (`FINAL ABSOLUTE OPERATIONAL DIRECTIVE - RESPONSE DEPTH & MANDATORY TERMINATION RULE`) to clarify that the mandatory stopping rule only applies *after* delivering a complete, rich, and thorough explanation, preventing the model from confusing "stop immediately" with "give minimal output".
* **`backend/tool_dispatcher.py` [UPDATED]**: Revised tool completion `_instruction` to prompt the assistant to deliver thorough results with full context and explanations before stopping.
* **`renderer/ai/gemini-client.js` [UPDATED]**: Injected `temperature: 0.7` into the Live API `generationConfig` setup payload to foster richer, more natural, and more expansive dialogue generation.

