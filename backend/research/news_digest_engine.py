import sys
import os
import datetime
import json
from typing import Dict, Any, List

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from research import search_provider, scrapling_engine, content_cleaner, source_ranker, cache_manager
from memory.memory_classifier import call_gemini_api
from notes.note_manager import save_markdown_note

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

def generate_news_digest(topic: str, period: str = "24h") -> Dict[str, Any]:
    """
    Builds a news digest for a given topic.
    Returns:
        Dict: {"summary": str, "report_markdown": str, "report_path": str, "sources": List[str]}
    """
    # 1. Check cache first
    cached = cache_manager.get_cached_news(topic)
    if cached:
        print(f"[*] News digest cache hit for: {topic}")
        # Add marker to status
        from research import research_manager
        research_manager.set_status("💾 Using Cached Research...")
        return cached

    from research import research_manager
    research_manager.set_status("🔍 Searching Web...")
    
    # 2. Search for news
    query = f"{topic} news latest"
    raw_results = search_provider.search(query, num_results=10)
    if not raw_results:
        return {
            "summary": f"I couldn't find any recent news search results for {topic}.",
            "report_markdown": f"# News Digest: {topic}\n\nNo recent news found.",
            "report_path": "",
            "sources": []
        }

    # 3. Rank sources
    ranked_results = source_ranker.rank_sources(raw_results, query)
    top_results = ranked_results[:8]  # Limit to top 8 news sources for speed

    # 4. Scrape and clean content
    research_manager.set_status("🌐 Scraping Sources...")
    scraped_articles = []
    sources_urls = []
    
    for i, res in enumerate(top_results):
        url = res["url"]
        sources_urls.append(url)
        print(f"[*] Scraping news source {i+1}/{len(top_results)}: {url}")
        
        extracted = scrapling_engine.extract_page(url)
        content = extracted.get("content", "")
        
        research_manager.set_status(f"🧹 Cleaning Content ({i+1}/{len(top_results)})...")
        cleaned_text = content_cleaner.clean_html(content)
        
        if len(cleaned_text) > 100:
            scraped_articles.append({
                "title": res.get("title", extracted.get("title", "Untitled")),
                "url": url,
                "text": cleaned_text
            })

    if not scraped_articles:
        return {
            "summary": f"I found news links but was unable to scrape their content for {topic}.",
            "report_markdown": f"# News Digest: {topic}\n\nFailed to scrape content from sources.",
            "report_path": "",
            "sources": sources_urls
        }

    # 5. Generate news digest using Gemini
    research_manager.set_status("🧠 Generating Report...")
    
    # Compile prompt
    today_str = datetime.date.today().strftime("%Y-%m-%d")
    
    articles_context = ""
    for i, art in enumerate(scraped_articles):
        articles_context += f"--- SOURCE {i+1} ---\nTitle: {art['title']}\nURL: {art['url']}\nContent:\n{art['text'][:3000]}\n\n"

    system_instruction = (
        "You are an expert news curator and analyst. Your goal is to build a structured, concise daily news digest based on the provided articles. "
        "Deduplicate different sources covering the same headlines. Structure your output exactly as specified."
    )

    prompt = (
        f"Generate a Daily News Digest for the topic: '{topic}' for the date {today_str}.\n\n"
        f"Provide a brief, engaging 1-2 sentence spoken summary wrapped in `<spoken_summary>...</spoken_summary>` tags. "
        "This spoken summary should highlight the single biggest development. NEVER end with a question, offer, or conversational closer like 'Anything else, sir?' or 'Would you like more details?'.\n\n"
        "Following that, output the full markdown digest containing:\n"
        "# Daily News Digest: [Topic]\n\n"
        "## Today's Headlines\n"
        "- Bullet points of top news headlines\n\n"
        "## Summary\n"
        "A brief overview paragraph of the current state of developments.\n\n"
        "## Important Developments\n"
        "Group the stories into 2-3 logical categories/themes, with 1-2 paragraphs analyzing what happened. "
        "Reference sources using bracketed numbers corresponding to the Sources section (e.g., [1], [2]).\n\n"
        "## Sources\n"
        "1. [Source Title](URL)\n"
        "2. [Source Title](URL)\n\n"
        f"Articles data:\n{articles_context}"
    )

    try:
        response_text = call_gemini_api(prompt, system_instruction)
    except Exception as e:
        print(f"[!] Gemini call failed for news digest: {str(e)}")
        response_text = f"<spoken_summary>Here is the news digest for {topic}.</spoken_summary>\n\n# Daily News Digest: {topic}\n\nUnable to generate via Gemini: {str(e)}"

    # 6. Parse spoken summary and report
    summary = f"Here is the latest news digest for {topic}."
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

    # 7. Save digest report to file
    today = datetime.date.today().strftime("%Y-%m-%d")
    slug = "".join(c if c.isalnum() or c in " _-" else "-" for c in topic.lower()).replace(" ", "-")
    filename = f"{today}-news-digest-{slug}.md"
    
    reports_dir = os.path.join(DATA_DIR, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    report_path = os.path.join(reports_dir, filename)
    
    try:
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report_markdown)
    except Exception as e:
        print(f"[!] Failed to write news digest report file: {str(e)}")

    # 8. Register as a Note
    note_title = f"News Digest: {topic}"
    try:
        save_markdown_note(note_title, report_markdown)
    except Exception as e:
        print(f"[!] Failed to save news digest as note: {str(e)}")

    # 9. Log in history
    history_file = os.path.join(DATA_DIR, "research_history.json")
    history_entry = {
        "query": f"News Digest: {topic}",
        "date": today,
        "report_file": filename,
        "sources": len(scraped_articles)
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

    final_result = {
        "summary": summary,
        "report_markdown": report_markdown,
        "report_path": report_path,
        "sources": sources_urls
    }

    # 10. Cache news digest
    cache_manager.save_cached_news(topic, final_result)
    
    return final_result
