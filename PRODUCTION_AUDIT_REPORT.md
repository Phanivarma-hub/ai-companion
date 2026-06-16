# Meiko Production Readiness Audit

Date: 2026-06-16
Status: NOT PRODUCTION READY
Audit scope: Electron shell, renderer, local FastAPI backend, Gmail/OAuth, WhatsApp automation, file tools, research/web scraping, packaging, dependency posture, UI/UX readiness.

## Executive Summary

This project is a promising local AI companion, but it is not safe to ship as a production desktop app yet. The main issue is not one single bug; it is the combination of:

- A powerful unauthenticated local backend.
- Plaintext secrets and OAuth tokens.
- Renderer XSS and remote script loading.
- Direct Gmail, file, app-control, scraping, and WhatsApp tooling.
- No repeatable Python environment or test suite.
- A failing release build.
- Known high-severity npm advisories in the Electron toolchain.

Treat the current local API keys, OAuth client secrets, and Gmail token as compromised if this repo or machine has ever been shared. Rotate them before doing anything else.

## Risk Summary

| Severity | Count | Theme |
| --- | ---: | --- |
| Critical | 8 | Secrets, unauthenticated privileged backend, XSS, OAuth/token handling |
| High | 13 | Dependency vulnerabilities, packaging failure, SSRF, IPC exposure, unsafe automation |
| Medium | 17 | Reliability, privacy, data retention, missing manifests/tests, UI issues |
| Low | 11 | Polish, documentation, accessibility, maintainability |

## Critical Findings

### 1. Local backend has no authentication or per-request authorization

Evidence:
- `backend/main.py:36` allows local/file/chrome-extension origins.
- `backend/main.py:38` allows all methods.
- `backend/main.py:246` exposes `POST /tool`.
- `backend/main.py:256` dispatches directly to tool handlers.
- `backend/tool_dispatcher.py:44` executes registered tools with no caller identity.

Impact:
- Any local process, browser page that can reach localhost, or malicious extension can potentially call privileged endpoints.
- Warning-level actions such as sending Gmail, replying to email, deleting sandbox files, closing apps, and WhatsApp sends are enforced only by the renderer UI, not by the backend.

Why production-blocking:
- A local-only backend is still an attack surface. Desktop apps frequently share machines with browsers, extensions, dev servers, and malware.

Required fix:
- Generate a random per-install backend auth token on startup.
- Pass it only through a constrained Electron preload bridge.
- Require it on every non-health endpoint.
- Move confirmation enforcement to backend using one-time action tokens or signed confirmation receipts.

### 2. Raw API keys are exposed over an unauthenticated endpoint

Evidence:
- `backend/main.py:165` defines `GET /settings/raw-keys`.
- `backend/main.py:171` returns the Gemini key unmasked.
- `backend/main.py:172` returns the Serper key unmasked.
- `renderer/app.js:1008` fetches that endpoint to start a session.

Impact:
- Any caller who reaches `127.0.0.1:8000/settings/raw-keys` can steal service keys.
- Stolen keys can create account cost, quota exhaustion, and data exposure.

Required fix:
- Do not expose raw keys over HTTP.
- Proxy Gemini calls through the backend or use a short-lived backend-issued session token.
- Encrypt keys at rest and decrypt only in the backend process.

### 3. Secrets and OAuth tokens are stored as plaintext local files

Evidence:
- `backend/config/config_manager.py:151` writes settings JSON directly.
- `backend/gmail/token_manager.py:22` writes token JSON directly.
- `backend/gmail/token_manager.py:23` writes `creds.to_json()` unencrypted.
- Local files currently exist for `.env`, `backend/config/settings.json`, `backend/credentials/credentials.json`, `backend/credentials/token.json`, and a root `client_secret_*.json`.

Impact:
- Any local file read, backup sync, malware, support bundle, or accidental share can expose API keys and Gmail refresh tokens.

Required fix:
- Rotate all current keys/tokens.
- Store secrets in OS keychain/credential vault: Windows Credential Manager, macOS Keychain, libsecret/KWallet.
- Use strict file permissions for fallback storage.
- Never store OAuth refresh tokens in the repo tree.

### 4. OAuth development bypass is always enabled

Evidence:
- `backend/gmail/auth.py:8` sets `OAUTHLIB_INSECURE_TRANSPORT=1`.

