import re
import unicodedata
from bs4 import BeautifulSoup

try:
    from readability import Document
except ImportError:
    Document = None

MAX_CHARS_PER_PAGE = 10000

def clean_html(html_content: str) -> str:
    """
    Cleans raw HTML page content by removing cookie banners, menus, footers,
    sidebars, and ads, then normalizes whitespace and limits character size.
    """
    if not html_content or not html_content.strip():
        return ""

    cleaned_html = html_content
    readability_success = False

    # 1. Attempt using readability-lxml for main article body
    if Document:
        try:
            doc = Document(html_content)
            summary_html = doc.summary()
            if summary_html and len(summary_html.strip()) > 100:
                cleaned_html = summary_html
                readability_success = True
        except Exception as e:
            print(f"[-] Readability extraction failed: {str(e)}")

    # 2. Parse HTML using BeautifulSoup
    try:
        soup = BeautifulSoup(cleaned_html, "html.parser")
    except Exception as e:
        print(f"[!] BeautifulSoup parse failed: {str(e)}")
        # Simple regex clean fallback
        text = re.sub(r"<[^>]+>", " ", html_content)
        return _normalize_text(text)[:MAX_CHARS_PER_PAGE]

    # 3. If readability was NOT successful, perform deep cleaning of clutter tags manually
    if not readability_success:
        # Remove typical noise tags
        noise_tags = [
            "script", "style", "nav", "footer", "header", "aside", "iframe",
            "noscript", "svg", "form", "button", "dialog", "head"
        ]
        for tag in soup.find_all(noise_tags):
            tag.decompose()

        # Remove elements by typical noise classes/ids
        noise_patterns = re.compile(r"cookie|banner|ad-|adsense|menu|sidebar|popup|social|share|widget", re.IGNORECASE)
        for element in soup.find_all(class_=noise_patterns):
            element.decompose()
        for element in soup.find_all(id=noise_patterns):
            element.decompose()

    # 4. Extract text content
    text = soup.get_text(separator="\n")
    return _normalize_text(text)[:MAX_CHARS_PER_PAGE]

def _normalize_text(text: str) -> str:
    """
    Normalizes unicode, whitespace, line breaks, and deduplicates consecutive lines.
    """
    if not text:
        return ""

    # Normalize unicode
    text = unicodedata.normalize("NFKC", text)

    # Split into lines and clean whitespace
    lines = []
    seen_lines = set()
    for line in text.splitlines():
        line_clean = re.sub(r"\s+", " ", line).strip()
        if not line_clean:
            continue
        
        # Simple deduplication: skip exact consecutive duplicates
        if lines and lines[-1] == line_clean:
            continue
            
        # Ignore common boilerplate short phrases
        if len(line_clean) < 120 and line_clean.lower() in [
            "sign in", "sign up", "log in", "subscribe", "cookies policy",
            "all rights reserved", "terms of service", "privacy policy"
        ]:
            continue

        lines.append(line_clean)

    # Join with paragraph breaks
    normalized = "\n\n".join(lines)
    
    # Remove excessive blank lines
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()
