from sqlalchemy import create_engine, Column, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

DATABASE_URL = "sqlite:///./api_gateway.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class UserConfig(Base):
    __tablename__ = "user_configs"

    id = Column(String(32), primary_key=True, index=True)
    provider = Column(String(50), nullable=False)
    base_url = Column(String(255), nullable=False)
    api_key = Column(String(255), nullable=False)
    proxy_key = Column(String(64), unique=True, index=True, nullable=False)
    is_disabled = Column(String(10), default="false")
    max_total_requests = Column(String(20), default=None)
    max_7d_requests = Column(String(20), default=None)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ApiLog(Base):
    __tablename__ = "api_logs"

    id = Column(String(32), primary_key=True, index=True)
    user_config_id = Column(String(32), nullable=False, index=True)
    request_method = Column(String(10), nullable=False)
    request_path = Column(String(255), nullable=False)
    request_body = Column(Text)
    response_status = Column(String(10))
    response_body = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

def migrate_db():
    from sqlalchemy import text
    
    with engine.connect() as conn:
        result = conn.execute(text("PRAGMA table_info(user_configs)"))
        columns = [row[1] for row in result.fetchall()]
        
        if 'is_disabled' not in columns:
            conn.execute(text("ALTER TABLE user_configs ADD COLUMN is_disabled VARCHAR(10) DEFAULT 'false'"))
            conn.commit()
        
        if 'max_total_requests' not in columns:
            conn.execute(text("ALTER TABLE user_configs ADD COLUMN max_total_requests VARCHAR(20) DEFAULT NULL"))
            conn.commit()
        
        if 'max_7d_requests' not in columns:
            conn.execute(text("ALTER TABLE user_configs ADD COLUMN max_7d_requests VARCHAR(20) DEFAULT NULL"))
            conn.commit()
        
        if 'updated_at' not in columns:
            conn.execute(text("ALTER TABLE user_configs ADD COLUMN updated_at DATETIME"))
            conn.commit()

def init_db():
    Base.metadata.create_all(bind=engine)
    migrate_db()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
