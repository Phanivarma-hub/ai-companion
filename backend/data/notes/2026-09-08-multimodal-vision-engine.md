# Multimodal Vision Engine

## Overview
Real-time webcam and screen-sharing streaming pipeline capturing and resizing video frames maintaining aspect ratio to send over Gemini Live API.

## Tech Stack & Dependencies
WebRTC, navigator.mediaDevices, Electron desktopCapturer, HTML5 Video, Base64 JPEG, Gemini Live Realtime Input

## Architectural Highlights & Key Features
- 1 FPS frame extraction rate-limited to avoid network contention
- Aspect-ratio preserving resize into a 768x768 envelope
- Webcam and full desktop/window screen share selection
- Floating Picture-in-Picture (PiP) live video preview container
- Header vision status indicator badge with pulse dot

## Creator
Phani (AI Systems Architect)

Created:
2026-09-08