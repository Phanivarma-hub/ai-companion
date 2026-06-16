export class MessageRenderer {
  constructor() {
    if (typeof window.marked === 'undefined') {
      console.warn('marked.js is not loaded. Markdown rendering will fallback to plain text.');
    }
  }

  render(content) {
    if (typeof window.marked !== 'undefined') {
      try {
        // Use marked.parse with basic safety and line breaks enabled
        return window.marked.parse(content, { gfm: true, breaks: true });
      } catch (e) {
        console.error('Markdown compilation error:', e);
        return this.escapeHtml(content);
      }
    }
    // Fallback to plain text escaping
    return this.escapeHtml(content);
  }

  escapeHtml(text) {
    const div = document.createElement('div');
    div.innerText = text;
    return div.innerHTML;
  }
}
