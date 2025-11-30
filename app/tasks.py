# backend/app/tasks.py
import os
import time
import json
from typing import List, Dict, Any
import json, datetime
from app.models import Claim, Mention
from app.social_collectors import collect_from_x, collect_from_reddit, collect_from_youtube

from app.config import Config
from app.models import Claim
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# try ddgs / ddg first
try:
    from ddgs import DDGS
except Exception:
    try:
        from duckduckgo_search import DDGS  # fallback for older naming
    except Exception:
        DDGS = None

import requests
import subprocess

from app.collectors import get_all_sources, get_india_sources

_engine = create_engine(Config.DATABASE_URL, future=True)
_Session = sessionmaker(bind=_engine, autoflush=False, autocommit=False)


def _search_web_simple(query: str, max_results: int = 4) -> List[Dict[str, Any]]:
    """Small, fast web search fallback using ddgs or skip if not available."""
    results = []
    if DDGS:
        try:
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=max_results):
                    results.append({
                        "title": r.get("title") or "",
                        "link": r.get("href") or r.get("url") or "",
                        "snippet": r.get("body") or ""
                    })
            if results:
                return results
        except Exception:
            pass
    # fallback: no-search; return empty list (heuristic will rely on collected feeds)
    return []


def _simple_rule_verdict(claim: str, searches: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Fast heuristic:
     - if authoritative domains found -> Verified
     - if negative terms -> False
     - fallback -> Unverified
    Designed to run quickly.
    """
    lc = (claim or "").lower()
    authoritative = ["nytimes", "reuters", "bbc", "aljazeera", "theguardian", "the hindu", "washingtonpost", "apnews"]
    negative_terms = ["hoax", "fake", "satire", "misinformation", "false", "debunk"]

    authority_hits = 0
    negative_hits = 0
    for r in (searches or []):
        t = (r.get("title") or "").lower()
        s = (r.get("snippet") or "").lower()
        src = (r.get("link") or "").lower()
        hay = t + " " + s + " " + src
        for a in authoritative:
            if a in hay:
                authority_hits += 1
        for n in negative_terms:
            if n in hay:
                negative_hits += 1

    # a couple of quick explicit checks:
    if "earth is flat" in lc or "flat earth" in lc:
        return {"verdict": "False", "explanation": "Contradicted by scientific consensus.", "search_count": len(searches)}
    if negative_hits > 0:
        return {"verdict": "False", "explanation": f"Search snippets show negative indicators ({negative_hits}).", "search_count": len(searches)}
    if authority_hits >= 1:
        return {"verdict": "Verified", "explanation": f"Found authoritative mention(s) ({authority_hits}).", "search_count": len(searches)}
    return {"verdict": "Unverified", "explanation": "No clear authoritative corroboration found.", "search_count": len(searches)}


def _call_ollama(prompt: str) -> str:
    """Optional; only used if Config.USE_OLLAMA is True and Config.USE_MOCK is False."""
    if not Config.USE_OLLAMA:
        return ""
    cmd = ["ollama", "run", Config.OLLAMA_MODEL, prompt]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return res.stdout.strip()
    except Exception as e:
        return f"OLLAMA_ERROR: {e}"


def analyze_and_store(claim_id: int) -> Dict[str, Any]:
    session = _Session()
    try:
        claim = session.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            return {"error": "claim not found", "id": claim_id}

        text = (claim.title or "").strip()
        # quick web searches (limited)
        searches = _search_web_simple(text, max_results=4)

        # if LLM enabled and allowed, call it (slow path). By default USE_OLLAMA is False.
        llm_output = ""
        if Config.USE_OLLAMA and not Config.USE_MOCK:
            prompt = f"You are a fact-checker. Claim: {json.dumps(text)}\nSearch results: {json.dumps(searches)}\nReturn JSON: {{'verdict':'Verified|False|Unverified','explanation':'short reason'}}"
            llm_output = _call_ollama(prompt)
            try:
                parsed = json.loads(llm_output)
                verdict = parsed.get("verdict", "Unverified")
                explanation = parsed.get("explanation", "")
            except Exception:
                parsed = _simple_rule_verdict(text, searches)
                verdict = parsed["verdict"]; explanation = parsed["explanation"]
        else:
            parsed = _simple_rule_verdict(text, searches)
            verdict = parsed["verdict"]; explanation = parsed["explanation"]

        # update DB
        claim.verdict = verdict
        claim.explanation = explanation
        from datetime import datetime
        claim.processed_at = datetime.utcnow()

        if searches:
            claim.source = claim.source or (searches[0].get("link") or "")
        session.add(claim)
        session.commit()
        return {"id": claim_id, "verdict": verdict, "explanation": explanation, "llm": llm_output}
    except Exception as e:
        session.rollback()
        return {"error": str(e)}
    finally:
        session.close()


# paste this replacing the existing collect_and_enqueue function
from datetime import datetime
try:
    from dateutil import parser as _dateparser
except Exception:
    _dateparser = None

def _parse_dt(v):
    """Return Python datetime or None for common string inputs."""
    if v is None:
        return None
    if isinstance(v, datetime):
        return v
    if isinstance(v, (int, float)):
        try:
            return datetime.fromtimestamp(v)
        except Exception:
            return None
    if isinstance(v, str):
        s = v.strip()
        if s == "":
            return None
        # Try ISO first
        try:
            # datetime.fromisoformat handles many ISO formats (python3.7+)
            return datetime.fromisoformat(s)
        except Exception:
            pass
        # fall back to dateutil if available
        if _dateparser:
            try:
                return _dateparser.parse(s)
            except Exception:
                return None
    return None


# inside backend/app/tasks.py — import at top:
from app.models import Claim, Mention
from app.social_collectors import collect_from_x, collect_from_reddit, collect_from_youtube

def collect_and_enqueue(limit: int = 10) -> List[int]:
    """
    Collect from news + social then insert Claim rows and (for social) Mention rows.
    Returns list of created claim ids.
    """
    # existing news collectors
    items = []
    try:
        items = get_all_sources(limit_per_feed=5) or []
    except Exception:
        items = []
    try:
        items += (get_india_sources(limit_per_feed=5) or [])
    except Exception:
        pass

    # social collectors
    try:
        social = []
        social += collect_from_x()
        social += collect_from_reddit()
        social += collect_from_youtube()
        items += social
    except Exception:
        pass

    session = _Session()
    created_ids = []
    try:
        for item in (items[:limit] if items else []):
            # normalize item which might be either a dict (from collectors) or a string
            if isinstance(item, str):
                title = item; link = ""; source = ""
                social_item = False
            else:
                # collectors follow either news shape or social shape
                # news collectors usually have title + link + source
                title = item.get("title") or item.get("headline") or item.get("text") or str(item)
                link = item.get("link") or item.get("url") or ""
                source = item.get("source") or item.get("platform") or ""
                social_item = item.get("platform") is not None

            if not title:
                continue

            # avoid duplicate claim titles
            exists = session.query(Claim).filter(Claim.title == title).first()
            if exists:
                # still record a mention for socials if social_item
                if social_item:
                    try:
                        already = session.query(Mention).filter(Mention.platform==item.get("platform"),
                                                               Mention.post_id==item.get("post_id")).first()
                        if not already:
                            m = Mention(claim_id = exists.id,
                                        platform = item.get("platform"),
                                        author = item.get("author"),
                                        author_handle = item.get("author_handle"),
                                        author_url = item.get("author_url"),
                                        post_id = item.get("post_id"),
                                        url = link,
                                        text = item.get("text"),
                                        timestamp = item.get("timestamp"),
                                        extra_metadata = json.dumps(item.get("extra", {})))
                            session.add(m)
                    except Exception:
                        pass
                continue

            # create claim row
            c = Claim(title=title[:1000],
                      source=source,
                      url=link,
                      country=item.get("country") if isinstance(item, dict) else None,
                      created_at=datetime.datetime.utcnow())
            session.add(c)
            session.flush()  # gives c.id
            created_ids.append(c.id)

            # if social item, create mention record and attach claim_id
            if social_item:
                try:
                    m = Mention(claim_id=c.id,
                                platform=item.get("platform"),
                                author=item.get("author"),
                                author_handle=item.get("author_handle"),
                                author_url=item.get("author_url"),
                                post_id=item.get("post_id"),
                                url=link,
                                text=item.get("text"),
                                timestamp=item.get("timestamp"),
                                extra_metadata=json.dumps(item.get("extra", {})))
                    session.add(m)
                except Exception:
                    pass

            # process immediately (synchronous)
            try:
                analyze_and_store(c.id)
            except Exception:
                pass

        session.commit()
        return created_ids
    finally:
        session.close()

