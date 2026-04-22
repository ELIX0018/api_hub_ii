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

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
