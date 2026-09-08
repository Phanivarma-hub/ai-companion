import sys
import os
import json
import datetime
from typing import Dict, Any, List

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from memory.memory_manager import get_memory_context
from memory.memory_classifier import call_gemini_api
from notes.note_manager import save_markdown_note

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

def generate_report(topic: str, sources_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Generates a structured research report using the scraped sources and user memory context.
    Returns:
        Dict: {"summary": str, "report_markdown": str, "report_path": str, "sources": List[str]}
    """
    from research import research_manager
    research_manager.set_status("🧠 Generating Report...")

    # 1. Load memory context
    mem_context = get_memory_context()
    user_context_list = mem_context.get("summary", [])
    user_context_str = ""
    if user_context_list:
        user_context_str = "\n".join([f"- {item}" for item in user_context_list])

    # 2. Format source text
    sources_text = ""
    sources_urls = []
    for i, src in enumerate(sources_data):
        url = src.get("url", "")
        sources_urls.append(url)
        sources_text += f"--- SOURCE {i+1} ---\nTitle: {src.get('title', 'Untitled')}\nURL: {url}\nContent:\n{src.get('text', '')[:4000]}\n\n"

    # 3. Build Prompt with instructions to emphasize user interests (e.g. Cybersecurity)
    system_instruction = (
        "You are an elite research analyst. Your goal is to write a comprehensive, rigorous research report based on the provided search results. "
        "Structure the output exactly as requested and reference facts back to the numbered sources using bracketed citations (e.g., [1], [2])."
    )

    prompt = (
        f"Generate a Research Report on the topic: '{topic}'.\n\n"
        "Here is the context of user interests and preferences. If the topic intersects with any of these "
        "(e.g., Cybersecurity, Python, AI Agents), make sure to emphasize the relevant details "
        f"(for Cybersecurity: emphasize threats, vulnerabilities, CVEs, defensive measures, and incident response):\n"
        f"{user_context_str or 'No stored interests.'}\n\n"
        f"Provide a brief, engaging 1-2 sentence spoken summary wrapped in `<spoken_summary>...</spoken_summary>` tags. "
        "This spoken summary should highlight the most critical takeaways. NEVER end with a question, offer, or conversational closer like 'Anything else, sir?' or 'Would you like more details?'.\n\n"
        "Following that, output the full structured markdown report. The report must contain these sections:\n"
        "# Research Report: [Topic]\n\n"
        "## Executive Summary\n"
        "[Provide a high-level summary of the findings]\n\n"
        "## Key Findings\n"
        "[Highlight the core findings or key aspects discovered]\n\n"
        "## Important Facts\n"
        "[List 4-5 crucial facts with citations to sources (e.g. [1])]\n\n"
        "## Risks\n"
        "[Detailed analysis of risks, threats, vulnerabilities, or complications related to this topic]\n\n"
        "## Recommendations\n"
        "[Actionable recommendations based on the findings]\n\n"
        "## Sources\n"
        "1. [Source 1 Title](URL 1)\n"
        "2. [Source 2 Title](URL 2)\n\n"
        f"Scraped Web Data:\n{sources_text}"
    )

    is_error = False
    try:
        response_text = call_gemini_api(prompt, system_instruction)
    except Exception as e:
        print(f"[!] Gemini call failed for report generation: {str(e)}")
        response_text = f"<spoken_summary>I gathered {len(sources_data)} web sources for {topic}, but could not complete the final AI summary due to an API quota limit.</spoken_summary>\n\n# Research Report: {topic}\n\nUnable to generate report: {str(e)}"
        is_error = True

    # 4. Parse spoken summary and report
    summary = f"Here is the research report on {topic}."
    report_markdown = response_text
    
    if "<spoken_summary>" in response_text and "</spoken_summary>" in response_text:
        try:
            parts = response_text.split("<spoken_summary>", 1)[1].split("</spoken_summary>", 1)
            summary = parts[0].strip()
            report_markdown = parts[1].strip()
        except Exception:
            pass
            
    # Clean tags from report_markdown just in case
    report_markdown = report_markdown.replace("<spoken_summary>", "").replace("</spoken_summary>", "").strip()

    # 5. Save report to backend/data/reports/YYYY-MM-DD-topic.md if not an error
    today = datetime.date.today().strftime("%Y-%m-%d")
    slug = "".join(c if c.isalnum() or c in " _-" else "-" for c in topic.lower()).replace(" ", "-")
    filename = f"{today}-{slug}.md"
    
    reports_dir = os.path.join(DATA_DIR, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    report_path = os.path.join(reports_dir, filename)
    
    if not is_error:
        try:
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(report_markdown)
        except Exception as e:
            print(f"[!] Failed to write report file: {str(e)}")

        # 6. Save/Register in Notes System
        note_title = f"Research Report: {topic}"
        try:
            save_markdown_note(note_title, report_markdown)
        except Exception as e:
            print(f"[!] Failed to register report as note: {str(e)}")

        # 7. Append to backend/data/research_history.json
        history_file = os.path.join(DATA_DIR, "research_history.json")
        history_entry = {
            "query": topic,
            "date": today,
            "report_file": filename,
            "sources": len(sources_data)
        }
        
        try:
            history = []
            if os.path.exists(history_file):
                with open(history_file, "r", encoding="utf-8") as f:
                    history = json.load(f)
            history.append(history_entry)
            with open(history_file, "w", encoding="utf-8") as f:
                json.dump(history, f, indent=2)
        except Exception as e:
            print(f"[!] Failed to write research history: {str(e)}")

    return {
        "success": not is_error,
        "summary": summary,
        "report_markdown": report_markdown,
        "report_path": report_path if not is_error else "",
        "sources": sources_urls
    }
