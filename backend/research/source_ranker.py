import urllib.parse
from typing import List, Dict, Any

try:
    import tldextract
except ImportError:
    tldextract = None

# Reputable news, tech, and encyclopedia domains
REPUTABLE_DOMAINS = {
    "wikipedia.org", "reuters.com", "bloomberg.com", "apnews.com", "nytimes.com",
    "wired.com", "techcrunch.com", "nature.com", "science.org", "sciencedirect.com",
    "ncbi.nlm.nih.gov", "github.com", "medium.com", "arxiv.org", "bleepingcomputer.com",
    "darkreading.com", "cisa.gov", "mitre.org", "nist.gov", "microsoft.com", "apple.com"
}

# Spam/Ad keywords inside domain name
SPAM_KEYWORDS = {
    "spam", "coupon", "discount", "free-download", "crack", "torrent", "adclick", "affiliate"
}

def rank_sources(sources: List[Dict[str, Any]], query: str = "") -> List[Dict[str, Any]]:
    """
    Ranks search results by domain reputation and relevance, penalizing duplicate domains.
    Returns:
        List[Dict[str, Any]]: Sorted list of sources.
    """
    ranked_list = []
    domain_counts = {}

    for src in sources:
        url = src.get("url", "")
        if not url:
            continue

        score = 50.0  # Base score
        domain = ""
        suffix = ""

        # Extract domain information
        if tldextract:
            try:
                extracted = tldextract.extract(url)
                domain = f"{extracted.domain}.{extracted.suffix}"
                suffix = extracted.suffix.lower()
            except Exception:
                pass
        
        if not domain:
            # Fallback simple URL parsing
            try:
                parsed = urllib.parse.urlparse(url)
                domain = parsed.netloc.lower()
                if domain.startswith("www."):
                    domain = domain[4:]
            except Exception:
                pass

        # 1. Prioritize TLD extensions
        if suffix in ["gov", "edu", "mil", "int"]:
            score += 25.0
        elif suffix == "org":
            score += 10.0

        # 2. Prioritize reputable domains
        if domain in REPUTABLE_DOMAINS:
            score += 20.0

        # 3. Penalize spam keywords in URL
        url_lower = url.lower()
        for kw in SPAM_KEYWORDS:
            if kw in url_lower:
                score -= 30.0

        # 4. Domain diversity penalty (penalize duplicate domains)
        domain_counts[domain] = domain_counts.get(domain, 0) + 1
        if domain_counts[domain] > 1:
            # First instance has no penalty, subsequent ones have increasing penalty
            score -= (domain_counts[domain] - 1) * 15.0

        # 5. Query matching boost (title or snippet containing terms)
        if query:
            terms = query.lower().split()
            title_lower = src.get("title", "").lower()
            snippet_lower = src.get("snippet", "").lower()
            match_count = 0
            for term in terms:
                if len(term) > 2:
                    if term in title_lower:
                        match_count += 3
                    if term in snippet_lower:
                        match_count += 1
            score += match_count * 2.0

        ranked_list.append((src, score))

    # Sort descending by score
    ranked_list.sort(key=lambda x: x[1], reverse=True)
    return [item[0] for item in ranked_list]
