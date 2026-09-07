"use client";

import React, { useState, useEffect } from "react";
import { VoicePoweredOrb } from "@/components/ui/voice-powered-orb";
import { Button } from "@/components/ui/button";
import { Mic, MicOff } from "lucide-react";

interface VoicePoweredOrbPageProps {
  externalState?: string;
  externalVoiceLevel?: number;
  hue?: number;
  onToggleSession?: () => void;
}

export default function VoicePoweredOrbPage({
  externalState = 'idle',
  externalVoiceLevel,
  hue = 0,
  onToggleSession
}: VoicePoweredOrbPageProps) {
  const [isRecording, setIsRecording] = useState(false);
  const [voiceDetected, setVoiceDetected] = useState(false);

  useEffect(() => {
    if (externalState === 'listening' || externalState === 'speaking' || externalState === 'thinking') {
      setIsRecording(true);
    } else {
      setIsRecording(false);
    }
  }, [externalState]);

  const toggleRecording = () => {
    const nextState = !isRecording;
    setIsRecording(nextState);
    if (onToggleSession) {
      onToggleSession();
    } else {
      const sessionBtn = document.getElementById('session-btn');
      if (sessionBtn) sessionBtn.click();
    }
  };

  return (
    <div className="w-full h-full flex flex-col items-center justify-center space-y-4 py-2">
      {/* Orb */}
      <div className="w-64 h-64 sm:w-72 sm:h-72 md:w-80 md:h-80 relative flex items-center justify-center">
        <VoicePoweredOrb
          enableVoiceControl={isRecording}
          externalVoiceLevel={externalVoiceLevel}
          externalState={externalState}
          hue={hue}
          className="w-full h-full rounded-xl overflow-hidden shadow-2xl"
          onVoiceDetected={setVoiceDetected}
        />
      </div>

      {/* Control Button */}
      <Button
        onClick={toggleRecording}
        variant={isRecording ? "destructive" : "default"}
        size="lg"
        className="px-8 py-3 font-semibold shadow-lg transition-all transform hover:scale-105"
      >
        {isRecording ? (
          <>
            <MicOff className="w-5 h-5 mr-2" />
            Stop Recording
          </>
        ) : (
          <>
            <Mic className="w-5 h-5 mr-2" />
            Start Recording
          </>
        )}
      </Button>

      {/* Simple Instructions */}
      <p className="text-xs text-slate-400 text-center max-w-xs px-2">
        Click the button to enable voice control. Speak to see the orb respond to your voice with subtle movements.
      </p>
    </div>
  );
}
