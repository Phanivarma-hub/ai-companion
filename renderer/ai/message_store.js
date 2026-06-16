const STORAGE_KEY = 'gemini_companion_history';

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

export class MessageStore {
  constructor() {
    this.messages = [];
    this.loadFromStorage();
  }

  loadFromStorage() {
    try {
      const data = storage.getItem(STORAGE_KEY);
      if (data) {
        this.messages = JSON.parse(data);
      } else {
        this.messages = [];
      }
    } catch (e) {
      console.error('Failed to load message history from storage:', e);
      this.messages = [];
    }
  }

  saveToStorage() {
    try {
      storage.setItem(STORAGE_KEY, JSON.stringify(this.messages));
    } catch (e) {
      console.error('Failed to save message history to storage:', e);
    }
  }

  addMessage(role, source, content, id = null) {
    const message = {
      id: id || 'msg_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9),
      role: role, // 'user' | 'assistant'
      source: source, // 'voice' | 'text'
      content: content,
      timestamp: new Date().toISOString()
    };
    this.messages.push(message);
    this.saveToStorage();
    return message;
  }

  updateMessageContent(id, newContent) {
    const msg = this.messages.find(m => m.id === id);
    if (msg) {
      msg.content = newContent;
      this.saveToStorage();
    }
    return msg;
  }

  getMessages() {
    return this.messages;
  }

  clear() {
    this.messages = [];
    this.saveToStorage();
  }
}
