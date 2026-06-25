import numpy as np
import json

def cosine_similarity(embedding1, embedding2):
    """Calculate cosine similarity between two embeddings."""
    a = np.array(embedding1)
    b = np.array(embedding2)
    
    if np.linalg.norm(a) == 0 or np.linalg.norm(b) == 0:
        return 0.0
        
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

def serialize_embedding(embedding):
    """Convert numpy array embedding to bytes for SQLite BLOB."""
    return np.array(embedding, dtype=np.float32).tobytes()

def deserialize_embedding(blob):
    """Convert SQLite BLOB back to numpy array embedding."""
    return np.frombuffer(blob, dtype=np.float32)
