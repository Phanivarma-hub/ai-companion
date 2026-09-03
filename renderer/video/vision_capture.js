/**
 * VisionCapture manages webcam and screen-share media streams for Gemini Live Multimodal API.
 * Captures frames at 1 FPS (recommended Gemini Live maximum), encodes them to JPEG,
 * and passes base64 payloads to the registered callback.
 */
export class VisionCapture {
  constructor(options = {}) {
    this.onFrame = options.onFrame || (() => {});
    this.onModeChange = options.onModeChange || (() => {});
    this.onError = options.onError || (() => {});

    this.mode = 'off'; // 'off' | 'webcam' | 'screen'
    this.mediaStream = null;
    this.captureInterval = null;
    this.targetFps = options.fps || 1; // 1 frame per second
    this.maxDimension = options.maxDimension || 768; // Gemini recommended frame width/height
    this.quality = options.quality || 0.6; // JPEG compression ratio

    // Video element to render the stream internally for canvas frame extraction
    this.videoElement = document.createElement('video');
    this.videoElement.autoplay = true;
    this.videoElement.playsInline = true;
    this.videoElement.muted = true;
    this.videoElement.style.display = 'none';
    document.body.appendChild(this.videoElement);

    // Offscreen canvas for frame resizing and JPEG encoding
    this.canvas = document.createElement('canvas');
    this.canvasContext = this.canvas.getContext('2d', { willReadFrequently: true });
  }

  get isCapturing() {
    return this.mode !== 'off' && this.mediaStream !== null;
  }

  /**
   * Start capturing from user's webcam.
   */
  async startWebcam() {
    if (this.mode === 'webcam') return;
    this.stop();

    try {
      this.mediaStream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: this.maxDimension },
          height: { ideal: this.maxDimension },
          facingMode: 'user'
        },
        audio: false
      });

      this._setupStream('webcam');
    } catch (err) {
      console.error('VisionCapture: Failed to start webcam:', err);
      this.onError(`Camera access error: ${err.message}`);
      this.stop();
      throw err;
    }
  }

  /**
   * Start capturing desktop screen or application window via getDisplayMedia.
   */
  async startScreenShare() {
    if (this.mode === 'screen') return;
    this.stop();

    try {
      // Primary method: standard getDisplayMedia (handled by Electron setDisplayMediaRequestHandler)
      this.mediaStream = await navigator.mediaDevices.getDisplayMedia({
        video: true,
        audio: false
      });

      this._setupStream('screen');
    } catch (err) {
      console.warn('VisionCapture: getDisplayMedia failed, attempting desktopCapturer fallback:', err);

      // Fallback for Electron environments using desktopCapturer
      if (window.electronAPI && window.electronAPI.getDesktopSources) {
        try {
          const sources = await window.electronAPI.getDesktopSources();
          if (sources && sources.length > 0) {
            const screenSource = sources.find(s => s.id.startsWith('screen:')) || sources[0];
            this.mediaStream = await navigator.mediaDevices.getUserMedia({
              audio: false,
              video: {
                mandatory: {
                  chromeMediaSource: 'desktop',
                  chromeMediaSourceId: screenSource.id
                }
              }
            });
            this._setupStream('screen');
            return;
          }
        } catch (fallbackErr) {
          console.error('VisionCapture: DesktopCapturer fallback also failed:', fallbackErr);
        }
      }

      console.error('VisionCapture: Failed to start screen share:', err);
      this.onError(`Screen share error: ${err.message}`);
      this.stop();
      throw err;
    }
  }

  /**
   * Internal stream pipeline setup.
   */
  _setupStream(newMode) {
    this.mode = newMode;
    this.videoElement.srcObject = this.mediaStream;

    // Listen to OS or browser-level native stop sharing button
    const videoTrack = this.mediaStream.getVideoTracks()[0];
    if (videoTrack) {
      videoTrack.addEventListener('ended', () => {
        console.log(`VisionCapture: Track ended for ${this.mode}`);
        this.stop();
      });
    }

    const startPlaying = () => {
      this.videoElement.play().catch(e => console.warn('Video play interrupted:', e));
      this._startCaptureLoop();
    };

    if (this.videoElement.readyState >= HTMLMediaElement.HAVE_METADATA) {
      startPlaying();
    } else {
      this.videoElement.onloadedmetadata = () => {
        startPlaying();
      };
    }

    this.onModeChange(this.mode);
  }

  /**
   * Frame extraction loop running at specified FPS.
   */
  _startCaptureLoop() {
    if (this.captureInterval) {
      clearInterval(this.captureInterval);
    }

    const intervalMs = Math.round(1000 / this.targetFps);
    this.captureInterval = setInterval(() => {
      this._captureAndEmitFrame();
    }, intervalMs);

    // Immediate first frame
    setTimeout(() => this._captureAndEmitFrame(), 200);
  }

  /**
   * Resizes video frame to target dimension, encodes as JPEG and emits base64.
   */
  _captureAndEmitFrame() {
    if (!this.isCapturing || !this.videoElement || this.videoElement.readyState < HTMLMediaElement.HAVE_CURRENT_DATA) {
      return;
    }

    const videoWidth = this.videoElement.videoWidth;
    const videoHeight = this.videoElement.videoHeight;

    if (!videoWidth || !videoHeight) return;

    // Calculate aspect-preserving dimensions within maxDimension x maxDimension
    let targetWidth = videoWidth;
    let targetHeight = videoHeight;

    if (targetWidth > this.maxDimension || targetHeight > this.maxDimension) {
      if (targetWidth > targetHeight) {
        targetHeight = Math.round((targetHeight * this.maxDimension) / targetWidth);
        targetWidth = this.maxDimension;
      } else {
        targetWidth = Math.round((targetWidth * this.maxDimension) / targetHeight);
        targetHeight = this.maxDimension;
      }
    }

    this.canvas.width = targetWidth;
    this.canvas.height = targetHeight;

    // Draw video frame to offscreen canvas
    this.canvasContext.drawImage(this.videoElement, 0, 0, targetWidth, targetHeight);

    // Convert to base64 JPEG
    const dataUrl = this.canvas.toDataURL('image/jpeg', this.quality);
    const base64Data = dataUrl.replace(/^data:image\/jpeg;base64,/, '');

    if (base64Data && this.onFrame) {
      this.onFrame(base64Data);
    }
  }

  /**
   * Stops any ongoing media stream and frame loop.
   */
  stop() {
    if (this.captureInterval) {
      clearInterval(this.captureInterval);
      this.captureInterval = null;
    }

    if (this.mediaStream) {
      this.mediaStream.getTracks().forEach(track => {
        try {
          track.stop();
        } catch (e) {
          console.warn('Error stopping track:', e);
        }
      });
      this.mediaStream = null;
    }

    if (this.videoElement) {
      this.videoElement.srcObject = null;
    }

    const prevMode = this.mode;
    this.mode = 'off';

    if (prevMode !== 'off') {
      this.onModeChange('off');
    }
  }

  /**
   * Destroys all DOM elements and stops streams.
   */
  destroy() {
    this.stop();
    if (this.videoElement && this.videoElement.parentNode) {
      this.videoElement.parentNode.removeChild(this.videoElement);
    }
    this.canvas = null;
    this.canvasContext = null;
  }
}
