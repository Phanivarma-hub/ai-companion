import { CONFIG } from './config/settings.js';
import { SYSTEM_INSTRUCTIONS } from './ai/personality.js';
import { ToolDispatcher } from './ai/tool_dispatcher.js';
import { ChatManager, ChatSettings } from './ai/chat_manager.js';
import { ChatPanel } from './ui/chat_panel.js';
import { InputBox } from './ui/input_box.js';
import { StatusIndicator } from './ui/status_indicator.js';
import { initQuickSetup } from './setup_wizard.js';

const storage = {
  getItem: (key) => {
    if (window.electronAPI && window.electronAPI.store) {
      return window.electronAPI.store.get(key);
    }
    return window.localStorage.getItem(key);
  },
  setItem: (key, value) => {
    if (window.electronAPI && window.electronAPI.store) {
      return window.electronAPI.store.set(key, value);
    }
    return window.localStorage.setItem(key, value);
  },
  removeItem: (key) => {
    if (window.electronAPI && window.electronAPI.store) {
      return window.electronAPI.store.delete(key);
    }
    return window.localStorage.removeItem(key);
  }
};

// ─── Backend Configuration ────────────────────────────────────────────────────
const BACKEND_URL = 'http://127.0.0.1:8000';

// Initialize Unified Tool Dispatcher and sync schemas
const toolDispatcher = new ToolDispatcher({ backendUrl: BACKEND_URL });
toolDispatcher.syncMetadata();

// Tools that require user confirmation before executing
// Tools that require user confirmation before executing
const WARNING_TOOLS = new Set(['write_file', 'close_app', 'manage_file', 'send_email', 'reply_email', 'send_whatsapp_message', 'browser_submit']);

// Human-readable labels for tool activity shown in the developer log
const TOOL_LABELS = {
  open_app:       '🚀 Opening app',
  close_app:      '🔒 Closing app',
  read_directory: '📁 Reading directory',
  create_folder:  '📂 Creating folder',
  read_file:      '📄 Reading file',
  write_file:     '✏️ Writing file',
  manage_file:    '🗂️ Managing file',
  google_search:  '🔍 Searching the web',
  get_weather:    '🌤️ Checking weather',
  open_map:       '🗺️ Opening map',
  get_navigation: '🧭 Getting directions',
  play_spotify:   '🎵 Playing music',
  draft_email:    '📧 Drafting email',
  send_email:     '✉️ Sending email',
  search_emails:  '🔍 Searching emails',
  read_email:     '📖 Reading email',
  reply_email:    '✍️ Replying to email',
  draft_whatsapp_message: '💬 Drafting WhatsApp message',
  send_whatsapp_message:  '💬 Sending WhatsApp message',
  save_core_memory:       '💾 Saving Memory...',
  retrieve_memory:        '📥 Retrieving Memory...',
  save_note:              '📝 Saving Note...',
  read_notes:             '📖 Reading Notes...',
  schedule_reminder:      '⏰ Scheduling Reminder...',
  get_reminders:          '📋 Fetching Reminders...',
  delete_reminder:        '🗑️ Cancelling Reminder...',
  read_emails:            '📧 Reading Emails...',
  summarize_emails:       '📬 Summarizing Inbox...',
  scrape_url:             '🌐 Scraping Website',
  summarize_website:      '📄 Summarizing Website',
  research_topic:         '🔍 Researching Topic',
  news_digest:            '📰 Building News Digest',
  multi_page_research:    '📚 Performing Deep Research',

  // Google Calendar
  get_calendar_calendars: '📅 Fetching Calendars',
  get_calendar_events:    '📅 Querying Events',
  create_calendar_event:  '📅 Booking Event',
  update_calendar_event:  '📅 Updating Event',
  delete_calendar_event:  '🗑️ Deleting Event',
  find_free_time:         '⏳ Calculating Free Time',

  // Browser Automation
  browser_open:           '🌐 Launching Browser',
  browser_navigate:       '🌐 Navigating Website',
  browser_inspect:        '🔍 Inspecting Page',
  browser_find:           '🎯 Finding Element',
  browser_click:          '👆 Clicking Element',
  browser_fill:           '✍️ Filling Field',
  browser_type:           '⌨️ Typing Text',
  browser_select:         '📋 Selecting Option',
  browser_check:          '☑️ Checking Box',
  browser_uncheck:        '⬜ Unchecking Box',
  browser_scroll:         '📜 Scrolling Page',
  browser_press:          '⌨️ Pressing Key',
  browser_screenshot:     '📸 Taking Screenshot',
  browser_extract:        '📄 Extracting Content',
  browser_back:           '⬅️ Navigating Back',
  browser_auto_fill_form: '🧠 Auto-filling Form',
  browser_submit:         '🚀 Submitting Form',
  browser_close:          '❌ Closing Browser',
};

// ─── Dom Elements ─────────────────────────────────────────────────────────────
const btnSession      = document.getElementById('session-btn');
const btnSessionText  = document.getElementById('session-btn-text');
const btnMute         = document.getElementById('mute-btn');
const btnSettings     = document.getElementById('settings-btn');
const btnCloseSettings = document.getElementById('close-settings-btn');
const btnSaveSettings = document.getElementById('save-settings-btn');
const btnClearLogs    = document.getElementById('clear-logs-btn');
const btnWebcam       = document.getElementById('webcam-btn');
const btnScreenShare  = document.getElementById('screenshare-btn');
const visionPip       = document.getElementById('vision-pip');
const visionPipTitle  = document.getElementById('vision-pip-title');
const visionPipVideo  = document.getElementById('vision-pip-video');
const btnVisionPipClose = document.getElementById('vision-pip-close');
const visionBadge     = document.getElementById('vision-status-badge');
const visionBadgeText = document.getElementById('vision-status-label');
const visionActivityDot = document.getElementById('vision-activity-dot');

const inputApiKey     = document.getElementById('settings-api-key');
const inputSerperKey   = document.getElementById('settings-serper-key');
const inputGoogleClientId = document.getElementById('settings-google-client-id');
const inputGoogleClientSecret = document.getElementById('settings-google-client-secret');
const selectVoice     = document.getElementById('settings-voice');
const selectLanguage  = document.getElementById('settings-language');

// Header Language Switcher
const btnLangTenglish = document.getElementById('lang-btn-tenglish');
const btnLangEnglish  = document.getElementById('lang-btn-english');

const checkVoiceEnabled = document.getElementById('settings-voice-enabled');
const checkResearchEnabled = document.getElementById('settings-research-enabled');
const checkDeveloperMode = document.getElementById('settings-developer-mode');

const bannerWarning     = document.getElementById('setup-warning-banner');
const btnBannerSettings = document.getElementById('banner-settings-btn');

const sidebarSettings   = document.getElementById('settings-sidebar');
const overlaySettings   = document.getElementById('sidebar-overlay');
const badgeConnection   = document.getElementById('connection-status');
const badgeStatusText   = badgeConnection.querySelector('.status-label');
const textCompanionStatus = document.getElementById('companion-status-text');
const orbCore           = document.getElementById('orb-core');
const orbGlow           = document.getElementById('orb-glow');
const containerLog      = document.getElementById('log-output');

// Tool Confirmation Modal Elements
const modalBackdrop   = document.getElementById('tool-modal-backdrop');
const modalTitle      = document.getElementById('tool-modal-title');
const modalBody       = document.getElementById('tool-modal-body');
const modalDetail     = document.getElementById('tool-modal-detail');
const modalIcon       = document.getElementById('tool-modal-icon');
const btnModalConfirm = document.getElementById('tool-modal-confirm');
const btnModalCancel  = document.getElementById('tool-modal-cancel');

// Presentation Mode Elements
const btnPresentation       = document.getElementById('presentation-btn');
const overlayPresentation   = document.getElementById('presentation-overlay');
const presProjectName       = document.getElementById('presentation-project-name');
const presSubtitle          = document.getElementById('presentation-subtitle');
const copresStateBadge      = document.getElementById('copresenter-state-badge');
const copresActiveDemo      = document.getElementById('copresenter-active-demo');
const demoStatusText        = document.getElementById('demo-status-text');
const btnPresExit           = document.getElementById('pres-exit-btn');
const btnPresLangToggle     = document.getElementById('pres-lang-toggle-btn');
const presLangLabel         = document.getElementById('pres-lang-label');
const pillVoice             = document.getElementById('pill-voice');
const pillResearch          = document.getElementById('pill-research');
const pillVision            = document.getElementById('pill-vision');
const pillMemory            = document.getElementById('pill-memory');
const pillLanguage          = document.getElementById('pill-language');
const pillLangText          = document.getElementById('pill-lang-text');

// ─── App Global State & Managers ──────────────────────────────────────────────
let chatPanel = null;
let statusIndicator = null;
let inputBox = null;
let chatManager = null;
let isPresentationMode = false;
let currentLanguage = 'tenglish';

