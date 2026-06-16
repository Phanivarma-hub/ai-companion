export class InputBox {
  constructor(textareaEl, sendBtnEl, onSubmitCallback) {
    this.textarea = textareaEl;
    this.sendBtn = sendBtnEl;
    this.onSubmit = onSubmitCallback;

    this.init();
  }

  init() {
    if (!this.textarea) return;

    // Handle key press inside textarea
    this.textarea.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault(); // Stop newline entry
        this.submit();
      }
    });

    // Handle send button click
    if (this.sendBtn) {
      this.sendBtn.addEventListener('click', () => {
        this.submit();
      });
    }

    // Auto-adjust textarea height dynamically (optional but premium feel)
    this.textarea.addEventListener('input', () => {
      this.textarea.style.height = 'auto';
      this.textarea.style.height = (this.textarea.scrollHeight) + 'px';
    });

    this.focus();
  }

  submit() {
    if (!this.textarea) return;

    const val = this.textarea.value.trim();
    if (val) {
      this.onSubmit(val);
      this.textarea.value = '';
      this.textarea.style.height = 'auto'; // Reset size
    }
    this.focus();
  }

  focus() {
    if (this.textarea) {
      this.textarea.focus();
    }
  }

  disable() {
    if (this.textarea) this.textarea.disabled = true;
    if (this.sendBtn) this.sendBtn.disabled = true;
  }

  enable() {
    if (this.textarea) this.textarea.disabled = false;
    if (this.sendBtn) this.sendBtn.disabled = false;
    this.focus();
  }
}
