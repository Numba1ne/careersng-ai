"""
Embedding generation pipeline for CareersNG chunks
"""
import json
import logging
import os
from pathlib import Path
from tqdm import tqdm
import numpy as np

logger = logging.getLogger(__name__)


class Embedder:
    """
    Generate embeddings for text chunks
    """
    
    def __init__(self, input_file, output_file, provider='local', batch_size=64):
        self.input_file = Path(input_file)
        self.output_file = Path(output_file)
        self.provider = provider
        self.batch_size = batch_size
        
        # Initialize embedding model
        self.model = self._load_model()
    
    def _load_model(self):
        """Load embedding model based on provider"""
        if self.provider == 'openai':
            try:
                from openai import OpenAI
                api_key = os.getenv('OPENAI_API_KEY')
                if not api_key:
                    raise ValueError("OPENAI_API_KEY environment variable not set")
                self.client = OpenAI(api_key=api_key)
                self.model_name = os.getenv('OPENAI_EMBEDDING_MODEL', 'text-embedding-3-small')
                logger.info(f"Using OpenAI embedding model: {self.model_name}")
                return 'openai'
            except ImportError:
                logger.warning("OpenAI library not available, falling back to local model")
                self.provider = 'local'
        
        # Default to local sentence-transformers model
        try:
            from sentence_transformers import SentenceTransformer
            model_name = 'sentence-transformers/all-MiniLM-L6-v2'
            logger.info(f"Loading local embedding model: {model_name}")
            model = SentenceTransformer(model_name)
            logger.info("Model loaded successfully")
            return model
        except ImportError:
            raise ImportError("sentence-transformers library not installed. Install with: pip install sentence-transformers")
    
    def embed(self):
        """Generate embeddings for all chunks"""
        # Ensure output directory exists
        self.output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Read all chunks
        chunks = []
        with open(self.input_file, 'r', encoding='utf-8') as infile:
            for line in infile:
                try:
                    chunk = json.loads(line.strip())
                    chunks.append(chunk)
                except json.JSONDecodeError as e:
                    logger.warning(f"Invalid JSON: {e}")
                    continue
        
        logger.info(f"Processing {len(chunks)} chunks in batches of {self.batch_size}")
        
        # Process in batches
        total_processed = 0
        
        with open(self.output_file, 'w', encoding='utf-8') as outfile:
            for i in tqdm(range(0, len(chunks), self.batch_size), desc="Embedding chunks"):
                batch = chunks[i:i + self.batch_size]
                
                try:
                    embeddings = self._embed_batch(batch)
                    
                    # Write chunks with embeddings
                    for chunk, embedding in zip(batch, embeddings):
                        chunk['embedding'] = embedding.tolist() if isinstance(embedding, np.ndarray) else embedding
                        json_line = json.dumps(chunk, ensure_ascii=False)
                        outfile.write(json_line + '\n')
                        total_processed += 1
                
                except Exception as e:
                    logger.error(f"Error processing batch {i//self.batch_size + 1}: {e}")
                    # Try with smaller batch size
                    if self.batch_size > 1:
                        logger.info(f"Retrying with smaller batch size")
                        self.batch_size = max(1, self.batch_size // 2)
                        continue
                    raise
        
        logger.info(f"Embedding complete: {total_processed} chunks processed")
        return total_processed
    
    def _embed_batch(self, batch):
        """Generate embeddings for a batch of chunks"""
        texts = [chunk['text'] for chunk in batch]
        
        if self.provider == 'openai':
            return self._embed_openai(texts)
        else:
            return self._embed_local(texts)
    
    def _embed_local(self, texts):
        """Generate embeddings using local sentence-transformers model"""
        embeddings = self.model.encode(texts, show_progress_bar=False, convert_to_numpy=True)
        return embeddings
    
    def _embed_openai(self, texts):
        """Generate embeddings using OpenAI API"""
        response = self.client.embeddings.create(
            model=self.model_name,
            input=texts
        )
        embeddings = [item.embedding for item in response.data]
        return np.array(embeddings)


def embed_chunks(input_file, output_file, provider=None, batch_size=64):
    """
    Convenience function to generate embeddings for chunks
    """
    if provider is None:
        provider = os.getenv('EMBEDDING_PROVIDER', 'local')
    
    embedder = Embedder(input_file, output_file, provider, batch_size)
    return embedder.embed()


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: python embedder.py <input_file> <output_file> [provider] [batch_size]")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    provider = sys.argv[3] if len(sys.argv) > 3 else os.getenv('EMBEDDING_PROVIDER', 'local')
    batch_size = int(sys.argv[4]) if len(sys.argv) > 4 else 64
    
    logging.basicConfig(level=logging.INFO)
    embed_chunks(input_file, output_file, provider, batch_size)
