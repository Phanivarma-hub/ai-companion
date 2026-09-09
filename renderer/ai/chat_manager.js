import { MessageStore } from './message_store.js';
import { ConversationManager } from './conversation_manager.js';
import { GeminiClient } from './gemini-client.js';
import { VisionCapture } from '../video/vision_capture.js';
import { CONFIG } from '../config/settings.js';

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

export const ChatSettings = {
  showCaptions: true,
  speakResponses: true,
  autoScroll: true,
  showTimestamps: true,
  debugMode: false,

  load() {
    this.showCaptions = storage.getItem('gemini_chat_show_captions') !== 'false';
    this.speakResponses = storage.getItem('gemini_chat_speak_responses') !== 'false';
    this.autoScroll = storage.getItem('gemini_chat_auto_scroll') !== 'false';
    this.showTimestamps = storage.getItem('gemini_chat_show_timestamps') !== 'false';
    this.debugMode = storage.getItem('gemini_chat_debug_mode') === 'true';
  },

  save() {
    storage.setItem('gemini_chat_show_captions', this.showCaptions);
    storage.setItem('gemini_chat_speak_responses', this.speakResponses);
    storage.setItem('gemini_chat_auto_scroll', this.autoScroll);
    storage.setItem('gemini_chat_show_timestamps', this.showTimestamps);
    storage.setItem('gemini_chat_debug_mode', this.debugMode);
  }
};

export class ChatManager {
  constructor(options = {}) {
    this.audioManager = null;
    this.geminiClient = null;
    this.isSessionActive = false;
    this.isMuted = false;
    this.presentationMode = false;

    // Elements & components
    this.chatPanel = options.chatPanel;
    this.inputBox = options.inputBox;
    this.statusIndicator = options.statusIndicator;
    this.orbController = options.orbController; // callbacks to adjust orb size/glow
    
    // Tools Dispatcher reference
    this.toolDispatcher = options.toolDispatcher;
    this.warningTools = options.warningTools || new Set();
    this.toolLabels = options.toolLabels || {};
    this.showConfirmationModal = options.showConfirmationModal;
    this.renderActionCard = options.renderActionCard;

    // Callbacks
    this.onDebugLog = options.onDebugLog || (() => {});
    this.onAudioSentDot = options.onAudioSentDot || (() => {});
    this.onVideoSentDot = options.onVideoSentDot || (() => {});
    this.onVisionModeChange = options.onVisionModeChange || (() => {});
    this.onSessionStarted = options.onSessionStarted || (() => {});
    this.onSessionStopped = options.onSessionStopped || (() => {});
    this.onSessionError = options.onSessionError || (() => {});
    this.onToolActivityLog = options.onToolActivityLog || (() => {});
    this.onToolStart = options.onToolStart || (() => {});
    this.onToolEnd = options.onToolEnd || (() => {});

    // Vision Capture module
    this.visionCapture = new VisionCapture({
      fps: 1,
      maxDimension: 768,
      quality: 0.6,
      onFrame: (base64JPEG) => {
        if (this.geminiClient && this.geminiClient.isConnected) {
          this.geminiClient.sendVideoFrame(base64JPEG);
        }
      },
      onModeChange: (mode) => {
        if (this.onVisionModeChange) {
          this.onVisionModeChange(mode);
        }
        if (this.onDebugLog) {
          this.onDebugLog(`Vision mode transitioned to: ${mode}`);
        }
      },
      onError: (errMsg) => {
        if (this.onDebugLog) {
          this.onDebugLog(`Vision error: ${errMsg}`);
        }
      }
    });

    // Setup Message Store
    this.messageStore = new MessageStore();
    
    // Initialize settings
    ChatSettings.load();

    // Callbacks from UI
    if (this.chatPanel) {
      this.chatPanel.setSettings(ChatSettings);
    }
    
    // Active assistant response parameters
    this.currentAssistantMessageId = null;
    this.currentAssistantMessageText = '';

    // Create Conversation Manager
    this.conversationManager = new ConversationManager(
      this.messageStore,
      null, // set later in startSession
      {
        onStateChange: (state) => this.handleStateChange(state),
        onMessageAdded: (msg, isPartial) => this.handleMessageAdded(msg, isPartial),
        onMessageUpdated: (msg, isPartial) => this.handleMessageUpdated(msg, isPartial),
        onInterrupted: () => this.handleLocalInterruption()
      }
    );

    // Audio amplitude tracking for interruptions
    this.AMPLITUDE_INTERRUPT_THRESHOLD = 0.07;
    this.consecutiveLoudFrames = 0;
  }

