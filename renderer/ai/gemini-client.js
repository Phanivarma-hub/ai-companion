import { CONFIG } from '../config/settings.js';

// Tool schemas matching the Gemini Live API functionDeclaration format
// These mirror the GEMINI_TOOL_SCHEMAS registered in the backend tool_registry.py
const TOOL_DECLARATIONS = [
  {
    name: "open_app",
    description: "Open a desktop application from the allowed list: chrome, edge, firefox, vscode, cursor, pycharm, cmd, powershell, windows_terminal, explorer, notepad, notepad++, discord, spotify, vlc, obsidian, steam, task_manager, calculator, paint.",
    parameters: {
      type: "object",
      properties: {
        app_name: { type: "string", description: "The name of the application to open (e.g. chrome, edge, firefox, vscode, cursor, pycharm, cmd, powershell, windows_terminal, explorer, notepad, notepad++, discord, spotify, vlc, obsidian, steam, task_manager, calculator, paint)" }
      },
      required: ["app_name"]
    }
  },
  {
    name: "close_app",
    description: "Terminate a running instance of any allowed application safely (chrome, edge, firefox, vscode, cursor, pycharm, cmd, powershell, windows_terminal, explorer, notepad, notepad++, discord, spotify, vlc, obsidian, steam, task_manager, calculator, paint).",
    parameters: {
      type: "object",
      properties: {
        app_name: { type: "string", description: "The name of the application to close (e.g. chrome, edge, firefox, vscode, cursor, pycharm, cmd, powershell, windows_terminal, explorer, notepad, notepad++, discord, spotify, vlc, obsidian, steam, task_manager, calculator, paint)" }
      },
      required: ["app_name"]
    }
  },
  {
    name: "read_directory",
    description: "List files and directories inside the sandbox workspace.",
    parameters: {
      type: "object",
      properties: {
        path: { type: "string", description: "The folder path relative to workspace root (defaults to '.')" }
      }
    }
  },
  {
    name: "create_folder",
    description: "Create a new folder or nested directory tree inside the sandbox workspace.",
    parameters: {
      type: "object",
      properties: {
        path: { type: "string", description: "The folder path to create relative to workspace root" }
      },
      required: ["path"]
    }
  },
  {
    name: "read_file",
    description: "Read text content of a UTF-8 encoded file within the sandbox workspace (fails for binaries or files >1MB).",
    parameters: {
      type: "object",
      properties: {
        path: { type: "string", description: "The file path to read relative to workspace root" }
      },
      required: ["path"]
    }
  },
  {
    name: "write_file",
    description: "Write or append text content to a file inside the sandbox workspace.",
    parameters: {
      type: "object",
      properties: {
        path: { type: "string", description: "The file path to write relative to workspace root" },
        content: { type: "string", description: "The text content to write into the file" },
        append: { type: "boolean", description: "Whether to append to the file instead of overwriting" }
      },
      required: ["path", "content"]
    }
  },
  {
    name: "manage_file",
    description: "Perform file management: copy, move, or delete a file or directory in the sandbox workspace.",
    parameters: {
      type: "object",
      properties: {
        operation: { type: "string", description: "The operation to perform: 'copy', 'move', or 'delete'" },
        source: { type: "string", description: "The source file or folder path relative to workspace" },
        destination: { type: "string", description: "The destination path relative to workspace (required for copy and move)" }
      },
      required: ["operation", "source"]
    }
  },
  {
    name: "google_search",
    description: "Search the internet for real-time information and top search result snippets.",
    parameters: {
      type: "object",
      properties: {
        query: { type: "string", description: "The internet search query to execute" }
      },
      required: ["query"]
    }
  },
  {
    name: "get_weather",
    description: "Get real-time weather conditions for a specified location (temperature, condition description, humidity, and wind).",
    parameters: {
      type: "object",
      properties: {
        location: { type: "string", description: "The location/city to retrieve weather for (e.g. 'New York', 'Tokyo, JP')" }
      },
      required: ["location"]
    }
  },
  {
    name: "open_map",
    description: "Open an interactive Google Map for a given location.",
    parameters: {
      type: "object",
      properties: {
        location: { type: "string", description: "The location to search and display on the map" }
      },
      required: ["location"]
    }
  },
  {
    name: "get_navigation",
    description: "Open real-time Google Maps directions/navigation for a target destination.",
    parameters: {
      type: "object",
      properties: {
        destination: { type: "string", description: "The destination address or place name to navigate to" }
      },
      required: ["destination"]
    }
  },
  {
    name: "play_spotify",
    description: "Open and search/play a song, artist, or playlist directly in the native Spotify desktop application.",
    parameters: {
      type: "object",
      properties: {
        query: { type: "string", description: "The music search query (e.g. song title, artist, playlist name)" }
      },
      required: ["query"]
    }
  },
  {
    name: "draft_email",
    description: "Generate an email draft/preview based on recipient, purpose, and tone. Does NOT send.",
    parameters: {
      type: "object",
      properties: {
        recipient: { type: "string", description: "The email address of the recipient." },
        subject: { type: "string", description: "Optional email subject. If missing, it will be automatically generated." },
        purpose: { type: "string", description: "The goal or purpose of the email (e.g. extension request, meeting schedule)." },
        tone: { type: "string", description: "The tone of the email: formal, casual, friendly, or urgent." }
      },
      required: ["recipient", "purpose", "tone"]
    }
  },
  {
    name: "send_email",
    description: "Send a new email to a recipient with a subject and body.",
    parameters: {
      type: "object",
      properties: {
        recipient: { type: "string", description: "The email address of the recipient." },
        subject: { type: "string", description: "The subject of the email." },
        body: { type: "string", description: "The main content/body of the email." }
      },
      required: ["recipient", "subject", "body"]
    }
  },
  {
    name: "search_emails",
    description: "Search inbox messages matching a search query (e.g. 'unread emails', 'from professor').",
    parameters: {
      type: "object",
      properties: {
        query: { type: "string", description: "The Gmail search query (e.g. 'from:amazon', 'is:unread', 'subject:urgent')." }
      },
      required: ["query"]
    }
  },
  {
    name: "read_email",
    description: "Read text content and headers of a specific email message using message ID.",
    parameters: {
      type: "object",
      properties: {
        message_id: { type: "string", description: "The unique message ID of the email." }
      },
      required: ["message_id"]
    }
  },
  {
    name: "reply_email",
    description: "Send a reply to an existing email thread using the message ID.",
    parameters: {
      type: "object",
      properties: {
        message_id: { type: "string", description: "The message ID of the email to reply to." },
        reply_text: { type: "string", description: "The text content of the reply." }
      },
      required: ["message_id", "reply_text"]
    }
  },
  {
    name: "draft_whatsapp_message",
    description: "Create a WhatsApp message draft.",
    parameters: {
      type: "object",
      properties: {
        contact: { type: "string", description: "The contact name or alias (e.g. Mom, Dad, Rahul) to send the message to." },
        purpose: { type: "string", description: "The message purpose or content to draft." }
      },
      required: ["contact", "purpose"]
    }
  },
  {
    name: "send_whatsapp_message",
    description: "Send a WhatsApp message to a contact.",
    parameters: {
      type: "object",
      properties: {
        contact: { type: "string", description: "The contact name or alias to send the message to." },
        message: { type: "string", description: "The exact message text to send." }
      },
      required: ["contact", "message"]
    }
  },
  {
    name: "save_core_memory",
    description: "Save long-term memory",
    parameters: {
      type: "object",
      properties: {
        category: { type: "string", description: "The memory category (e.g. preference, project, goal, identity, habit, fact)" },
        key: { type: "string", description: "The key of the memory (e.g. favorite_language, career_goal)" },
        value: { type: "string", description: "The content/value of the memory" }
      },
      required: ["category", "key", "value"]
    }
  },
  {
    name: "retrieve_memory",
    description: "Retrieve stored memories",
    parameters: {
      type: "object",
      properties: {
        query: { type: "string", description: "The query to search memories (leave empty to retrieve all)" }
      }
    }
  },
  {
    name: "save_note",
    description: "Save a markdown note",
    parameters: {
      type: "object",
      properties: {
        title: { type: "string", description: "The title of the note" },
        content: { type: "string", description: "The markdown content of the note" }
      },
      required: ["title", "content"]
    }
  },
  {
    name: "read_notes",
    description: "Read and search notes",
    parameters: {
      type: "object",
      properties: {
        query: { type: "string", description: "Optional search term to filter notes" }
      }
    }
  },
  {
    name: "schedule_reminder",
    description: "Schedule a reminder. The time must be an absolute ISO 8601 formatted datetime (e.g. YYYY-MM-DDTHH:MM:SS) resolved using the current system time provided in the instructions.",
    parameters: {
      type: "object",
      properties: {
        datetime: { type: "string", description: "The absolute target date and time in ISO 8601 format (YYYY-MM-DDTHH:MM:SS) when the reminder should trigger." },
        note: { type: "string", description: "The reminder note message." }
      },
      required: ["datetime", "note"]
    }
  },
  {
    name: "get_reminders",
    description: "List all active, scheduled reminders.",
    parameters: {
      type: "object",
      properties: {}
    }
  },
  {
    name: "delete_reminder",
    description: "Delete or cancel a scheduled reminder by its ID.",
    parameters: {
      type: "object",
      properties: {
        id: { type: "string", description: "The ID of the reminder to delete." }
      },
      required: ["id"]
    }
  },
  {
    name: "read_emails",
    description: "Read emails from Gmail",
    parameters: {
      type: "object",
      properties: {
        limit: { type: "integer", description: "Maximum number of emails to retrieve (default 10)" }
      }
    }
  },
  {
    name: "summarize_emails",
    description: "Summarize unread emails",
    parameters: {
      type: "object",
      properties: {
        limit: { type: "integer", description: "Maximum number of emails to summarize" }
      }
    }
  },
  {
    name: "scrape_url",
    description: "Read and scrape the clean raw text content of a webpage.",
    parameters: {
      type: "object",
      properties: {
        url: { type: "string", description: "The webpage URL to scrape" }
      },
      required: ["url"]
    }
  },
  {
    name: "summarize_website",
    description: "Fetch and generate a concise summary of a webpage content.",
    parameters: {
      type: "object",
      properties: {
        url: { type: "string", description: "The webpage URL to summarize" }
      },
      required: ["url"]
    }
  },
  {
    name: "research_topic",
    description: "Perform structured, multi-source web research on a specific topic.",
    parameters: {
      type: "object",
      properties: {
        topic: { type: "string", description: "The research query or topic description" },
        sources: { type: "integer", description: "The maximum number of web sources to crawl (default 10)" }
      },
      required: ["topic"]
    }
  },
  {
    name: "news_digest",
    description: "Gather the latest headlines and curate a Daily News Digest report for a topic.",
    parameters: {
      type: "object",
      properties: {
        topic: { type: "string", description: "The news topic (e.g. 'Cybersecurity News', 'AI technology')" },
        period: { type: "string", description: "The news age threshold (default '24h')" }
      },
      required: ["topic"]
    }
  },
  {
    name: "multi_page_research",
    description: "Perform deep research across a large number of web sources (up to 20).",
    parameters: {
      type: "object",
      properties: {
        topic: { type: "string", description: "The deep research topic query" },
        max_sources: { type: "integer", description: "The maximum number of web sources to crawl (default 20)" }
      },
      required: ["topic"]
    }
  }
];

