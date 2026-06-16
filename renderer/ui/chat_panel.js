import { MessageRenderer } from './message_renderer.js';

export class ChatPanel {
  constructor(containerEl) {
    this.container = containerEl;
    this.renderer = new MessageRenderer();
    this.settings = {
      showCaptions: true,
      speakResponses: true,
      autoScroll: true,
      showTimestamps: true
    };
  }

  setSettings(settings) {
    this.settings = settings;
    this.applySettingsClasses();
  }

  applySettingsClasses() {
    if (!this.container) return;
    
    // Toggle class to hide/show timestamps in CSS
    if (this.settings.showTimestamps) {
      this.container.classList.add('show-timestamps');
    } else {
      this.container.classList.remove('show-timestamps');
    }

    // Toggle class to hide/show captions in CSS
    if (this.settings.showCaptions) {
      this.container.classList.add('show-captions');
    } else {
      this.container.classList.remove('show-captions');
    }
  }

  renderMessage(message, isPartial = false) {
    if (!this.container) return;

    // Check if element already exists
    let wrapper = this.container.querySelector(`[data-msg-id="${message.id}"]`);
    if (wrapper) {
      this.updateMessage(message, isPartial);
      return;
    }

    // Create wrapper
    wrapper = document.createElement('div');
    wrapper.className = `message-bubble-wrapper ${message.role}-wrapper`;
    wrapper.setAttribute('data-msg-id', message.id);

    // Create bubble
    const bubble = document.createElement('div');
    bubble.className = `message-bubble ${message.role}-bubble ${message.source}-source`;
    if (isPartial) {
      bubble.classList.add('partial');
    }

    // Source Indicator
    const indicator = document.createElement('span');
    indicator.className = 'message-source-indicator';
    indicator.textContent = message.source === 'voice' ? '🎤' : '⌨️';
    bubble.appendChild(indicator);

    // Message Content Area
    const content = document.createElement('div');
    content.className = 'message-content';
    content.innerHTML = this.renderer.render(message.content);
    bubble.appendChild(content);

    // Timestamp
    const timeSpan = document.createElement('span');
    timeSpan.className = 'message-timestamp';
    timeSpan.textContent = this.formatTime(message.timestamp);
    bubble.appendChild(timeSpan);

    wrapper.appendChild(bubble);
    this.container.appendChild(wrapper);

    this.scrollToBottom();
  }

  updateMessage(message, isPartial = false) {
    if (!this.container) return;

    const wrapper = this.container.querySelector(`[data-msg-id="${message.id}"]`);
    if (!wrapper) {
      this.renderMessage(message, isPartial);
      return;
    }

    const bubble = wrapper.querySelector('.message-bubble');
    if (bubble) {
      if (isPartial) {
        bubble.classList.add('partial');
      } else {
        bubble.classList.remove('partial');
      }

      // Update content
      const content = bubble.querySelector('.message-content');
      if (content) {
        content.innerHTML = this.renderer.render(message.content);
      }

      // Update timestamp if it wasn't set correctly
      const timeSpan = bubble.querySelector('.message-timestamp');
      if (timeSpan && !timeSpan.textContent) {
        timeSpan.textContent = this.formatTime(message.timestamp);
      }
    }

    this.scrollToBottom();
  }

  scrollToBottom() {
    if (this.settings.autoScroll && this.container) {
      // Small timeout to ensure browser has completed layout reflow
      setTimeout(() => {
        this.container.scrollTop = this.container.scrollHeight;
      }, 50);
    }
  }

  formatTime(isoString) {
    try {
      const d = new Date(isoString);
      return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    } catch (e) {
      return '';
    }
  }

  clear() {
    if (this.container) {
      this.container.innerHTML = '';
    }
  }
}