  handleStateChange(state) {
    if (this.statusIndicator) {
      this.statusIndicator.updateStatus(state);
    }
    if (this.orbController && this.orbController.updateState) {
      this.orbController.updateState(state);
    }
  }

  handleMessageAdded(message, isPartial) {
    if (this.chatPanel) {
      this.chatPanel.renderMessage(message, isPartial);
    }
  }

  handleMessageUpdated(message, isPartial) {
    if (this.chatPanel) {
      this.chatPanel.updateMessage(message, isPartial);
    }
  }

  handleLocalInterruption() {
    // Stop local playback instantly
    if (this.audioManager) {
      this.audioManager.stopPlayback();
    }
    
    // If the assistant was in the middle of speaking, finalize/truncate the bubble text
    if (this.currentAssistantMessageId) {
      const msg = this.messageStore.updateMessageContent(
        this.currentAssistantMessageId,
        this.currentAssistantMessageText + ' [interrupted]'
      );
      if (msg && this.chatPanel) {
        this.chatPanel.updateMessage(msg, false);
      }
      this.currentAssistantMessageId = null;
      this.currentAssistantMessageText = '';
    }

    this.conversationManager.setState(this.isMuted ? 'muted' : 'listening');
  }

  async startSession(apiKey, model, voiceName, systemInstruction) {
    if (this.isSessionActive) return;

    this.conversationManager.setState('connecting');
    
    try {
      // 1. Initialize AudioManager
      const { AudioManager } = await import('../audio/audio-manager.js');
      this.audioManager = new AudioManager(
        // onAudioChunk
        (base64PCM) => {
          if (this.geminiClient && this.geminiClient.isConnected && !this.isMuted) {
            this.geminiClient.sendAudioChunk(base64PCM);
          }
        },
        // onMicAmplitude
        (amplitude) => {
          if (this.orbController && this.orbController.adjustMicAmplitude) {
            this.orbController.adjustMicAmplitude(amplitude);
          }

          // Interrupt model if user speaks during playback
          const isAiSpeaking = this.audioManager && this.audioManager.player.activeSources.length > 0;
          if (isAiSpeaking && !this.isMuted) {
            if (amplitude > this.AMPLITUDE_INTERRUPT_THRESHOLD) {
              this.consecutiveLoudFrames++;
              if (this.consecutiveLoudFrames >= 3) {
                this.consecutiveLoudFrames = 0;
                this.handleLocalInterruption();
              }
            } else {
              this.consecutiveLoudFrames = 0;
            }
          }
        },
        // onPlaybackVolume
        (rms) => {
          if (this.orbController && this.orbController.adjustPlaybackVolume) {
            this.orbController.adjustPlaybackVolume(rms);
          }
        }
      );

      await this.audioManager.init();

      // 2. Setup Gemini client with the primary model
      this.geminiClient = new GeminiClient({
        apiKey,
        model,
        voiceName,
        systemInstruction,

        onDebug: (msg) => {
          if (ChatSettings.debugMode && this.onDebugLog) {
            this.onDebugLog(msg);
          }
          console.log('[Gemini Debug]', msg);
        },

        onToolCall: (toolCall) => {
          this.handleToolCall(toolCall);
        },

        onAudioResponse: (base64PCM) => {
          // Speak responses toggle control
          if (ChatSettings.speakResponses && this.audioManager) {
            this.audioManager.playAudioChunk(base64PCM);
          }
          this.conversationManager.setState('speaking');
        },

        onTextResponse: (text, source = 'text') => {
          if (!this.currentAssistantMessageId) {
            // First chunk of assistant response, create message
            const message = this.messageStore.addMessage('assistant', source, text);
            this.currentAssistantMessageId = message.id;
            this.currentAssistantMessageText = text;
            this.handleMessageAdded(message, false);
          } else {
            this.currentAssistantMessageText += text;
            const msg = this.messageStore.updateMessageContent(
              this.currentAssistantMessageId,
              this.currentAssistantMessageText
            );
            if (msg) {
              this.handleMessageUpdated(msg, false);
            }
          }
        },

        onInputTranscription: (text, isPartial) => {
          this.conversationManager.handleInputTranscription(text, isPartial);
        },

        onAudioSent: () => {
          if (this.onAudioSentDot) this.onAudioSentDot();
        },

        onVideoSent: () => {
          if (this.onVideoSentDot) this.onVideoSentDot();
        },

        onTurnComplete: () => {
          this.currentAssistantMessageId = null;
          this.currentAssistantMessageText = '';
          setTimeout(() => {
            if (this.isSessionActive && this.conversationManager.state === 'speaking') {
              this.conversationManager.setState(this.isMuted ? 'muted' : 'listening');
            }
          }, 800);
        },

        onInterrupted: () => {
          this.handleLocalInterruption();
        },

        onStatusChange: (status) => {
          if (status === 'connected') {
            this.isSessionActive = true;
            this.conversationManager.setState('listening');
            if (this.onSessionStarted) this.onSessionStarted();

            // Start streaming mic audio chunks
            if (this.audioManager) {
              this.audioManager.startRecording().catch(err => {
                console.error('Microphone error:', err);
                this.stopSession();
              });
            }
          } else if (status === 'disconnected') {
            this.stopSession();
          }
        },

        onError: (errorMsg) => {
          if (this.onSessionError) this.onSessionError(errorMsg);
          this.stopSession();
        }
      });

      // Bind gemini client to conversation manager
      this.conversationManager.geminiClient = this.geminiClient;

      // Connect client WebSocket
      this.geminiClient.connect();

    } catch (err) {
      console.error('Session start failed:', err);
      if (this.onSessionError) this.onSessionError(err.message);
      this.stopSession();
    }
  }

