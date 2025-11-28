"""
Database setup and initialization for GradePath.
Uses SQLite for simplicity with SQLAlchemy ORM.
"""
import logging
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from app.config import settings

logger = logging.getLogger(__name__)

# Database file path
DB_DIR = Path("backend/app/storage")
DB_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DB_DIR / "database.db"

# SQLite connection string
DATABASE_URL = f"sqlite:///{DB_PATH}"

# Create engine with connection pooling for SQLite
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # Needed for SQLite
    poolclass=StaticPool,
    echo=False,  # Set to True for SQL query logging
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()


def get_db() -> Session:
    """
    Dependency for getting database session.
    Use in FastAPI route dependencies.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def migrate_db() -> None:
    """
    Migrate database schema by adding new columns if they don't exist.
    This handles schema updates for existing databases.
    """
    try:
        from sqlalchemy import inspect, text
        
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        if "agent_priority_links" in tables:
            # Check if new columns exist
            columns = [col["name"] for col in inspector.get_columns("agent_priority_links")]
            
            with engine.connect() as conn:
                if "board" not in columns:
                    logger.info("Adding 'board' column to agent_priority_links")
                    conn.execute(text("ALTER TABLE agent_priority_links ADD COLUMN board VARCHAR(50)"))
                    conn.commit()
                
                if "grade" not in columns:
                    logger.info("Adding 'grade' column to agent_priority_links")
                    conn.execute(text("ALTER TABLE agent_priority_links ADD COLUMN grade INTEGER"))
                    conn.commit()
                
                if "subject" not in columns:
                    logger.info("Adding 'subject' column to agent_priority_links")
                    conn.execute(text("ALTER TABLE agent_priority_links ADD COLUMN subject VARCHAR(100)"))
                    conn.commit()
                
                # Create indexes for new columns
                indexes = [idx["name"] for idx in inspector.get_indexes("agent_priority_links")]
                if "ix_agent_priority_links_board" not in indexes:
                    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_agent_priority_links_board ON agent_priority_links(board)"))
                    conn.commit()
                if "ix_agent_priority_links_grade" not in indexes:
                    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_agent_priority_links_grade ON agent_priority_links(grade)"))
                    conn.commit()
                if "ix_agent_priority_links_subject" not in indexes:
                    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_agent_priority_links_subject ON agent_priority_links(subject)"))
                    conn.commit()
                    
        logger.info("Database migration completed")
    except Exception as e:
        logger.warning(f"Migration warning (may be expected for new databases): {str(e)}")


def init_db() -> None:
    """
    Initialize database by creating all tables.
    Call this on application startup.
    """
    try:
        # Import all models to ensure they're registered with Base
        from app.models.db_models import AgentPriorityLink, CachedContent
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        
        # Run migrations for existing databases
        migrate_db()
        
        logger.info(f"Database initialized at {DB_PATH}")
    except Exception as e:
        logger.error(f"Error initializing database: {str(e)}")
        raise