// ─── Initialize Page ──────────────────────────────────────────────────────────
async function initApp() {
  await new Promise(resolve => {
    initQuickSetup(() => resolve());
  });

  // LocalStorage to electron-store migration on first launch
  if (window.electronAPI && window.electronAPI.migrateLocalStorage) {
    try {
      const migrationData = {};
      const keysToMigrate = [
        'gemini_companion_api_key',
        'gemini_companion_voice',
        'gemini_companion_model',
        'gemini_companion_memory',
        'gemini_chat_show_captions',
        'gemini_chat_speak_responses',
        'gemini_chat_auto_scroll',
        'gemini_chat_show_timestamps',
        'gemini_chat_debug_mode',
        'gemini_companion_history'
      ];

      let found = false;
      for (const key of keysToMigrate) {
        const val = window.localStorage.getItem(key);
        if (val !== null) {
          migrationData[key] = val;
          found = true;
        }
      }

      if (found) {
        console.log('Migrating local storage to electron-store...');
        const success = await window.electronAPI.migrateLocalStorage(migrationData);
        if (success) {
          for (const key of keysToMigrate) {
            window.localStorage.removeItem(key);
          }
          console.log('LocalStorage migration successfully completed.');
        } else {
          console.warn('LocalStorage migration returned failure.');
        }
      }
    } catch (err) {
      console.warn('Failed to migrate localStorage:', err);
    }
  }

  // Load settings from backend ConfigManager
  await loadBackendSettings();

  // Load chat UI components
  chatPanel = new ChatPanel(document.getElementById('chat-messages'));
  statusIndicator = new StatusIndicator(textCompanionStatus);
  inputBox = new InputBox(
    document.getElementById('chat-textarea'),
    document.getElementById('chat-send-btn'),
    (text) => {
      if (chatManager) {
        chatManager.conversationManager.sendTextMessage(text);
      }
    }
  );
  inputBox.disable(); // Disabled until session starts

  // Setup Orb state machine mappings
  const orbController = {
    updateState(state) {
      if (orbCore) orbCore.className = 'orb-core';
      document.body.className = state;

      // Forward session state to React VoicePoweredOrb
      if (window.ReactOrbController && typeof window.ReactOrbController.setState === 'function') {
        window.ReactOrbController.setState(state);
      }

      // Update badge
      if (state === 'idle' || state === 'listening' || state === 'muted' || state === 'transcribing' || state === 'thinking' || state === 'speaking' || state === 'executing' || 
          state === 'drafting_email' || state === 'connecting_gmail' || state === 'searching_inbox' || state === 'sending_email' || state === 'email_sent') {
        badgeConnection.className = 'status-badge connected';
        badgeStatusText.innerText = 'Connected';
      } else if (state === 'connecting') {
        badgeConnection.className = 'status-badge connecting';
        badgeStatusText.innerText = 'Connecting';
      } else {
        badgeConnection.className = 'status-badge disconnected';
        badgeStatusText.innerText = 'Disconnected';
      }

      if (orbCore) {
        switch (state) {
          case 'listening':
          case 'muted':
            orbCore.classList.add('idle');
            break;
          case 'connecting':
            orbCore.classList.add('connecting');
            break;
          case 'transcribing':
          case 'thinking':
            orbCore.classList.add('thinking');
            break;
          case 'speaking':
            orbCore.classList.add('speaking');
            break;
        }
      }
    },
    adjustMicAmplitude(amplitude) {
      if (window.ReactOrbController && typeof window.ReactOrbController.setVoiceLevel === 'function') {
        window.ReactOrbController.setVoiceLevel(amplitude);
      }
      if (orbCore && orbGlow) {
        if (document.body.className === 'listening' && amplitude > 0.01) {
          const scale = 1 + amplitude * 1.5;
          orbCore.style.transform = `scale(${scale})`;
          orbGlow.style.transform = `scale(${scale * 1.1})`;
        } else {
          orbCore.style.transform = '';
          orbGlow.style.transform = '';
        }
      }
    },
    adjustPlaybackVolume(rms) {
      if (window.ReactOrbController && typeof window.ReactOrbController.setVoiceLevel === 'function') {
        window.ReactOrbController.setVoiceLevel(rms);
      }
      if (orbCore && orbGlow) {
        if (document.body.className === 'speaking') {
          const scale = 1 + rms * 1.8;
          orbCore.style.transform = `scale(${scale})`;
          orbGlow.style.transform = `scale(${scale * 1.2})`;
        }
      }
    }
  };

  // Setup Chat Manager
  chatManager = new ChatManager({
    chatPanel,
    inputBox,
    statusIndicator,
    orbController,
    toolDispatcher,
    warningTools: WARNING_TOOLS,
    toolLabels: TOOL_LABELS,
    showConfirmationModal,
    renderActionCard,
    
    // Developer Logs / Visual triggers callbacks
    onDebugLog: (msg) => {
      logToConsole(msg, 'system');
    },
    onAudioSentDot: () => {
      const micDot = document.getElementById('mic-activity-dot');
      if (micDot) {
        micDot.classList.add('flash');
        setTimeout(() => micDot.classList.remove('flash'), 85);
      }
    },
    onVideoSentDot: () => {
      if (visionActivityDot) {
        visionActivityDot.classList.add('flash');
        setTimeout(() => visionActivityDot.classList.remove('flash'), 120);
      }
    },
    onVisionModeChange: (mode) => {
      updateVisionUI(mode);
      if (isPresentationMode && pillVision) {
        if (mode !== 'off') {
          pillVision.classList.add('active', 'demonstrating');
        } else {
          pillVision.classList.remove('demonstrating');
        }
      }
    },
    onSessionStarted: () => {
      btnSessionText.innerText = 'Stop Session';
      btnSession.classList.add('active');
      btnMute.disabled = false;
      if (btnWebcam) btnWebcam.disabled = false;
      if (btnScreenShare) btnScreenShare.disabled = false;
      btnSession.disabled = false;
      logToConsole('Session started — Alfred is ready!', 'system');
      inputBox.enable();

      const micBadge = document.getElementById('mic-status-badge');
      if (micBadge) micBadge.style.display = 'flex';
    },
    onSessionStopped: () => {
      btnSessionText.innerText = 'Start Session';
      btnSession.classList.remove('active');
      btnMute.disabled = true;
      if (btnWebcam) btnWebcam.disabled = true;
      if (btnScreenShare) btnScreenShare.disabled = true;
      btnSession.disabled = false;
      logToConsole('Session ended.', 'system');
      inputBox.disable();

      const micBadge = document.getElementById('mic-status-badge');
      if (micBadge) micBadge.style.display = 'none';
      updateVisionUI('off');
      if (chatManager.isMuted) toggleMute();
      if (isPresentationMode) {
        exitPresentationMode();
      }
    },
    onSessionError: (errorMsg) => {
      logToConsole(`API Error: ${errorMsg}`, 'system');
    },
    onToolActivityLog: (text, type) => {
      return logToConsole(text, type);
    },
    onToolStart: (name, args) => {
      if (isPresentationMode) {
        handlePresentationToolActivity(name);
      }
    },
    onToolEnd: (name, result) => {
      if (isPresentationMode) {
        handlePresentationToolCompleted(name);
      }
    }
  });

  // Render switches toggles checks on Settings Sidebar
  document.getElementById('settings-show-captions').checked = ChatSettings.showCaptions;
  document.getElementById('settings-speak-responses').checked = ChatSettings.speakResponses;
  document.getElementById('settings-auto-scroll').checked = ChatSettings.autoScroll;
  document.getElementById('settings-show-timestamps').checked = ChatSettings.showTimestamps;
  document.getElementById('settings-debug-mode').checked = ChatSettings.debugMode;

  // Set chat panel settings classes on start
  chatPanel.setSettings(ChatSettings);
  toggleDeveloperLogsVisibility();

  // Populate UI from stored message history
  chatManager.messageStore.getMessages().forEach(msg => {
    chatPanel.renderMessage(msg, false);
  });

  // Event Listeners
  btnSession.addEventListener('click', toggleSession);
  btnMute.addEventListener('click', toggleMute);
  
  // Connect input area mic button to toggleMute
  const chatMicBtn = document.getElementById('chat-mic-btn');
  if (chatMicBtn) {
    chatMicBtn.addEventListener('click', toggleMute);
  }

  // Vision Toggle Listeners
  if (btnWebcam) {
    btnWebcam.addEventListener('click', async () => {
      if (!chatManager || !chatManager.isSessionActive) return;
      try {
        await chatManager.toggleVision('webcam');
      } catch (err) {
        logToConsole(`Webcam error: ${err.message}`, 'system');
      }
    });
  }

  if (btnScreenShare) {
    btnScreenShare.addEventListener('click', async () => {
      if (!chatManager || !chatManager.isSessionActive) return;
      try {
        await chatManager.toggleVision('screen');
      } catch (err) {
        logToConsole(`Screen share error: ${err.message}`, 'system');
      }
    });
  }

  if (btnVisionPipClose) {
    btnVisionPipClose.addEventListener('click', () => {
      if (chatManager && chatManager.visionCapture) {
        chatManager.visionCapture.stop();
      }
    });
  }

  // Co-Presenter Presentation Mode Listeners
  if (btnPresentation) {
    btnPresentation.addEventListener('click', togglePresentationMode);
  }
  if (btnPresExit) {
    btnPresExit.addEventListener('click', exitPresentationMode);
  }
  window.addEventListener('keydown', (e) => {
    if (isPresentationMode && e.key === 'Escape') {
      exitPresentationMode();
    }
  });

  btnSettings.addEventListener('click', openSettings);
  btnCloseSettings.addEventListener('click', closeSettings);
  overlaySettings.addEventListener('click', closeSettings);
  btnSaveSettings.addEventListener('click', saveSettings);
  
  
  if (btnBannerSettings) {
    btnBannerSettings.addEventListener('click', openSettings);
  }

  // Language Switcher Listeners
  if (btnLangTenglish) {
    btnLangTenglish.addEventListener('click', () => setLanguage('tenglish', true));
  }
  if (btnLangEnglish) {
    btnLangEnglish.addEventListener('click', () => setLanguage('english', true));
  }
  if (selectLanguage) {
    selectLanguage.addEventListener('change', (e) => setLanguage(e.target.value, true));
  }
  if (btnPresLangToggle) {
    btnPresLangToggle.addEventListener('click', () => {
      setLanguage(currentLanguage === 'tenglish' ? 'english' : 'tenglish', true);
    });
  }

  document.getElementById('toggle-gemini-visibility').addEventListener('click', () => {
    toggleVisibility('settings-api-key', 'toggle-gemini-visibility');
  });
  document.getElementById('toggle-serper-visibility').addEventListener('click', () => {
    toggleVisibility('settings-serper-key', 'toggle-serper-visibility');
  });
  document.getElementById('toggle-google-secret-visibility').addEventListener('click', () => {
    toggleVisibility('settings-google-client-secret', 'toggle-google-secret-visibility');
  });

  document.getElementById('test-gemini-btn').addEventListener('click', () => testConnection('gemini'));
  document.getElementById('test-serper-btn').addEventListener('click', () => testConnection('serper'));
  btnClearLogs.addEventListener('click', () => {
    chatPanel.clear();
    chatManager.messageStore.clear();
    containerLog.innerHTML = '';
    logToConsole('Chat history and logs cleared.', 'system');
  });

  // Google Auth Button Listeners
  document.getElementById('google-connect-btn').addEventListener('click', connectGmail);
  document.getElementById('google-disconnect-btn').addEventListener('click', disconnectGmail);

  // Initial update
  updateGoogleStatus();

  // Reveal and configure Electron launch-on-startup setting if running in Electron
  if (window.electronAPI) {
    const systemDivider = document.getElementById('settings-system-divider');
    const autostartGroup = document.getElementById('settings-autostart-group');
    const autostartCheck = document.getElementById('settings-launch-on-startup');
    
    if (systemDivider && autostartGroup && autostartCheck) {
      systemDivider.style.display = 'block';
      autostartGroup.style.display = 'flex';
      
      const startOnBoot = await window.electronAPI.getLaunchOnStartup();
      autostartCheck.checked = !!startOnBoot;
    }

    // Set up polling for Google connection status when settings are open
    setInterval(() => {
      if (sidebarSettings.classList.contains('open')) {
        updateGoogleStatus();
      }
    }, 3000);
  }

  // Check URL params for redirect from Google OAuth flow
  const urlParams = new URLSearchParams(window.location.search);
  if (urlParams.has('auth_success')) {
    logToConsole('Gmail account connected successfully! 🌸', 'system');
    window.history.replaceState({}, document.title, window.location.pathname);
  } else if (urlParams.has('auth_error')) {
    const error = urlParams.get('auth_error');
    logToConsole(`Gmail connection failed: ${error}`, 'system');
    window.history.replaceState({}, document.title, window.location.pathname);
  }

  // Set up Notes & Reminders system and listeners
  setupNotesAndReminders();

  // Set up Super Brain Knowledge Graph Visualizer
  setupKnowledgeGraphVisualizer();

  orbController.updateState('idle');
}

