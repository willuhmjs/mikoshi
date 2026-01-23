from sentence_transformers import SentenceTransformer

print("Loading shared embedding model...")
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
print("Shared embedding model loaded.")
