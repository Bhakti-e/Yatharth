# backend/app/social_collectors.py
import os, time, datetime, requests
from typing import List, Dict, Any

# env keys (make sure these exist in your .env)
X_BEARER = os.getenv("X_BEARER") or os.getenv("TWITTER_BEARER") or os.getenv("TWITTER_API_BEARER")
REDDIT_USER_AGENT = os.getenv("REDDIT_USER_AGENT")
YOUTUBE_KEY = os.getenv("YOUTUBE_API_KEY") or os.getenv("YOUTUBE_KEY")

def _iso_now():
    return datetime.datetime.utcnow().isoformat()

def collect_from_x(query: str = "(breaking OR #breaking OR news OR flood OR fire) -is:retweet",
                   max_results: int = 15) -> List[Dict[str, Any]]:
    """Collect recent tweets (requires bearer token). Returns normalized items."""
    if not X_BEARER:
        return []
    url = "https://api.twitter.com/2/tweets/search/recent"
    params = {
        "query": query,
        "max_results": str(min(max_results, 100)),
        "tweet.fields": "created_at,public_metrics,author_id,lang",
        "expansions": "author_id",
        "user.fields": "username,name"
    }
    headers = {"Authorization": f"Bearer {X_BEARER}"}
    try:
        r = requests.get(url, params=params, headers=headers, timeout=10)
        r.raise_for_status()
        data = r.json()
        users = {u["id"]: u for u in (data.get("includes", {}).get("users", []) or [])}
        out = []
        for t in data.get("data", []):
            author = users.get(t.get("author_id"), {})
            username = author.get("username") or ""
            out.append({
                "platform": "x",
                "author": author.get("name"),
                "author_handle": f"@{username}" if username else None,
                "author_url": f"https://x.com/{username}" if username else None,
                "url": f"https://x.com/{username}/status/{t['id']}" if username else "",
                "post_id": t["id"],
                "text": t.get("text",""),
                "timestamp": t.get("created_at") or _iso_now(),
                "extra": {"metrics": t.get("public_metrics", {})}
            })
        return out
    except Exception:
        return []

def collect_from_reddit(subs: List[str] = None, limit: int = 12) -> List[Dict[str, Any]]:
    if not REDDIT_USER_AGENT:
        return []
    subs = subs or ["news","worldnews","india","politics"]
    out = []
    headers = {"User-Agent": REDDIT_USER_AGENT}
    for s in subs:
        try:
            r = requests.get(f"https://www.reddit.com/r/{s}/new.json?limit={limit}", headers=headers, timeout=8)
            r.raise_for_status()
            for child in r.json().get("data", {}).get("children", []):
                p = child.get("data", {})
                ts = None
                if p.get("created_utc"):
                    ts = datetime.datetime.utcfromtimestamp(p.get("created_utc")).isoformat()
                out.append({
                    "platform": "reddit",
                    "author": p.get("author"),
                    "author_handle": p.get("author"),
                    "author_url": f"https://reddit.com/user/{p.get('author')}" if p.get("author") else None,
                    "url": "https://reddit.com" + p.get("permalink",""),
                    "post_id": p.get("id"),
                    "text": (p.get("title","") + ("\n\n" + (p.get("selftext") or ""))).strip(),
                    "timestamp": ts or _iso_now(),
                    "extra": {"score": p.get("score"), "num_comments": p.get("num_comments")}
                })
        except Exception:
            pass
        time.sleep(0.6)
    return out

def collect_from_youtube(q: str = "breaking news", max_results: int = 8) -> List[Dict[str, Any]]:
    if not YOUTUBE_KEY:
        return []
    url = "https://www.googleapis.com/youtube/v3/search"
    params = {"part":"snippet","q":q,"type":"video","maxResults":str(max_results),"key":YOUTUBE_KEY}
    out = []
    try:
        r = requests.get(url, params=params, timeout=8)
        r.raise_for_status()
        for item in r.json().get("items", []):
            sn = item.get("snippet", {})
            vid = item.get("id", {}).get("videoId")
            out.append({
                "platform": "youtube",
                "author": sn.get("channelTitle"),
                "author_handle": sn.get("channelId"),
                "author_url": f"https://www.youtube.com/channel/{sn.get('channelId')}" if sn.get("channelId") else None,
                "url": f"https://www.youtube.com/watch?v={vid}" if vid else "",
                "post_id": vid or item.get("id", {}).get("videoId"),
                "text": (sn.get("title","") + "\n\n" + (sn.get("description") or "")).strip(),
                "timestamp": sn.get("publishedAt") or _iso_now(),
                "extra": {}
            })
    except Exception:
        pass
    return out
