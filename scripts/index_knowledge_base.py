"""
Knowledge Base Indexer for Bashmaqawal RAG System.
Automatically indexes all documents in the knowledge_base directory.
"""
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from ai.rag.document_loader import DocumentLoader
from ai.rag.vector_store import VectorStore


def index_knowledge_base(knowledge_dir: str = None, vector_dir: str = None):
    """
    Index all documents in the knowledge base directory.
    
    Args:
        knowledge_dir: Path to knowledge base directory
        vector_dir: Path to vector store directory
    
    Returns:
        Total number of chunks indexed
    """
    if knowledge_dir is None:
        knowledge_dir = os.path.join(project_root, "knowledge_base")
    
    if vector_dir is None:
        vector_dir = os.path.join(project_root, "vector_db")
    
    print(f"[INFO] Knowledge Base Directory: {knowledge_dir}")
    print(f"[INFO] Vector Store Directory: {vector_dir}")
    print("-" * 50)
    
    # Initialize components
    loader = DocumentLoader(chunk_size=800, chunk_overlap=150)
    vector_store = VectorStore(persist_dir=vector_dir)
    
    total_chunks = 0
    files_processed = 0
    
    # Get all supported files
    supported_extensions = ['.txt', '.pdf', '.md']
    
    for root, dirs, files in os.walk(knowledge_dir):
        for filename in files:
            ext = os.path.splitext(filename)[1].lower()
            if ext not in supported_extensions:
                continue
            
            file_path = os.path.join(root, filename)
            print(f"[FILE] Processing: {filename}")
            
            try:
                if ext == '.pdf':
                    chunks = loader.load_pdf(file_path)
                else:  # .txt or .md
                    chunks = loader.load_text(file_path)
                
                if chunks:
                    count = vector_store.add_documents(chunks)
                    total_chunks += count
                    files_processed += 1
                    print(f"   [OK] Indexed {count} chunks")
                else:
                    print(f"   [WARN] No content extracted")
                    
            except Exception as e:
                print(f"   [ERROR] {e}")
    
    print("-" * 50)
    print(f"[DONE] Indexing Complete!")
    print(f"   Files processed: {files_processed}")
    print(f"   Total chunks: {total_chunks}")
    print(f"   Vector store saved to: {vector_dir}")
    
    return total_chunks


def clear_vector_store(vector_dir: str = None):
    """Clear the existing vector store."""
    if vector_dir is None:
        vector_dir = os.path.join(project_root, "vector_db")
    
    vector_store = VectorStore(persist_dir=vector_dir)
    vector_store.clear()
    print(f"[INFO] Vector store cleared: {vector_dir}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Index knowledge base for RAG system")
    parser.add_argument("--clear", action="store_true", help="Clear existing index first")
    parser.add_argument("--knowledge-dir", type=str, help="Knowledge base directory")
    parser.add_argument("--vector-dir", type=str, help="Vector store directory")
    
    args = parser.parse_args()
    
    args = parser.parse_args()
    
    if args.clear:
        clear_vector_store(args.vector_dir)
        print()
    
    index_knowledge_base(args.knowledge_dir, args.vector_dir)
