# backend/app/main_api.py
from datetime import datetime
from flask import jsonify, request
from app import create_app
from app.models import Base, Claim
from app.config import Config

# create app
app = create_app()

# ensure tables
Base.metadata.create_all(bind=app.state['db_engine'])
SessionLocal = app.state['db_session_factory']

# import tasks
from app.tasks import analyze_and_store, collect_and_enqueue

@app.route("/")
def home():
    return jsonify({"status": "Yatharth backend (REAL mode)", "mock": Config.USE_MOCK})

@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json() or {}
    claim_text = data.get("claim", "").strip()
    if not claim_text:
        return jsonify({"error": "No claim provided"}), 400

    session = SessionLocal()
    try:
        existing = session.query(Claim).filter(Claim.title == claim_text).order_by(Claim.created_at.desc()).first()
        if existing and existing.verdict:
            return jsonify({
                "claim": existing.title,
                "verdict": existing.verdict,
                "explanation": existing.explanation,
                "cached": True,
                "id": existing.id
            })

        c = Claim(title=claim_text, created_at=datetime.utcnow())
        session.add(c)
        session.commit()

        # analyze synchronously (no redis)
        analyze_and_store(c.id)

        final = session.query(Claim).filter(Claim.id == c.id).first()
        return jsonify({
            "claim": final.title,
            "verdict": final.verdict,
            "explanation": final.explanation,
            "source": final.source,
            "id": final.id
        })
    finally:
        session.close()

# replace existing collect_and_analyze route in backend/app/main_api.py
@app.route("/collect_and_analyze", methods=["GET"])
def collect_and_analyze():
    # collect + process synchronously (no Redis needed)
    ids = collect_and_enqueue(limit=20)
    # fetch those claims and return structured results
    session = SessionLocal()
    try:
        rows = session.query(Claim).filter(Claim.id.in_(ids)).all() if ids else []
        out = []
        for r in rows:
            out.append({
                "id": r.id,
                "title": r.title,
                "source": r.source,
                "url": r.url,
                "country": r.country,
                "verdict": r.verdict,
                "explanation": r.explanation,
                "created_at": r.created_at.isoformat() if r.created_at else None,
                "processed_at": r.processed_at.isoformat() if r.processed_at else None
            })
        return jsonify({"results": out})
    finally:
        session.close()

@app.route("/claims", methods=["GET"])
def claims_list():
    session = SessionLocal()
    try:
        items = session.query(Claim).order_by(Claim.created_at.desc()).limit(200).all()
        out = []
        for it in items:
            out.append({
                "id": it.id,
                "title": it.title,
                "source": it.source,
                "verdict": it.verdict,
                "explanation": it.explanation,
                "country": it.country,
                "url": it.url,
                "created_at": it.created_at.isoformat() if it.created_at else None,
                "processed_at": it.processed_at
            })
        return jsonify({"results": out})
    finally:
        session.close()

@app.route("/recent_fake_news", methods=["GET"])
def recent_fake_news():
    session = SessionLocal()
    try:
        from sqlalchemy import or_, desc

        items = (
            session.query(Claim)
            .filter(or_(Claim.verdict == "False",
                        Claim.verdict == "Unverified",
                        Claim.verdict.is_(None)))
            .order_by(desc(Claim.created_at))
            .limit(30)
            .all()
        )

        out = []
        for i in items:
            out.append({
                "title": i.title,
                "source": i.source,
                "url": i.url,
                "explanation": i.explanation,
                "verdict": i.verdict
            })
        return jsonify({"results": out})
    finally:
        session.close()


if __name__ == "__main__":
    print("Starting Yatharth backend (REAL mode) on http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=True)
