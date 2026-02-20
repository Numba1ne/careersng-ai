"""
Text chunking pipeline for CareersNG processed data
"""
import json
import logging
import os
import uuid
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)


class TextChunker:
    """
    Chunk text into smaller pieces for embedding
    """
    
    def __init__(self, input_file, output_file, chunk_size=600, chunk_overlap=100):
        self.input_file = Path(input_file)
        self.output_file = Path(output_file)
        
        # Initialize text splitter
        # Note: chunk_size and chunk_overlap are in characters, not tokens
        # Approximate: 1 token ≈ 4 characters for English text
        # So 600 tokens ≈ 2400 characters, 100 tokens ≈ 400 characters
        self.chunk_size = chunk_size * 4  # Convert tokens to characters
        self.chunk_overlap = chunk_overlap * 4  # Convert tokens to characters
        
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            separators=['\n\n', '\n', '. ', ' '],
            length_function=len,
        )
    
    def chunk(self):
        """Process all records and create chunks"""
        # Ensure output directory exists
        self.output_file.parent.mkdir(parents=True, exist_ok=True)
        
        total_chunks = 0
        
        with open(self.input_file, 'r', encoding='utf-8') as infile, \
             open(self.output_file, 'w', encoding='utf-8') as outfile:
            
            for line_num, line in enumerate(infile, 1):
                try:
                    record = json.loads(line.strip())
                    chunks = self._chunk_record(record)
                    
                    for chunk in chunks:
                        json_line = json.dumps(chunk, ensure_ascii=False)
                        outfile.write(json_line + '\n')
                        total_chunks += 1
                
                except json.JSONDecodeError as e:
                    logger.warning(f"Invalid JSON at line {line_num}: {e}")
                    continue
                except Exception as e:
                    logger.error(f"Error processing line {line_num}: {e}")
                    continue
        
        logger.info(f"Chunking complete: {total_chunks} chunks created")
        return total_chunks
    
    def _chunk_record(self, record):
        """Chunk a single record into multiple chunks"""
        text = record.get('content', '')
        
        if not text:
            return []
        
        # Split text into chunks
        text_chunks = self.text_splitter.split_text(text)
        
        # Create chunk records with metadata
        chunks = []
        for chunk_text in text_chunks:
            chunk = {
                'chunk_id': str(uuid.uuid4()),
                'text': chunk_text,
                'source_url': record.get('url'),
                'title': record.get('title'),
                'category': record.get('category'),
                'thread_title': record.get('thread_title'),
                'post_date': record.get('post_date'),
            }
            chunks.append(chunk)
        
        return chunks


def chunk_text(input_file, output_file, chunk_size=600, chunk_overlap=100):
    """
    Convenience function to chunk text from input file
    """
    chunker = TextChunker(input_file, output_file, chunk_size, chunk_overlap)
    return chunker.chunk()


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: python chunker.py <input_file> <output_file> [chunk_size] [chunk_overlap]")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    chunk_size = int(sys.argv[3]) if len(sys.argv) > 3 else 600
    chunk_overlap = int(sys.argv[4]) if len(sys.argv) > 4 else 100
    
    logging.basicConfig(level=logging.INFO)
    chunk_text(input_file, output_file, chunk_size, chunk_overlap)
