export class AudioPlayer {
  constructor(onPlaybackVolumeChange) {
    this.onPlaybackVolumeChange = onPlaybackVolumeChange;
    this.audioContext = null;
    this.nextStartTime = 0;
    this.activeSources = [];
    this.analyser = null;
    this.analyserInterval = null;
  }

  start(audioContext) {
    this.audioContext = audioContext;
    this.nextStartTime = this.audioContext.currentTime;

    // Create an AnalyserNode to monitor playout amplitude for waveforms
    this.analyser = this.audioContext.createAnalyser();
    this.analyser.fftSize = 256;
    this.analyser.connect(this.audioContext.destination);

    // Periodically update playback volume to UI
    if (this.onPlaybackVolumeChange) {
      const bufferLength = this.analyser.frequencyBinCount;
      const dataArray = new Uint8Array(bufferLength);
      
      this.analyserInterval = setInterval(() => {
        if (!this.analyser) return;
        this.analyser.getByteTimeDomainData(dataArray);
        
        // Calculate root-mean-square (RMS)
        let sum = 0;
        for (let i = 0; i < bufferLength; i++) {
          const val = (dataArray[i] - 128) / 128;
          sum += val * val;
        }
        const rms = Math.sqrt(sum / bufferLength);
        this.onPlaybackVolumeChange(rms);
      }, 30);
    }
  }

  playChunk(base64Audio) {
    if (!this.audioContext) return;

    try {
      // 1. Decode base64 to ArrayBuffer
      const arrayBuffer = this.base64ToArrayBuffer(base64Audio);
      const int16Array = new Int16Array(arrayBuffer);
      const sampleCount = int16Array.length;

      if (sampleCount === 0) return;

      // 2. Convert 16-bit Int16 PCM to Float32 array [-1.0, 1.0]
      const float32Array = new Float32Array(sampleCount);
      for (let i = 0; i < sampleCount; i++) {
        float32Array[i] = int16Array[i] / 32768.0;
      }

      // 3. Create AudioBuffer (Gemini voice output is 24kHz mono PCM)
      const audioBuffer = this.audioContext.createBuffer(
        1, 
        sampleCount, 
        24000 // Gemini default audio output sample rate
      );
      audioBuffer.getChannelData(0).set(float32Array);

      // 4. Create Source Node
      const source = this.audioContext.createBufferSource();
      source.buffer = audioBuffer;
      source.connect(this.analyser);

      // 5. Schedule playout
      const currentTime = this.audioContext.currentTime;
      // If the schedule timeline fell behind the current time, sync it up
      if (this.nextStartTime < currentTime) {
        this.nextStartTime = currentTime;
      }

      const playTime = this.nextStartTime;
      source.start(playTime);

      // Keep track of active source to allow interruptions
      this.activeSources.push(source);
      
      // Update next start time
      this.nextStartTime += audioBuffer.duration;

      // Cleanup source tracking after it finishes playing
      source.onended = () => {
        const index = this.activeSources.indexOf(source);
        if (index > -1) {
          this.activeSources.splice(index, 1);
        }
      };

    } catch (error) {
      console.error('Error playing audio chunk:', error);
    }
  }

  stop() {
    // Stop all playing or scheduled sources (interruption)
    this.activeSources.forEach(source => {
      try {
        source.stop();
      } catch (e) {
        // Source might have already finished or not started yet
      }
    });
    this.activeSources = [];
    
    // Reset scheduling timeline
    if (this.audioContext) {
      this.nextStartTime = this.audioContext.currentTime;
    }
    
    if (this.onPlaybackVolumeChange) {
      this.onPlaybackVolumeChange(0);
    }
  }

  destroy() {
    this.stop();
    if (this.analyserInterval) {
      clearInterval(this.analyserInterval);
      this.analyserInterval = null;
    }
    this.analyser = null;
    this.audioContext = null;
  }

  base64ToArrayBuffer(base64) {
    const binaryString = atob(base64);
    const len = binaryString.length;
    const bytes = new Uint8Array(len);
    for (let i = 0; i < len; i++) {
      bytes[i] = binaryString.charCodeAt(i);
    }
    return bytes.buffer;
  }
}
