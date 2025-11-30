# backend/app/config.py
import os

class Config:
    # Database
    DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./yatharth.db")

    # Redis (not used here) - empty means sync mode
    REDIS_URL = os.environ.get("REDIS_URL", "")

    # Ollama model name (if you have Ollama)
    OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "phi3:mini")
    USE_OLLAMA = os.environ.get("USE_OLLAMA", "0") in ("1", "true", "True")

    # Mock mode: set to "1" to skip LLM and use heuristics (useful if Ollama not installed)
    # For REAL mode, set USE_MOCK=0 in your .env
    USE_MOCK = os.environ.get("USE_MOCK", "0") in ("1", "true", "True")

    # Rate limiting (keeps a sane default for local dev)
    RATE_LIMIT = os.environ.get("RATE_LIMIT", "500/minute")
