import glob
import os
import re
from sentence_transformers import SentenceTransformer
from backend.src.db.vector_db import get_chroma_client, get_or_create_collection

# Define the embedding model globally
EMBEDDING_MODEL = SentenceTransformer('all-MiniLM-L6-v2')

def chunk_markdown_file(file_path):
    """Reads a markdown file and splits it into chunks based on headers."""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Extract frontmatter (metadata)
    frontmatter_match = re.match(r'---\n(.*?)\n---', content, re.DOTALL)
    metadata = {}
    if frontmatter_match:
        frontmatter_str = frontmatter_match.group(1)
        for line in frontmatter_str.split('\n'):
            if ':' in line:
                key, value = line.split(':', 1)
                metadata[key.strip()] = value.strip().strip("'\"")
        content = content[frontmatter_match.end():].strip() # Remove frontmatter from content

    # Split by level 2 headers, but keep the header with the chunk
    # This regex looks for '## ' and splits, using a lookahead to keep the delimiter
    chunks_raw = re.split(r'(?=##\s)', content)
    
    processed_chunks = []
    current_title = metadata.get('title', os.path.basename(file_path).replace('.md', ''))
    
    # The first chunk might be content before the first H2 or empty after frontmatter removal
    if chunks_raw and not chunks_raw[0].startswith('##'):
        if chunks_raw[0].strip():
            processed_chunks.append({
                "content": chunks_raw[0].strip(),
                "metadata": {**metadata, "section_title": "Introduction", "chunk_id": 0}
            })
        chunks_raw = chunks_raw[1:] # Remove the processed first chunk

    for i, chunk_content in enumerate(chunks_raw):
        if chunk_content.strip():
            # Extract section title from the chunk content itself
            section_title_match = re.match(r'##\s*(.*?)\n', chunk_content)
            section_title = section_title_match.group(1).strip() if section_title_match else f"Section {i+1}"
            
            processed_chunks.append({
                "content": chunk_content.strip(),
                "metadata": {**metadata, "section_title": section_title, "chunk_id": i + (1 if processed_chunks and processed_chunks[0]["metadata"]["section_title"] == "Introduction" else 0)}
            })
            
    return processed_chunks

def generate_embeddings(texts):
    """Generates embeddings for a list of texts."""
    embeddings = EMBEDDING_MODEL.encode(texts, convert_to_tensor=True)
    return embeddings.tolist() # Convert to list for ChromaDB

def process_and_store_markdown_files():
    """
    Main function to find all markdown files, process them,
    generate embeddings, and store them in ChromaDB.
    """
    root_dir = os.path.join(os.path.dirname(__file__), '..', '..', '..')
    docs_path = os.path.join(root_dir, 'frontend', 'docs')
    
    markdown_files = glob.glob(os.path.join(docs_path, '*.md'))
    
    if not markdown_files:
        print(f"No markdown files found at {docs_path}")
        return
        
    print(f"Found {len(markdown_files)} markdown files.")

    # Initialize ChromaDB
    chroma_client = get_chroma_client(path=os.path.join(root_dir, 'chroma_data'))
    collection = get_or_create_collection(chroma_client)
    
    print(f"ChromaDB collection '{collection.name}' contains {collection.count()} documents before processing.")

    documents_to_add = []
    metadatas_to_add = []
    ids_to_add = []

    for file_path in markdown_files:
        print(f"--- Processing {os.path.basename(file_path)} ---")
        chunks_data = chunk_markdown_file(file_path)
        
        for chunk_item in chunks_data:
            content = chunk_item["content"]
            metadata = chunk_item["metadata"]
            
            # Create a unique ID for each chunk
            doc_id = f"{os.path.basename(file_path).replace('.md', '')}_chunk_{metadata['chunk_id']}"
            
            documents_to_add.append(content)
            metadatas_to_add.append(metadata)
            ids_to_add.append(doc_id)

    if documents_to_add:
        print(f"Generating embeddings for {len(documents_to_add)} chunks...")
        embeddings = generate_embeddings(documents_to_add)
        
        print("Adding documents to ChromaDB...")
        # Add in batches to avoid large single requests if many documents
        batch_size = 100
        for i in range(0, len(ids_to_add), batch_size):
            collection.add(
                embeddings=embeddings[i:i+batch_size],
                documents=documents_to_add[i:i+batch_size],
                metadatas=metadatas_to_add[i:i+batch_size],
                ids=ids_to_add[i:i+batch_size]
            )
        print(f"Finished adding documents. Collection now contains {collection.count()} documents.")
    else:
        print("No content chunks to add to ChromaDB.")

if __name__ == "__main__":
    process_and_store_markdown_files()