  stopSession() {
    if (!this.isSessionActive && !this.geminiClient && !this.audioManager) return;
    this.isSessionActive = false;
    this.conversationManager.setState('idle');

    if (this.visionCapture) {
      this.visionCapture.stop();
    }

    if (this.audioManager) {
      const am = this.audioManager;
      this.audioManager = null;
      am.shutdown();
    }

    if (this.geminiClient) {
      const client = this.geminiClient;
      this.geminiClient = null;
      client.disconnect();
    }

    this.currentAssistantMessageId = null;
    this.currentAssistantMessageText = '';

    if (this.onSessionStopped) this.onSessionStopped();
  }

  toggleMute() {
    if (!this.isSessionActive) return;
    this.isMuted = !this.isMuted;

    if (this.isMuted) {
      // Tell Gemini to flush and process whatever speech was buffered before muting
      if (this.geminiClient && this.geminiClient.isConnected) {
        this.geminiClient.sendAudioStreamEnd();
      }

      // Reflect muted status on companion indicator if not currently busy
      if (this.conversationManager.state === 'listening' || this.conversationManager.state === 'transcribing') {
        this.conversationManager.setState('muted');
      }
    } else {
      // Unmuted: return to listening if was muted
      if (this.conversationManager.state === 'muted') {
        this.conversationManager.setState('listening');
      }
    }
    return this.isMuted;
  }

  get visionMode() {
    return this.visionCapture ? this.visionCapture.mode : 'off';
  }

  get visionVideoElement() {
    return this.visionCapture ? this.visionCapture.videoElement : null;
  }