Impact:
- OAuth transport safety is disabled globally for the process.
- This should never be enabled in packaged/release mode.

Required fix:
- Gate this behind explicit development-only config.
- In production, use only registered loopback redirect URIs and normal OAuth verification.

### 5. Gmail OAuth scopes are broader than needed

Evidence:
- `backend/gmail/auth.py:10` to `backend/gmail/auth.py:14` request `gmail.send`, `gmail.readonly`, and `gmail.modify`.

Impact:
- If token theft or local endpoint compromise happens, the attacker gets read/send/modify capability.
- `gmail.modify` appears broader than the current visible features require.

Required fix:
- Request least-privilege scopes per feature.
- Separate read-only and send flows where possible.
- Show the user exactly what capability is enabled.

### 6. Markdown rendering is vulnerable to XSS

Evidence:
- `renderer/index.html:13` loads `marked` from a CDN.
- `renderer/ui/message_renderer.js:12` returns `marked.parse(...)` without sanitization.
- `renderer/ui/chat_panel.js:69` assigns rendered content with `innerHTML`.
- `renderer/ui/chat_panel.js:104` assigns updated content with `innerHTML`.

Impact:
- User or model-provided content can become executable HTML.
- In this app, renderer compromise is serious because the renderer can call backend endpoints and Electron preload APIs.

Required fix:
- Vendor dependencies locally.
- Add DOMPurify or a strict allowlist sanitizer.
- Disable raw HTML in markdown.
- Add a CSP that blocks inline and remote scripts.

### 7. External URL opening is unvalidated

Evidence:
- `electron/preload.js:4` exposes `openExternal`.
- `electron/main.js:254` passes renderer-provided URL directly to `shell.openExternal`.
- `renderer/app.js:943` opens report paths.
- `renderer/app.js:978` opens arbitrary card button URLs.

Impact:
- Malicious rendered content or backend-provided card data could trigger dangerous schemes or local file/protocol opens.

Required fix:
- Allowlist protocols: `https:`, `mailto:` only where needed, `whatsapp:` only for WhatsApp controls.
- Reject `file:`, `javascript:`, `data:`, custom shell protocols, and malformed URLs.
- Validate in the main process, not only the renderer.

### 8. Tool execution logs can capture sensitive data

Evidence:
- `backend/tool_dispatcher.py:22` logs full arguments.
- `backend/tool_dispatcher.py:23` logs full results.
- Tool arguments include email bodies, file contents, messages, search terms, and possibly secrets.

Impact:
- Logs become a shadow database of private user content.
- Support uploads or crash reports could leak messages, emails, memory facts, and file content.

Required fix:
- Redact sensitive keys and large content before logging.
- Log metadata only by default: tool name, risk, success/failure, duration, request id.
- Add explicit debug mode with retention limits.

## High Findings

### 9. Frontend confirmation is bypassable

Evidence:
- `renderer/app.js:39` defines warning tools.
- `renderer/ai/chat_manager.js:359` checks `requires_confirmation` in the renderer.
- `backend/tool_registry.py:152`, `159`, `166`, `215`, `236`, and `250` mark dangerous tools as requiring confirmation, but backend dispatch does not validate a confirmation token.

Impact:
- A direct request to `/tool` can skip the modal.

Required fix:
- Backend must require a signed confirmation token for warning tools.

### 10. Research/scraping tools have SSRF and local-network reachability risk

Evidence:
- `backend/research/scrapling_engine.py:33` calls `Fetcher.get(url, timeout=20)`.
- `backend/research/scrapling_engine.py:53` calls `DynamicFetcher.fetch(url, headless=True, timeout=30)`.
- `backend/main.py:246` exposes arbitrary tool calls.

Impact:
- If exposed to untrusted input, the backend can fetch internal network URLs, localhost services, cloud metadata endpoints, or large pages.

Required fix:
- Validate URL scheme and hostname.
- Block private, loopback, link-local, multicast, and file URLs.
- Enforce response size, redirect, DNS rebinding, and content-type limits.

### 11. Electron has known high-severity advisories

Evidence:
- `package.json:22` allows Electron `^28.2.0`.
- `package-lock.json:1940` resolves Electron `28.3.3`.
- `npm.cmd audit --json` reported seven high-severity advisories, including Electron and transitive `tar`/`form-data` issues.

Impact:
- Production desktop shells must stay current. Electron 28 is very stale relative to current advisories.

