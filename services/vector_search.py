"""
Vector search helpers for product semantic search.

This module does two jobs:
1. Build embeddings for product text and store them in a persistent (saved on disk,
not just on memory) vector database. 
2. Convert a user query into an embedding and retrieve the closest product IDs.

The module uses:
- ChromaDB for local persistent vector storage
- SentenceTransformers for turning text into vectors. 
"""
import chromadb;
from sentence_transformers import SentenceTransformer
import os
import math 
from functools import lru_cache

@lru_cache(maxsize=1)
def get_model():
    return SentenceTransformer(MODEL_NAME)

def encode_with_normalization(texts):
    model = get_model()
    try:
        vectors = model.encode(texts, normalize_embeddings=True)
    except TypeError:
        vectors = model.encode(texts)
        if hasattr(vectors, "tolist"):
            vectors = vectors.tolist()

        normalized = []
        for v in vectors:
            norm = math.sqrt(sum(x * x for x in v)) or 1.0
            normalized.append([x / norm for x in v])
        return normalized

    return vectors.tolist() if hasattr(vectors, "tolist") else vectors

@lru_cache(maxsize=200)
def _encode_query(query):
    """
    Cache query embeddings so repeated/similar searches skip the
    (relatively expensive) SentenceTransformer encode step.

    Returns a tuple (hashable, cache-friendly) representation of the
    normalized embedding vector for a single query string.
    """
    embedding = encode_with_normalization([query])[0]
    return tuple(embedding)

# Initialize database
VECTOR_STORE_PATH = os.environ.get("VECTOR_STORE_PATH", "vector_store")
MODEL_NAME = os.environ.get("SENTENCE_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
client = chromadb.PersistentClient(path=VECTOR_STORE_PATH)
collection = client.get_or_create_collection(name="products")

def make_document(product_name, description, category_name=""):
    """
    Build the text that will be embedded for one product.
    """
    parts = []
    if product_name:
        # Repeat product name to weight it more heavily
        # This makes it more influential in the vector representation
        parts.append(product_name)
        parts.append(product_name)
    if description:
        parts.append(description)
    if category_name:
        parts.append(category_name)
    
    return ". ".join(part for part in parts if part)

def index_products(products):
    """
    Insert or update products in the vector database.

    Expected input:
        products = [
            {
                "product_id": 123,
                "product_name": "Milk Bread",
                "description": "Soft bread for breakfast",
                "category_name": "Bakery"
            },
            ...
        ]

    For each product:
    - create one text document
    - create one embedding vector
    - store the vector together with product metadata
    """
    ids = []
    documents = []
    metadatas = []

    for product in products:
        product_id = str(product["product_id"])

        document = make_document(
            product.get("product_name", ""),
            product.get("description", ""),
            product.get("category_name", "")
        )

        ids.append(product_id)
        documents.append(document)
        metadatas.append(
            {
                "product_id": product["product_id"],
                "product_name": product.get("product_name", "")
            }
        )

    # normalize_embeddings=True makes similarity comparisons more stable
    # for cosine-like matching. Similarity determined just by a vector's 
    # direction rather than its length
    embeddings = encode_with_normalization(documents)

    collection.upsert(
        ids = ids,
        documents = documents,
        embeddings = embeddings,
        metadatas = metadatas
    )

def search_product_ids(query, limit=50, min_similarity=0.25):
    """
    Search the vector database for products that are semantically close to the query.

    Args:
        query: Search term
        limit: Max results to fetch for filtering
        min_distance: Minimum similarity (0-1)

    Returns:
        A list of product IDs sorted by relevance.
    """
    query_embedding = [list(_encode_query(query))]

    # Retrieve nearest vector from the database
    result = collection.query(
        query_embeddings=query_embedding,
        n_results=limit,
        include=['distances'] # Includes similarity scores
    )
    # Chroma returns nested lists. We only care about first query result.
    # Typical Chroma response: {"ids": [["12", "45", "9"]]}
    if not result["ids"] or not result["ids"][0]:
        return []

    # Filter by minimum similarity threshold
    product_ids = []
    distances = result.get('distances', [[]])[0]

    for product_id, distance in zip(result["ids"][0], distances):
        # ChromaDB returns distance (0=identical, 1=opposite)
        # Lower distance = better match
        similarity = 1 - (distance / 2) # Chroma default is squared Euclidean distance
        if similarity >= min_similarity:
            product_ids.append(int(product_id))

    return product_ids


def hybrid_search_product_ids(query, cur, limit, min_similarity=0.25):
    """
    Hybrid search: exact keyword matching + semantic search.
    Returns best matches from both approaches combined.
    
    Returns:
        List of product IDs ordered by relevance (keywords first, then semantic).
    """
    query_lower = query.strip().lower()
    if not query_lower or limit <= 0:
        return []

    keyword_limit = max(1, int(limit * 0.6))
    cur.execute(
        """
        SELECT product_id
        FROM products
        WHERE LOWER(product_name) LIKE %s
        ORDER BY
            CASE
                WHEN LOWER(product_name) = %s THEN 0
                WHEN LOWER(product_name) LIKE %s THEN 1
                ELSE 2
            END,
            CHAR_LENGTH(product_name)
        LIMIT %s
        """, (f"%{query_lower}%", query_lower, f"{query_lower}%", keyword_limit)
    )
    keyword_matches = [row[0] for row in cur.fetchall()]
    
    # Get semantic matches
    semantic_ids = search_product_ids(query, limit, min_similarity)
    
    # Combine results: keywords first (higher relevance), then semantic
    seen = set(keyword_matches)
    combined = keyword_matches + [pid for pid in semantic_ids if pid not in seen]
    
    return combined[:limit]
    
def debug_check():
    result = collection.get(limit=5)
    print("Sample documents in vector DB:")
    for doc, meta in zip(result['documents'], result['metadatas']):
        print(f"  Name: {meta.get('product_name')}")
        print(f"  Document: {doc[:1000]}...")
        print()

if __name__ == "__main__":
    results = search_product_ids("hud")
    print(f"Results are : {results}")
