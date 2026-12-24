"""Idempotent DB seeding helper for development."""
from app.core.database import engine, Base, SessionLocal
from app.main import seed_data


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_data(db)
    finally:
        db.close()


if __name__ == '__main__':
    main()