// ─── Log Utility ──────────────────────────────────────────────────────────────
function logToConsole(message, type = 'system') {
  const entry = document.createElement('div');
  entry.className = `log-entry ${type}-entry`;
  entry.innerText = message;
  containerLog.appendChild(entry);
  containerLog.scrollTop = containerLog.scrollHeight;
  return entry;
}

// ─── Language Management (Tenglish & English) ──────────────────────────────────
async function setLanguage(newLang, triggerInjection = true) {
  newLang = (newLang || 'tenglish').toLowerCase().trim();
  if (newLang !== 'tenglish' && newLang !== 'english') {
    newLang = 'tenglish';
  }

  const previousLanguage = currentLanguage;
  currentLanguage = newLang;

  // Update Header Segmented Pill Buttons
  if (btnLangTenglish && btnLangEnglish) {
    if (newLang === 'tenglish') {
      btnLangTenglish.classList.add('active');
      btnLangEnglish.classList.remove('active');
    } else {
      btnLangEnglish.classList.add('active');
      btnLangTenglish.classList.remove('active');
    }
  }

  // Update Settings Dropdown
  if (selectLanguage && selectLanguage.value !== newLang) {
    selectLanguage.value = newLang;
  }

  // Update Presentation HUD elements
  if (presLangLabel) {
    presLangLabel.innerText = newLang === 'tenglish' ? 'Switch to English' : 'Switch to Tenglish';
  }
  if (pillLangText) {
    pillLangText.innerText = newLang === 'tenglish' ? '🌐 Tenglish' : '🌐 English';
  }

  // Persist to Backend Settings
  try {
    await fetch(`${BACKEND_URL}/settings/language`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ language: newLang })
    });
  } catch (err) {
    console.warn('[!] Failed to persist language to backend:', err);
  }

  // If session is active and language changed, perform direct conversational injection
  if (triggerInjection && previousLanguage !== newLang) {
    const langDisplayName = newLang === 'tenglish' ? 'Tenglish (Telugu + English)' : 'English';
    logToConsole(`Language switched to ${langDisplayName}.`, 'system');

    if (chatManager && chatManager.isSessionActive) {
      if (isPresentationMode) {
        if (newLang === 'tenglish') {
          chatManager.sendPresentationCue('[System Directive: Immediately switch presentation language to TENGLISH. All remarks, judge greetings, and demos must be in natural Tenglish using Romanized script. Absolute rule: Even if Phani, judges, or audience speak in 100% English, you MUST reply strictly in Tenglish. Never speak pure English.]');
        } else {
          chatManager.sendPresentationCue('[System Directive: Immediately switch presentation language to ENGLISH. All co-presenter remarks, judge greetings, and demos must be in standard English.]');
        }
      } else {
        chatManager.sendLanguageSwitchDirective(newLang);
      }
      logToConsole(`Direct instruction sent to active session: Speak in ${langDisplayName}.`, 'system');
    }
  }
}

// ─── Settings Panel ───────────────────────────────────────────────────────────
function openSettings() {
  sidebarSettings.classList.add('open');
  overlaySettings.classList.add('open');
  updateGoogleStatus();
  loadBackendSettings();
}

function closeSettings() {
  sidebarSettings.classList.remove('open');
  overlaySettings.classList.remove('open');
  
  // Clear any connection testing messages on close
  const geminiIndicator = document.getElementById('gemini-status-indicator');
  const serperIndicator = document.getElementById('serper-status-indicator');
  if (geminiIndicator) geminiIndicator.innerText = '';
  if (serperIndicator) serperIndicator.innerText = '';
}

async function loadBackendSettings() {
  try {
    const res = await fetch(`${BACKEND_URL}/settings`);
    if (!res.ok) throw new Error(`HTTP status ${res.status}`);
    const data = await res.json();

    // Populate keys (masked)
    inputApiKey.value = data.gemini_api_key || '';
    inputSerperKey.value = data.serper_api_key || '';
    inputGoogleClientId.value = data.google_client_id || '';
    inputGoogleClientSecret.value = data.google_client_secret || '';

    // Populate voice & research enabled toggles
    checkVoiceEnabled.checked = data.voice_enabled !== false;
    checkResearchEnabled.checked = data.research_enabled !== false;
    checkDeveloperMode.checked = !!data.developer_mode;

    // Populate language setting
    currentLanguage = data.language || 'tenglish';
    await setLanguage(currentLanguage, false);

    // Alfred is the permanent companion
    selectedPersonalityId = 'alfred';

    // Toggle Developer HUD
    toggleDeveloperHud(data.developer_mode);

    // Populate voice from local storage
    selectVoice.value = storage.getItem(CONFIG.STORAGE_KEYS.SELECTED_VOICE) || CONFIG.DEFAULT_VOICE;

    // Gate features dynamically based on loaded configurations
    gateFeatures(data);

    // Show developer mode configuration source info panel
    const configSourceDiv = document.getElementById('developer-config-source');
    if (configSourceDiv) {
      configSourceDiv.style.display = data.developer_mode ? 'block' : 'none';
    }
  } catch (err) {
    console.error('[!] Failed to load backend settings:', err);
    logToConsole('Error: Failed to fetch API settings from backend configuration manager.', 'system');
  }
}

function gateFeatures(data) {
  const hasGemini = data.gemini_configured;
  const hasSerper = data.serper_configured;
  
  // 1. Show Setup Warning Banner if any key is missing
  if (!hasGemini || !hasSerper) {
    bannerWarning.classList.remove('hidden');
    let missingStr = [];
    if (!hasGemini) missingStr.push('Gemini API Key');
    if (!hasSerper) missingStr.push('Serper API Key');
    bannerWarning.querySelector('span').innerText = `⚠ Setup Required: Missing ${missingStr.join(' & ')}. Affected features are disabled.`;
  } else {
    bannerWarning.classList.add('hidden');
  }

  // 2. Gate Gemini Voice Companion
  if (!hasGemini) {
    btnSession.disabled = true;
    btnSession.style.opacity = '0.5';
    btnSession.style.pointerEvents = 'none';
    btnSession.title = 'Configure Gemini API Key in settings to enable voice session.';
  } else {
    btnSession.disabled = false;
    btnSession.style.opacity = '1';
    btnSession.style.pointerEvents = 'auto';
    btnSession.title = 'Start Voice Session';
  }
}

async function saveSettings() {
  const payload = {
    gemini_api_key: inputApiKey.value.trim(),
    serper_api_key: inputSerperKey.value.trim(),
    google_client_id: inputGoogleClientId.value.trim(),
    google_client_secret: inputGoogleClientSecret.value.trim(),
    voice_enabled: checkVoiceEnabled.checked,
    research_enabled: checkResearchEnabled.checked,
    developer_mode: checkDeveloperMode.checked,
    active_personality: selectedPersonalityId,
    language: selectLanguage ? selectLanguage.value : currentLanguage
  };

  try {
    const res = await fetch(`${BACKEND_URL}/settings/update`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    if (!res.ok) throw new Error(`HTTP status ${res.status}`);

    // Save voice selection locally
    storage.setItem(CONFIG.STORAGE_KEYS.SELECTED_VOICE, selectVoice.value);

    // Read chat settings toggles
    ChatSettings.showCaptions = document.getElementById('settings-show-captions').checked;
    ChatSettings.speakResponses = document.getElementById('settings-speak-responses').checked;
    ChatSettings.autoScroll = document.getElementById('settings-auto-scroll').checked;
    ChatSettings.showTimestamps = document.getElementById('settings-show-timestamps').checked;
    ChatSettings.debugMode = document.getElementById('settings-debug-mode').checked;
    ChatSettings.save();

    // Save autostart configuration inside Electron
    if (window.electronAPI) {
      const autostartCheck = document.getElementById('settings-launch-on-startup');
      if (autostartCheck) {
        window.electronAPI.setLaunchOnStartup(autostartCheck.checked);
      }
    }

    // Apply local toggles immediately
    chatPanel.setSettings(ChatSettings);
    toggleDeveloperLogsVisibility();

    // Refresh configurations list and validation checks
    await loadBackendSettings();

    const chosenLang = selectLanguage ? selectLanguage.value : currentLanguage;
    if (chosenLang !== currentLanguage) {
      await setLanguage(chosenLang, true);
    }

    logToConsole('Configuration saved successfully.', 'system');
    closeSettings();

    if (chatManager && chatManager.isSessionActive) {
      logToConsole('Restart the current session to apply new model configurations.', 'system');
    }
  } catch (err) {
    console.error('[!] Failed to save configurations:', err);
    logToConsole('Error: Failed to save configurations to backend.', 'system');
  }
}

async function testConnection(provider) {
  const inputElement = provider === 'gemini' ? inputApiKey : inputSerperKey;
  const indicator = document.getElementById(`${provider}-status-indicator`);
  const testBtn = document.getElementById(`test-${provider}-btn`);

  if (!inputElement || !indicator || !testBtn) return;

  const rawValue = inputElement.value.trim();
  if (!rawValue) {
    indicator.innerText = 'Key is empty.';
    indicator.className = 'key-status-indicator error';
    return;
  }

  indicator.innerText = 'Testing connection...';
  indicator.className = 'key-status-indicator';
  testBtn.disabled = true;

  try {
    const res = await fetch(`${BACKEND_URL}/settings/test`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        provider: provider,
        api_key: rawValue
      })
    });

    if (!res.ok) throw new Error(`HTTP status ${res.status}`);
    const data = await res.json();

    if (data.success) {
      indicator.innerText = 'Connection successful! ✓';
      indicator.className = 'key-status-indicator success';
    } else {
      indicator.innerText = 'Connection failed. ✗';
      indicator.className = 'key-status-indicator error';
    }
  } catch (err) {
    console.error(`[!] Test connection failed for ${provider}:`, err);
    indicator.innerText = 'Testing failed (network error).';
    indicator.className = 'key-status-indicator error';
  } finally {
    testBtn.disabled = false;
  }
}

function toggleVisibility(inputId, btnId) {
  const input = document.getElementById(inputId);
  const btn = document.getElementById(btnId);
  if (input && btn) {
    if (input.type === 'password') {
      input.type = 'text';
      btn.textContent = '🔒';
    } else {
      input.type = 'password';
      btn.textContent = '👁';
    }
  }
}

function toggleDeveloperLogsVisibility() {
  const panel = document.getElementById('developer-logs-panel');
  if (ChatSettings.debugMode) {
    panel.classList.remove('hidden');
  } else {
    panel.classList.add('hidden');
  }
}

