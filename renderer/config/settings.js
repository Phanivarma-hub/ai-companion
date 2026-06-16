export const CONFIG = {
  // Direct Gemini Live API WebSocket endpoint (using v1beta for API Key auth)
  WS_ENDPOINT: 'wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent',
  DEFAULT_MODEL: 'models/gemini-live-2.5-flash-native-audio',
  DEFAULT_VOICE: 'Aoede', // Supported: 'Aoede', 'Puck'
  
  // Audio configuration
  AUDIO: {
    INPUT_SAMPLE_RATE: 16000,
    OUTPUT_SAMPLE_RATE: 24000, // Gemini voice output is typically 24kHz PCM
    CHANNELS: 1
  },

  // Storage keys
  STORAGE_KEYS: {
    API_KEY: 'gemini_companion_api_key',
    SELECTED_VOICE: 'gemini_companion_voice',
    SELECTED_MODEL: 'gemini_companion_model',
    MEMORY: 'gemini_companion_memory'
  }
};
