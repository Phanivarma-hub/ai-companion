# Production Web Research Engine

## Overview
Autonomous deep multi-source internet research engine with bot-detection bypass, readability content cleaning, domain reputation scoring, and dual output synthesis.

## Tech Stack & Dependencies
Google Serper API, Scrapling Crawler, Playwright, Readability-lxml, BeautifulSoup4, Gemini 3.6 Flash, Python

## Architectural Highlights & Key Features
- Serper API search provider for real-time web results
- Scrapling engine with static Fetcher and dynamic DynamicFetcher browser fallback
- Content cleaner limiting extracted text to 10k clean characters
- Source ranker prioritizing governmental, educational, and reputable news outlets
- Automatic dual-output generation: concise spoken summary + deep markdown report
- Local file caching with corrupted result validation guards

## Creator
Phani (AI Systems Architect)

Created:
2026-09-08