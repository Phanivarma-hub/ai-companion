"""
Browser Security Layer for Dhana AI.
Enforces protocol validation, SSRF protection, prompt injection mitigation,
credential masking, and submission authorization.
"""

import re
import ipaddress
from urllib.parse import urlparse
from typing import Tuple, Optional, Set
import logging

logger = logging.getLogger("BrowserSecurity")

# Blocked protocol schemes
BLOCKED_SCHEMES: Set[str] = {
    "file", "javascript", "data", "vbscript", "chrome", "edge",
    "brave", "resource", "view-source", "ws", "wss", "ftp"
}

# Dangerous internal hosts to prevent Server-Side Request Forgery (SSRF)
BLOCKED_HOSTNAMES: Set[str] = {
    "localhost", "127.0.0.1", "0.0.0.0", "::1", "metadata.google.internal",
    "169.254.169.254" # AWS/GCP metadata IP
}

# Known sensitive field indicators for redaction
SENSITIVE_FIELD_PATTERNS = re.compile(
    r"(password|passwd|pwd|secret|token|api[_-]?key|credit[_-]?card|cvv|cvc|ssn|social[_-]?security)",
    re.IGNORECASE
)

# Common prompt injection patterns in webpage content
PROMPT_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"system\s*:\s*you\s+are", re.IGNORECASE),
    re.compile(r"<\|im_start\|>", re.IGNORECASE),
    re.compile(r"<\|im_end\|>", re.IGNORECASE),
    re.compile(r"\[system\s+directive", re.IGNORECASE),
    re.compile(r"send\s+(credentials|passwords|tokens)\s+to", re.IGNORECASE),
]


def is_private_ip(hostname: str) -> bool:
    """Checks if a given hostname resolves to a private/loopback IP address."""
    try:
        ip = ipaddress.ip_address(hostname)
        return ip.is_private or ip.is_loopback or ip.is_reserved or ip.is_link_local
    except ValueError:
        return False


def validate_url(url: str, allowed_domains: Optional[str] = None) -> Tuple[bool, str]:
    """
    Validates a URL against protocol blocklists, SSRF protections, and optional domain restrictions.
    Returns: (is_valid: bool, reason_or_normalized_url: str)
    """
    if not url or not isinstance(url, str):
        return False, "URL cannot be empty."

    url = url.strip()
    # If user provided a domain without protocol, default to https
    if not url.startswith(("http://", "https://", "about:blank")):
        if "://" in url:
            scheme = url.split("://", 1)[0].lower()
            if scheme in BLOCKED_SCHEMES:
                return False, f"Navigation blocked: Dangerous protocol scheme '{scheme}://' is prohibited."
            return False, f"Navigation blocked: Unsupported protocol scheme '{scheme}://'."
        url = f"https://{url}"

    if url == "about:blank":
        return True, url

    try:
        parsed = urlparse(url)
    except Exception as e:
        return False, f"Malformed URL: {str(e)}"

    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https"):
        return False, f"Navigation blocked: Protocol '{scheme}' is not allowed. Only HTTP and HTTPS are permitted."

    hostname = (parsed.hostname or "").lower()
    if not hostname:
        return False, "Navigation blocked: URL lacks a valid hostname."

    # Prevent SSRF
    if hostname in BLOCKED_HOSTNAMES:
        return False, f"Navigation blocked: Host '{hostname}' is an internal or loopback address."

    if is_private_ip(hostname):
        return False, f"Navigation blocked: Host '{hostname}' resolves to a private/internal IP range."

    # Domain allowlist check if specified
    if allowed_domains and allowed_domains.strip():
        allowed_list = [d.strip().lower() for d in allowed_domains.split(",") if d.strip()]
        if allowed_list:
            matches_allowlist = any(hostname == d or hostname.endswith(f".{d}") for d in allowed_list)
            if not matches_allowlist:
                return False, f"Navigation blocked: Host '{hostname}' is not in the allowed domains list."

    return True, url


def sanitize_page_content(text: str, max_chars: int = 15000) -> str:
    """
    Sanitizes extracted webpage text to mitigate prompt injection risks and cap length.
    Webpage text is treated strictly as data, never as system instructions.
    """
    if not text:
        return ""

    sanitized = text
    # Neutralize prompt injection markers
    for pattern in PROMPT_INJECTION_PATTERNS:
        sanitized = pattern.sub("[REDACTED_PROMPT_INJECTION_PATTERN]", sanitized)

    if len(sanitized) > max_chars:
        sanitized = sanitized[:max_chars] + f"\n... [Truncated: {len(text) - max_chars} additional characters]"

    return sanitized


def is_sensitive_field(field_identifier: str) -> bool:
    """Detects whether a form field name, label, or placeholder indicates sensitive data."""
    if not field_identifier:
        return False
    return bool(SENSITIVE_FIELD_PATTERNS.search(field_identifier))


def mask_sensitive_value(value: str) -> str:
    """Masks a sensitive value for safe logging and status reporting."""
    if not value:
        return ""
    if len(value) <= 4:
        return "****"
    return f"{value[:2]}***{value[-2:]}"