  get isVisionCapturing() {
    return this.visionCapture ? this.visionCapture.isCapturing : false;
  }

  async toggleVision(targetMode) {
    if (!this.isSessionActive) {
      if (this.onDebugLog) {
        this.onDebugLog('Cannot toggle vision: Gemini Live session is not active.');
      }
      return 'off';
    }

    if (!this.visionCapture) return 'off';

    // If currently running targetMode, toggle off
    if (this.visionCapture.mode === targetMode) {
      this.visionCapture.stop();
      return 'off';
    }

    try {
      if (targetMode === 'webcam') {
        await this.visionCapture.startWebcam();
      } else if (targetMode === 'screen') {
        await this.visionCapture.startScreenShare();
      }
      return this.visionCapture.mode;
    } catch (err) {
      console.error(`ChatManager: Failed to switch vision mode to ${targetMode}:`, err);
      return 'off';
    }
  }

  setPresentationMode(active) {
    this.presentationMode = Boolean(active);
    if (this.onDebugLog) {
      this.onDebugLog(`Presentation mode ${this.presentationMode ? 'enabled' : 'disabled'} in ChatManager.`);
    }
  }

  sendPresentationCue(cueText) {
    if (!cueText || !cueText.trim()) return;
    if (this.geminiClient && this.geminiClient.isConnected) {
      if (this.conversationManager) {
        this.conversationManager.setState('thinking');
      }
      this.geminiClient.sendClientContent(cueText, true);
      if (this.onDebugLog) {
        this.onDebugLog(`Sent presentation cue to Gemini Live: ${cueText}`);
      }
    }
  }

  sendLanguageSwitchDirective(newLanguage) {
    if (!this.geminiClient || !this.geminiClient.isConnected) return;
    let directive = '';
    if (newLanguage === 'tenglish') {
      directive = '[System Directive: Immediately switch your language to TENGLISH. Follow all Tenglish master instructions completely: use natural Telugu-English code-switching in Romanized script, retain English technical words, attach Telugu verbal/noun inflections, and match conversational register. Speak in Tenglish from now on.]';
    } else {
      directive = '[System Directive: Immediately switch your language to ENGLISH. Converse strictly, naturally, and completely in English for all dialogue, responses, and captions from now on.]';
    }
    this.geminiClient.sendClientContent(directive, true);
    if (this.onDebugLog) {
      this.onDebugLog(`Sent dynamic language switch directive to Gemini Live: ${newLanguage}`);
    }
  }

  /**
   * Immediately interrupts any active conversation and instructs Gemini Live
   * to verbally announce a due reminder or completed scheduled task.
   */
  injectInterruptiveAnnouncement(announcementText, note = '', actionType = 'reminder') {
    if (!announcementText && !note) return false;
    const textToAnnounce = announcementText || note;

    // 1. Immediately halt local audio playback and truncate speech if assistant is speaking
    this.handleLocalInterruption();

    if (this.conversationManager) {
      this.conversationManager.setState('thinking');
    }

    if (this.geminiClient && this.geminiClient.isConnected) {
      const directive = `[URGENT SYSTEM INTERRUPT - SCHEDULED EVENT TRIGGERED]: A scheduled event or reminder has just triggered: "${textToAnnounce}". Stop whatever you were previously discussing and verbally announce this update directly to the user right now in your natural persona and active language. If it was an action that completed (such as a sent email), confirm the completion to the user clearly.`;
      this.geminiClient.sendClientContent(directive, true);
      if (this.onDebugLog) {
        this.onDebugLog(`Dispatched conversational interruption directive: ${textToAnnounce}`);
      }
      return true;
    }
    return false;
  }

