# backend/process_pending.py
from app import create_app
from app.tasks import analyze_and_store
from app.models import Base, Claim
from app.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import time

app = create_app()
engine = app.state['db_engine']
SessionLocal = app.state['db_session_factory']

def run():
    session = SessionLocal()
    try:
        pending = session.query(Claim).filter(Claim.processed_at == None).order_by(Claim.created_at.asc()).all()
        print("Pending claims:", len(pending))
        for c in pending:
            print("Processing id:", c.id, "-", (c.title[:120] if c.title else ""))
            try:
                res = analyze_and_store(c.id)
                print(" ->", res)
                # tiny sleep to avoid hammering remote services / rate limits
                time.sleep(0.5)
            except Exception as e:
                print("Error processing", c.id, e)
    finally:
        session.close()

if __name__ == "__main__":
    run()

