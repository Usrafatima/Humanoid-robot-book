import chromadb

def get_chroma_client(path="./chroma_db"):
    """
    Returns a persistent ChromaDB client.
    
    Args:
        path (str): The directory to store the ChromaDB data.
    """
    client = chromadb.PersistentClient(path=path)
    return client

def get_or_create_collection(client, collection_name="humanoid_chapters"):
    """
    Gets an existing collection or creates a new one.
    """
    collection = client.get_or_create_collection(name=collection_name)
    return collection

if __name__ == "__main__":
    # Example usage
    client = get_chroma_client()
    collection = get_or_create_collection(client)
    print(f"ChromaDB client and collection '{collection.name}' initialized.")
    print(f"Collection count: {collection.count()} documents.")
