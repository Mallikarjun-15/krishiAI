"""Permitted official government source monitor respecting robots.txt and rate limits."""

from __future__ import annotations

import logging
import re
import time
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

OFFICIAL_SOURCES: list[dict[str, str]] = [
    {
        "id": "agriwelfare",
        "name": "Department of Agriculture & Farmers Welfare (GoI)",
        "url": "https://agriwelfare.gov.in/",
        "scheme_name": "Ministry of Agriculture & Farmers Welfare Notices",
        "category": "Central Ministry",
    },
    {
        "id": "myscheme",
        "name": "myScheme Portal",
        "url": "https://www.myscheme.gov.in/",
        "scheme_name": "myScheme Agriculture Directory",
        "category": "Scheme Discovery",
    },
    {
        "id": "pmkisan",
        "name": "PM-KISAN Portal",
        "url": "https://pmkisan.gov.in/",
        "scheme_name": "Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)",
        "category": "Income Support",
    },
    {
        "id": "pmfby",
        "name": "PMFBY Crop Insurance Portal",
        "url": "https://pmfby.gov.in/",
        "scheme_name": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        "category": "Crop Insurance",
    },
    {
        "id": "raitamitra",
        "name": "Karnataka Raita Mitra",
        "url": "https://raitamitra.karnataka.gov.in/",
        "scheme_name": "Karnataka Department of Agriculture",
        "category": "State Welfare",
    },
]

RELEVANT_KEYWORDS = (
    "kisan",
    "farmer",
    "scheme",
    "subsidy",
    "yojana",
    "fasal",
    "bima",
    "crop",
    "agriculture",
    "krishi",
    "raita",
    "raitha",
    "deadline",
    "installment",
    "seed",
    "fertilizer",
    "irrigation",
    "notification",
    "circular",
    "guideline",
    "ekyc",
    "e-kyc",
    "welfare",
)

DATE_PATTERN = re.compile(
    r"\b(\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|\d{4}[-/]\d{1,2}[-/]\d{1,2}|"
    r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4})\b",
    re.IGNORECASE,
)

USER_AGENT = "KrishiAI-Academic-Monitor/1.0"


def _can_fetch(url: str) -> bool:
    """Check robots.txt politely; allow if robots.txt is absent or permits fetching."""
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = RobotFileParser()
    try:
        resp = requests.get(robots_url, headers={"User-Agent": USER_AGENT}, timeout=6)
        if resp.status_code == 200:
            rp.parse(resp.text.splitlines())
            return rp.can_fetch(USER_AGENT, url)
    except Exception:
        return True
    return True


def _looks_like_challenge(html_text: str, status_code: int) -> bool:
    if status_code in (401, 403, 429):
        return True
    lowered = html_text[:4000].lower()
    markers = ("captcha", "verify you are human", "cf-turnstile", "access denied")
    return any(m in lowered for m in markers)


def fetch_source_notices(source: dict[str, str], delay_sec: float = 0.8) -> dict[str, Any]:
    """Fetch permitted public notices from one official agriculture portal."""
    url = source["url"]
    checked_at = datetime.now(timezone.utc).isoformat()

    if not _can_fetch(url):
        return {
            "source_id": source["id"],
            "source_name": source["name"],
            "source_url": url,
            "status": "blocked_by_robots",
            "checked_at": checked_at,
            "notices": [],
            "error": "Disallowed by source robots.txt policy.",
        }

    time.sleep(delay_sec)
    try:
        resp = requests.get(
            url,
            headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"},
            timeout=12,
        )
    except requests.RequestException as exc:
        return {
            "source_id": source["id"],
            "source_name": source["name"],
            "source_url": url,
            "status": "failed",
            "checked_at": checked_at,
            "notices": [],
            "error": str(exc),
        }

    if _looks_like_challenge(resp.text, resp.status_code):
        return {
            "source_id": source["id"],
            "source_name": source["name"],
            "source_url": url,
            "status": "access_restricted",
            "checked_at": checked_at,
            "notices": [],
            "error": f"Portal returned status {resp.status_code} or anti-bot gate; skipped without bypassing.",
        }

    if resp.status_code >= 400:
        return {
            "source_id": source["id"],
            "source_name": source["name"],
            "source_url": url,
            "status": "failed",
            "checked_at": checked_at,
            "notices": [],
            "error": f"HTTP {resp.status_code}",
        }

    soup = BeautifulSoup(resp.text, "html.parser")
    seen_titles: set[str] = set()
    notices: list[dict[str, Any]] = []

    for anchor in soup.find_all("a", href=True):
        title = " ".join(anchor.get_text(" ", strip=True).split())
        if len(title) < 16 or len(title) > 260:
            continue
        lowered = title.lower()
        if not any(kw in lowered for kw in RELEVANT_KEYWORDS):
            continue

        norm_key = lowered
        if norm_key in seen_titles:
            continue
        seen_titles.add(norm_key)

        href = urljoin(url, anchor["href"])
        date_match = DATE_PATTERN.search(title)
        published_date = date_match.group(1) if date_match else checked_at[:10]

        notices.append(
            {
                "title": title,
                "scheme_name": source["scheme_name"],
                "department": source["name"],
                "category": source["category"],
                "source_url": href,
                "portal_url": url,
                "published_date": published_date,
                "raw_text": title,
            }
        )
        if len(notices) >= 12:
            break

    return {
        "source_id": source["id"],
        "source_name": source["name"],
        "source_url": url,
        "status": "success",
        "checked_at": checked_at,
        "notices": notices,
        "error": None,
    }
