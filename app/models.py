# backend/app/models.py
from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Claim(Base):
    __tablename__ = "claims"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(Text, nullable=False)
    source = Column(String(255), nullable=True)
    url = Column(String(1024), nullable=True)
    country = Column(String(8), nullable=True)
    verdict = Column(String(64), nullable=True)
    explanation = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=True)
    processed_at = Column(DateTime, nullable=True)

    # New social-tracking fields
    first_seen_at = Column(DateTime, nullable=True)
    first_seen_source = Column(String(128), nullable=True)
    mentions_count = Column(Integer, default=0)
    origin_user = Column(String(256), nullable=True)
    origin_url = Column(String(1024), nullable=True)
    spread_score = Column(Integer, default=0)
    meta = Column(Text, nullable=True)   # JSON blob


class Mention(Base):
    __tablename__ = "mentions"
    id = Column(Integer, primary_key=True)
    claim_id = Column(Integer, index=True)
    platform = Column(String(50))   # 'x','reddit','youtube','rss'
    author = Column(String(255))
    author_handle = Column(String(255))
    author_url = Column(String(1024))
    post_id = Column(String(255))
    url = Column(String(1024))
    text = Column(Text)
    timestamp = Column(DateTime)

    # IMPORTANT: rename metadata → extra_metadata
    extra_metadata = Column(Text)  # JSON for extras (likes, shares etc)
