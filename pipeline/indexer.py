"""
ChromaDB indexing pipeline for CareersNG embeddings
"""
import json
import logging
import os
from pathlib import Path
import chromadb
from chromadb.config import Settings
from tqdm import tqdm

logger = logging.getLogger(__name__)


class ChromaDBIndexer:
    """
    Index embeddings into ChromaDB vector database
    """
    
    def __init__(self, input_file, db_path=None, collection_name='careersng_v1', reset=False):
        self.input_file = Path(input_file)
        self.db_path = Path(db_path) if db_path else Path(__file__).parent.parent / 'data' / 'chroma_db'
        self.collection_name = collection_name
        self.reset = reset
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=str(self.db_path),
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Get or create collection
        self.collection = self._get_or_create_collection()
    
    def _get_or_create_collection(self):
        """Get existing collection or create new one"""
        try:
            # Try to get existing collection
            collection = self.client.get_collection(name=self.collection_name)
            
            if self.reset:
                logger.info(f"Resetting collection: {self.collection_name}")
                self.client.delete_collection(name=self.collection_name)
                collection = self.client.create_collection(
                    name=self.collection_name,
                    metadata={"description": "CareersNG forum content embeddings"}
                )
            else:
                logger.info(f"Using existing collection: {self.collection_name}")
            
            return collection
        
        except Exception:
            # Collection doesn't exist, create it
            logger.info(f"Creating new collection: {self.collection_name}")
            return self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "CareersNG forum content embeddings"}
            )
    
    def index(self):
        """Index all chunks with embeddings into ChromaDB"""
        # Read all chunks with embeddings
        chunks = []
        with open(self.input_file, 'r', encoding='utf-8') as infile:
            for line in infile:
                try:
                    chunk = json.loads(line.strip())
                    if 'embedding' not in chunk:
                        logger.warning(f"Chunk missing embedding: {chunk.get('chunk_id', 'unknown')}")
                        continue
                    chunks.append(chunk)
                except json.JSONDecodeError as e:
                    logger.warning(f"Invalid JSON: {e}")
                    continue
        
        logger.info(f"Indexing {len(chunks)} chunks into ChromaDB")
        
        # Prepare data for ChromaDB
        ids = []
        embeddings = []
        documents = []
        metadatas = []
        
        for chunk in tqdm(chunks, desc="Preparing chunks"):
            chunk_id = chunk.get('chunk_id')
            text = chunk.get('text', '')
            embedding = chunk.get('embedding')
            
            if not chunk_id or not text or not embedding:
                logger.warning(f"Skipping incomplete chunk: {chunk_id}")
                continue
            
            ids.append(chunk_id)
            embeddings.append(embedding)
            documents.append(text)
            
            # Prepare metadata
            metadata = {
                'source_url': chunk.get('source_url', ''),
                'title': chunk.get('title', ''),
                'category': chunk.get('category', '') or '',
                'thread_title': chunk.get('thread_title', '') or '',
                'post_date': chunk.get('post_date', '') or '',
            }
            metadatas.append(metadata)
        
        # Upsert into ChromaDB in batches
        batch_size = 1000
        total_indexed = 0
        
        for i in tqdm(range(0, len(ids), batch_size), desc="Indexing to ChromaDB"):
            batch_ids = ids[i:i + batch_size]
            batch_embeddings = embeddings[i:i + batch_size]
            batch_documents = documents[i:i + batch_size]
            batch_metadatas = metadatas[i:i + batch_size]
            
            try:
                self.collection.upsert(
                    ids=batch_ids,
                    embeddings=batch_embeddings,
                    documents=batch_documents,
                    metadatas=batch_metadatas
                )
                total_indexed += len(batch_ids)
            except Exception as e:
                logger.error(f"Error indexing batch {i//batch_size + 1}: {e}")
                raise
        
        logger.info(f"Indexing complete: {total_indexed} chunks indexed")
        
        # Log collection stats
        count = self.collection.count()
        logger.info(f"Total chunks in collection: {count}")
        
        return total_indexed


def index_embeddings(input_file, db_path=None, collection_name='careersng_v1', reset=False):
    """
    Convenience function to index embeddings into ChromaDB
    """
    indexer = ChromaDBIndexer(input_file, db_path, collection_name, reset)
    return indexer.index()


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python indexer.py <input_file> [db_path] [collection_name] [--reset]")
        sys.exit(1)
    
    input_file = sys.argv[1]
    db_path = sys.argv[2] if len(sys.argv) > 2 else None
    collection_name = sys.argv[3] if len(sys.argv) > 3 else 'careersng_v1'
    reset = '--reset' in sys.argv
    
    logging.basicConfig(level=logging.INFO)
    index_embeddings(input_file, db_path, collection_name, reset)