  // Handle Tool Calling Integration through ChatManager orchestrator
  async handleToolCall({ id, name, args }) {
    // 1. Determine active execution state for status indicators
    let executionState = 'executing';
    if (name === 'draft_email') {
      executionState = 'drafting_email';
    } else if (name === 'search_emails') {
      executionState = 'searching_inbox';
    } else if (name === 'send_email' || name === 'reply_email') {
      executionState = 'sending_email';
    } else if (name === 'draft_whatsapp_message') {
      executionState = 'drafting_whatsapp';
    } else if (name === 'send_whatsapp_message') {
      executionState = 'sending_whatsapp';
    } else if (['save_core_memory', 'retrieve_memory', 'save_note', 'read_notes', 'read_emails', 'summarize_emails', 'scrape_url', 'summarize_website', 'research_topic', 'news_digest', 'multi_page_research'].includes(name)) {
      executionState = name;
    }

    this.conversationManager.setState(executionState);
    const label = this.toolLabels[name] || `Running ${name}`;

    let logEntry = null;
    if (this.onToolActivityLog) {
      logEntry = this.onToolActivityLog(`⚙️ ${label}...`, 'tool');
    }
    if (this.onToolStart) {
      try { this.onToolStart(name, args); } catch (e) {}
    }

    const toolMeta = this.toolDispatcher ? this.toolDispatcher.metadata[name] : null;
    const requiresConfirmation = toolMeta ? toolMeta.requires_confirmation : this.warningTools.has(name);

    if (requiresConfirmation && this.showConfirmationModal) {
      const confirmed = await this.showConfirmationModal(name, args);
      if (!confirmed) {
        if (logEntry) logEntry.innerText = `⊘ ${label} — cancelled`;
        if (this.geminiClient) {
          this.geminiClient.sendToolResponse(id, name, {
            success: false,
            message: 'Action was cancelled by the user.',
            data: {}
          });
        }
        this.conversationManager.setState('listening');
        return;
      }
    }

    let pollingInterval = null;
    const isResearchTool = ['scrape_url', 'summarize_website', 'research_topic', 'news_digest', 'multi_page_research'].includes(name);
    if (isResearchTool) {
      pollingInterval = setInterval(async () => {
        try {
          const res = await fetch(`${this.toolDispatcher.backendUrl}/research/status`);
          if (res.ok) {
            const data = await res.json();
            if (data.state && data.state !== 'idle') {
              this.conversationManager.setState(data.state);
            }
          }
        } catch (e) {
          console.warn("Error polling research status:", e);
        }
      }, 500);
    }

    let result;
    try {
      if (this.toolDispatcher) {
        result = await this.toolDispatcher.execute(name, args);
      } else {
        throw new Error('Tool dispatcher unavailable');
      }

      if (result.auth_required) {
        if (this.onDebugLog) {
          this.onDebugLog("Gmail account is not connected. Open Settings to connect your Google Account.");
        }
        if (logEntry) {
          logEntry.innerText = `✗ ${label}: Gmail Account not connected.`;
        }
      } else {
        if (logEntry) {
          logEntry.innerText = result.success
            ? `✓ ${label}`
            : `✗ ${label}: ${result.message}`;
        }
      }

      if (result.success && (name === 'send_email' || name === 'reply_email')) {
        this.conversationManager.setState('email_sent');
        // Let the user see "Email Sent" briefly
        await new Promise(resolve => setTimeout(resolve, 1500));
      }

      if (result.success && name === 'send_whatsapp_message') {
        this.conversationManager.setState('whatsapp_sent');
        // Let the user see "WhatsApp Sent" briefly
        await new Promise(resolve => setTimeout(resolve, 1500));
      }

      if (result.success && result.data && result.data.renderCard === true && result.data.cardSpec && this.renderActionCard) {
        this.renderActionCard(result.data.cardSpec);
      }
    } catch (err) {
      result = {
        success: false,
        message: `Execution failed: ${err.message}`,
        data: {}
      };
      if (logEntry) logEntry.innerText = `✗ ${label}: ${err.message}`;
    } finally {
      if (pollingInterval) {
        clearInterval(pollingInterval);
      }
    }

    if (this.onToolEnd) {
      try { this.onToolEnd(name, result); } catch (e) {}
    }

    if (this.geminiClient) {
      this.geminiClient.sendToolResponse(id, name, result);
    }
  }
}
