/**
 * Unified Tool Dispatcher - Client Orchestrator
 * Determines whether to execute tools locally on the frontend or remote them to the FastAPI backend.
 * Provides a standardized response structure for Gemini consumption.
 */

// Fallback Tool Metadata System in case backend schemas are unavailable on startup
const LOCAL_TOOL_METADATA = {
  // Filesystem Tools
  "read_directory": { execution: "backend", category: "filesystem", risk: "safe", requires_confirmation: false },
  "read_file":      { execution: "backend", category: "filesystem", risk: "safe", requires_confirmation: false },
  "create_folder":  { execution: "backend", category: "filesystem", risk: "safe", requires_confirmation: false },
  "write_file":     { execution: "backend", category: "filesystem", risk: "warning", requires_confirmation: true },
  "manage_file":    { execution: "backend", category: "filesystem", risk: "warning", requires_confirmation: true },

  // System Control Tools
  "open_app":       { execution: "backend", category: "system", risk: "safe", requires_confirmation: false },
  "close_app":      { execution: "backend", category: "system", risk: "warning", requires_confirmation: true },

  // Web & Media Tools
  "google_search":  { execution: "backend", category: "information", risk: "safe", requires_confirmation: false },
  "get_weather":    { execution: "backend", category: "information", risk: "safe", requires_confirmation: false },
  "play_spotify":   { execution: "backend", category: "media", risk: "safe", requires_confirmation: false },
  "open_map":       { execution: "frontend", category: "navigation", risk: "safe", requires_confirmation: false },
  "get_navigation": { execution: "frontend", category: "navigation", risk: "safe", requires_confirmation: false },

  // Gmail Tools
  "draft_email":    { execution: "backend", category: "gmail", risk: "safe", requires_confirmation: false },
  "send_email":     { execution: "backend", category: "gmail", risk: "warning", requires_confirmation: true },
  "search_emails":  { execution: "backend", category: "gmail", risk: "safe", requires_confirmation: false },
  "read_email":     { execution: "backend", category: "gmail", risk: "safe", requires_confirmation: false },
  "reply_email":    { execution: "backend", category: "gmail", risk: "warning", requires_confirmation: true },

  // WhatsApp Tools
  "draft_whatsapp_message": { execution: "backend", category: "communication", risk: "safe", requires_confirmation: false },
  "send_whatsapp_message":  { execution: "backend", category: "communication", risk: "warning", requires_confirmation: true },

  // Memory Tools
  "save_core_memory":       { execution: "backend", category: "memory", risk: "safe", requires_confirmation: false },
  "retrieve_memory":        { execution: "backend", category: "memory", risk: "safe", requires_confirmation: false },

  // Notes Tools
  "save_note":              { execution: "backend", category: "notes", risk: "safe", requires_confirmation: false },
  "read_notes":             { execution: "backend", category: "notes", risk: "safe", requires_confirmation: false },
  "schedule_reminder":      { execution: "backend", category: "notes", risk: "safe", requires_confirmation: false },
  "get_reminders":          { execution: "backend", category: "notes", risk: "safe", requires_confirmation: false },
  "delete_reminder":        { execution: "backend", category: "notes", risk: "safe", requires_confirmation: false },

  // Gmail Read & Summarize Tools
  "read_emails":            { execution: "backend", category: "gmail", risk: "warning", requires_confirmation: false },
  "summarize_emails":       { execution: "backend", category: "gmail", risk: "warning", requires_confirmation: false },

  // Research Engine Tools
  "scrape_url":             { execution: "backend", category: "research", risk: "safe", requires_confirmation: false },
  "summarize_website":      { execution: "backend", category: "research", risk: "safe", requires_confirmation: false },
  "research_topic":         { execution: "backend", category: "research", risk: "safe", requires_confirmation: false },
  "news_digest":            { execution: "backend", category: "research", risk: "safe", requires_confirmation: false },
  "multi_page_research":    { execution: "backend", category: "research", risk: "safe", requires_confirmation: false },

  // Google Calendar Tools
  "get_calendar_calendars": { execution: "backend", category: "calendar", risk: "safe", requires_confirmation: false },
  "get_calendar_events":    { execution: "backend", category: "calendar", risk: "safe", requires_confirmation: false },
  "create_calendar_event":  { execution: "backend", category: "calendar", risk: "safe", requires_confirmation: false },
  "update_calendar_event":  { execution: "backend", category: "calendar", risk: "safe", requires_confirmation: false },
  "delete_calendar_event":  { execution: "backend", category: "calendar", risk: "safe", requires_confirmation: false },
  "find_free_time":         { execution: "backend", category: "calendar", risk: "safe", requires_confirmation: false },

  // Browser Automation Tools
  "browser_open":           { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false },
  "browser_navigate":       { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false },
  "browser_inspect":        { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false },
  "browser_find":           { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false },
  "browser_click":          { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false },
  "browser_fill":           { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false },
  "browser_type":           { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false },
  "browser_select":         { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false },
  "browser_check":          { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false },
  "browser_uncheck":        { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false },
  "browser_scroll":         { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false },
  "browser_press":          { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false },
  "browser_screenshot":     { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false },
  "browser_extract":        { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false },
  "browser_back":           { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false },
  "browser_auto_fill_form": { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false },
  "browser_submit":         { execution: "backend", category: "browser", risk: "warning", requires_confirmation: true },
  "browser_close":          { execution: "backend", category: "browser", risk: "safe", requires_confirmation: false }
};

