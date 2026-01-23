import os
import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ARRAY, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker
from pgvector.sqlalchemy import Vector

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@db:5432/mikoshi")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Source(Base):
    __tablename__ = 'sources'
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String)
    file_path = Column(String)
    uploaded_at = Column(DateTime, default=datetime.datetime.utcnow)

class MemoryStream(Base):
    __tablename__ = 'memory_stream'
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    speaker = Column(String)
    content = Column(Text)
    # Using 384 dimensions as a default for small models like all-MiniLM-L6-v2
    embedding = Column(Vector(384)) 
    tags = Column(ARRAY(String))

class Concept(Base):
    __tablename__ = 'concepts'
    id = Column(Integer, primary_key=True, index=True)
    entity_a = Column(String)
    relation = Column(String)
    entity_b = Column(String)

class Engram(Base):
    __tablename__ = 'engrams'
    id = Column(String, primary_key=True) # UUID
    name = Column(String)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    file_path = Column(String)