Required fix:
- Upgrade Electron to a currently supported major.
- Upgrade electron-builder and regenerate the lockfile.
- Run `npm audit` in CI and block release on high/critical findings.

### 12. Release build currently fails

Evidence:
- `npm.cmd run build` fails in electron-builder while extracting `winCodeSign` because Windows symlink privilege is missing.
- electron-builder also reports that the default Electron icon is used.

Impact:
- You cannot produce a reliable signed installer from this machine/config.

Required fix:
- Configure a Windows build environment with symlink permissions or Developer Mode.
- Add explicit app icon, appId, productName, artifact names, signing/notarization settings, and files whitelist.

### 13. Electron security hardening is incomplete

Evidence:
- `electron/main.js:49` defines main window webPreferences.
- `electron/main.js:51` disables nodeIntegration.
- `electron/main.js:52` enables contextIsolation.
- No `sandbox: true`, CSP, navigation handler, window open handler, permission request handler, or webContents URL policy was found.

Impact:
- Good baseline settings exist, but the renderer is still too trusted for a privileged desktop app.

Required fix:
- Add `sandbox: true`.
- Set a strict CSP in local HTML.
- Block unexpected navigation and window creation.
- Add permission request handling for microphone and external media.

### 14. Preload bridge exposes broad storage mutation

Evidence:
- `electron/preload.js:6` to `electron/preload.js:8` expose arbitrary store get/set/delete.
- `electron/main.js:258` to `electron/main.js:267` accept arbitrary keys.

Impact:
- Renderer compromise can change app state, potentially launch settings, model config, and future auth fields.

Required fix:
- Expose narrow methods for known settings only.
- Validate key names, value types, and max lengths in the main process.

### 15. Backend manager kills any process listening on port 8000

Evidence:
- `electron/backend-manager.js:114` calls `killProcessOnPort(8000, ...)`.
- `electron/backend-manager.js:77` uses `taskkill /F /PID`.
- `electron/backend-manager.js:89` uses `kill -9` on non-Windows.

Impact:
- Starting the app can terminate unrelated user or system processes.

Required fix:
- Use a dynamic free port or verify process ownership/command before stopping anything.
- Store the child process PID and only kill that PID.

### 16. WhatsApp automation is fragile and potentially unsafe

Evidence:
- `backend/whatsapp/whatsapp_controller.py:96` launches `whatsapp://` through `cmd.exe`.
- `backend/whatsapp/whatsapp_controller.py:172` writes contact to clipboard.
- `backend/whatsapp/whatsapp_controller.py:184` writes message to clipboard.
- `backend/whatsapp/whatsapp_controller.py:189` presses Enter to send.

Impact:
- Clipboard leaks message content.
- Focus errors can send to the wrong chat.
- Automation is hard to verify and audit.

Required fix:
- Prefer an official API or require a final OS-level visible confirmation.
- Never auto-press send unless the active chat identity is verified.
- Restore clipboard after use.

### 17. Python backend environment is not reproducible

Evidence:
- No `requirements.txt`, `pyproject.toml`, `Pipfile`, `poetry.lock`, or `environment.yml` found.
- `python` and `py` were not available in this shell.
- Backend imports FastAPI, pydantic, google auth libraries, psutil, bs4, scrapling, pyautogui, pyperclip, pygetwindow, uvicorn, and more.

Impact:
- New machines cannot reliably run, test, or package the backend.

Required fix:
- Add pinned Python dependency manifest.
- Add setup instructions.
- Add runtime Python bundling or installer checks for packaged Electron.

### 18. Gmail send/reply lacks safety validation

Evidence:
- `backend/tools/send_email.py:6` sends directly via Gmail client.
- `backend/gmail/gmail_client.py:102` sends new messages.
- `backend/gmail/gmail_client.py:181` replies to an existing thread.

Impact:
- Backend direct calls can send email without UI confirmation.
- Recipient, body size, attachments, domains, and rate are not constrained.

Required fix:
- Backend-side confirmation token.
- Recipient display/normalization and blocklist/allowlist support.
- Rate limits and audit event without full body logging.

## Medium Findings

### 19. No test suite

Evidence:
- No test/spec files found.

Impact:
- Security fixes, OAuth changes, filesystem sandboxing, renderer sanitization, and packaging can regress silently.

