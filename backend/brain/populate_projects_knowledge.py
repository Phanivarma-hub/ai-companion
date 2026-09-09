"""
Super Brain Project Ingestion Script
Extracts all major projects, tech stacks, and architectures from the project history
and registers them into BrainDB (entities, relations, vector-embedded notes, and memories).
"""

import os
import sys
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from brain.brain_db import get_db
from brain.knowledge_graph import get_knowledge_graph
from notes.note_manager import save_markdown_note
from memory.memory_manager import save_core_memory

PROJECTS_DATA = [
    {
        "name": "Meiko AI Desktop Companion",
        "category": "core_platform",
        "description": "Standalone native desktop companion application bundling real-time multimodal audio/video streaming with a self-managing FastAPI Python backend inside an Electron runtime.",
        "tech_stack": ["Electron", "Node.js", "Python", "FastAPI", "WebSockets", "WebRTC", "Tailwind CSS", "Lucide Icons", "PyPCM"],
        "key_features": [
            "Single-command launch (npm start / Meiko.exe)",
            "Automatic health-check synchronization",
            "Native OS system tray menus and global shortcuts",
            "Real-time bidirectional audio streaming via Gemini Live API",
            "Process management and automatic port conflict resolution"
        ]
    },
    {
        "name": "Super Brain Architecture",
        "category": "memory_engine",
        "description": "Unified neural memory and hybrid search engine combining vector semantic search (sqlite-vec 768d), lexical keyword search (SQLite FTS5), and Reciprocal Rank Fusion (RRF k=60).",
        "tech_stack": ["SQLite", "sqlite-vec", "FTS5", "Gemini Embeddings", "Gemini Flash", "APScheduler", "Python"],
        "key_features": [
            "768-dimensional cosine vector embeddings via gemini-embedding-2",
            "FTS5 full-text keyword indexing with auto-sync triggers",
            "Reciprocal Rank Fusion (RRF) combining vector and BM25 rankings",
            "Continuous background entity extraction and Knowledge Graph tracking",
            "Token-budgeted dynamic context builder for system instructions",
            "Production background scheduler (APScheduler) for recurring reminders"
        ]
    },
    {
        "name": "Knowledge Graph Visualizer",
        "category": "visualization",
        "description": "Interactive Obsidian-style 2D Canvas force-directed graph visualizer rendering all memories, notes, reminders, and entities with physics simulation, hover illumination, and sliding inspector drawer.",
        "tech_stack": ["HTML5 Canvas", "JavaScript", "Force Simulation", "CSS Backdrop Filter", "Space Grotesk", "Quiet Luxury Design"],
        "key_features": [
            "60 FPS physics loop with Coulomb repulsion and Hooke spring attraction",
            "Smooth mouse-anchored zoom, pan, and elastic node dragging",
            "Dual-layer edges: explicit Knowledge Graph relations + vector proximity links",
            "Hover illumination dimming unrelated nodes to 12% opacity",
            "Sliding glassmorphic inspector drawer showing connected neighbor nodes",
            "Category filter pills and instant search input"
        ]
    },
    {
        "name": "Production Web Research Engine",
        "category": "research_engine",
        "description": "Autonomous deep multi-source internet research engine with bot-detection bypass, readability content cleaning, domain reputation scoring, and dual output synthesis.",
        "tech_stack": ["Google Serper API", "Scrapling Crawler", "Playwright", "Readability-lxml", "BeautifulSoup4", "Gemini 3.6 Flash", "Python"],
        "key_features": [
            "Serper API search provider for real-time web results",
            "Scrapling engine with static Fetcher and dynamic DynamicFetcher browser fallback",
            "Content cleaner limiting extracted text to 10k clean characters",
            "Source ranker prioritizing governmental, educational, and reputable news outlets",
            "Automatic dual-output generation: concise spoken summary + deep markdown report",
            "Local file caching with corrupted result validation guards"
        ]
    },
    {
        "name": "Master Tenglish Language Engine",
        "category": "nlp_engine",
        "description": "Bilingual conversational engine enforcing natural Telugu-English code-switching, Romanized script, retained English technical nouns, and Telugu verb/particle inflections.",
        "tech_stack": ["Python", "Tenglish Grammar Rules", "Prompt Engineering", "WebSockets", "FastAPI"],
        "key_features": [
            "Strict adherence to the 1,116-line master instruction in backend/Tenglish.md",
            "Romanized phonetic script (e.g. 'Nenu meku help chestanu')",
            "Retention of all technical terms and architecture concepts in English",
            "Zero-drop conversational directives over active Gemini Live WebSocket",
            "One-click header language toggle between Tenglish and English"
        ]
    },
    {
        "name": "Hands-Free AI Co-Presenter Mode",
        "category": "presentation_mode",
        "description": "Hands-free voice-triggered presentation co-host for project expos and demonstrations, transforming Alfred into an attentive butler who listens over mic and chimes in naturally.",
        "tech_stack": ["Gemini Live Native Audio", "WebSockets", "JavaScript", "FastAPI", "Minimalist HUD"],
        "key_features": [
            "Autonomous WebSocket cue bootstrapping upon entering presentation mode",
            "No manual clickers or rigid cue words required",
            "Voice-triggered live demonstrations (e.g. 'Alfred, show the judges how you research')",
            "Substantive witty remarks (1-3 sentences or deep technical explanations)",
            "Hands-Free Showcase HUD with pulsing live indicators and feature pills"
        ]
    },
    {
        "name": "Multimodal Vision Engine",
        "category": "computer_vision",
        "description": "Real-time webcam and screen-sharing streaming pipeline capturing and resizing video frames maintaining aspect ratio to send over Gemini Live API.",
        "tech_stack": ["WebRTC", "navigator.mediaDevices", "Electron desktopCapturer", "HTML5 Video", "Base64 JPEG", "Gemini Live Realtime Input"],
        "key_features": [
            "1 FPS frame extraction rate-limited to avoid network contention",
            "Aspect-ratio preserving resize into a 768x768 envelope",
            "Webcam and full desktop/window screen share selection",
            "Floating Picture-in-Picture (PiP) live video preview container",
            "Header vision status indicator badge with pulse dot"
        ]
    },
    {
        "name": "Gmail & WhatsApp Automation Hub",
        "category": "communication_automation",
        "description": "Autonomous communication system capable of searching, reading, summarizing unread emails, drafting replies, and composing WhatsApp messages.",
        "tech_stack": ["Google OAuth 2.0", "Gmail REST API", "Token Manager", "WhatsApp Web Protocol", "FastAPI"],
        "key_features": [
            "OAuth 2.0 PKCE authentication with local callback redirect",
            "Email search and unread message summarization",
            "Editable draft modal with tone and purpose adjustment",
            "Modal confirmation for high-risk write actions (send email, send WhatsApp)",
            "WhatsApp message drafting with desktop contact resolution"
        ]
    },
    {
        "name": "Dynamic Persona & Character System",
        "category": "agent_identity",
        "description": "Configurable persona engine loading characters from JSON manifests with dynamic system instructions, voice assignment, and Developer HUD inspection.",
        "tech_stack": ["JSON Schema", "Python", "FastAPI REST Endpoints", "Gemini Voice Config", "Developer HUD"],
        "key_features": [
            "JSON-based character definitions with system prompts and behavioral rules",
            "Dynamic runtime instruction envelope compiler",
            "Voice selection support (Puck, Aoede, Fenrir, etc.)",
            "Developer HUD displaying active instructions, memory tokens, and tool latency"
        ]
    },
    {
        "name": "Quiet Luxury Dark Design System",
        "category": "ui_design_system",
        "description": "Unified modern UI architecture adhering to the Quiet Luxury Dark aesthetic with deep navy surfaces, restrained radial gradients, and WCAG AAA contrast ratios.",
        "tech_stack": ["Tailwind CSS", "CSS Variables", "Sora Font", "Inter Font", "Space Grotesk Font", "Lucide SVG Icons"],
        "key_features": [
            "Restrained radial gradients replacing neon scanlines",
            "Deep Navy (#0B0D17, #12142B) and Indigo/Violet (#818CF8, #C084FC) tokens",
            "WCAG AAA/AA text contrast ratios (>14:1 on primary text)",
            "Centered single-column chat-first layout with smooth custom scrollbars",
            "Comprehensive accessibility prefers-reduced-motion overrides"
        ]
    }
]

