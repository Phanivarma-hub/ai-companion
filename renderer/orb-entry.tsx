import React, { useState, useEffect, useRef, useCallback } from 'react';
import { createRoot } from 'react-dom/client';
import VoicePoweredOrbPage from '@/components/ui/demo';

const ReactOrbWrapper: React.FC = () => {
  const [sessionState, setSessionState] = useState('idle');
  const [hue, setHue] = useState(0);
  // Use ref for voice level to avoid 60fps re-renders
  const voiceLevelRef = useRef(0);
  const [voiceLevel, setVoiceLevel] = useState(0);
  const rafRef = useRef<number | null>(null);
  const lastVoiceLevelRef = useRef(0);

  // Throttle voice level updates to ~30fps via rAF to avoid excessive re-renders
  const scheduleVoiceUpdate = useCallback(() => {
    if (rafRef.current !== null) return; // Already scheduled
    rafRef.current = requestAnimationFrame(() => {
      rafRef.current = null;
      const current = voiceLevelRef.current;
      // Only update state if value changed meaningfully
      if (Math.abs(current - lastVoiceLevelRef.current) > 0.005) {
        lastVoiceLevelRef.current = current;
        setVoiceLevel(current);
      }
    });
  }, []);

  useEffect(() => {
    // Expose global bridge for app.js orbController
    (window as any).ReactOrbController = {
      setState: (stateName: string) => {
        let hueVal = 0;
        switch (stateName) {
          case 'listening':
            hueVal = 180;
            break;
          case 'thinking':
          case 'transcribing':
            hueVal = 270;
            break;
          case 'speaking':
            hueVal = 120;
            break;
          case 'connecting':
            hueVal = 45;
            break;
          case 'idle':
          default:
            hueVal = 0;
            break;
        }

        setSessionState(stateName);
        setHue(hueVal);
      },
      setVoiceLevel: (level: number) => {
        voiceLevelRef.current = level;
        scheduleVoiceUpdate();
      },
      setHue: (newHue: number) => {
        setHue(newHue);
      }
    };

    return () => {
      if (rafRef.current !== null) {
        cancelAnimationFrame(rafRef.current);
      }
    };
  }, [scheduleVoiceUpdate]);

  return (
    <div className="w-full h-full relative flex items-center justify-center overflow-hidden">
      <VoicePoweredOrbPage
        externalState={sessionState}
        externalVoiceLevel={voiceLevel}
        hue={hue}
      />
    </div>
  );
};

// Auto-mount when DOM is ready
const mountOrb = () => {
  const rootEl = document.getElementById('orb-mount-root');
  if (rootEl) {
    const root = createRoot(rootEl);
    root.render(<ReactOrbWrapper />);
    console.log('[*] VoicePoweredOrb React component mounted successfully.');
  } else {
    console.warn('[!] #orb-mount-root element not found.');
  }
};

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', mountOrb);
} else {
  mountOrb();
}