// ─── Tool Confirmation Modal ──────────────────────────────────────────────────
function showConfirmationModal(toolName, args) {
  return new Promise((resolve) => {
    const isEmailTool = toolName === 'send_email' || toolName === 'reply_email';
    const isWhatsAppTool = toolName === 'send_whatsapp_message';
    const emailEditFields = document.getElementById('email-edit-fields');
    const whatsappEditFields = document.getElementById('whatsapp-edit-fields');

    // Build human-readable descriptions per tool
    const descriptions = {
      write_file: `Write content to file: "${args.path || '?'}"`,
      close_app:  `Terminate application: "${args.app_name || '?'}"`,
      manage_file: `${(args.operation || 'manage').toUpperCase()} → "${args.source || '?'}"${args.destination ? ` → "${args.destination}"` : ''}`,
      send_email: 'Please review and edit the email draft below before sending:',
      reply_email: 'Please review and edit the reply content below before sending:',
      send_whatsapp_message: 'Please review and edit the WhatsApp message below before sending:'
    };

    const icons = {
      write_file: '📝',
      close_app: '⚠️',
      manage_file: args.operation === 'delete' ? '🗑️' : '📦',
      send_email: '✉️',
      reply_email: '✍️',
      send_whatsapp_message: '💬'
    };

    modalIcon.textContent  = icons[toolName] || '⚠️';
    modalTitle.textContent = isEmailTool 
      ? (toolName === 'reply_email' ? 'Confirm Email Reply' : 'Confirm Send Email') 
      : (isWhatsAppTool ? 'Send WhatsApp Message' : 'Confirm Action');
    modalBody.textContent  = descriptions[toolName] || `Execute tool: "${toolName}"?`;

    // Reset editable fields visibility
    emailEditFields.style.display = 'none';
    if (whatsappEditFields) whatsappEditFields.style.display = 'none';

    if (isEmailTool) {
      modalDetail.classList.remove('visible');
      emailEditFields.style.display = 'flex';

      // Prefill fields
      if (toolName === 'send_email') {
        document.getElementById('email-to').value = args.recipient || '';
        document.getElementById('email-to').disabled = false;
        document.getElementById('email-subject').value = args.subject || '';
        document.getElementById('email-subject').disabled = false;
        document.getElementById('email-body').value = args.body || '';
      } else {
        // reply_email
        document.getElementById('email-to').value = `Message ID: ${args.message_id || ''}`;
        document.getElementById('email-to').disabled = true;
        document.getElementById('email-subject').value = 'Re: (Auto-threaded)';
        document.getElementById('email-subject').disabled = true;
        document.getElementById('email-body').value = args.reply_text || '';
      }
    } else if (isWhatsAppTool && whatsappEditFields) {
      modalDetail.classList.remove('visible');
      whatsappEditFields.style.display = 'flex';
      
      // Prefill WhatsApp fields
      document.getElementById('whatsapp-contact').value = args.contact || '';
      document.getElementById('whatsapp-message').value = args.message || '';
    } else {
      const detailStr = Object.entries(args)
        .map(([k, v]) => `${k}: ${JSON.stringify(v)}`)
        .join('  ·  ');

      if (detailStr) {
        modalDetail.textContent = detailStr;
        modalDetail.classList.add('visible');
      } else {
        modalDetail.classList.remove('visible');
      }
    }

    modalBackdrop.classList.add('open');

    const cleanup = () => {
      modalBackdrop.classList.remove('open');
      btnModalConfirm.removeEventListener('click', onConfirm);
      btnModalCancel.removeEventListener('click', onCancel);
    };

    const onConfirm = () => { 
      if (isEmailTool) {
        if (toolName === 'send_email') {
          args.recipient = document.getElementById('email-to').value.trim();
          args.subject = document.getElementById('email-subject').value.trim();
          args.body = document.getElementById('email-body').value;
        } else {
          // reply_email
          args.reply_text = document.getElementById('email-body').value;
        }
      } else if (isWhatsAppTool) {
        args.contact = document.getElementById('whatsapp-contact').value.trim();
        args.message = document.getElementById('whatsapp-message').value;
      }
      cleanup(); 
      resolve(true); 
    };
    
    const onCancel  = () => { cleanup(); resolve(false); };

    btnModalConfirm.addEventListener('click', onConfirm);
    btnModalCancel.addEventListener('click', onCancel);
  });
}

// ─── Google Account OAuth Helpers ─────────────────────────────────────────────
async function updateGoogleStatus() {
  try {
    const response = await fetch(`${BACKEND_URL}/auth/status`);
    if (response.ok) {
      const data = await response.json();
      const statusLabel = document.getElementById('google-status-label');
      const emailContainer = document.getElementById('google-email-container');
      const emailLabel = document.getElementById('google-email-label');
      const connectBtn = document.getElementById('google-connect-btn');
      const disconnectBtn = document.getElementById('google-disconnect-btn');

      if (!statusLabel) return; // UI not fully initialized yet

      if (data.connected) {
        statusLabel.textContent = 'Connected';
        statusLabel.style.color = '#10b981'; // Green
        emailLabel.textContent = data.email || '';
        emailContainer.style.display = 'flex';
        connectBtn.textContent = 'Reconnect';
        disconnectBtn.style.display = 'inline-flex';
      } else {
        statusLabel.textContent = 'Not Connected';
        statusLabel.style.color = '#ef4444'; // Red
        emailContainer.style.display = 'none';
        connectBtn.textContent = 'Connect Gmail';
        disconnectBtn.style.display = 'none';
      }
    }
  } catch (e) {
    console.error('Failed to retrieve Google OAuth status from backend:', e);
  }
}

async function connectGmail() {
  try {
    logToConsole('Retrieving Google OAuth connection URL...', 'system');
    const response = await fetch(`${BACKEND_URL}/auth/login`);
    if (response.ok) {
      const data = await response.json();
      if (data.url) {
        logToConsole('Opening Google Login page in a new window...', 'system');
        if (window.electronAPI) {
          window.electronAPI.openExternal(data.url);
        } else {
          window.open(data.url, '_blank');
        }
      } else {
        logToConsole('Failed to retrieve authorization URL.', 'system');
      }
    } else {
      logToConsole('Failed to communicate with authorization server.', 'system');
    }
  } catch (err) {
    logToConsole(`Connection error: ${err.message}`, 'system');
  }
}

async function disconnectGmail() {
  try {
    logToConsole('Disconnecting Google Account...', 'system');
    const response = await fetch(`${BACKEND_URL}/auth/disconnect`, { method: 'POST' });
    if (response.ok) {
      logToConsole('Gmail account disconnected successfully.', 'system');
      await updateGoogleStatus();
    } else {
      logToConsole('Failed to disconnect Gmail account.', 'system');
    }
  } catch (err) {
    logToConsole(`Disconnect error: ${err.message}`, 'system');
  }
}

// ─── Tool Execution Render Action Card ─────────────────────────────────────────
function renderActionCard({ title, icon, body, detail, buttonText, buttonUrl, isResearchReport, reportMarkdown, reportPath }) {
  const card = document.createElement('div');
  card.className = 'action-card';

  // Card Header
  const header = document.createElement('div');
  header.className = 'action-card-header';
  
  const cardIcon = document.createElement('span');
  cardIcon.className = 'action-card-icon';
  cardIcon.textContent = icon || '⚙️';
  
  const cardTitle = document.createElement('span');
  cardTitle.textContent = title || 'Action Card';
  
  header.appendChild(cardIcon);
  header.appendChild(cardTitle);
  card.appendChild(header);

  // Card Body
  const cardBody = document.createElement('div');
  cardBody.className = 'action-card-body';
  cardBody.textContent = body || '';
  card.appendChild(cardBody);

  // Card Detail (monospace parameters)
  if (detail) {
    const cardDetail = document.createElement('div');
    cardDetail.className = 'action-card-detail';
    cardDetail.textContent = detail;
    card.appendChild(cardDetail);
  }

  // Handle Research Report Actions
  if (isResearchReport) {
    const btnContainer = document.createElement('div');
    btnContainer.className = 'action-card-btn-container';
    btnContainer.style.display = 'flex';
    btnContainer.style.gap = '8px';
    btnContainer.style.marginTop = '12px';
    btnContainer.style.flexWrap = 'wrap';

    // 1. View Report Button
    const btnView = document.createElement('button');
    btnView.className = 'action-card-btn';
    btnView.innerHTML = '👁 View Report';
    btnView.addEventListener('click', () => {
      // Create dynamically styled popup modal
      const modal = document.createElement('div');
      modal.className = 'report-viewer-modal';
      Object.assign(modal.style, {
        position: 'fixed',
        top: '0',
        left: '0',
        width: '100vw',
        height: '100vh',
        background: 'rgba(9, 10, 15, 0.85)',
        backdropFilter: 'blur(16px)',
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        zIndex: '9999',
        animation: 'fadeIn 0.2s ease-out'
      });

      const modalInner = document.createElement('div');
      Object.assign(modalInner.style, {
        background: 'rgba(18, 20, 29, 0.8)',
        border: '1px solid rgba(255, 255, 255, 0.08)',
        borderRadius: '24px',
        padding: '32px',
        width: '850px',
        maxWidth: '92%',
        maxHeight: '82vh',
        overflowY: 'auto',
        color: '#f0f3f8',
        boxShadow: '0 25px 60px rgba(0, 0, 0, 0.7), 0 0 30px rgba(0, 245, 255, 0.05)',
        display: 'flex',
        flexDirection: 'column',
        gap: '16px'
      });

      const modalHeader = document.createElement('div');
      modalHeader.style.display = 'flex';
      modalHeader.style.justifyContent = 'space-between';
      modalHeader.style.alignItems = 'center';
      modalHeader.style.borderBottom = '1px solid rgba(255, 255, 255, 0.07)';
      modalHeader.style.paddingBottom = '12px';

      const modalTitle = document.createElement('h2');
      modalTitle.textContent = title;
      modalTitle.style.margin = '0';
      modalTitle.style.fontSize = '1.4rem';
      modalTitle.style.color = 'var(--accent-primary)';

      const btnClose = document.createElement('button');
      btnClose.className = 'action-card-btn';
      btnClose.textContent = '✕ Close';
      btnClose.addEventListener('click', () => modal.remove());

      modalHeader.appendChild(modalTitle);
      modalHeader.appendChild(btnClose);
      modalInner.appendChild(modalHeader);

      const modalBody = document.createElement('div');
      modalBody.className = 'markdown-content';
      Object.assign(modalBody.style, {
        whiteSpace: 'pre-wrap',
        fontFamily: 'inherit',
        lineHeight: '1.6',
        fontSize: '0.95rem',
        color: '#d1d5db',
        overflowY: 'auto',
        paddingRight: '8px'
      });
      modalBody.textContent = reportMarkdown;
      modalInner.appendChild(modalBody);

      modal.appendChild(modalInner);
      document.body.appendChild(modal);
    });
    btnContainer.appendChild(btnView);

    // 2. Open File Button (if file exists)
    if (reportPath) {
      const btnOpen = document.createElement('button');
      btnOpen.className = 'action-card-btn';
      btnOpen.innerHTML = '📂 Open File';
      btnOpen.addEventListener('click', () => {
        if (window.electronAPI && window.electronAPI.openExternal) {
          window.electronAPI.openExternal(reportPath);
        } else {
          // Fallback if browser context
          window.open(`file:///${reportPath}`, '_blank');
        }
      });
      btnContainer.appendChild(btnOpen);
    }

    // 3. Copy Report Button
    const btnCopy = document.createElement('button');
    btnCopy.className = 'action-card-btn';
    btnCopy.innerHTML = '📋 Copy Report';
    btnCopy.addEventListener('click', () => {
      navigator.clipboard.writeText(reportMarkdown).then(() => {
        const origText = btnCopy.innerHTML;
        btnCopy.innerHTML = '✓ Copied!';
        setTimeout(() => { btnCopy.innerHTML = origText; }, 2000);
      });
    });
    btnContainer.appendChild(btnCopy);

    card.appendChild(btnContainer);
  } else if (buttonText && buttonUrl) {
    // Card Button to bypass blocker (Default fallback)
    const button = document.createElement('button');
    button.className = 'action-card-btn';
    button.textContent = buttonText;
    
    const btnIcon = document.createElement('span');
    btnIcon.textContent = ' ↗';
    button.appendChild(btnIcon);

    button.addEventListener('click', () => {
      if (window.electronAPI) {
        window.electronAPI.openExternal(buttonUrl);
      } else {
        window.open(buttonUrl, '_blank');
      }
    });
    
    card.appendChild(button);
  }

  const chatMessagesEl = document.getElementById('chat-messages');
  if (chatMessagesEl) {
    chatMessagesEl.appendChild(card);
    chatMessagesEl.scrollTop = chatMessagesEl.scrollHeight;
  }
}