Required fix:
- Add unit tests for path validation, tool dispatch authorization, settings masking, OAuth state, URL validation, and markdown sanitization.
- Add at least one Electron smoke test for startup.

### 20. No backend rate limiting or abuse throttling

Impact:
- Local callers can brute force settings tests, spam email searches, scrape URLs, or hammer Gemini calls.

Required fix:
- Add per-tool rate limits and request size limits.

### 21. No request size controls

Evidence:
- `backend/main.py` request models accept arbitrary strings/dicts.

Impact:
- Large requests can exhaust memory, fill logs, or create huge files.

Required fix:
- Enforce max body size in ASGI middleware.
- Enforce per-field Pydantic lengths.

### 22. Settings update accepts too much trust

Evidence:
- `backend/main.py:175` defines bulk settings update.
- `backend/main.py:180` iterates over arbitrary provided settings fields.

Impact:
- Any local caller can change API keys, OAuth client, developer mode, active personality, and feature toggles.

Required fix:
- Authenticate settings update.
- Require current app session token and, for secrets, explicit user interaction.

### 23. Developer mode can trigger reload server behavior

Evidence:
- `backend/main.py:568` reads developer mode.
- `backend/main.py:569` passes it to uvicorn reload.

Impact:
- A local caller can enable developer mode via settings, affecting backend runtime behavior.

Required fix:
- Do not allow runtime remote toggling of reload behavior.
- Separate dev and prod builds.

### 24. Memory and notes store private data unencrypted

Evidence:
- `backend/memory/memory_store.py:27` writes JSON memory.
- `backend/notes/note_manager.py:39` writes markdown notes.

Impact:
- User facts, preferences, notes, and summaries are readable from disk.

Required fix:
- Encrypt personal data at rest or clearly document local-only storage and provide delete/export controls.

### 25. Custom personalities are untrusted prompt injection surface

Evidence:
- `backend/personality/personality_manager.py:70` writes user-controlled system prompts.
- `backend/personality/personality_manager.py:123` injects them into active prompts with memory context.

Impact:
- A malicious local caller can create a personality that instructs the model to misuse tools or leak memory.

Required fix:
- Authenticate personality APIs.
- Treat custom personalities as privileged configuration.
- Add prompt safety boundaries around tool use.

### 26. CDN script dependency breaks offline and supply-chain safety

Evidence:
- `renderer/index.html:13` loads marked from jsDelivr.

Impact:
- App behavior depends on remote code.
- Offline packaged app may fail or differ from tested code.

Required fix:
- Bundle all renderer dependencies locally.
- Pin versions with lockfile integrity.

### 27. No content security policy

Impact:
- XSS impact is much higher without CSP.

Required fix:
- Add a strict local CSP that allows only app scripts/styles and required HTTPS API endpoints.

### 28. Packaging metadata is incomplete

Evidence:
- `package.json` has only a bare `build` script and no electron-builder config.
- Build output uses the default Electron icon.

Impact:
- No controlled files whitelist, app identity, installer metadata, code signing config, or update channel.

Required fix:
- Add `build` config with `appId`, `productName`, icons, `files`, `asar`, Windows target, signing, and publish policy.

### 29. README is not production-grade

Evidence:
- `README.md` contains only `# ai-companion`.

Impact:
- No setup, security model, installation, troubleshooting, or privacy explanation.

Required fix:
- Write setup docs, secrets handling docs, architecture overview, and privacy notes.

### 30. UI has polish and accessibility issues

Evidence:
- `renderer/css/style.css:35` locks body to `100vh` and hides overflow.
- `renderer/css/style.css:51` to `renderer/css/style.css:54` constrain app size.
- `renderer/css/style.css:146`, `262`, and `653` use large 24px card radii.
- `renderer/css/style.css:42` to `renderer/css/style.css:43` use heavy cyan/purple ambient gradients.
- Inline styles are widespread in `renderer/index.html`.

Impact:
- Smaller screens and accessibility zoom can clip content.
- Visual style is one-note and heavily decorative for a work-focused assistant.
- Inline styling makes responsive fixes harder.

Required fix:
- Add responsive/mobile layout.
- Reduce decorative gradients and over-rounded panels.
- Move inline styles into CSS.
- Add keyboard/focus states and accessibility labels.

### 31. Encoding corruption appears in UI strings

Evidence:
- Several rendered files contain mojibake-like sequences in comments/text labels.

