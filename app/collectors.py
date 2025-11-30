# backend/app/collectors.py
import os
import time
import requests
import feedparser

NEWS_API_KEY = os.environ.get("NEWS_API_KEY", "").strip()

# A small curated list of reliable news RSS feeds (global + india)
RSS_FEEDS = {
    "Reuters World": "http://feeds.reuters.com/Reuters/worldNews",
    "BBC World": "http://feeds.bbci.co.uk/news/world/rss.xml",
    "NYTimes World": "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
    "The Guardian": "https://www.theguardian.com/world/rss",
    "Al Jazeera": "https://www.aljazeera.com/xml/rss/all.xml",
    # India-specific
    "The Hindu": "https://www.thehindu.com/news/feeder/default.rss",
    "Indian Express": "https://indianexpress.com/section/india/feed/",
    "NDTV News": "https://feeds.feedburner.com/ndtvnews-latest"
}

def _fetch_newsapi_top(country=None, page_size=20):
    """Fetch top headlines from NewsAPI.org (if NEWS_API_KEY provided)."""
    if not NEWS_API_KEY:
        return []
    try:
        params = {"apiKey": NEWS_API_KEY, "pageSize": page_size}
        if country:
            params["country"] = country
        else:
            params["language"] = "en"
        resp = requests.get("https://newsapi.org/v2/top-headlines", params=params, timeout=6)
        data = resp.json()
        out = []
        for a in data.get("articles", []):
            out.append({
                "title": a.get("title") or a.get("description") or "",
                "link": a.get("url") or "",
                "source": (a.get("source") or {}).get("name") or "NewsAPI",
                "published": a.get("publishedAt"),
                "country": country
            })
        return out
    except Exception:
        return []

def _fetch_rss_feeds(limit_per_feed=6):
    items = []
    for name, url in RSS_FEEDS.items():
        try:
            d = feedparser.parse(url)
            entries = d.get("entries", [])[:limit_per_feed]
            for e in entries:
                items.append({
                    "title": e.get("title") or "",
                    "link": e.get("link") or "",
                    "source": name,
                    "published": e.get("published") or e.get("updated"),
                    "country": None
                })
        except Exception:
            continue
    return items

def get_all_sources(limit_per_feed: int = 5):
    """
    Return a list of items (dicts) combining:
      - NewsAPI global/top headlines (if key present)
      - RSS feeds
    Items are sorted by available published time (newest first) when possible.
    """
    items = []
    # 1) newsapi world (fast)
    items += _fetch_newsapi_top(country=None, page_size=limit_per_feed) if NEWS_API_KEY else []
    # 2) RSS
    items += _fetch_rss_feeds(limit_per_feed=limit_per_feed)
    # dedupe by title (simple)
    seen = set()
    out = []
    for it in items:
        title = (it.get("title") or "").strip()
        if not title or title in seen:
            continue
        seen.add(title)
        out.append(it)
    # keep limit
    return out[: limit_per_feed * 8]

def get_india_sources(limit_per_feed: int = 5):
    """Return a shorter focused list for India (try NewsAPI with country 'in' first)."""
    items = []
    if NEWS_API_KEY:
        items += _fetch_newsapi_top(country="in", page_size=limit_per_feed)
    # also include Indian RSS from RSS_FEEDS (they're included in get_all_sources)
    # return deduped slice
    seen = set()
    out = []
    for it in items:
        t = (it.get("title") or "").strip()
        if not t or t in seen:
            continue
        seen.add(t)
        out.append(it)
    return out[:limit_per_feed]