export class GeminiClient {
  constructor(options = {}) {
    this.apiKey = options.apiKey || '';
    this.model = options.model || CONFIG.DEFAULT_MODEL;
    this.voiceName = options.voiceName || CONFIG.DEFAULT_VOICE;
    this.systemInstruction = options.systemInstruction || '';

    // Callbacks
    this.onAudioResponse = options.onAudioResponse || (() => {});
    this.onTextResponse = options.onTextResponse || (() => {});
    this.onInputTranscription = options.onInputTranscription || (() => {});
    this.onInterrupted = options.onInterrupted || (() => {});
    this.onTurnComplete = options.onTurnComplete || (() => {});
    this.onStatusChange = options.onStatusChange || (() => {});
    this.onError = options.onError || (() => {});
    this.onAudioSent = options.onAudioSent || (() => {});
    this.onVideoSent = options.onVideoSent || (() => {});
    this.onDebug = options.onDebug || (() => {});
    // Called when Gemini requests a tool execution — handled in app.js
    this.onToolCall = options.onToolCall || (() => {});

    this.ws = null;
    this.isConnected = false;
    this.lastChunkLogTime = 0;
    this.lastVideoLogTime = 0;

    // Fallback/Retry states
    this.setupCompleteReceived = false;
    this.currentModelAttempt = this.model;
    this.fallbackAttempted = false;
    this.isRetrying = false;
  }