// ─── Session Lifecycle ────────────────────────────────────────────────────────
async function toggleSession() {
  if (chatManager && chatManager.isSessionActive) {
    chatManager.stopSession();
  } else {
    await startSession();
  }
}

async function startSession() {
  btnSession.disabled = true;

  let apiKey = '';
  try {
    const res = await fetch(`${BACKEND_URL}/settings/raw-keys`);
    if (res.ok) {
      const data = await res.json();
      apiKey = data.gemini_api_key || '';
    }
  } catch (err) {
    console.error('[!] Failed to fetch Gemini API Key from backend:', err);
  }

  if (!apiKey) {
    logToConsole('Error: Gemini API Key is not configured. Open settings and enter a key.', 'system');
    btnSession.disabled = false;
    openSettings();
    return;
  }

  const voiceName = storage.getItem(CONFIG.STORAGE_KEYS.SELECTED_VOICE) || CONFIG.DEFAULT_VOICE;
  const model = CONFIG.DEFAULT_MODEL;

  let dynamicInstructions = '';
  let memoryCount = 0;

  // 1. Fetch dynamically compiled active personality prompt from backend
  try {
    const promptRes = await fetch(`${BACKEND_URL}/personalities/active/prompt?language=${encodeURIComponent(currentLanguage)}`);
    if (promptRes.ok) {
      const promptData = await promptRes.json();
      dynamicInstructions = promptData.prompt || '';
    }
  } catch (err) {
    console.error('[!] Failed to fetch active personality prompt:', err);
  }

  // Fallback if backend fetch failed
  if (!dynamicInstructions) {
    dynamicInstructions = SYSTEM_INSTRUCTIONS;
    try {
      const memoryRes = await fetch(`${BACKEND_URL}/memory/context`);
      if (memoryRes.ok) {
        const memoryData = await memoryRes.json();
        if (memoryData.summary && memoryData.summary.length > 0) {
          dynamicInstructions += "\n\nUser Context / Long-term Memories:\n" + 
                                 memoryData.summary.map(m => `- ${m}`).join("\n");
        }
      }
    } catch (e) {
      console.warn("[!] Failed to fetch dynamic memory context:", e);
    }
  }

  // 2. Fetch memory context metadata for Developer HUD count
  try {
    const memoryRes = await fetch(`${BACKEND_URL}/memory/context`);
    if (memoryRes.ok) {
      const memoryData = await memoryRes.json();
      memoryCount = (memoryData.summary || []).length;
    }
  } catch (e) {
    console.warn("[!] Failed to get memory count:", e);
  }

  // 3. Update Developer HUD HUD fields
  try {
    const activeRes = await fetch(`${BACKEND_URL}/personalities/active`);
    if (activeRes.ok) {
      const activeP = await activeRes.json();
      const hudP = document.getElementById('hud-personality');
      const hudV = document.getElementById('hud-voice');
      const hudS = document.getElementById('hud-prompt-size');
      const hudM = document.getElementById('hud-memory-entries');
      if (hudP) hudP.textContent = activeP.name || 'Unknown';
      if (hudV) hudV.textContent = voiceName || 'Unknown';
      if (hudS) hudS.textContent = `${dynamicInstructions.length.toLocaleString()} chars`;
      if (hudM) hudM.textContent = memoryCount;
    }
  } catch (err) {
    console.warn('[!] Failed to update Developer HUD:', err);
  }

  if (chatManager) {
    await chatManager.startSession(apiKey, model, voiceName, dynamicInstructions);
  }
}

// ─── Mute / Unmute ────────────────────────────────────────────────────────────
function toggleMute() {
  if (!chatManager || !chatManager.isSessionActive) return;

  const isMutedNow = chatManager.toggleMute();

  const footerIconUnmuted = document.getElementById('mic-icon-unmuted');
  const footerIconMuted   = document.getElementById('mic-icon-muted');
  const inputIconUnmuted  = document.getElementById('chat-mic-icon-unmuted');
  const inputIconMuted    = document.getElementById('chat-mic-icon-muted');
  const chatMicBtn        = document.getElementById('chat-mic-btn');

  if (isMutedNow) {
    btnMute.classList.add('active');
    btnMute.title = 'Unmute Microphone';
    footerIconUnmuted.classList.add('hidden');
    footerIconMuted.classList.remove('hidden');

    if (chatMicBtn) {
      chatMicBtn.classList.add('active');
      chatMicBtn.title = 'Unmute Microphone';
    }
    if (inputIconUnmuted) inputIconUnmuted.classList.add('hidden');
    if (inputIconMuted) inputIconMuted.classList.remove('hidden');

    logToConsole('Microphone muted.', 'system');
  } else {
    btnMute.classList.remove('active');
    btnMute.title = 'Mute Microphone';
    footerIconUnmuted.classList.remove('hidden');
    footerIconMuted.classList.add('hidden');

    if (chatMicBtn) {
      chatMicBtn.classList.remove('active');
      chatMicBtn.title = 'Mute Microphone';
    }
    if (inputIconUnmuted) inputIconUnmuted.classList.remove('hidden');
    if (inputIconMuted) inputIconMuted.classList.add('hidden');

    logToConsole('Microphone unmuted.', 'system');
  }
}

// ─── Vision State Manager ───────────────────────────────────────────────────
function updateVisionUI(mode) {
  if (mode === 'webcam') {
    if (btnWebcam) {
      btnWebcam.classList.add('active');
      btnWebcam.title = 'Turn Off Webcam';
    }
    if (btnScreenShare) {
      btnScreenShare.classList.remove('active', 'active-screen');
      btnScreenShare.title = 'Toggle Screen Share';
    }
    if (visionBadge) {
      visionBadge.style.display = 'flex';
      if (visionBadgeText) visionBadgeText.innerText = 'Webcam Streaming';
      visionBadge.style.color = 'var(--accent-primary)';
      visionBadge.style.borderColor = 'rgba(129, 140, 248, 0.3)';
      if (visionActivityDot) visionActivityDot.style.background = 'var(--accent-primary)';
    }
    if (visionPip) {
      visionPip.classList.remove('hidden', 'screen-mode');
      if (visionPipTitle) visionPipTitle.innerText = 'Webcam Feed';
      if (visionPipVideo && chatManager && chatManager.visionCapture) {
        visionPipVideo.srcObject = chatManager.visionCapture.mediaStream;
      }
    }
    if (statusIndicator) {
      statusIndicator.updateStatus('vision_webcam');
    }
    logToConsole('Webcam input enabled. Meiko can now see you!', 'system');
  } else if (mode === 'screen') {
    if (btnWebcam) {
      btnWebcam.classList.remove('active');
      btnWebcam.title = 'Toggle Webcam';
    }
    if (btnScreenShare) {
      btnScreenShare.classList.add('active-screen');
      btnScreenShare.title = 'Stop Screen Share';
    }
    if (visionBadge) {
      visionBadge.style.display = 'flex';
      if (visionBadgeText) visionBadgeText.innerText = 'Screen Sharing';
      visionBadge.style.color = 'var(--accent-secondary)';
      visionBadge.style.borderColor = 'rgba(192, 132, 252, 0.35)';
      if (visionActivityDot) visionActivityDot.style.background = 'var(--accent-secondary)';
    }
    if (visionPip) {
      visionPip.classList.remove('hidden');
      visionPip.classList.add('screen-mode');
      if (visionPipTitle) visionPipTitle.innerText = 'Screen Feed';
      if (visionPipVideo && chatManager && chatManager.visionCapture) {
        visionPipVideo.srcObject = chatManager.visionCapture.mediaStream;
      }
    }
    if (statusIndicator) {
      statusIndicator.updateStatus('vision_screen');
    }
    logToConsole('Screen share enabled. Meiko can now see your screen!', 'system');
  } else {
    if (btnWebcam) {
      btnWebcam.classList.remove('active');
      btnWebcam.title = 'Toggle Webcam';
    }
    if (btnScreenShare) {
      btnScreenShare.classList.remove('active', 'active-screen');
      btnScreenShare.title = 'Toggle Screen Share';
    }
    if (visionBadge) {
      visionBadge.style.display = 'none';
    }
    if (visionPip) {
      visionPip.classList.add('hidden');
      if (visionPipVideo) visionPipVideo.srcObject = null;
    }
    if (chatManager && chatManager.isSessionActive && statusIndicator) {
      statusIndicator.updateStatus(chatManager.isMuted ? 'muted' : 'listening');
    }
    logToConsole('Vision input stopped.', 'system');
  }
}

// ─── Companion Identity (Alfred) ─────────────────────────────────────────────
let selectedPersonalityId = 'alfred';

function toggleDeveloperHud(enabled) {
  const hud = document.getElementById('developer-hud');
  if (hud) {
    if (enabled) {
      hud.classList.remove('hidden');
    } else {
      hud.classList.add('hidden');
    }
  }
}

// ─── Notes & Reminders Frontend Integration ────────────────────────────────────
let triggeredReminderIds = new Set();

