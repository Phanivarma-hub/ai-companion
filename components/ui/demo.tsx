"use client";

import React from "react";
import { VoicePoweredOrb } from "@/components/ui/voice-powered-orb";

interface VoicePoweredOrbPageProps {
  externalState?: string;
  externalVoiceLevel?: number;
  hue?: number;
}

export default function VoicePoweredOrbPage({
  externalState = 'idle',
  externalVoiceLevel,
  hue = 0,
}: VoicePoweredOrbPageProps) {
  // Determine if voice control should be active based on session state
  const isActive = externalState === 'listening' || externalState === 'speaking' ||
                   externalState === 'thinking' || externalState === 'transcribing' ||
                   externalState === 'executing' || externalState === 'connecting' ||
                   externalState === 'muted';

  return (
    <div className="w-full h-full flex items-center justify-center overflow-hidden">
      <VoicePoweredOrb
        enableVoiceControl={isActive}
        externalVoiceLevel={externalVoiceLevel}
        externalState={externalState}
        hue={hue}
        className="w-full h-full"
        voiceSensitivity={1.8}
        maxRotationSpeed={1.5}
        maxHoverIntensity={0.9}
      />
    </div>
  );
}