  connect() {
    this.setupCompleteReceived = false;
    this.fallbackAttempted = false;
    this.isRetrying = false;
    this.currentModelAttempt = this.model;
    this.connectWithModel(this.currentModelAttempt);
  }

  connectWithModel(model) {
    if (this.isConnected) return;

    if (!this.apiKey) {
      this.onError('API Key is missing. Please provide a valid Gemini API Key.');
      return;
    }

    this.onStatusChange('connecting');
    this.onDebug(`Initiating WebSocket connection using model: ${model}...`);
    const url = `${CONFIG.WS_ENDPOINT}?key=${this.apiKey}`;

    try {
      this.ws = new WebSocket(url);

      this.ws.onopen = () => {
        this.isConnected = true;
        this.onStatusChange('connected');
        this.onDebug(`WebSocket opened for model ${model}. Negotiating session setup...`);
        console.log(`WebSocket connected to Gemini Live API with model ${model}.`);
        this.sendSetup(model);
      };

      this.ws.onmessage = async (event) => {
        await this.handleMessage(event);
      };

      this.ws.onerror = (event) => {
        console.error('WebSocket Error:', event);
        this.onDebug("WebSocket connection encountered an error.");
      };

      this.ws.onclose = (event) => {
        this.isConnected = false;

        // Fallback recovery check:
        // WebSocket closes or errors out if the model setup fails or endpoint is invalid
        if (!this.setupCompleteReceived && !this.fallbackAttempted) {
          if (model.includes('gemini-live-2.5-flash-native-audio')) {
            this.fallbackAttempted = true;
            this.currentModelAttempt = 'models/gemini-3.1-flash-live-preview';
            this.onDebug(`Primary model setup failed. Retrying with fallback: ${this.currentModelAttempt}`);
            this.isRetrying = true;
            setTimeout(() => {
              this.connectWithModel(this.currentModelAttempt);
            }, 500);
            return;
          } else if (model.includes('gemini-3.1-flash-live-preview')) {
            this.fallbackAttempted = true;
            this.currentModelAttempt = 'models/gemini-live-2.5-flash-native-audio';
            this.onDebug(`Primary model setup failed. Retrying with fallback: ${this.currentModelAttempt}`);
            this.isRetrying = true;
            setTimeout(() => {
              this.connectWithModel(this.currentModelAttempt);
            }, 500);
            return;
          }
        }

        this.onStatusChange('disconnected');
        this.onDebug(`WebSocket connection closed. Code: ${event.code}, Reason: ${event.reason || 'None'}`);
        console.log('WebSocket closed:', event.code, event.reason);

        // If it's a real disconnect and we are not in the middle of retrying, notify client
        if (!this.isRetrying) {
          this.onError('Session closed. Connection failed.');
        }
      };

    } catch (e) {
      console.error('Failed to create WebSocket:', e);
      this.onDebug(`Failed to instantiate WebSocket: ${e.message}`);
      if (!this.isRetrying) {
        this.onError('Failed to connect to API.');
      }
    }
  }