export class ToolDispatcher {
  constructor(options = {}) {
    this.backendUrl = options.backendUrl || 'http://127.0.0.1:8000';
    this.metadata = LOCAL_TOOL_METADATA;
  }

  /**
   * Dynamically fetch live schema metadata configurations from the FastAPI backend.
   */
  async syncMetadata() {
    try {
      const response = await fetch(`${this.backendUrl}/schemas`, { method: 'GET' });
      if (response.ok) {
        const data = await response.json();
        if (data.metadata) {
          this.metadata = { ...LOCAL_TOOL_METADATA, ...data.metadata };
          console.log("[*] Dispatcher successfully synced schemas and tool metadata from backend.");
        }
      }
    } catch (e) {
      console.warn("[!] Dispatcher failed to sync live schemas. Falling back to local tool configurations:", e.message);
    }
  }

  /**
   * Main entry point to route and execute a requested tool.
   * @param {string} toolName - Name of the tool function.
   * @param {object} args - Parameter arguments.
   * @returns {Promise<object>} Standardized execution response.
   */
  async execute(toolName, args) {
    const meta = this.metadata[toolName];
    if (!meta) {
      return {
        success: false,
        message: `Execution Denied: Tool '${toolName}' is unregistered in the Unified Dispatcher.`,
        data: {}
      };
    }

    // ─── Case 1: Frontend local tool execution ────────────────────────────
    if (meta.execution === 'frontend') {
      try {
        switch (toolName) {
          case 'open_map': {
            const { openMap } = await import('../web_tools/open_map.js');
            return await openMap(args);
          }
          case 'get_navigation': {
            const { getNavigation } = await import('../web_tools/get_navigation.js');
            return await getNavigation(args);
          }
          default:
            throw new Error(`Frontend tool handler for '${toolName}' is not defined.`);
        }
      } catch (err) {
        return {
          success: false,
          message: `Local execution failure for tool '${toolName}': ${err.message}`,
          data: {}
        };
      }
    }

    // ─── Case 2: Backend sandboxed tool execution (or proxy API calls) ──────
    try {
      const headers = { 'Content-Type': 'application/json' };

      const response = await fetch(`${this.backendUrl}/tool`, {
        method: 'POST',
        headers: headers,
        body: JSON.stringify({ tool: toolName, args })
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Backend HTTP error status ${response.status}: ${errorText}`);
      }

      const result = await response.json();
      return result;

    } catch (err) {
      return {
        success: false,
        message: `Backend execution connection failure: ${err.message}`,
        data: {}
      };
    }
  }
}
