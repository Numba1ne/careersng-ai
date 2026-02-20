"""
Pipeline orchestrator for CareersNG data processing
"""
import argparse
import logging
import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from pipeline.cleaner import clean_html
from pipeline.chunker import chunk_text
from pipeline.embedder import embed_chunks
from pipeline.indexer import index_embeddings

logger = logging.getLogger(__name__)


def setup_logging(level=logging.INFO):
    """Setup logging configuration"""
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )


def run_pipeline(
    input_file=None,
    processed_file=None,
    chunks_file=None,
    embedded_file=None,
    db_path=None,
    collection_name='careersng_v1',
    reset=False,
    skip_clean=False,
    skip_chunk=False,
    dry_run=False
):
    """
    Run the complete pipeline: clean → chunk → embed → index
    """
    # Set default paths
    base_dir = Path(__file__).parent.parent
    data_dir = base_dir / 'data'
    
    if input_file is None:
        input_file = os.getenv('RAW_DATA_PATH', str(data_dir / 'raw' / 'careersng_raw.jsonl'))
    if processed_file is None:
        processed_file = os.getenv('PROCESSED_DATA_PATH', str(data_dir / 'processed' / 'careersng_clean.jsonl'))
    if chunks_file is None:
        chunks_file = os.getenv('CHUNKS_PATH', str(data_dir / 'chunks' / 'careersng_chunks.jsonl'))
    if embedded_file is None:
        embedded_file = str(data_dir / 'chunks' / 'careersng_embedded.jsonl')
    if db_path is None:
        db_path = os.getenv('CHROMA_DB_PATH', str(data_dir / 'chroma_db'))
    
    # Get configuration from environment
    chunk_size = int(os.getenv('CHUNK_SIZE', 600))
    chunk_overlap = int(os.getenv('CHUNK_OVERLAP', 100))
    embedding_provider = os.getenv('EMBEDDING_PROVIDER', 'local')
    batch_size = int(os.getenv('EMBEDDING_BATCH_SIZE', 64))
    
    logger.info("=" * 60)
    logger.info("CareersNG Data Processing Pipeline")
    logger.info("=" * 60)
    logger.info(f"Input file: {input_file}")
    logger.info(f"Processed file: {processed_file}")
    logger.info(f"Chunks file: {chunks_file}")
    logger.info(f"Embedded file: {embedded_file}")
    logger.info(f"DB path: {db_path}")
    logger.info(f"Collection: {collection_name}")
    logger.info("=" * 60)
    
    # Step 1: Clean HTML
    if not skip_clean:
        logger.info("\n[Step 1/4] Cleaning HTML content...")
        try:
            clean_html(input_file, processed_file)
            logger.info("✓ Cleaning complete")
        except Exception as e:
            logger.error(f"✗ Cleaning failed: {e}")
            return False
    else:
        logger.info("\n[Step 1/4] Skipping cleaning step")
    
    # Step 2: Chunk text
    if not skip_chunk:
        logger.info("\n[Step 2/4] Chunking text...")
        try:
            chunk_text(processed_file, chunks_file, chunk_size, chunk_overlap)
            logger.info("✓ Chunking complete")
        except Exception as e:
            logger.error(f"✗ Chunking failed: {e}")
            return False
    else:
        logger.info("\n[Step 2/4] Skipping chunking step")
    
    # Step 3: Generate embeddings
    logger.info("\n[Step 3/4] Generating embeddings...")
    try:
        embed_chunks(chunks_file, embedded_file, embedding_provider, batch_size)
        logger.info("✓ Embedding complete")
    except Exception as e:
        logger.error(f"✗ Embedding failed: {e}")
        return False
    
    # Step 4: Index into ChromaDB
    if not dry_run:
        logger.info("\n[Step 4/4] Indexing into ChromaDB...")
        try:
            index_embeddings(embedded_file, db_path, collection_name, reset)
            logger.info("✓ Indexing complete")
        except Exception as e:
            logger.error(f"✗ Indexing failed: {e}")
            return False
    else:
        logger.info("\n[Step 4/4] Dry run - skipping ChromaDB indexing")
    
    logger.info("\n" + "=" * 60)
    logger.info("Pipeline completed successfully!")
    logger.info("=" * 60)
    
    return True


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Run CareersNG data processing pipeline')
    
    parser.add_argument('--input', type=str, help='Input JSONL file (raw scraped data)')
    parser.add_argument('--processed', type=str, help='Output file for cleaned data')
    parser.add_argument('--chunks', type=str, help='Output file for chunked data')
    parser.add_argument('--embedded', type=str, help='Output file for embedded chunks')
    parser.add_argument('--db-path', type=str, help='ChromaDB persistence directory')
    parser.add_argument('--collection', type=str, default='careersng_v1', help='ChromaDB collection name')
    parser.add_argument('--reset', action='store_true', help='Reset ChromaDB collection before indexing')
    parser.add_argument('--skip-clean', action='store_true', help='Skip cleaning step')
    parser.add_argument('--skip-chunk', action='store_true', help='Skip chunking step')
    parser.add_argument('--dry-run', action='store_true', help='Run pipeline without writing to ChromaDB')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')
    
    args = parser.parse_args()
    
    # Setup logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    setup_logging(log_level)
    
    # Run pipeline
    success = run_pipeline(
        input_file=args.input,
        processed_file=args.processed,
        chunks_file=args.chunks,
        embedded_file=args.embedded,
        db_path=args.db_path,
        collection_name=args.collection,
        reset=args.reset,
        skip_clean=args.skip_clean,
        skip_chunk=args.skip_chunk,
        dry_run=args.dry_run
    )
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
