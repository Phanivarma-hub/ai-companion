import React, { useState, useEffect } from 'react';
import { createRoot } from 'react-dom/client';
import VoicePoweredOrbPage from '@/components/ui/demo';

interface AppOrbState {
  state: string;
  hue: number;
  voiceLevel: number;
}

const ReactOrbWrapper: React.FC = () => {
  const [orbState, setOrbState] = useState<AppOrbState>({
    state: 'idle',
    hue: 0,
    voiceLevel: 0
  });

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

        setOrbState(prev => ({
          ...prev,
          state: stateName,
          hue: hueVal
        }));
      },
      setVoiceLevel: (level: number) => {
        setOrbState(prev => ({
          ...prev,
          voiceLevel: level
        }));
      },
      setHue: (hue: number) => {
        setOrbState(prev => ({
          ...prev,
          hue: hue
        }));
      }
    };
  }, []);

  return (
    <div className="w-full h-full relative flex items-center justify-center overflow-hidden">
      <VoicePoweredOrbPage
        externalState={orbState.state}
        externalVoiceLevel={orbState.voiceLevel}
        hue={orbState.hue}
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
    console.log('[*] VoicePoweredOrbPage React component mounted successfully.');
  } else {
    console.warn('[!] #orb-mount-root element not found.');
  }
};

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', mountOrb);
} else {
  mountOrb();
}
