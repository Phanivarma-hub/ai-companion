import sys
import os
import time
import threading
from typing import Dict, Any, List

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from research import search_provider, scrapling_engine, content_cleaner, source_ranker, cache_manager, report_generator, news_digest_engine
from memory.memory_classifier import call_gemini_api

# Global thread-safe status tracking
_status_lock = threading.Lock()
_current_status = "idle"

def get_status() -> str:
    """Returns the current active research engine status label."""
    with _status_lock:
        return _current_status

def set_status(status_str: str):
    """Sets the current active research engine status label."""
    global _current_status
    with _status_lock:
        _current_status = status_str
        try:
            print(f"[Research Status Update] -> {status_str}")
        except Exception:
            try:
                # Fallback to ascii/safe characters if standard output cannot encode the emojis
                safe_str = status_str.encode("ascii", errors="replace").decode("ascii")
                print(f"[Research Status Update] -> {safe_str}")
            except Exception:
                pass

# System Configuration Limits
MAX_URLS = 20
MAX_CHARS_PER_PAGE = 10000
MAX_TOTAL_CONTENT = 100000
TIMEOUT = 30
MAX_RESEARCH_DURATION = 120.0

def scrape_url_workflow(url: str) -> Dict[str, Any]:
    """Reads a single webpage content and cleans it."""
    set_status("🌐 Scraping Sources...")
    try:
        extracted = scrapling_engine.extract_page(url)
        content = extracted.get("content", "")
        
        set_status("🧹 Cleaning Content...")
        cleaned = content_cleaner.clean_html(content)
        
        set_status("idle")
        return {
            "success": True,
            "title": extracted.get("title") or "Webpage Content",
            "content": cleaned,
            "url": url
        }
    except Exception as e:
        set_status("idle")
        return {
            "success": False,
            "message": f"Failed to scrape url: {str(e)}",
            "data": {}
        }

def summarize_website_workflow(url: str) -> Dict[str, Any]:
    """Scrapes a webpage and calls Gemini to create a summary."""
    try:
        scrape_res = scrape_url_workflow(url)
        if not scrape_res.get("success"):
            return {
                "success": False,
                "message": scrape_res.get("message", "Scrape failed."),
                "data": {}
            }
            
        content = scrape_res.get("content", "")
        title = scrape_res.get("title", "")
        
        set_status("🧠 Generating Report...")
        prompt = (
            f"Please summarize this webpage. Content title: '{title}' (URL: {url}).\n\n"
            "Format your response with the following sections:\n"
            "# Summary: [Page Title]\n"
            "**Key Points:**\n"
            "- Point 1\n"
            "- Point 2\n\n"
            "**Source:** [Page Title](URL)\n\n"
            f"Webpage Content:\n{content[:8000]}"
        )
        
        system_instruction = "You are a concise information summarizer. Extract only core facts and summarize the page."
        
        summary = call_gemini_api(prompt, system_instruction)
        
        # Build standard spoken summary for Gemini Live
        spoken_prompt = f"Provide a brief 1-sentence factual summary of this webpage. Do NOT end with a question, offer, or conversational closer like 'Anything else, sir?' or 'Would you like...':\n{summary}"
        spoken_summary = call_gemini_api(spoken_prompt, "You are a concise factual summarizer. State only the findings. Under no circumstances should you ask a question or offer additional help.")

        set_status("idle")
        return {
            "success": True,
            "summary": spoken_summary.strip(),
            "report_markdown": summary,
            "report_path": "",
            "sources": [url]
        }
    except Exception as e:
        set_status("idle")
        return {
            "success": False,
            "message": f"Failed to summarize website: {str(e)}",
            "data": {}
        }

def research_topic_workflow(topic: str, sources: int = 10) -> Dict[str, Any]:
    """Performs structured web research using cache, ranking, and Gemini report generator."""
    start_time = time.time()
    
    # Cap sources at MAX_URLS
    sources_limit = min(sources, MAX_URLS)
    
    # 1. Check cache first
    cached = cache_manager.get_cached_research(topic)
    if cached:
        set_status("💾 Using Cached Research...")
        time.sleep(1.0)  # Brief sleep for status visual
        set_status("idle")
        return cached

    # 2. Search web
    set_status("🔍 Searching Web...")
    raw_results = search_provider.search(topic, num_results=sources_limit)
    if not raw_results:
        set_status("idle")
        return {
            "success": True,
            "summary": f"I couldn't find any search results online for the topic: {topic}.",
            "report_markdown": f"# Research Report: {topic}\n\nNo search results found.",
            "report_path": "",
            "sources": []
        }

    # 3. Rank sources
    set_status("📊 Ranking Sources...")
    ranked_results = source_ranker.rank_sources(raw_results, topic)
    
    # 4. Scrape top sources with limits checks
    set_status("🌐 Scraping Sources...")
    scraped_content = []
    sources_urls = []
    total_chars_scraped = 0
    
    for i, res in enumerate(ranked_results):
        # Limit check: total research duration
        if time.time() - start_time > MAX_RESEARCH_DURATION:
            print("[!] Research duration limit hit. Stopping scraping.")
            break
            
        # Limit check: max scraped chars
        if total_chars_scraped >= MAX_TOTAL_CONTENT:
            print("[!] Max total content limit hit. Stopping scraping.")
            break

        url = res["url"]
        sources_urls.append(url)
        print(f"[*] Scraping source {i+1}/{len(ranked_results)}: {url}")
        
        try:
            extracted = scrapling_engine.extract_page(url)
            page_content = extracted.get("content", "")
            
            set_status(f"🧹 Cleaning Content ({i+1}/{len(ranked_results)})...")
            cleaned_text = content_cleaner.clean_html(page_content)
            
            if len(cleaned_text) > 100:
                scraped_content.append({
                    "title": res.get("title", extracted.get("title", "Untitled")),
                    "url": url,
                    "text": cleaned_text
                })
                total_chars_scraped += len(cleaned_text)
        except Exception as e:
            print(f"[!] Error processing source {url}: {str(e)}")

    if not scraped_content:
        set_status("idle")
        return {
            "success": True,
            "summary": f"I found links for {topic} but was unable to extract any readable content.",
            "report_markdown": f"# Research Report: {topic}\n\nFailed to scrape content from links.",
            "report_path": "",
            "sources": sources_urls
        }

    # 5. Generate and register report
    set_status("🧠 Generating Report...")
    try:
        report_result = report_generator.generate_report(topic, scraped_content)
        
        # Save to cache only if report generation actually succeeded
        if report_result.get("success", False) and "Unable to generate report" not in report_result.get("report_markdown", ""):
            cache_manager.save_cached_research(topic, report_result)
        
        set_status("idle")
        return report_result
    except Exception as e:
        set_status("idle")
        return {
            "success": False,
            "message": f"Failed to generate report: {str(e)}",
            "data": {}
        }

def news_digest_workflow(topic: str, period: str = "24h") -> Dict[str, Any]:
    """Wraps news digest generation."""
    try:
        res = news_digest_engine.generate_news_digest(topic, period)
        res["success"] = True
        set_status("idle")
        return res
    except Exception as e:
        set_status("idle")
        return {
            "success": False,
            "message": f"Failed to generate news digest: {str(e)}",
            "data": {}
        }

def multi_page_research_workflow(topic: str, max_sources: int = 20) -> Dict[str, Any]:
    """Performs deep research across many sources (up to 20)."""
    # Cap sources at 20
    sources_limit = min(max_sources, 20)
    return research_topic_workflow(topic, sources=sources_limit)