def populate_brain_projects():
    print("[*] Starting Project & Tech Stack Ingestion into Super Brain...")
    db = get_db()
    conn = db.get_connection()
    kg = get_knowledge_graph()

    # Ensure Phani (User) entity exists
    user_id = kg.add_or_update_entity(
        name="Phani",
        entity_type="person",
        description="Lead creator, software architect, and primary developer of the Meiko AI ecosystem.",
        aliases=["User", "Developer", "Creator", "Phanivarma"]
    )

    projects_ingested = 0
    tech_ingested = set()
    relations_created = 0

    for proj in PROJECTS_DATA:
        p_name = proj["name"]
        p_desc = proj["description"]
        p_tech = proj["tech_stack"]
        p_cat = proj["category"]

        # 1. Add Project Entity
        p_id = kg.add_or_update_entity(
            name=p_name,
            entity_type="project",
            description=p_desc,
            metadata={"category": p_cat, "tech_stack": p_tech}
        )
        projects_ingested += 1

        # Link User -> works_on -> Project
        kg.add_or_update_relation(user_id, p_id, "works_on", context="Created and architected by Phani", strength=3.0)
        relations_created += 1

        # Link Project -> part_of -> Meiko AI Desktop Companion (if not self)
        if p_name != "Meiko AI Desktop Companion":
            meiko_id = kg.resolve_entity_id("Meiko AI Desktop Companion", default_type="project")
            kg.add_or_update_relation(p_id, meiko_id, "part_of", context="Core subsystem of Meiko companion", strength=2.5)
            relations_created += 1

        # 2. Add Tech Stack Entities & Relations
        for tech in p_tech:
            t_id = kg.add_or_update_entity(
                name=tech,
                entity_type="technology",
                description=f"Technology and tool used in {p_name}."
            )
            tech_ingested.add(tech)

            # Project -> uses -> Technology
            kg.add_or_update_relation(p_id, t_id, "uses", context=f"Used in {p_name}", strength=2.0)
            relations_created += 1

        # 3. Save Technical Architecture Note (Vector-embedded into notes_vec & synced to disk)
        features_md = "\n".join([f"- {f}" for f in proj["key_features"]])
        tech_str = ", ".join(p_tech)
        note_content = f"""# {p_name}

## Overview
{p_desc}

## Tech Stack & Dependencies
{tech_str}

## Architectural Highlights & Key Features
{features_md}

## Creator
Phani (AI Systems Architect)
"""
        save_markdown_note(
            title=p_name,
            content=note_content,
            category="project",
            tags=p_tech + [p_cat, "architecture"]
        )

        # 4. Save Core Memory
        save_core_memory(
            category="project",
            key=f"project_{p_name.lower().replace(' ', '_').replace('-', '_')}",
            value=f"Phani developed '{p_name}': {p_desc} Tech stack includes: {tech_str}.",
            importance=9,
            source="project_ingestion",
            tags=p_tech
        )

    print(f"[OK] Successfully ingested {projects_ingested} projects, {len(tech_ingested)} technologies, and {relations_created} relationship edges into Super Brain!")
    return {
        "projects_ingested": projects_ingested,
        "technologies_ingested": len(tech_ingested),
        "relations_created": relations_created
    }

if __name__ == "__main__":
    populate_brain_projects()
