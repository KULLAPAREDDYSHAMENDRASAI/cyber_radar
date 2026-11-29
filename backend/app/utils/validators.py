"""URL, HTML, and prompt-injection safety validators."""
import ipaddress
import re
import socket
from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode
from bs4 import BeautifulSoup

_BLOCKED_SCHEMES = {"javascript", "data", "vbscript", "file", "ftp"}
_TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "fbclid",
    "gclid",
    "ref",
}


def is_private_or_loopback_host(hostname: str) -> bool:
    """Return True if hostname resolves to loopback, private, link-local, or reserved IP."""
    if not hostname:
        return True
    lower = hostname.lower().strip("[]")
    if lower in {"localhost", "localhost.localdomain", "0.0.0.0", "169.254.169.254", "metadata.google.internal"}:
        return True
    try:
        ip_obj = ipaddress.ip_address(lower)
        return (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        )
    except ValueError:
        pass

    # Check DNS resolution if available, blocking internal resolutions
    try:
        infos = socket.getaddrinfo(lower, None, proto=socket.IPPROTO_TCP)
        for info in infos:
            ip_str = info[4][0].split("%")[0]
            ip_obj = ipaddress.ip_address(ip_str)
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_multicast
                or ip_obj.is_reserved
                or ip_obj.is_unspecified
            ):
                return True
    except socket.gaierror:
        # Unresolvable offline/test domain names are checked syntactically only
        return False
    return False


def validate_safe_external_url(url: str, resolve_dns: bool = False) -> tuple[bool, str]:
    """Validate an external URL is http/https and does not target internal/SSRF destinations."""
    if not url or not isinstance(url, str):
        return False, "Empty URL"
    trimmed = url.strip()
    if len(trimmed) > 1000:
        return False, "URL exceeds maximum length"
    try:
        parsed = urlparse(trimmed)
    except Exception:
        return False, "Malformed URL"

    scheme = parsed.scheme.lower()
    if scheme in _BLOCKED_SCHEMES or scheme not in {"http", "https"}:
        return False, f"Disallowed URL scheme: {scheme or 'missing'}"
    if not parsed.netloc or not parsed.hostname:
        return False, "Missing URL host"
    if parsed.username or parsed.password:
        return False, "Credentials in URL are disallowed"

    hostname = parsed.hostname.lower().strip("[]")
    if hostname in {"localhost", "localhost.localdomain", "0.0.0.0", "169.254.169.254", "metadata.google.internal"}:
        return False, "Loopback or metadata host disallowed"
    try:
        ip_obj = ipaddress.ip_address(hostname)
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        ):
            return False, "Private or loopback IP disallowed"
    except ValueError:
        if resolve_dns and is_private_or_loopback_host(hostname):
            return False, "Host resolves to private or loopback address"

    return True, trimmed


def canonicalize_url(url: str) -> str:
    """Normalize URL for duplicate detection (lowercase host, strip tracking params & trailing slash)."""
    ok, clean = validate_safe_external_url(url, resolve_dns=False)
    if not ok:
        return url.strip()
    parsed = urlparse(clean)
    query_items = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if k.lower() not in _TRACKING_PARAMS
    ]
    path = parsed.path.rstrip("/") or "/"
    return urlunparse(
        (
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            path,
            "",
            urlencode(sorted(query_items)),
            "",
        )
    )


def sanitize_html_text(raw_html: str, max_len: int = 4000) -> str:
    """Strip HTML tags, scripts, and control characters from untrusted scraped text."""
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    for tag in soup(["script", "style", "iframe", "object", "embed", "noscript"]):
        tag.decompose()
    text = soup.get_text(" ", strip=True)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_len]


def wrap_untrusted_event_text(text: str, max_len: int = 3500) -> str:
    """Sanitize and wrap untrusted scraped text to mitigate prompt injection."""
    clean = sanitize_html_text(text, max_len=max_len)
    # Strip tag-like delimiter breakouts
    clean = clean.replace("<untrusted_event_data>", "").replace("</untrusted_event_data>", "")
    return f"<untrusted_event_data>\n{clean}\n</untrusted_event_data>"
