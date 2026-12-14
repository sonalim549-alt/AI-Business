from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.config import get_settings

settings = get_settings()

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    # Ensure all models are imported before creating tables
    from sqlalchemy import text
    from backend import models  # noqa: F401

    Base.metadata.create_all(bind=engine)

    # Lightweight additive migration for SQLite when new columns are introduced
    if settings.database_url.startswith("sqlite"):
        with engine.begin() as conn:
            lead_cols = {
                row[1]
                for row in conn.execute(text("PRAGMA table_info(leads)")).fetchall()
            }
            lead_additions = [
                ("email_opens", "INTEGER NOT NULL DEFAULT 0"),
                ("site_visits", "INTEGER NOT NULL DEFAULT 0"),
                ("replies_count", "INTEGER NOT NULL DEFAULT 0"),
                ("response_time_hours", "FLOAT"),
                ("needs_attention", "INTEGER NOT NULL DEFAULT 0"),
                ("attention_reason", "VARCHAR(250)"),
                ("campaign_id", "INTEGER"),
            ]
            for col_name, col_def in lead_additions:
                if col_name not in lead_cols:
                    conn.execute(text(f"ALTER TABLE leads ADD COLUMN {col_name} {col_def}"))

            fu_cols = {
                row[1]
                for row in conn.execute(text("PRAGMA table_info(followups)")).fetchall()
            }
            fu_additions = [
                ("tone", "VARCHAR(30) NOT NULL DEFAULT 'friendly'"),
                ("language", "VARCHAR(30) NOT NULL DEFAULT 'English'"),
                ("sequence_step", "INTEGER NOT NULL DEFAULT 1"),
                ("sequence_label", "VARCHAR(100)"),
                ("delivery_mode", "VARCHAR(40)"),
                ("delivery_note", "VARCHAR(250)"),
                ("generation_mode", "VARCHAR(60)"),
            ]
            for col_name, col_def in fu_additions:
                if col_name not in fu_cols:
                    conn.execute(text(f"ALTER TABLE followups ADD COLUMN {col_name} {col_def}"))

            # Normalize any legacy 'Draft' status rows to 'Pending'
            conn.execute(text("UPDATE followups SET status = 'Pending' WHERE status = 'Draft'"))

            # Step 5 additive migrations for blog_contents, social_posts, campaigns
            blog_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(blog_contents)")).fetchall()}
            for col_name, col_def in [
                ("content_type", "VARCHAR(60) NOT NULL DEFAULT 'Blog Post'"),
                ("tone", "VARCHAR(40) NOT NULL DEFAULT 'Professional'"),
                ("language", "VARCHAR(30) NOT NULL DEFAULT 'English'"),
                ("meta_title", "VARCHAR(200)"),
                ("channel_rewrites", "JSON NOT NULL DEFAULT '{}'"),
                ("rag_sources", "JSON NOT NULL DEFAULT '[]'"),
                ("generation_mode", "VARCHAR(60)"),
            ]:
                if col_name not in blog_cols:
                    conn.execute(text(f"ALTER TABLE blog_contents ADD COLUMN {col_name} {col_def}"))

            social_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(social_posts)")).fetchall()}
            for col_name, col_def in [
                ("post_idea", "VARCHAR(250)"),
                ("image_prompt", "TEXT"),
            ]:
                if col_name not in social_cols:
                    conn.execute(text(f"ALTER TABLE social_posts ADD COLUMN {col_name} {col_def}"))

            camp_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(campaigns)")).fetchall()}
            for col_name, col_def in [
                ("duration", "VARCHAR(60) NOT NULL DEFAULT '4 Weeks'"),
                ("target_segments", "JSON NOT NULL DEFAULT '[]'"),
                ("key_messages", "JSON NOT NULL DEFAULT '[]'"),
                ("kpis_expected", "JSON NOT NULL DEFAULT '{}'"),
                ("generation_mode", "VARCHAR(60)"),
            ]:
                if col_name not in camp_cols:
                    conn.execute(text(f"ALTER TABLE campaigns ADD COLUMN {col_name} {col_def}"))
