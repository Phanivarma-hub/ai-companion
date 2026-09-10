"use client";

import React, { useEffect, useRef, FC, useCallback } from "react";
import { Renderer, Program, Mesh, Triangle, Vec3 } from "ogl";
import { cn } from "@/lib/utils";

interface VoicePoweredOrbProps {
  className?: string;
  hue?: number;
  enableVoiceControl?: boolean;
  voiceSensitivity?: number;
  maxRotationSpeed?: number;
  maxHoverIntensity?: number;
  onVoiceDetected?: (detected: boolean) => void;
  externalVoiceLevel?: number;
  externalState?: string;
}

export const VoicePoweredOrb: FC<VoicePoweredOrbProps> = ({
  className,
  hue = 0,
  enableVoiceControl = true,
  voiceSensitivity = 1.5,
  maxRotationSpeed = 1.2,
  maxHoverIntensity = 0.8,
  onVoiceDetected,
  externalVoiceLevel,
  externalState = 'idle',
}) => {
  const ctnDom = useRef<HTMLDivElement>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const microphoneRef = useRef<MediaStreamAudioSourceNode | null>(null);
  const dataArrayRef = useRef<Uint8Array | null>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);

  // Store mutable refs for values that change frequently but shouldn't trigger re-renders
  const externalVoiceLevelRef = useRef(externalVoiceLevel);
  const externalStateRef = useRef(externalState);
  const hueRef = useRef(hue);

  // Keep refs in sync
  useEffect(() => { externalVoiceLevelRef.current = externalVoiceLevel; }, [externalVoiceLevel]);
  useEffect(() => { externalStateRef.current = externalState; }, [externalState]);
  useEffect(() => { hueRef.current = hue; }, [hue]);

  const vert = /* glsl */ `
    precision highp float;
    attribute vec2 position;
    attribute vec2 uv;
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = vec4(position, 0.0, 1.0);
    }
  `;

  const frag = /* glsl */ `
    precision highp float;

    uniform float iTime;
    uniform vec3 iResolution;
    uniform float hue;
    uniform float hover;
    uniform float rot;
    uniform float hoverIntensity;
    uniform float voiceScale;
    varying vec2 vUv;

    vec3 rgb2yiq(vec3 c) {
      float y = dot(c, vec3(0.299, 0.587, 0.114));
      float i = dot(c, vec3(0.596, -0.274, -0.322));
      float q = dot(c, vec3(0.211, -0.523, 0.312));
      return vec3(y, i, q);
    }

    vec3 yiq2rgb(vec3 c) {
      float r = c.x + 0.956 * c.y + 0.621 * c.z;
      float g = c.x - 0.272 * c.y - 0.647 * c.z;
      float b = c.x - 1.106 * c.y + 1.703 * c.z;
      return vec3(r, g, b);
    }

    vec3 adjustHue(vec3 color, float hueDeg) {
      float hueRad = hueDeg * 3.14159265 / 180.0;
      vec3 yiq = rgb2yiq(color);
      float cosA = cos(hueRad);
      float sinA = sin(hueRad);
      float i = yiq.y * cosA - yiq.z * sinA;
      float q = yiq.y * sinA + yiq.z * cosA;
      yiq.y = i;
      yiq.z = q;
      return yiq2rgb(yiq);
    }

    vec3 hash33(vec3 p3) {
      p3 = fract(p3 * vec3(0.1031, 0.11369, 0.13787));
      p3 += dot(p3, p3.yxz + 19.19);
      return -1.0 + 2.0 * fract(vec3(
        p3.x + p3.y,
        p3.x + p3.z,
        p3.y + p3.z
      ) * p3.zyx);
    }

    float snoise3(vec3 p) {
      const float K1 = 0.333333333;
      const float K2 = 0.166666667;
      vec3 i = floor(p + (p.x + p.y + p.z) * K1);
      vec3 d0 = p - (i - (i.x + i.y + i.z) * K2);
      vec3 e = step(vec3(0.0), d0 - d0.yzx);
      vec3 i1 = e * (1.0 - e.zxy);
      vec3 i2 = 1.0 - e.zxy * (1.0 - e);
      vec3 d1 = d0 - (i1 - K2);
      vec3 d2 = d0 - (i2 - K1);
      vec3 d3 = d0 - 0.5;
      vec4 h = max(0.6 - vec4(
        dot(d0, d0),
        dot(d1, d1),
        dot(d2, d2),
        dot(d3, d3)
      ), 0.0);
      vec4 n = h * h * h * h * vec4(
        dot(d0, hash33(i)),
        dot(d1, hash33(i + i1)),
        dot(d2, hash33(i + i2)),
        dot(d3, hash33(i + 1.0))
      );
      return dot(vec4(31.316), n);
    }

    vec4 extractAlpha(vec3 colorIn) {
      float a = max(max(colorIn.r, colorIn.g), colorIn.b);
      return vec4(colorIn.rgb / (a + 1e-5), a);
    }

    const vec3 baseColor1 = vec3(0.611765, 0.262745, 0.996078);
    const vec3 baseColor2 = vec3(0.298039, 0.760784, 0.913725);
    const vec3 baseColor3 = vec3(0.062745, 0.078431, 0.600000);
    const float baseInnerRadius = 0.6;
    const float noiseScale = 0.65;

    float light1(float intensity, float attenuation, float dist) {
      return intensity / (1.0 + dist * attenuation);
    }

    float light2(float intensity, float attenuation, float dist) {
      return intensity / (1.0 + dist * dist * attenuation);
    }

    vec4 draw(vec2 uv) {
      vec3 color1 = adjustHue(baseColor1, hue);
      vec3 color2 = adjustHue(baseColor2, hue);
      vec3 color3 = adjustHue(baseColor3, hue);

      // Voice-driven contraction/expansion: modulate the inner radius
      // voiceScale ranges 0..1; we contract (shrink) then expand the orb shape
      float innerRadius = baseInnerRadius - voiceScale * 0.15 + voiceScale * 0.08 * sin(iTime * 12.0);
      
      float ang = atan(uv.y, uv.x);
      float len = length(uv);
      float invLen = len > 0.0 ? 1.0 / len : 0.0;

      // Noise speed driven by voice activity
      float noiseSpeed = 0.5 + voiceScale * 2.5;
      float n0 = snoise3(vec3(uv * noiseScale, iTime * noiseSpeed)) * 0.5 + 0.5;
      float r0 = mix(mix(innerRadius, 1.0, 0.4), mix(innerRadius, 1.0, 0.6), n0);
      float d0 = distance(uv, (r0 * invLen) * uv);
      float v0 = light1(1.0, 10.0, d0);
      v0 *= smoothstep(r0 * 1.05, r0, len);
      
      // Orbit speed driven by voice
      float orbitSpeed = 2.0 + voiceScale * 6.0;
      float cl = cos(ang + iTime * orbitSpeed) * 0.5 + 0.5;

      float a = iTime * (-1.0 - voiceScale * 3.0);
      vec2 pos = vec2(cos(a), sin(a)) * r0;
      float d = distance(uv, pos);
      float v1 = light2(1.5 + voiceScale * 1.0, 5.0, d);
      v1 *= light1(1.0, 50.0, d0);

      float v2 = smoothstep(1.0, mix(innerRadius, 1.0, n0 * 0.5), len);
      float v3 = smoothstep(innerRadius, mix(innerRadius, 1.0, 0.5), len);

      vec3 col = mix(color1, color2, cl);
      col = mix(color3, col, v0);
      col = (col + v1) * v2 * v3;
      
      // Brightness boost when voice active
      col *= 1.0 + voiceScale * 0.4;
      col = clamp(col, 0.0, 1.0);

      return extractAlpha(col);
    }

    vec4 mainImage(vec2 fragCoord) {
      vec2 center = iResolution.xy * 0.5;
      float size = min(iResolution.x, iResolution.y);
      vec2 uv = (fragCoord - center) / size * 2.0;

      float angle = rot;
      float s = sin(angle);
      float c = cos(angle);
      uv = vec2(c * uv.x - s * uv.y, s * uv.x + c * uv.y);

      // Voice-driven distortion (contract/expand effect)
      float distortAmount = hover * hoverIntensity * 0.1;
      float distortFreq = 10.0 + voiceScale * 8.0;
      uv.x += distortAmount * sin(uv.y * distortFreq + iTime * (1.0 + voiceScale * 4.0));
      uv.y += distortAmount * sin(uv.x * distortFreq + iTime * (1.0 + voiceScale * 4.0));

      return draw(uv);
    }

    void main() {
      vec2 fragCoord = vUv * iResolution.xy;
      vec4 col = mainImage(fragCoord);
      gl_FragColor = vec4(col.rgb * col.a, col.a);
    }
  `;

  // Voice analysis function
  const analyzeAudio = useCallback(() => {
    // Prefer external voice level from the main app
    if (typeof externalVoiceLevelRef.current === 'number' && externalVoiceLevelRef.current >= 0) {
      return externalVoiceLevelRef.current;
    }

    if (!analyserRef.current || !dataArrayRef.current) return 0;

    analyserRef.current.getByteFrequencyData(dataArrayRef.current as any);

    let sum = 0;
    for (let i = 0; i < dataArrayRef.current.length; i++) {
      const value = dataArrayRef.current[i] / 255;
      sum += value * value;
    }
    const rms = Math.sqrt(sum / dataArrayRef.current.length);
    const level = Math.min(rms * voiceSensitivity * 3.0, 1);

    return level;
  }, [voiceSensitivity]);

  // Stop microphone and cleanup
  const stopMicrophone = useCallback(() => {
    try {
      if (mediaStreamRef.current) {
        mediaStreamRef.current.getTracks().forEach(track => track.stop());
        mediaStreamRef.current = null;
      }
      if (microphoneRef.current) {
        microphoneRef.current.disconnect();
        microphoneRef.current = null;
      }
      if (analyserRef.current) {
        analyserRef.current.disconnect();
        analyserRef.current = null;
      }
      if (audioContextRef.current && audioContextRef.current.state !== 'closed') {
        audioContextRef.current.close();
        audioContextRef.current = null;
      }
      dataArrayRef.current = null;
    } catch (error) {
      console.warn('Error stopping microphone:', error);
    }
  }, []);

  // Initialize microphone access
  const initMicrophone = useCallback(async () => {
    if (typeof externalVoiceLevelRef.current === 'number') {
      return true; // Main app drives audio externally
    }
    try {
      stopMicrophone();

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: false,
          noiseSuppression: false,
          autoGainControl: false,
          sampleRate: 44100,
        },
      });

      mediaStreamRef.current = stream;
      audioContextRef.current = new (window.AudioContext || (window as any).webkitAudioContext)();

      if (audioContextRef.current.state === 'suspended') {
        await audioContextRef.current.resume();
      }

      analyserRef.current = audioContextRef.current.createAnalyser();
      microphoneRef.current = audioContextRef.current.createMediaStreamSource(stream);
      analyserRef.current.fftSize = 512;
      analyserRef.current.smoothingTimeConstant = 0.3;
      analyserRef.current.minDecibels = -90;
      analyserRef.current.maxDecibels = -10;
      microphoneRef.current.connect(analyserRef.current);
      dataArrayRef.current = new Uint8Array(analyserRef.current.frequencyBinCount);

      return true;
    } catch (error) {
      console.warn("Microphone access denied or not available:", error);
      return false;
    }
  }, [stopMicrophone]);

  useEffect(() => {
    const container = ctnDom.current;
    if (!container) return;

    let rendererInstance: Renderer | null = null;
    let glContext: WebGLRenderingContext | WebGL2RenderingContext | null = null;
    let rafId: number;
    let program: Program | null = null;

    try {
      rendererInstance = new Renderer({
        alpha: true,
        premultipliedAlpha: false,
        antialias: true,
        dpr: window.devicePixelRatio || 1
      });
      glContext = rendererInstance.gl;
      glContext.clearColor(0, 0, 0, 0);
      glContext.enable(glContext.BLEND);
      glContext.blendFunc(glContext.SRC_ALPHA, glContext.ONE_MINUS_SRC_ALPHA);

      while (container.firstChild) {
        container.removeChild(container.firstChild);
      }
      container.appendChild(glContext.canvas as HTMLCanvasElement);

      const geometry = new Triangle(glContext as any);
      program = new Program(glContext as any, {
        vertex: vert,
        fragment: frag,
        uniforms: {
          iTime: { value: 0 },
          iResolution: {
            value: new Vec3(
              glContext.canvas.width,
              glContext.canvas.height,
              glContext.canvas.width / glContext.canvas.height
            ),
          },
          hue: { value: hue },
          hover: { value: 0 },
          rot: { value: 0 },
          hoverIntensity: { value: 0 },
          voiceScale: { value: 0 },
        },
      });

      const mesh = new Mesh(glContext as any, { geometry, program });

      const resize = () => {
        if (!container || !rendererInstance || !glContext) return;
        const dpr = window.devicePixelRatio || 1;
        const width = container.clientWidth;
        const height = container.clientHeight;

        if (width === 0 || height === 0) return;

        rendererInstance.setSize(width * dpr, height * dpr);
        (glContext.canvas as HTMLCanvasElement).style.width = width + "px";
        (glContext.canvas as HTMLCanvasElement).style.height = height + "px";

        if (program) {
          program.uniforms.iResolution.value.set(
            glContext.canvas.width,
            glContext.canvas.height,
            glContext.canvas.width / glContext.canvas.height
          );
        }
      };
      window.addEventListener("resize", resize);
      resize();

      let lastTime = 0;
      let currentRot = 0;
      let smoothedVoiceLevel = 0;
      let activeTime = 0;      // Time accumulator only when active
      let isMicrophoneInitialized = false;

      if (enableVoiceControl) {
        initMicrophone().then((success) => {
          isMicrophoneInitialized = success;
        });
      } else {
        stopMicrophone();
      }

      const update = (t: number) => {
        rafId = requestAnimationFrame(update);
        if (!program) return;

        const dt = Math.min((t - lastTime) * 0.001, 0.05); // Cap dt to avoid jumps
        lastTime = t;

        const currentState = externalStateRef.current;
        const currentHue = hueRef.current;
        
        program.uniforms.hue.value = currentHue;

        // Determine if the orb should be "active" (animating)
        const isActive = currentState === 'listening' || currentState === 'speaking' ||
                         currentState === 'thinking' || currentState === 'transcribing' ||
                         currentState === 'executing' || currentState === 'connecting' ||
                         currentState === 'muted';

        const isDrivenExternally = typeof externalVoiceLevelRef.current === 'number';

        // Get voice level
        let rawVoiceLevel = 0;
        if (isActive) {
          if (isDrivenExternally) {
            rawVoiceLevel = externalVoiceLevelRef.current || 0;
          } else if (enableVoiceControl && isMicrophoneInitialized) {
            rawVoiceLevel = analyzeAudio();
          }
        }

        // Smooth the voice level for fluid animation (fast attack, slower release)
        const attackSpeed = 12.0;  // How fast the orb responds to voice
        const releaseSpeed = 4.0;  // How fast it settles back
        if (rawVoiceLevel > smoothedVoiceLevel) {
          smoothedVoiceLevel += (rawVoiceLevel - smoothedVoiceLevel) * Math.min(attackSpeed * dt, 1.0);
        } else {
          smoothedVoiceLevel += (rawVoiceLevel - smoothedVoiceLevel) * Math.min(releaseSpeed * dt, 1.0);
        }

        // Clamp very small values to zero to fully freeze when idle
        if (smoothedVoiceLevel < 0.005) {
          smoothedVoiceLevel = 0;
        }

        if (onVoiceDetected) {
          onVoiceDetected(smoothedVoiceLevel > 0.05);
        }

        // ─── IDLE = FROZEN, ACTIVE = ANIMATED ────────────────────────
        if (isActive) {
          // Accumulate animation time only when active — gives smooth motion
          const timeSpeed = 1.0 + smoothedVoiceLevel * 2.0;
          activeTime += dt * timeSpeed;

          // Rotation driven by voice
          const rotSpeed = smoothedVoiceLevel * maxRotationSpeed * 2.5;
          currentRot += dt * rotSpeed;

          // Set uniforms for voice-driven animation
          program.uniforms.hover.value = Math.min(smoothedVoiceLevel * 2.5, 1.0);
          program.uniforms.hoverIntensity.value = Math.min(smoothedVoiceLevel * maxHoverIntensity, maxHoverIntensity);
          program.uniforms.voiceScale.value = smoothedVoiceLevel;
        } else {
          // IDLE: Freeze everything — orb is completely still
          // Don't advance activeTime, don't rotate
          program.uniforms.hover.value = 0;
          program.uniforms.hoverIntensity.value = 0;
          program.uniforms.voiceScale.value = smoothedVoiceLevel; // let it decay to 0
        }

        program.uniforms.iTime.value = activeTime;
        program.uniforms.rot.value = currentRot;

        if (rendererInstance && glContext) {
          glContext.clear(glContext.COLOR_BUFFER_BIT | glContext.DEPTH_BUFFER_BIT);
          rendererInstance.render({ scene: mesh });
        }
      };

      rafId = requestAnimationFrame(update);

      return () => {
        cancelAnimationFrame(rafId);
        window.removeEventListener("resize", resize);

        if (container && glContext && glContext.canvas) {
          try {
            if (container.contains(glContext.canvas as HTMLCanvasElement)) {
              container.removeChild(glContext.canvas as HTMLCanvasElement);
            }
          } catch (error) {
            console.warn("Canvas cleanup error:", error);
          }
        }

        stopMicrophone();

        if (glContext) {
          glContext.getExtension("WEBGL_lose_context")?.loseContext();
        }
      };

    } catch (error) {
      console.error("Error initializing Voice Powered Orb:", error);
      if (container && container.firstChild) {
        container.removeChild(container.firstChild);
      }
      return () => {
        window.removeEventListener("resize", () => {});
      };
    }
  }, [
    enableVoiceControl,
    maxRotationSpeed,
    maxHoverIntensity,
    vert,
    frag,
    analyzeAudio,
    initMicrophone,
    stopMicrophone,
    onVoiceDetected,
  ]);

  // Handle microphone state changes
  useEffect(() => {
    let isMounted = true;

    const handleMicrophoneState = async () => {
      if (enableVoiceControl) {
        await initMicrophone();
        if (!isMounted) return;
      } else {
        stopMicrophone();
      }
    };

    handleMicrophoneState();

    return () => {
      isMounted = false;
    };
  }, [enableVoiceControl, initMicrophone, stopMicrophone]);

  return (
    <div
      ref={ctnDom}
      className={cn(
        "w-full h-full relative",
        className
      )}
    >
    </div>
  );
};
