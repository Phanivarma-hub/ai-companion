import { AudioRecorder } from './recorder.js';
import { AudioPlayer } from './player.js';

export class AudioManager {
  constructor(onAudioChunk, onMicAmplitude, onPlaybackVolume) {
    this.audioContext = null;
    this.recorder = new AudioRecorder(onAudioChunk, onMicAmplitude);
    this.player = new AudioPlayer(onPlaybackVolume);
    this.isRecording = false;
  }

  async init() {
    // Instantiate AudioContext on demand (must be triggered by a user gesture)
    if (!this.audioContext) {
      this.audioContext = new (window.AudioContext || window.webkitAudioContext)({
        latencyHint: 'interactive'
      });
    }

    if (this.audioContext.state === 'suspended') {
      await this.audioContext.resume();
    }
  }

  async startRecording() {
    await this.init();
    
    // Start playback receiver
    this.player.start(this.audioContext);

    // Start mic recording
    await this.recorder.start(this.audioContext);
    this.isRecording = true;
  }

  stopRecording() {
    this.recorder.stop();
    this.isRecording = false;
  }

  playAudioChunk(base64Audio) {
    this.player.playChunk(base64Audio);
  }

  stopPlayback() {
    this.player.stop();
  }

  shutdown() {
    this.stopRecording();
    this.player.destroy();
    
    if (this.audioContext) {
      this.audioContext.close();
      this.audioContext = null;
    }
  }
}