function setupNotesAndReminders() {
  const tabBtnChat = document.getElementById('tab-btn-chat');
  const tabBtnNotes = document.getElementById('tab-btn-notes');
  const tabContentChat = document.getElementById('tab-content-chat');
  const tabContentNotes = document.getElementById('tab-content-notes');
  const clearChatBtn = document.getElementById('clear-logs-btn');

  // Tabs switching
  if (tabBtnChat && tabBtnNotes && tabContentChat && tabContentNotes) {
    tabBtnChat.addEventListener('click', () => {
      tabBtnChat.classList.add('active');
      tabBtnNotes.classList.remove('active');
      tabBtnChat.style.color = 'var(--accent-primary)';
      tabBtnChat.style.borderBottomColor = 'var(--accent-primary)';
      tabBtnNotes.style.color = 'var(--text-secondary)';
      tabBtnNotes.style.borderBottomColor = 'transparent';
      
      tabContentChat.classList.add('active');
      tabContentChat.classList.remove('hidden');
      tabContentNotes.classList.add('hidden');
      tabContentNotes.classList.remove('active');
      if (clearChatBtn) clearChatBtn.style.display = 'block';
    });

    tabBtnNotes.addEventListener('click', () => {
      tabBtnNotes.classList.add('active');
      tabBtnChat.classList.remove('active');
      tabBtnNotes.style.color = 'var(--accent-primary)';
      tabBtnNotes.style.borderBottomColor = 'var(--accent-primary)';
      tabBtnChat.style.color = 'var(--text-secondary)';
      tabBtnChat.style.borderBottomColor = 'transparent';
      
      tabContentNotes.classList.add('active');
      tabContentNotes.classList.remove('hidden');
      tabContentChat.classList.add('hidden');
      tabContentChat.classList.remove('active');
      if (clearChatBtn) clearChatBtn.style.display = 'none';
      
      loadNotes();
      loadReminders();
    });
  }

  // Modals elements
  const noteModalBackdrop = document.getElementById('note-modal-backdrop');
  const noteModalTitle = document.getElementById('note-modal-title');
  const noteFormFilename = document.getElementById('note-form-filename');
  const noteTitleInput = document.getElementById('note-title-input');
  const noteContentInput = document.getElementById('note-content-input');
  const noteModalCancel = document.getElementById('note-modal-cancel');
  const noteModalSave = document.getElementById('note-modal-save');
  const addNoteBtnTrigger = document.getElementById('add-note-btn-trigger');
  const notesSearchBox = document.getElementById('notes-search-box');

  const reminderModalBackdrop = document.getElementById('reminder-modal-backdrop');
  const reminderTimeInput = document.getElementById('reminder-time-input');
  const reminderNoteInput = document.getElementById('reminder-note-input');
  const reminderModalCancel = document.getElementById('reminder-modal-cancel');
  const reminderModalSave = document.getElementById('reminder-modal-save');
  const addReminderBtnTrigger = document.getElementById('add-reminder-btn-trigger');

  const triggeredReminderBackdrop = document.getElementById('triggered-reminder-backdrop');
  const triggeredReminderText = document.getElementById('triggered-reminder-text');
  const triggeredReminderDismiss = document.getElementById('triggered-reminder-dismiss');

  let allNotes = [];

  // Notes actions
  if (addNoteBtnTrigger) {
    addNoteBtnTrigger.addEventListener('click', () => {
      if (noteModalTitle) noteModalTitle.innerText = "Create Note";
      if (noteFormFilename) noteFormFilename.value = "";
      if (noteTitleInput) noteTitleInput.value = "";
      if (noteContentInput) noteContentInput.value = "";
      if (noteModalBackdrop) noteModalBackdrop.classList.add('open');
    });
  }

  if (noteModalCancel) {
    noteModalCancel.addEventListener('click', () => {
      if (noteModalBackdrop) noteModalBackdrop.classList.remove('open');
    });
  }

  if (noteModalSave) {
    noteModalSave.addEventListener('click', async () => {
      const filename = noteFormFilename.value;
      const title = noteTitleInput.value.trim();
      const content = noteContentInput.value.trim();

      if (!title || !content) {
        alert("Title and content are required.");
        return;
      }

      try {
        let res;
        if (filename) {
          res = await fetch(`${BACKEND_URL}/notes/update`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ filename, title, content })
          });
        } else {
          res = await fetch(`${BACKEND_URL}/notes`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title, content })
          });
        }

        if (res.ok) {
          if (noteModalBackdrop) noteModalBackdrop.classList.remove('open');
          loadNotes();
        } else {
          const err = await res.json();
          alert("Error saving note: " + (err.detail || "Unknown error"));
        }
      } catch (err) {
        console.error("Save note error:", err);
      }
    });
  }

  if (notesSearchBox) {
    notesSearchBox.addEventListener('input', () => {
      const q = notesSearchBox.value.toLowerCase();
      renderNotesList(allNotes.filter(n => n.title.toLowerCase().includes(q) || n.preview.toLowerCase().includes(q)));
    });
  }

  async function loadNotes() {
    try {
      const res = await fetch(`${BACKEND_URL}/notes`);
      if (res.ok) {
        const data = await res.json();
        allNotes = data.notes || [];
        const q = notesSearchBox ? notesSearchBox.value.toLowerCase() : "";
        if (q) {
          renderNotesList(allNotes.filter(n => n.title.toLowerCase().includes(q) || n.preview.toLowerCase().includes(q)));
        } else {
          renderNotesList(allNotes);
        }
      }
    } catch (e) {
      console.error("Failed to load notes:", e);
    }
  }

  function renderNotesList(notes) {
    const container = document.getElementById('notes-list-container');
    if (!container) return;
    container.innerHTML = "";

    if (notes.length === 0) {
      container.innerHTML = `<div class="neu-empty-state"><span class="empty-icon">📝</span>No notes found.</div>`;
      return;
    }

    notes.forEach(note => {
      const card = document.createElement('div');
      card.className = 'note-card';
      
      const titleRow = document.createElement('div');
      titleRow.className = 'note-card-title-row';
      
      const title = document.createElement('div');
      title.className = 'note-card-title';
      title.innerText = note.title;
      
      const date = document.createElement('div');
      date.className = 'note-card-date';
      date.innerText = note.date;
      
      titleRow.appendChild(title);
      titleRow.appendChild(date);
      
      const preview = document.createElement('div');
      preview.className = 'note-card-preview';
      preview.innerText = note.preview || "";
      
      const actions = document.createElement('div');
      actions.className = 'card-actions';
      
      const editBtn = document.createElement('button');
      editBtn.className = 'card-action-btn';
      editBtn.innerHTML = '✏️';
      editBtn.title = "Edit Note";
      editBtn.addEventListener('click', async (e) => {
        e.stopPropagation();
        await openNoteForEdit(note.filename);
      });
      
      const deleteBtn = document.createElement('button');
      deleteBtn.className = 'card-action-btn delete';
      deleteBtn.innerHTML = '🗑️';
      deleteBtn.title = "Delete Note";
      deleteBtn.addEventListener('click', async (e) => {
        e.stopPropagation();
        if (confirm(`Are you sure you want to delete the note "${note.title}"?`)) {
          await deleteNote(note.filename);
        }
      });
      
      actions.appendChild(editBtn);
      actions.appendChild(deleteBtn);
      
      card.appendChild(titleRow);
      card.appendChild(preview);
      card.appendChild(actions);
      
      container.appendChild(card);
    });
  }

  async function openNoteForEdit(filename) {
    try {
      const res = await fetch(`${BACKEND_URL}/notes/content?filename=${encodeURIComponent(filename)}`);
      if (res.ok) {
        const data = await res.json();
        const fullContent = data.data.content;
        
        let titleVal = "";
        let contentVal = fullContent;
        
        const lines = fullContent.split('\n');
        if (lines[0] && lines[0].startsWith('# ')) {
          titleVal = lines[0].substring(2).trim();
          contentVal = lines.slice(1).join('\n').trim();
        }
        
        const createdIndex = contentVal.lastIndexOf("Created:\n");
        if (createdIndex !== -1) {
          contentVal = contentVal.substring(0, createdIndex).trim();
        } else {
          const createdIndexAlt = contentVal.lastIndexOf("Created:");
          if (createdIndexAlt !== -1) {
            contentVal = contentVal.substring(0, createdIndexAlt).trim();
          }
        }

        if (noteModalTitle) noteModalTitle.innerText = "Edit Note";
        if (noteFormFilename) noteFormFilename.value = filename;
        if (noteTitleInput) noteTitleInput.value = titleVal;
        if (noteContentInput) noteContentInput.value = contentVal;
        if (noteModalBackdrop) noteModalBackdrop.classList.add('open');
      }
    } catch (e) {
      console.error("Failed to load note content for edit:", e);
    }
  }

  async function deleteNote(filename) {
    try {
      const res = await fetch(`${BACKEND_URL}/notes/delete`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filename })
      });
      if (res.ok) {
        loadNotes();
      } else {
        const err = await res.json();
        alert("Failed to delete note: " + (err.detail || "Unknown error"));
      }
    } catch (e) {
      console.error("Delete note error:", e);
    }
  }

  // Reminders actions
  if (addReminderBtnTrigger) {
    addReminderBtnTrigger.addEventListener('click', () => {
      if (reminderTimeInput) {
        const now = new Date();
        const tzOffset = now.getTimezoneOffset() * 60000;
        const localISOTime = (new Date(now - tzOffset)).toISOString().slice(0, 16);
        reminderTimeInput.min = localISOTime;
        reminderTimeInput.value = localISOTime;
      }
      if (reminderNoteInput) reminderNoteInput.value = "";
      if (reminderModalBackdrop) reminderModalBackdrop.classList.add('open');
    });
  }

  if (reminderModalCancel) {
    reminderModalCancel.addEventListener('click', () => {
      if (reminderModalBackdrop) reminderModalBackdrop.classList.remove('open');
    });
  }

  if (reminderModalSave) {
    reminderModalSave.addEventListener('click', async () => {
      const dt = reminderTimeInput.value;
      const note = reminderNoteInput.value.trim();

      if (!dt || !note) {
        alert("Datetime and reminder message are required.");
        return;
      }

      try {
        const res = await fetch(`${BACKEND_URL}/reminders`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ datetime: dt, note })
        });

        if (res.ok) {
          if (reminderModalBackdrop) reminderModalBackdrop.classList.remove('open');
          loadReminders();
        } else {
          const err = await res.json();
          alert("Error scheduling reminder: " + (err.detail || "Unknown error"));
        }
      } catch (err) {
        console.error("Schedule reminder error:", err);
      }
    });
  }

  async function loadReminders() {
    try {
      const res = await fetch(`${BACKEND_URL}/reminders`);
      if (res.ok) {
        const data = await res.json();
        const reminders = data.reminders || [];
        renderRemindersList(reminders);
        checkDueReminders(reminders);
      }
    } catch (e) {
      console.error("Failed to load reminders:", e);
    }
  }

  function renderRemindersList(reminders) {
    const container = document.getElementById('reminders-list-container');
    if (!container) return;
    container.innerHTML = "";

    if (reminders.length === 0) {
      container.innerHTML = `<div class="neu-empty-state"><span class="empty-icon">⏰</span>No active reminders.</div>`;
      return;
    }

    reminders.forEach(rem => {
      const card = document.createElement('div');
      card.className = 'reminder-card';
      
      const titleRow = document.createElement('div');
      titleRow.className = 'reminder-card-title-row';
      
      const time = document.createElement('div');
      time.className = 'reminder-card-time';
      try {
        const d = new Date(rem.datetime);
        time.innerText = d.toLocaleString();
      } catch (e) {
        time.innerText = rem.datetime;
      }
      
      titleRow.appendChild(time);
      
      const noteEl = document.createElement('div');
      noteEl.className = 'reminder-card-note';
      noteEl.innerText = rem.note;
      
      const actions = document.createElement('div');
      actions.className = 'card-actions';
      
      const completeBtn = document.createElement('button');
      completeBtn.className = 'card-action-btn';
      completeBtn.innerHTML = '✓';
      completeBtn.title = "Complete Reminder";
      completeBtn.addEventListener('click', async (e) => {
        e.stopPropagation();
        await completeReminderOnBackend(rem.id);
      });
      
      const deleteBtn = document.createElement('button');
      deleteBtn.className = 'card-action-btn delete';
      deleteBtn.innerHTML = '🗑️';
      deleteBtn.title = "Delete Reminder";
      deleteBtn.addEventListener('click', async (e) => {
        e.stopPropagation();
        if (confirm(`Are you sure you want to delete this reminder?`)) {
          await deleteReminderOnBackend(rem.id);
        }
      });
      
      actions.appendChild(completeBtn);
      actions.appendChild(deleteBtn);
      
      card.appendChild(titleRow);
      card.appendChild(noteEl);
      card.appendChild(actions);
      
      container.appendChild(card);
    });
  }

  async function completeReminderOnBackend(id) {
    try {
      const res = await fetch(`${BACKEND_URL}/reminders/complete`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id })
      });
      if (res.ok) {
        loadReminders();
      }
    } catch (e) {
      console.error("Complete reminder error:", e);
    }
  }

  async function deleteReminderOnBackend(id) {
    try {
      const res = await fetch(`${BACKEND_URL}/reminders/delete`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id })
      });
      if (res.ok) {
        loadReminders();
      }
    } catch (e) {
      console.error("Delete reminder error:", e);
    }
  }

  function checkDueReminders(reminders) {
    const now = new Date();
    reminders.forEach(rem => {
      const remTime = new Date(rem.datetime);
      if (remTime <= now && !triggeredReminderIds.has(rem.id)) {
        triggeredReminderIds.add(rem.id);
        completeReminderOnBackend(rem.id);
        handleFiredNotification({
          id: rem.id,
          note: rem.note,
          action_type: rem.action_type || 'reminder',
          action_payload: rem.action_payload,
          spoken_announcement: rem.action_type && rem.action_type !== 'reminder' 
            ? `The scheduled task to ${rem.note} has been executed.` 
            : `Excuse me sir, this is your reminder: ${rem.note}.`
        });
      }
    });
  }

  async function pollReminderNotifications() {
    try {
      const res = await fetch(`${BACKEND_URL}/reminders/notifications`);
      if (res.ok) {
        const data = await res.json();
        const notifications = data.notifications || [];
        for (const notif of notifications) {
          if (!triggeredReminderIds.has(notif.id)) {
            triggeredReminderIds.add(notif.id);
            handleFiredNotification(notif);
          }
        }
      }
    } catch (e) {
      // Backend may be reloading or busy
    }
  }

  function handleFiredNotification(notif) {
    const isEmail = notif.action_type === 'send_email';
    const isAction = notif.action_type && notif.action_type !== 'reminder';
    const announcement = notif.spoken_announcement || (isEmail ? `The scheduled email regarding '${notif.note}' has been sent.` : (isAction ? `The scheduled task to ${notif.note} has been executed.` : `Excuse me sir, this is your reminder: ${notif.note}.`));

    // 1. Interrupt active conversation and announce via Gemini Live native voice
    let spokenByAi = false;
    if (chatManager && chatManager.isSessionActive) {
      spokenByAi = chatManager.injectInterruptiveAnnouncement(
        announcement,
        notif.note,
        notif.action_type
      );
    }

    // 2. Play luxury harmonic chime if AI voice session is idle
    if (!spokenByAi) {
      playLuxuryNotificationChime();
      vocalizeReminder(announcement);
    }

    // 3. Show Quiet Luxury floating notification toast
    showReminderToast(notif);

    // 4. Render message in chat feed
    if (chatPanel) {
      const title = isEmail ? '✉️ Scheduled Email Sent' : (isAction ? '⚡ Scheduled Task Completed' : '⏰ Reminder Due');
      const msg = {
        id: `reminder-${notif.id}-${Date.now()}`,
        sender: 'assistant',
        text: `**${title}**\n\n${announcement}`,
        timestamp: new Date().toLocaleTimeString()
      };
      chatPanel.renderMessage(msg, false);
    }

    // 5. Refresh reminder list UI
    loadReminders();
  }

  function showReminderToast(notif) {
    let container = document.getElementById('reminder-toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'reminder-toast-container';
      container.className = 'reminder-toast-container';
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = 'reminder-toast';

    const isEmail = notif.action_type === 'send_email';
    const isAction = notif.action_type && notif.action_type !== 'reminder';
    const tagText = isEmail ? '✉️ Scheduled Email' : (isAction ? '⚡ Scheduled Task' : '⏰ Reminder');
    const bodyText = notif.spoken_announcement || notif.note;

    toast.innerHTML = `
      <div class="reminder-toast-header">
        <div class="reminder-toast-tag">${tagText}</div>
        <button class="reminder-toast-close" title="Close">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
        </button>
      </div>
      <div class="reminder-toast-body">${bodyText}</div>
      <div class="reminder-toast-actions">
        <button class="reminder-toast-btn snooze" data-id="${notif.id}">Snooze 5m</button>
        <button class="reminder-toast-btn dismiss" data-id="${notif.id}">Dismiss</button>
      </div>
    `;

    const closeBtn = toast.querySelector('.reminder-toast-close');
    const snoozeBtn = toast.querySelector('.reminder-toast-btn.snooze');
    const dismissBtn = toast.querySelector('.reminder-toast-btn.dismiss');

    const removeToast = () => {
      toast.classList.remove('show');
      setTimeout(() => toast.remove(), 400);
    };

    if (closeBtn) closeBtn.addEventListener('click', removeToast);
    if (dismissBtn) dismissBtn.addEventListener('click', removeToast);
    if (snoozeBtn) {
      snoozeBtn.addEventListener('click', async () => {
        try {
          await fetch(`${BACKEND_URL}/tool`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              tool: 'snooze_reminder',
              args: { id: String(notif.id), minutes: 5 }
            })
          });
          loadReminders();
        } catch (e) {
          console.warn("Error snoozing reminder:", e);
        }
        removeToast();
      });
    }

    container.appendChild(toast);
    requestAnimationFrame(() => toast.classList.add('show'));

    setTimeout(() => {
      if (toast.parentElement) {
        removeToast();
      }
    }, 10000);
  }

  if (triggeredReminderDismiss) {
    triggeredReminderDismiss.addEventListener('click', () => {
      if (triggeredReminderBackdrop) {
        triggeredReminderBackdrop.classList.remove('open');
      }
    });
  }

  setInterval(() => {
    loadReminders();
  }, 5000);

  setInterval(() => {
    pollReminderNotifications();
  }, 2500);

  window.MeikoNotes = {
    loadNotes,
    loadReminders,
    pollReminderNotifications
  };

  loadNotes();
  loadReminders();
  pollReminderNotifications();
}

