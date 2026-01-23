import os
import tempfile
from datetime import datetime
from typing import List
from fastapi import UploadFile
from sqlalchemy.orm import Session

# Parsing & Chunking
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Embeddings
from services.shared import embedding_model

# Database
from models import MemoryStream, Source

async def process_upload(file: UploadFile, db: Session):
    """
    Ingests a file, extracts text, chunks it, embeds it, and stores it in the MemoryStream.
    """
    filename = file.filename
    content = await file.read()
    
    text_content = ""
    
    # 1. Extract Text based on file type
    if filename.lower().endswith('.pdf'):
        # Write to temp file because PyPDFLoader needs a path
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(content)
            tmp_path = tmp.name
        
        try:
            print(f"Parsing PDF: {tmp_path}")
            loader = PyPDFLoader(tmp_path)
            pages = loader.load()
            text_content = "\n\n".join([p.page_content for p in pages])
            print(f"Extracted {len(text_content)} characters from PDF")
        except Exception as e:
            print(f"PDF Parsing Failed: {e}")
            raise e
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    else:
        # Assume text/markdown
        try:
            text_content = content.decode('utf-8')
        except UnicodeDecodeError:
            # Fallback for other encodings
            text_content = content.decode('latin-1')

    if not text_content.strip():
        return {"status": "skipped", "reason": "No text content found"}

    # 2. Record Source
    new_source = Source(
        filename=filename,
        # file_type not in model
        uploaded_at=datetime.utcnow()
    )
    db.add(new_source)
    db.commit()
    db.refresh(new_source)

    # 3. Chunking
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    chunks = text_splitter.split_text(text_content)

    # 4. Embedding
    # Batch encode for speed
    vectors = embedding_model.encode(chunks)

    # 5. Store in MemoryStream
    memory_objects = []
    for chunk, vector in zip(chunks, vectors):
        mem = MemoryStream(
            timestamp=datetime.utcnow(),
            speaker="File", # Data sources are marked as 'File' or 'System' usually
            content=chunk,
            embedding=vector.tolist(),
            tags=[f"source_id:{new_source.id}", f"file:{filename}"]
        )
        memory_objects.append(mem)

    db.add_all(memory_objects)
    db.commit()

    return {
        "filename": filename,
        "chunks_created": len(chunks),
        "source_id": new_source.id
    }

async def process_text_entry(content: str, filename: str, db: Session):
    """
    Ingests raw text directly into MemoryStream.
    """
    if not content.strip():
        return {"status": "skipped", "reason": "Empty content"}

    # 1. Record Source
    new_source = Source(
        filename=filename,
        # file_type not in model
        uploaded_at=datetime.utcnow()
    )
    db.add(new_source)
    db.commit()
    db.refresh(new_source)

    # 2. Chunking
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    chunks = text_splitter.split_text(content)

    # 3. Embedding
    vectors = embedding_model.encode(chunks)

    # 4. Store
    memory_objects = []
    for chunk, vector in zip(chunks, vectors):
        mem = MemoryStream(
            timestamp=datetime.utcnow(),
            speaker="User",
            content=chunk,
            embedding=vector.tolist(),
            tags=[f"source_id:{new_source.id}", "type:interview"]
        )
        memory_objects.append(mem)

    db.add_all(memory_objects)
    db.commit()

    return {
        "filename": filename,
        "chunks_created": len(chunks),
        "source_id": new_source.id
    }
