export class StatusIndicator {
  constructor(statusTextEl) {
    this.statusTextEl = statusTextEl;
  }

  updateStatus(state) {
    if (!this.statusTextEl) return;

    let text = '';
    let icon = '';

    switch (state) {
      case 'idle':
        text = 'Meiko is idle';
        icon = '💤';
        break;
      case 'listening':
        text = 'Listening...';
        icon = '🎤';
        break;
      case 'muted':
        text = 'Microphone Muted';
        icon = '🔇';
        break;
      case 'vision_webcam':
        text = 'Webcam Streaming';
        icon = '📷';
        break;
      case 'vision_screen':
        text = 'Screen Sharing';
        icon = '🖥️';
        break;
      case 'transcribing':
        text = 'Transcribing...';
        icon = '📝';
        break;
      case 'thinking':
        text = 'Thinking...';
        icon = '🧠';
        break;
      case 'drafting_email':
        text = 'Drafting Email...';
        icon = '📧';
        break;
      case 'connecting_gmail':
        text = 'Connecting Gmail...';
        icon = '🔑';
        break;
      case 'searching_inbox':
        text = 'Searching Inbox...';
        icon = '🔍';
        break;
      case 'sending_email':
        text = 'Sending Email...';
        icon = '✉️';
        break;
      case 'email_sent':
        text = 'Email Sent';
        icon = '✓';
        break;
      case 'drafting_whatsapp':
        text = 'Drafting WhatsApp...';
        icon = '💬';
        break;
      case 'sending_whatsapp':
        text = 'Sending WhatsApp...';
        icon = '💬';
        break;
      case 'whatsapp_sent':
        text = 'WhatsApp Sent';
        icon = '✓';
        break;
      case 'save_core_memory':
        text = 'Saving Memory...';
        icon = '💾';
        break;
      case 'retrieve_memory':
        text = 'Retrieving Memory...';
        icon = '📥';
        break;
      case 'save_note':
        text = 'Saving Note...';
        icon = '📝';
        break;
      case 'read_notes':
        text = 'Reading Notes...';
        icon = '📖';
        break;
      case 'schedule_reminder':
        text = 'Scheduling Reminder...';
        icon = '⏰';
        break;
      case 'get_reminders':
        text = 'Fetching Reminders...';
        icon = '📋';
        break;
      case 'delete_reminder':
        text = 'Cancelling Reminder...';
        icon = '🗑️';
        break;
      case 'read_emails':
        text = 'Reading Emails...';
        icon = '📧';
        break;
      case 'summarize_emails':
        text = 'Summarizing Inbox...';
        icon = '📬';
        break;
      case 'scrape_url':
        text = 'Scraping Webpage...';
        icon = '🌐';
        break;
      case 'summarize_website':
        text = 'Summarizing Page...';
        icon = '📄';
        break;
      case 'research_topic':
        text = 'Researching Topic...';
        icon = '🔍';
        break;
      case 'news_digest':
        text = 'Gathering News...';
        icon = '📰';
        break;
      case 'multi_page_research':
        text = 'Deep Researching...';
        icon = '📚';
        break;
      case '🔍 Searching Web...':
        text = 'Searching Web...';
        icon = '🔍';
        break;
      case '🌐 Scraping Sources...':
        text = 'Scraping Sources...';
        icon = '🌐';
        break;
      case '🧹 Cleaning Content...':
        text = 'Cleaning Content...';
        icon = '🧹';
        break;
      case '📊 Ranking Sources...':
        text = 'Ranking Sources...';
        icon = '📊';
        break;
      case '🧠 Generating Report...':
        text = 'Generating Report...';
        icon = '🧠';
        break;
      case '📰 Building News Digest...':
        text = 'Building News Digest...';
        icon = '📰';
        break;
      case '💾 Using Cached Research...':
        text = 'Using Cached Research...';
        icon = '💾';
        break;
      case 'executing':
        text = 'Executing Tool...';
        icon = '🛠';
        break;
      case 'speaking':
        text = 'Speaking...';
        icon = '🗣';
        break;
      case 'connecting':
        text = 'Connecting to Meiko...';
        icon = '⚡';
        break;
      case 'presenting':
        text = `Presenting — Step ${this.presentationStep || '?'}`;
        icon = '📊';
        break;
      case 'presenting_transition':
        text = 'Transitioning...';
        icon = '🎬';
        break;
      case 'qa_mode':
        text = 'Q&A Mode — Ask me anything!';
        icon = '🎤';
        break;
      case 'demo_running':
        text = 'Running live demo...';
        icon = '🚀';
        break;
      default:
        text = 'Click "Start Session" to begin';
        icon = '✦';
        break;
    }

    this.statusTextEl.innerHTML = `<span class="status-icon">${icon}</span> ${text}`;
  }

  setPresentationStep(stepIndex, totalSteps) {
    this.presentationStep = `${stepIndex + 1} of ${totalSteps}`;
  }
}
