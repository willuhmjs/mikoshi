from typing import List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import select
from models import MemoryStream
from services.shared import embedding_model

def retrieve_context(query: str, db: Session, k: int = 5) -> List[MemoryStream]:
    """
    Retrieves top-k similar memory chunks from the database using cosine distance.
    """
    query_vector = embedding_model.encode(query).tolist()
    
    # Use pgvector's cosine distance operator (<=>) which is exposed as cosine_distance
    # Note: Ensure pgvector extension is enabled in DB
    results = db.scalars(
        select(MemoryStream)
        .order_by(MemoryStream.embedding.cosine_distance(query_vector))
        .limit(k)
    ).all()
    
    return results

def construct_prompt(query: str, retrieved_items: List[MemoryStream]) -> str:
    """
    Constructs a RAG prompt with context.
    """
    context_str = "\n\n".join([f"[{item.timestamp}] {item.content}" for item in retrieved_items])
    
    prompt = f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>

You are an Engram, a digital construct built from the following memory fragments. 
Answer the user's question based primarily on these memories. If the answer is not in the memories, state that you don't recall.

Context Memories:
{context_str}
<|eot_id|><|start_header_id|>user<|end_header_id|>

{query}<|eot_id|><|start_header_id|>assistant<|end_header_id|>
"""
    return prompt