function playLuxuryNotificationChime() {
  try {
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextClass) return;
    const ctx = new AudioContextClass();
    const now = ctx.currentTime;
    [523.25, 783.99].forEach((freq, i) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(freq, now);
      
      gain.gain.setValueAtTime(0, now);
      gain.gain.linearRampToValueAtTime(0.12, now + 0.05 + i * 0.04);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.85);
      
      osc.connect(gain);
      gain.connect(ctx.destination);
      
      osc.start(now + i * 0.04);
      osc.stop(now + 0.9);
    });
  } catch (e) {
    console.warn("Failed to play luxury audio chime:", e);
  }
}

function vocalizeReminder(note) {
  try {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(note);
      const voices = window.speechSynthesis.getVoices();
      const englishVoice = voices.find(voice => voice.lang.startsWith('en'));
      if (englishVoice) {
        utterance.voice = englishVoice;
      }
      window.speechSynthesis.speak(utterance);
    }
  } catch (e) {
    console.warn("Failed to synthesize reminder vocalization:", e);
  }
}

// ─── Super Brain Knowledge Graph Visualizer ─────────────────────────────────
let brainGraphVisualizer = null;
let cachedGraphData = null;

function setupKnowledgeGraphVisualizer() {
  const floatingBtn = document.getElementById('floating-brain-btn');
  const modal = document.getElementById('brain-graph-modal');
  const closeBtn = document.getElementById('graph-close-btn');
  const canvas = document.getElementById('brain-graph-canvas');
  const statsLabel = document.getElementById('graph-modal-stats');
  const badgeCount = document.getElementById('brain-nodes-count');
  const filterPills = document.querySelectorAll('.graph-filter-pill');
  const searchInput = document.getElementById('graph-search-input');
  
  const zoomInBtn = document.getElementById('graph-zoom-in-btn');
  const zoomOutBtn = document.getElementById('graph-zoom-out-btn');
  const resetBtn = document.getElementById('graph-reset-btn');

  const inspector = document.getElementById('graph-inspector-drawer');
  const inspectorCloseBtn = document.getElementById('inspector-close-btn');
  const inspectorBadge = document.getElementById('inspector-badge');
  const inspectorTitle = document.getElementById('inspector-title');
  const inspectorMeta = document.getElementById('inspector-meta');
  const inspectorContent = document.getElementById('inspector-content');
  const inspectorNeighborsCount = document.getElementById('inspector-neighbors-count');
  const inspectorNeighborsList = document.getElementById('inspector-neighbors-list');

  if (!floatingBtn || !modal || !canvas) return;

  // Initialize visualizer instance
  if (window.GraphVisualizer) {
    brainGraphVisualizer = new window.GraphVisualizer(canvas, {
      onNodeClick: (node) => {
        openInspector(node);
      }
    });
  }

  function openInspector(node) {
    if (!inspector) return;
    inspector.classList.remove('hidden');

    if (inspectorBadge) {
      const typeLabel = node.group ? node.group.toUpperCase() : 'NODE';
      const sub = node.subType ? ` • ${node.subType.toUpperCase()}` : '';
      inspectorBadge.textContent = `${typeLabel}${sub}`;
      inspectorBadge.style.color = node.color || 'var(--accent-primary)';
      inspectorBadge.style.borderColor = node.color || 'var(--accent-primary)';
    }

    if (inspectorTitle) {
      inspectorTitle.textContent = node.label || 'Unnamed Node';
    }

    if (inspectorMeta) {
      const timeStr = node.timestamp ? `Timestamp: ${node.timestamp.slice(0, 19).replace('T', ' ')}` : '';
      const mentionStr = node.mentionCount ? `Mentions: ${node.mentionCount}` : '';
      const impStr = node.importance ? `Importance: ${node.importance}/10` : '';
      inspectorMeta.textContent = [impStr, mentionStr, timeStr].filter(Boolean).join(' • ');
    }

    if (inspectorContent) {
      inspectorContent.textContent = node.fullContent || node.description || 'No additional content available.';
    }

    if (inspectorNeighborsList && inspectorNeighborsCount) {
      inspectorNeighborsList.innerHTML = '';
      const neighbors = Array.from(node.neighbors || []);
      inspectorNeighborsCount.textContent = neighbors.length;

      if (neighbors.length === 0) {
        inspectorNeighborsList.innerHTML = '<div style="font-size: 0.8rem; color: var(--text-dim); font-style: italic;">No direct connections</div>';
      } else {
        neighbors.forEach(neigh => {
          const chip = document.createElement('div');
          chip.className = 'neighbor-chip';
          chip.innerHTML = `
            <span class="neighbor-chip-label">${neigh.label}</span>
            <span class="neighbor-chip-type" style="color: ${neigh.color};">${neigh.group}</span>
          `;
          chip.addEventListener('click', () => {
            openInspector(neigh);
          });
          inspectorNeighborsList.appendChild(chip);
        });
      }
    }
  }

  function closeInspector() {
    if (inspector) inspector.classList.add('hidden');
  }

  if (inspectorCloseBtn) {
    inspectorCloseBtn.addEventListener('click', closeInspector);
  }

  async function fetchAndRenderGraph() {
    try {
      if (statsLabel) statsLabel.textContent = 'Mapping Super Brain neural network...';
      const backendUrl = (typeof toolDispatcher !== 'undefined' && toolDispatcher.backendUrl) ? toolDispatcher.backendUrl : BACKEND_URL;
      const resp = await fetch(`${backendUrl}/brain/graph`);
      const data = await resp.json();

      if (data && data.success && data.graph) {
        cachedGraphData = data.graph;
        if (brainGraphVisualizer) {
          brainGraphVisualizer.setData(data.graph);
        }

        const totalNodes = data.graph.nodes ? data.graph.nodes.length : 0;
        const totalLinks = data.graph.links ? data.graph.links.length : 0;
        
        if (badgeCount) badgeCount.textContent = totalNodes;
        if (statsLabel) {
          statsLabel.textContent = `${totalNodes} nodes • ${totalLinks} connections`;
        }
      }
    } catch (err) {
      console.error('[!] Failed to load Super Brain graph:', err);
      if (statsLabel) statsLabel.textContent = 'Failed to load graph data.';
    }
  }

  // Pre-fetch node count for badge
  async function updateBadgeCount() {
    try {
      const backendUrl = (typeof toolDispatcher !== 'undefined' && toolDispatcher.backendUrl) ? toolDispatcher.backendUrl : BACKEND_URL;
      const resp = await fetch(`${backendUrl}/brain/stats`);
      const data = await resp.json();
      if (data && data.success && data.stats) {
        const total = (data.stats.memories || 0) + (data.stats.notes || 0) + (data.stats.entities || 0) + (data.stats.active_reminders || 0);
        if (badgeCount) badgeCount.textContent = total;
      }
    } catch (e) {}
  }
  updateBadgeCount();

  // Floating button opens modal
  floatingBtn.addEventListener('click', () => {
    modal.classList.remove('hidden');
    if (brainGraphVisualizer) {
      brainGraphVisualizer.resize();
    }
    fetchAndRenderGraph();
  });

  // Close button & Esc key
  closeBtn.addEventListener('click', () => {
    modal.classList.add('hidden');
    closeInspector();
    if (brainGraphVisualizer) {
      brainGraphVisualizer.stopSimulation();
    }
  });

  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !modal.classList.contains('hidden')) {
      modal.classList.add('hidden');
      closeInspector();
      if (brainGraphVisualizer) {
        brainGraphVisualizer.stopSimulation();
      }
    }
  });

  // Filter Pills
  filterPills.forEach(pill => {
    pill.addEventListener('click', () => {
      filterPills.forEach(p => p.classList.remove('active'));
      pill.classList.add('active');
      const filter = pill.getAttribute('data-filter') || 'all';
      if (brainGraphVisualizer) {
        brainGraphVisualizer.setCategoryFilter(filter);
      }
    });
  });

  // Search input
  if (searchInput) {
    searchInput.addEventListener('input', (e) => {
      if (brainGraphVisualizer) {
        brainGraphVisualizer.setSearchQuery(e.target.value);
      }
    });
  }

  // Zoom controls
  if (zoomInBtn) zoomInBtn.addEventListener('click', () => brainGraphVisualizer && brainGraphVisualizer.zoomIn());
  if (zoomOutBtn) zoomOutBtn.addEventListener('click', () => brainGraphVisualizer && brainGraphVisualizer.zoomOut());
  if (resetBtn) resetBtn.addEventListener('click', () => brainGraphVisualizer && brainGraphVisualizer.resetView());

  // Expose global refresher
  window.refreshSuperBrainGraph = fetchAndRenderGraph;
}

