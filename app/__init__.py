# backend/app/__init__.py
from flask import Flask
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.config import Config

def create_app():
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    CORS(app)

    # rate limiter (in-memory for dev)
    limiter = Limiter(key_func=get_remote_address, default_limits=[Config.RATE_LIMIT])
    limiter.init_app(app)

    # DB engine (SQLite by default)
    engine = create_engine(Config.DATABASE_URL, future=True)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    app.state = {}
    app.state['db_engine'] = engine
    app.state['db_session_factory'] = SessionLocal

    return app
