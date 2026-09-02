export class AudioRecorder {
  constructor(onAudioChunk, onAmplitudeChange) {
    this.onAudioChunk = onAudioChunk;
    this.onAmplitudeChange = onAmplitudeChange;
    this.audioContext = null;
    this.mediaStream = null;
    this.sourceNode = null;
    this.workletNode = null;
    this.isRecording = false;
    this.chunkBuffer = [];
    this.bufferedSampleCount = 0;
  }

  async start(audioContext) {
    if (this.isRecording) return;
    
    this.audioContext = audioContext;
    this.chunkBuffer = [];
    this.bufferedSampleCount = 0;

    try {
      // 1. Request microphone access
      this.mediaStream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true
        }
      });

      // 2. Load AudioWorklet module with cache-busting query parameter
      await this.audioContext.audioWorklet.addModule(`audio/worklet-processor.js?v=${new Date().getTime()}`);

      // 3. Create AudioNodes
      this.sourceNode = this.audioContext.createMediaStreamSource(this.mediaStream);
      this.workletNode = new AudioWorkletNode(this.audioContext, 'audio-recorder-worklet');

      // 4. Register message handler to receive PCM chunks
      this.workletNode.port.onmessage = (event) => {
        if (!this.isRecording) return;
        
        const arrayBuffer = event.data; // This is the raw PCM Int16 ArrayBuffer
        const int16Array = new Int16Array(arrayBuffer);
        
        // Calculate amplitude for UI visualizer & interruption checks on every frame
        let sum = 0;
        for (let i = 0; i < int16Array.length; i++) {
          sum += Math.abs(int16Array[i] / 32768.0);
        }
        const averageAmplitude = sum / int16Array.length;
        if (this.onAmplitudeChange) {
          this.onAmplitudeChange(averageAmplitude);
        }

        // Buffer audio chunks to ~32ms (512 samples at 16kHz) for optimal WebSocket packet rate
        this.chunkBuffer.push(int16Array);
        this.bufferedSampleCount += int16Array.length;

        if (this.bufferedSampleCount >= 512) {
          const merged = new Int16Array(this.bufferedSampleCount);
          let offset = 0;
          for (const chunk of this.chunkBuffer) {
            merged.set(chunk, offset);
            offset += chunk.length;
          }
          this.chunkBuffer = [];
          this.bufferedSampleCount = 0;

          const base64Data = this.arrayBufferToBase64(merged.buffer);
          if (this.onAudioChunk) {
            this.onAudioChunk(base64Data);
          }
        }
      };

      // 5. Connect nodes
      this.sourceNode.connect(this.workletNode);
      // We don't connect the workletNode to this.audioContext.destination
      // to avoid routing the user's microphone loopback to their speakers.
      
      this.isRecording = true;
      console.log('Audio recording started successfully.');
    } catch (error) {
      console.error('Failed to start audio recording:', error);
      this.stop();
      throw error;
    }
  }

  stop() {
    if (!this.isRecording) return;
    this.isRecording = false;

    // Flush any remaining buffered samples
    if (this.chunkBuffer && this.chunkBuffer.length > 0 && this.bufferedSampleCount > 0) {
      const merged = new Int16Array(this.bufferedSampleCount);
      let offset = 0;
      for (const chunk of this.chunkBuffer) {
        merged.set(chunk, offset);
        offset += chunk.length;
      }
      this.chunkBuffer = [];
      this.bufferedSampleCount = 0;

      const base64Data = this.arrayBufferToBase64(merged.buffer);
      if (this.onAudioChunk) {
        this.onAudioChunk(base64Data);
      }
    }

    if (this.workletNode) {
      this.workletNode.disconnect();
      this.workletNode.port.onmessage = null;
      this.workletNode = null;
    }

    if (this.sourceNode) {
      this.sourceNode.disconnect();
      this.sourceNode = null;
    }

    if (this.mediaStream) {
      this.mediaStream.getTracks().forEach(track => track.stop());
      this.mediaStream = null;
    }
    
    console.log('Audio recording stopped.');
  }

  arrayBufferToBase64(buffer) {
    let binary = '';
    const bytes = new Uint8Array(buffer);
    const len = bytes.byteLength;
    for (let i = 0; i < len; i++) {
      binary += String.fromCharCode(bytes[i]);
    }
    return btoa(binary);
  }
}
