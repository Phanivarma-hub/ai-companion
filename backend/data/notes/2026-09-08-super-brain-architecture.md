# Super Brain Architecture

## Overview
Unified neural memory and hybrid search engine combining vector semantic search (sqlite-vec 768d), lexical keyword search (SQLite FTS5), and Reciprocal Rank Fusion (RRF k=60).

## Tech Stack & Dependencies
SQLite, sqlite-vec, FTS5, Gemini Embeddings, Gemini Flash, APScheduler, Python

## Architectural Highlights & Key Features
- 768-dimensional cosine vector embeddings via gemini-embedding-2
- FTS5 full-text keyword indexing with auto-sync triggers
- Reciprocal Rank Fusion (RRF) combining vector and BM25 rankings
- Continuous background entity extraction and Knowledge Graph tracking
- Token-budgeted dynamic context builder for system instructions
- Production background scheduler (APScheduler) for recurring reminders

## Creator
Phani (AI Systems Architect)

Created:
2026-09-08