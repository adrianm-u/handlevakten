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

# Initialize database
client = chromadb.PersistentClient(path="vector_store")
collection = client.get_or_create_collection(name="products")
model = SentenceTransformer("all-MiniLM-L6-v2")

def make_document(product_name, description, category_name=""):
    """
    Build the text that will be embedded for one product.
    """
    parts = [
        product_name or "",
        description or "",
        category_name or ""
    ]
    # Remove empty parts and join the remaining text into one document.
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
    embeddings = model.encode(documents, normalize_embeddings=True).tolist()

    collection.upsert(
        ids = ids,
        documents = documents,
        embeddings = embeddings,
        metadatas = metadatas
    )

def search_product_ids(query, limit=50):
    """
    Search the vector database for products that are semantically close to the query.

    Returns:
        A list of product IDs sorted by relevance.
    """
    query_embedding = model.encode([query], normalize_embeddings=True).tolist()

    # Retrieve nearest vector from the database
    result = collection.query(
        query_embeddings=query_embedding,
        n_results=limit
    )

    # Chroma return nested lists. We only care about first query result.
    # Typical Chroma response: {"ids": [["12", "45", "9"]]}
    if not result["ids"] or not result["ids"][0]:
        return []
    
    return [int(product_id) for product_id in result["ids"][0]]