  disconnect() {
    this.isRetrying = false;
    if (this.ws) {
      this.ws.onopen = null;
      this.ws.onmessage = null;
      this.ws.onerror = null;
      this.ws.onclose = null;
      this.ws.close();
      this.ws = null;
    }
    this.isConnected = false;
    this.onStatusChange('disconnected');
  }

  sendSetup(model) {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return;

    const formattedModel = model.startsWith('models/') ? model : `models/${model}`;

    const setupMessage = {
      setup: {
        model: formattedModel,
        generationConfig: {
          responseModalities: ['AUDIO'],
          temperature: 0.7,
          speechConfig: {
            voiceConfig: {
              prebuiltVoiceConfig: {
                voiceName: this.voiceName
              }
            }
          }
        },
        inputAudioTranscription: {},
        outputAudioTranscription: {},
        // Declare all available tools for Gemini function calling
        tools: [
          { functionDeclarations: TOOL_DECLARATIONS }
        ]
      }
    };

    // Inject system instructions if available
    if (this.systemInstruction) {
      setupMessage.setup.systemInstruction = {
        parts: [{ text: this.systemInstruction }]
      };
    }

    this.onDebug(`Sending setup config for model: ${formattedModel}, voice: ${this.voiceName}, tools: ${TOOL_DECLARATIONS.length} registered.`);
    console.log('Sending setup configuration to Gemini Live API:', setupMessage);
    this.ws.send(JSON.stringify(setupMessage));
  }

