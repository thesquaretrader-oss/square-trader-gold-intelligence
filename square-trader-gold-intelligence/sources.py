import datetime as dt
import hashlib
import logging
import re
import requests
import feedparser
from dateutil import parser as dateparser

log = logging.getLogger(__name__)
TIMEOUT = 20

RSS_FEEDS = [
    ("Federal Reserve", "https://www.federalreserve.gov/feeds/press_all.xml", "official"),
    ("US Treasury", "https://home.treasury.gov/news/press-releases/feed", "official"),
    ("BLS", "https://www.bls.gov/feed/news_release.rss", "official"),
    ("BEA", "https://www.bea.gov/news/blog/rss.xml", "official"),
    ("Reuters World", "https://feeds.reuters.com/Reuters/worldNews", "media"),
]

KEYWORDS = [
    "gold", "bullion", "dollar", "dxy", "federal reserve", "fed",
    "interest rate", "inflation", "cpi", "pce", "payroll", "nfp",
    "unemployment", "treasury yield", "real yield", "sanction",
    "tariff", "war", "ceasefire", "geopolitical", "central bank",
    "oil", "china", "iran", "israel", "ukraine", "trade"
]

def _clean(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()

def _story_id(url, title):
    return hashlib.sha256((url or title).encode("utf-8")).hexdigest()[:20]

def collect_rss():
    stories = []
    for publisher, url, source_type in RSS_FEEDS:
        try:
            parsed = feedparser.parse(url)
            for entry in parsed.entries[:30]:
                title = _clean(getattr(entry, "title", ""))
                summary = _clean(getattr(entry, "summary", ""))
                link = getattr(entry, "link", "")
                haystack = (title + " " + summary).lower()
                if not any(k in haystack for k in KEYWORDS):
                    continue
                published = getattr(entry, "published", "") or getattr(entry, "updated", "")
                try:
                    published_at = dateparser.parse(published).isoformat() if published else ""
                except Exception:
                    published_at = ""
                stories.append({
                    "id": _story_id(link, title), "title": title,
                    "summary": summary[:1800], "url": link,
                    "publisher": publisher, "source_type": source_type,
                    "published_at": published_at
                })
        except Exception as exc:
            log.warning("RSS source failed (%s): %s", publisher, exc)
    return stories

def collect_gdelt():
    query = '(gold OR "US dollar" OR "Federal Reserve" OR inflation OR sanctions OR tariff OR war OR "Treasury yield")'
    url = "https://api.gdeltproject.org/api/v2/doc/doc"
    params = {
        "query": query, "mode": "ArtList", "format": "json",
        "sort": "DateDesc", "maxrecords": 50
    }
    stories = []
    try:
        response = requests.get(url, params=params, timeout=TIMEOUT,
                                headers={"User-Agent": "SquareTraderGoldIntelligence/1.0"})
        response.raise_for_status()
        payload = response.json()
        for item in payload.get("articles", []):
            title = _clean(item.get("title", ""))
            link = item.get("url", "")
            if not title or not link:
                continue
            stories.append({
                "id": _story_id(link, title), "title": title,
                "summary": _clean(item.get("seendate", "")),
                "url": link, "publisher": item.get("domain", "GDELT-indexed source"),
                "source_type": "aggregated_media",
                "published_at": item.get("seendate", "")
            })
    except Exception as exc:
        log.warning("GDELT query failed: %s", exc)
    return stories

def collect_all():
    merged = {}
    for story in collect_rss() + collect_gdelt():
        merged[story["id"]] = story
    # Newest first when timestamps are present; retain unknown dates afterward.
    return sorted(merged.values(), key=lambda s: s.get("published_at") or "", reverse=True)
