export class ConversationManager {
  constructor(messageStore, geminiClient, callbacks = {}) {
    this.messageStore = messageStore;
    this.geminiClient = geminiClient;
    this.onStateChange = callbacks.onStateChange || (() => {});
    this.onMessageAdded = callbacks.onMessageAdded || (() => {});
    this.onMessageUpdated = callbacks.onMessageUpdated || (() => {});
    this.onInterrupted = callbacks.onInterrupted || (() => {});

    this.state = 'idle'; // 'idle' | 'listening' | 'transcribing' | 'thinking' | 'executing' | 'speaking'
    this.currentVoiceMessageId = null;
  }

  setState(newState) {
    if (this.state === newState) return;
    this.state = newState;
    this.onStateChange(newState);
  }

  sendTextMessage(text) {
    // 1. Manually trigger local interruption if assistant is speaking
    this.onInterrupted();

    // 2. Add message to store and UI
    const message = this.messageStore.addMessage('user', 'text', text);
    this.onMessageAdded(message, false);

    // 3. Set state to thinking
    this.setState('thinking');

    // 4. Send clientContent turn to Gemini Live WebSocket
    this.processMessage(message);

    // 5. Trigger background memory check
    this.triggerBackgroundMemoryClassification(text);
  }

  sendVoiceMessage(text) {
    // Check if we are finalizing an existing partial voice message
    if (this.currentVoiceMessageId) {
      const msg = this.messageStore.updateMessageContent(this.currentVoiceMessageId, text);
      if (msg) {
        this.onMessageUpdated(msg, false); // Mark as finalized
      }
      this.currentVoiceMessageId = null;
    } else {
      const message = this.messageStore.addMessage('user', 'voice', text);
      this.onMessageAdded(message, false);
    }

    this.setState('thinking');

    // Trigger background memory check
    this.triggerBackgroundMemoryClassification(text);
  }

  triggerBackgroundMemoryClassification(text) {
    if (!text || text.trim() === '') return;
    const headers = { 'Content-Type': 'application/json' };

    fetch('http://127.0.0.1:8000/memory/process-message', {
      method: 'POST',
      headers: headers,
      body: JSON.stringify({ message: text })
    }).then(res => {
      if (res.ok) {
        return res.json();
      }
    }).then(data => {
      if (data && data.saved) {
        console.log(`[*] Background memory saved: ${data.key} = ${data.value}`);
      }
    }).catch(err => {
      console.warn('[!] Background memory classification failed:', err);
    });
  }

  /**
   * Processes input transcription callbacks from the server.
   * Updates partial user transcripts in-place using gray/italic fonts.
   */
  handleInputTranscription(text, isPartial) {
    if (!text || text.trim() === '') return;

    if (this.state !== 'thinking') {
      this.setState('transcribing');
    }

    if (!this.currentVoiceMessageId) {
      const message = this.messageStore.addMessage('user', 'voice', text);
      this.currentVoiceMessageId = message.id;
      this.onMessageAdded(message, true); // true indicates partial/interim representation
    } else {
      const msg = this.messageStore.updateMessageContent(this.currentVoiceMessageId, text);
      if (msg) {
        this.onMessageUpdated(msg, true);
      }
    }

    if (!isPartial) {
      // Finished transcribing, finalize message and change state to thinking
      const textFinal = text;
      this.sendVoiceMessage(textFinal);
    }
  }

  addAssistantResponse(text) {
    const message = this.messageStore.addMessage('assistant', 'text', text);
    this.onMessageAdded(message, false);
  }

  getConversationHistory() {
    return this.messageStore.getMessages();
  }

  processMessage(message) {
    if (message.role === 'user' && message.source === 'text') {
      this.geminiClient.sendClientContent(message.content);
    }
  }
}