  sendAudioChunk(base64PCM) {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return;

    const audioMessage = {
      realtimeInput: {
        audio: {
          mimeType: 'audio/pcm;rate=16000',
          data: base64PCM
        }
      }
    };

    this.ws.send(JSON.stringify(audioMessage));

    // Log once every 2.5 seconds to avoid UI lag
    if (!this.lastChunkLogTime || Date.now() - this.lastChunkLogTime > 2500) {
      this.onDebug(`Streaming microphone audio chunks... (base64 size: ${base64PCM.length} bytes)`);
      this.lastChunkLogTime = Date.now();
    }

    this.onAudioSent();
  }

  /**
   * Sends a JPEG video frame (webcam or screen share) to the Gemini Live session.
   * Uses the realtimeInput mediaChunks envelope.
   * @param {string} base64JPEG - The base64-encoded JPEG image frame.
   */
  sendVideoFrame(base64JPEG) {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return;

    const videoMessage = {
      realtimeInput: {
        video: {
          mimeType: 'image/jpeg',
          data: base64JPEG
        }
      }
    };

    this.ws.send(JSON.stringify(videoMessage));

    // Log once every 5 seconds to keep debug console clean
    if (!this.lastVideoLogTime || Date.now() - this.lastVideoLogTime > 5000) {
      this.onDebug(`Streaming vision frame... (base64 size: ${base64JPEG.length} bytes)`);
      this.lastVideoLogTime = Date.now();
    }

    this.onVideoSent();
  }

  /**
   * Signals to the Gemini Live API that user audio streaming has stopped or paused.
   * Flushes any cached audio on the server side so the model processes speech immediately.
   */
  sendAudioStreamEnd() {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return;

    const endMessage = {
      realtimeInput: {
        audioStreamEnd: true
      }
    };

    this.onDebug('Sending audioStreamEnd signal to commit audio buffer.');
    console.log('Sending audioStreamEnd to Gemini Live API:', endMessage);
    this.ws.send(JSON.stringify(endMessage));
  }

  /**
   * Sends a client content message (text turn) to the session.
   * @param {string} text - The user typed text.
   * @param {boolean} turnComplete - Defaults to true.
   */
  sendClientContent(text, turnComplete = true) {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      this.onDebug(`Cannot send client content — WebSocket not open.`);
      return;
    }

    const clientContentMessage = {
      clientContent: {
        turns: [
          {
            role: 'user',
            parts: [
              {
                text: text
              }
            ]
          }
        ],
        turnComplete: turnComplete
      }
    };