// ─── Co-Presenter Mode Functions (Hands-Free) ─────────────────────────────────

async function togglePresentationMode() {
  if (isPresentationMode) {
    await exitPresentationMode();
  } else {
    await enterPresentationMode();
  }
}

async function enterPresentationMode() {
  try {
    await fetch(`${BACKEND_URL}/presentation/start`, { method: 'POST' });
  } catch (e) {
    console.warn('[!] Failed to notify presentation backend:', e);
  }

  isPresentationMode = true;
  document.body.classList.add('presentation-mode');
  if (btnPresentation) btnPresentation.classList.add('active');
  if (overlayPresentation) overlayPresentation.classList.remove('hidden');

  if (chatManager) {
    chatManager.setPresentationMode(true);
  }

  if (statusIndicator) {
    statusIndicator.updateStatus('presenting');
  }

  resetCoPresenterPills();
  if (pillVoice) pillVoice.classList.add('active');
  if (pillLanguage) {
    pillLanguage.classList.add('active');
    if (pillLangText) {
      pillLangText.innerText = currentLanguage === 'tenglish' ? '🌐 Tenglish' : '🌐 English';
    }
  }
  if (presLangLabel) {
    presLangLabel.innerText = currentLanguage === 'tenglish' ? 'Switch to English' : 'Switch to Tenglish';
  }

  // If live voice session is not running, start it
  if (chatManager && !chatManager.isSessionActive) {
    await startSession();
  } else if (chatManager && chatManager.isSessionActive) {
    // If live session is already active, immediately inject presentation directive
    if (currentLanguage === 'tenglish') {
      chatManager.sendPresentationCue('[System Directive: Expo Co-Presenter Mode is now LIVE with the judges and audience. You must co-present and speak strictly in TENGLISH using Romanized script. Absolute rule: Even if Phani, judges, or attendees speak in 100% English, you MUST respond in Tenglish! When addressed about the judges, greet them directly in charismatic butler Tenglish: "Honorable judges, namaskaram! Nenu eppudu mee service lo untanu..."]');
    } else {
      chatManager.sendPresentationCue('[System Directive: Expo Co-Presenter Mode is now LIVE with the judges and audience. Co-present in English with British butler wit and concise remarks.]');
    }
  }
}

async function exitPresentationMode() {
  try {
    await fetch(`${BACKEND_URL}/presentation/stop`, { method: 'POST' });
  } catch (e) {
    console.warn('[!] Presentation stop request failed:', e);
  }

  isPresentationMode = false;
  document.body.classList.remove('presentation-mode');
  if (btnPresentation) btnPresentation.classList.remove('active');
  if (overlayPresentation) overlayPresentation.classList.add('hidden');

  if (chatManager) {
    chatManager.setPresentationMode(false);
  }

  if (statusIndicator) {
    statusIndicator.updateStatus(chatManager && chatManager.isSessionActive ? 'listening' : 'idle');
  }

  resetCoPresenterPills();
}

function resetCoPresenterPills() {
  [pillVoice, pillResearch, pillVision, pillMemory, pillLanguage].forEach(pill => {
    if (pill) {
      pill.classList.remove('active', 'demonstrating');
    }
  });
  if (pillLanguage) {
    pillLanguage.classList.add('active');
    if (pillLangText) {
      pillLangText.innerText = currentLanguage === 'tenglish' ? '🌐 Tenglish' : '🌐 English';
    }
  }
  if (copresActiveDemo) {
    copresActiveDemo.classList.add('hidden');
  }
}

function handlePresentationToolActivity(toolName) {
  if (!isPresentationMode) return;

  if (['research_topic', 'scrape_url', 'summarize_website', 'news_digest', 'multi_page_research'].includes(toolName)) {
    if (pillResearch) {
      pillResearch.classList.add('active', 'demonstrating');
    }
    if (copresActiveDemo && demoStatusText) {
      demoStatusText.textContent = 'Conducting live web research & report synthesis...';
      copresActiveDemo.classList.remove('hidden');
    }
    if (statusIndicator) {
      statusIndicator.updateStatus('demo_running');
    }
  } else if (['save_core_memory', 'retrieve_memory', 'save_note', 'read_notes'].includes(toolName)) {
    if (pillMemory) {
      pillMemory.classList.add('active', 'demonstrating');
    }
    if (copresActiveDemo && demoStatusText) {
      demoStatusText.textContent = 'Accessing persistent memory engine...';
      copresActiveDemo.classList.remove('hidden');
    }
  }
}

function handlePresentationToolCompleted(toolName) {
  if (!isPresentationMode) return;

  if (['research_topic', 'scrape_url', 'summarize_website', 'news_digest', 'multi_page_research'].includes(toolName)) {
    if (pillResearch) pillResearch.classList.remove('demonstrating');
    if (copresActiveDemo) copresActiveDemo.classList.add('hidden');
    if (statusIndicator) statusIndicator.updateStatus('presenting');
  } else if (['save_core_memory', 'retrieve_memory', 'save_note', 'read_notes'].includes(toolName)) {
    if (pillMemory) pillMemory.classList.remove('demonstrating');
    if (copresActiveDemo) copresActiveDemo.classList.add('hidden');
  }
}

// ─── Boot ─────────────────────────────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', initApp);
