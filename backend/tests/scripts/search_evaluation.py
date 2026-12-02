"""
Search Evaluation Script
Tests 20 synthetic queries against the story database and reports precision.
Requires the backend to be running (or uses direct DB access).
"""
import os
import sys
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

os.environ.setdefault("DATABASE_URL", "sqlite:///./echolegacy.db")
os.environ.setdefault("LLM_PROVIDER", "mock")

# 20 test queries evaluated against the seeded oral history corpus
TEST_QUERIES = [
    {"query": "monsoon", "expect_results": True, "description": "Theme / keyword search"},
    {"query": "Kerala", "expect_results": True, "description": "Birthplace state search"},
    {"query": "grandmother", "expect_results": True, "description": "Family relation search"},
    {"query": "rice pudding", "expect_results": True, "description": "Culinary tradition keyword"},
    {"query": "printing press", "expect_results": True, "description": "Work & vocation theme"},
    {"query": "Calicut", "expect_results": True, "description": "Apprenticeship town search"},
    {"query": "Menon", "expect_results": True, "description": "Mentor name search"},
    {"query": "hard work", "expect_results": True, "description": "Life lesson theme"},
    {"query": "first job", "expect_results": True, "description": "Early career search"},
    {"query": "Bombay", "expect_results": True, "description": "Migration city search"},
    {"query": "migration", "expect_results": True, "description": "Migration theme search"},
    {"query": "Onam", "expect_results": True, "description": "Cultural festival search"},
    {"query": "roots", "expect_results": True, "description": "Heritage keyword"},
    {"query": "rain", "expect_results": True, "description": "Weather memory keyword"},
    {"query": "village", "expect_results": True, "description": "Village life search"},
    {"query": "1950s", "expect_results": True, "description": "Decade search"},
    {"query": "xyznonexistentterm99", "expect_results": False, "description": "Synthetic non-existent word"},
    {"query": "quantum computing", "expect_results": False, "description": "Out-of-domain modern term"},
    {"query": "cryptocurrency blockchain", "expect_results": False, "description": "Out-of-domain financial term"},
    {"query": "abcdefghijklmnop", "expect_results": False, "description": "Random string negative test"},
]


def evaluate():
    try:
        from sqlalchemy import create_engine, text
        from sqlalchemy.orm import sessionmaker
        from app.database import Base
        import app.models  # noqa

        db_url = os.environ.get("DATABASE_URL", "sqlite:///./echolegacy.db")
        engine = create_engine(db_url, connect_args={"check_same_thread": False})
        SessionLocal = sessionmaker(bind=engine)
        db = SessionLocal()
    except Exception as e:
        print(f"[ERROR] Could not connect to database: {e}")
        print("Make sure to run seed.py first and set DATABASE_URL correctly.")
        return

    print("\n" + "=" * 80)
    print(f"{'#':<4} {'Query':<30} {'Expected':<12} {'Got':<8} {'Pass?':<6} Description")
    print("=" * 80)

    passed = 0
    total = len(TEST_QUERIES)

    for i, test in enumerate(TEST_QUERIES, 1):
        try:
            # Direct FTS5 query
            rows = db.execute(
                text("SELECT id FROM stories_fts WHERE stories_fts MATCH :q LIMIT 5"),
                {"q": test["query"]},
            ).fetchall()
            got_results = len(rows) > 0
        except Exception:
            # FTS table might not exist yet — try LIKE fallback
            from app.models.story import Story
            rows = db.query(Story).filter(
                Story.title.ilike(f"%{test['query']}%")
                | Story.summary.ilike(f"%{test['query']}%")
                | Story.keywords.ilike(f"%{test['query']}%")
            ).limit(5).all()
            got_results = len(rows) > 0

        expected = test["expect_results"]
        correct = got_results == expected
        if correct:
            passed += 1
        status = "PASS" if correct else "FAIL"
        print(
            f"{i:<4} {test['query']:<30} {str(expected):<12} {str(got_results):<8} "
            f"{status:<6} {test['description']}"
        )

    db.close()
    success_rate = passed / total
    print("=" * 80)
    print(f"Search Success Rate: {passed}/{total} = {success_rate:.0%}")
    print("=" * 80)
    return {"passed": passed, "total": total, "success_rate": success_rate}


if __name__ == "__main__":
    evaluate()