    this.onDebug(`Sending client text turn: "${text}"`);
    console.log('Sending clientContent:', clientContentMessage);
    this.ws.send(JSON.stringify(clientContentMessage));
  }

  /**
   * Sends a tool execution result back to Gemini so it can continue the conversation.
   * @param {string} toolCallId - The ID provided by Gemini in the toolCall message.
   * @param {string} toolName - The name of the tool that was called.
   * @param {object} result - The JSON result returned by the FastAPI backend.
   */
  sendToolResponse(toolCallId, toolName, result) {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      this.onDebug(`Cannot send tool response — WebSocket not open.`);
      return;
    }

    const toolResponseMessage = {
      toolResponse: {
        functionResponses: [
          {
            id: toolCallId,
            name: toolName,
            response: { output: result }
          }
        ]
      }
    };

    this.onDebug(`Sending tool response for '${toolName}' (id: ${toolCallId}) back to Gemini.`);
    console.log('Sending tool response:', toolResponseMessage);
    this.ws.send(JSON.stringify(toolResponseMessage));
  }

  async handleMessage(event) {
    let messageText;

    if (event.data instanceof Blob) {
      try {
        messageText = await event.data.text();
      } catch (err) {
        this.onDebug(`Error reading Blob message: ${err.message}`);
        console.error('Failed to read Blob from server:', err);
        return;
      }
    } else if (typeof event.data === 'string') {
      messageText = event.data;
    } else {
      this.onDebug(`Received unsupported WebSocket message type: ${typeof event.data}`);
      return;
    }

    try {
      const response = JSON.parse(messageText);

      // Connection handshake acknowledgment
      if (response.setupComplete) {
        this.setupCompleteReceived = true;
        this.isRetrying = false;
        this.onDebug("Session initialization complete (setupComplete received). Companion ready with tools!");
        return;
      }

      // Handle server input transcription of user audio input (both root and nested under serverContent)
      let inputTx = response.inputTranscription;
      if (response.serverContent && response.serverContent.inputTranscription) {
        inputTx = response.serverContent.inputTranscription;
      }
      if (inputTx) {
        const { text, partial } = inputTx;
        this.onDebug(`Received input transcription (partial: ${partial}): "${text}"`);
        this.onInputTranscription(text, partial);
      }

      // Handle server output transcription of AI's voice (both root and nested under serverContent)
      let outputTx = response.outputAudioTranscription;
      if (response.serverContent && response.serverContent.outputTranscription) {
        outputTx = response.serverContent.outputTranscription;
      }
      if (outputTx && outputTx.text) {
        this.onTextResponse(outputTx.text, 'voice');
      }

      // Handle Gemini function/tool call request
      if (response.toolCall) {
        const { functionCalls } = response.toolCall;
        if (functionCalls && functionCalls.length > 0) {
          for (const call of functionCalls) {
            this.onDebug(`Gemini requested tool: '${call.name}' (id: ${call.id}) args: ${JSON.stringify(call.args)}`);
            // Dispatch to app.js via callback — app.js handles confirmation + backend fetch
            this.onToolCall({
              id: call.id,
              name: call.name,
              args: call.args || {}
            });
          }
        }
        return;
      }

      if (response.serverContent) {
        const { interrupted, turnComplete, modelTurn } = response.serverContent;

        // 1. Interruption signal
        if (interrupted) {
          this.onDebug("Server event: Response generation interrupted.");
          console.log('Server reports: Interrupted by user.');
          this.onInterrupted();
          return;
        }

        // 2. Incoming content chunks (Audio & Text)
        if (modelTurn && modelTurn.parts) {
          let audioChunks = 0;
          let textChars = 0;

          modelTurn.parts.forEach(part => {
            if (part.inlineData && part.inlineData.mimeType.startsWith('audio/')) {
              audioChunks++;
              this.onAudioResponse(part.inlineData.data);
            }
            if (part.text) {
              if (part.thought === true || part.thinking === true) {
                return;
              }
              textChars += part.text.length;
              this.onTextResponse(part.text, 'text');
            }
          });

          if (audioChunks > 0 || textChars > 0) {
            this.onDebug(`Received server response: ${audioChunks} audio frame(s), ${textChars} transcript characters.`);
          }
        }

        // 3. Turn complete
        if (turnComplete) {
          this.onDebug("Server event: Turn complete. Meiko finished speaking.");
          this.onTurnComplete();
        }
      } else {
        const keys = Object.keys(response);
        // Avoid spamming log outputs for known fields outside serverContent
        if (!keys.includes('inputTranscription') && !keys.includes('setupComplete') && !keys.includes('outputAudioTranscription')) {
          this.onDebug(`Received server message with keys: [${keys.join(', ')}]`);
        }
      }
    } catch (error) {
      this.onDebug(`Error parsing server message: ${error.message}`);
      console.error('Failed to parse WebSocket message:', error);
    }
  }
}
