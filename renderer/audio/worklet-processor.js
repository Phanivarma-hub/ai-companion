class AudioWorkletProcessorImpl extends AudioWorkletProcessor {
  constructor() {
    super();
    this.buffer = [];
    this.targetSampleRate = 16000;
  }

  process(inputs, outputs, parameters) {
    const input = inputs[0];
    if (!input || input.length === 0) return true;

    // Use only the first channel (mono)
    const inputChannel = input[0];
    for (let i = 0; i < inputChannel.length; i++) {
      this.buffer.push(inputChannel[i]);
    }

    // Access sampleRate safely (global in AudioWorkletGlobalScope)
    const currentSampleRate = typeof sampleRate !== 'undefined' ? sampleRate : 48000;
    const ratio = currentSampleRate / this.targetSampleRate;
    const requiredInputLength = Math.max(1, Math.floor(128 * ratio));

    // Safeguard: Prevent division by zero or NaN issues
    if (isNaN(requiredInputLength) || requiredInputLength <= 0) {
      this.buffer = [];
      return true;
    }

    let iterations = 0;
    while (this.buffer.length >= requiredInputLength) {
      // Loop-limit guard to avoid infinite loops and browser lockups
      if (iterations++ > 100) {
        this.buffer = [];
        break;
      }

      const outputBuffer = new Int16Array(128);
      
      for (let i = 0; i < 128; i++) {
        const sourceIndex = i * ratio;
        const low = Math.floor(sourceIndex);
        const high = Math.min(low + 1, this.buffer.length - 1);
        const interpolation = sourceIndex - low;
        
        // Linear interpolation
        const sample = (1 - interpolation) * this.buffer[low] + interpolation * this.buffer[high];
        
        // Clamp and scale to 16-bit signed integer
        const clampedSample = Math.max(-1.0, Math.min(1.0, sample));
        outputBuffer[i] = clampedSample < 0 ? clampedSample * 0x8000 : clampedSample * 0x7FFF;
      }
      
      // Remove consumed samples from the buffer
      this.buffer.splice(0, requiredInputLength);
      
      // Post the downsampled PCM chunk to the main thread
      this.port.postMessage(outputBuffer.buffer, [outputBuffer.buffer]);
    }

    return true;
  }
}

registerProcessor('audio-recorder-worklet', AudioWorkletProcessorImpl);