Impact:
- UI and reports can display broken symbols.

Required fix:
- Normalize files to UTF-8.
- Replace emoji-heavy labels with accessible text/icon components.

### 32. Logs and local generated content are not managed

Impact:
- Research reports, notes, cache, memory, tool history, and logs can grow and retain private data indefinitely.

Required fix:
- Add retention settings, secure delete/export controls, and clear privacy boundaries.

### 33. No observability strategy

Impact:
- Production issues are hard to diagnose without leaking sensitive content.

Required fix:
- Add structured redacted logs, error codes, health diagnostics, and safe support bundle generation.

### 34. No update or rollback story

Impact:
- A security fix cannot be reliably delivered to installed users.

Required fix:
- Add signed auto-update or documented manual update flow.

### 35. No model/tool safety policy at the execution boundary

Impact:
- The model can request powerful tools, and the app mostly trusts renderer orchestration.

Required fix:
- Add a policy engine in backend: tool allowlist by mode, risk tier, user confirmation token, rate limit, and argument validation.

## Low Findings

- The app title/name alternates between Meiko and ai-companion.
- `package.json` license/author metadata is placeholder-level.
- No changelog or release process.
- No issue templates or security policy.
- No app icon configured.
- Many UI controls use text/emoji instead of a consistent local icon system.
- Settings are dense and need grouping by user intent.
- Error messages often expose internal implementation details.
- Backend imports modify `sys.path` in several modules, which is brittle.
- Reports and notes write directly without atomic writes.
- `read_directory` returns metadata but no pagination for large folders.

## Validation Results

Commands run:

- `npm.cmd audit --json`
  - Result: failed audit with 7 high-severity vulnerabilities.
  - Main affected packages: Electron, electron-builder, app-builder-lib, dmg-builder, electron-builder-squirrel-windows, form-data, tar.

- `npm.cmd run build`
  - Result: failed.
  - First sandboxed run failed due AppData cache access.
  - Elevated run downloaded Electron but failed extracting winCodeSign because symbolic link privilege is missing.
  - Build also reported default Electron icon is used.

- `python -m compileall backend`
  - Result: could not run; `python` not found.

- `py -m compileall backend`
  - Result: could not run; `py` not found.

Additional checks:

- No Python dependency manifest found.
- No tests/specs found.
- `.gitignore` excludes secrets, but ignored secret files currently exist locally.

## Production Readiness Checklist

P0 before any sharing/release:

1. Rotate Gemini, Serper, OpenWeather, Google OAuth client secret, and Gmail OAuth token.
2. Remove local secret files from repo workspace and store secrets in OS keychain.
3. Add backend authentication for every non-health endpoint.
4. Enforce backend-side confirmation for all warning/high-risk tools.
5. Remove unauthenticated `/settings/raw-keys`.
6. Sanitize markdown and add CSP.
7. Validate external URLs and blocked protocols in the Electron main process.
8. Disable `OAUTHLIB_INSECURE_TRANSPORT` outside development.

P1 before beta:

1. Upgrade Electron/electron-builder and clear `npm audit`.
2. Add Python dependency manifest and install/bootstrap docs.
3. Add tests for security-sensitive boundaries.
4. Fix build packaging, icons, appId, files whitelist, signing strategy.
5. Add SSRF protections to scraping/research tools.
6. Add redacted structured logging and retention controls.

P2 before public release:

1. Improve UI responsiveness and accessibility.
2. Write production README, privacy notes, security policy, and troubleshooting docs.
3. Add update/rollback mechanism.
4. Add safe support bundle/export-delete flows.
5. Add CI checks for npm audit, backend tests, renderer lint, and packaging smoke tests.

## Recommended Remediation Order

1. Secrets cleanup and rotation.
2. Backend auth token and removal of raw-key endpoint.
3. Backend-side tool confirmation and policy engine.
4. Renderer XSS/CSP/external URL hardening.
5. OAuth/token storage rewrite.
6. Dependency upgrade and build-system repair.
7. Python packaging and tests.
8. UI/accessibility/README polish.

## Final Assessment

This app should remain local-development only for now. The core issue is that it gives AI and local web callers access to a meaningful slice of the user's digital life: Gmail, notes, memory, files, app control, WhatsApp automation, and web scraping. That can be made production-ready, but only after privilege boundaries move from "frontend convention" to "backend-enforced security."
