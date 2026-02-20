"""
RAG Chain - Combines retriever and generator
"""
import logging
from typing import Dict, Optional, Iterator
from rag.retriever import CareersNGRetriever, create_retriever
from rag.generator import CareersNGGenerator, create_generator

logger = logging.getLogger(__name__)


class CareersNGChain:
    """
    Complete RAG chain combining retrieval and generation
    """
    
    def __init__(self, retriever=None, generator=None):
        self.retriever = retriever or create_retriever()
        self.generator = generator or create_generator()
    
    def ask(
        self,
        query: str,
        category: Optional[str] = None,
        k: int = 6,
        stream: bool = False
    ) -> Dict:
        """
        Ask a question and get an answer with sources
        
        Args:
            query: User question
            category: Optional category filter
            k: Number of chunks to retrieve
            stream: Whether to stream the response
        
        Returns:
            Dictionary with 'answer' and 'sources' keys
        """
        # Retrieve relevant chunks
        chunks = self.retriever.query(query, k=k, category=category)
        
        if not chunks:
            return {
                'answer': "I couldn't find any relevant information in the CareersNG forum content to answer your question. Please try rephrasing your query or asking about a different topic.",
                'sources': []
            }
        
        # Generate response
        result = self.generator.generate(query, chunks, stream=stream)
        
        return result
    
    def ask_stream(
        self,
        query: str,
        category: Optional[str] = None,
        k: int = 6
    ) -> Iterator[str]:
        """
        Ask a question and get a streaming response
        
        Args:
            query: User question
            category: Optional category filter
            k: Number of chunks to retrieve
        
        Yields:
            Text chunks of the response
        """
        # Retrieve relevant chunks
        chunks = self.retriever.query(query, k=k, category=category)
        
        if not chunks:
            yield "I couldn't find any relevant information in the CareersNG forum content to answer your question."
            return
        
        # Generate streaming response
        for chunk in self.generator.generate(query, chunks, stream=True):
            yield chunk
    
    def get_categories(self) -> list:
        """Get list of available categories"""
        return self.retriever.get_categories()


def create_chain(retriever=None, generator=None):
    """Factory function to create a RAG chain"""
    return CareersNGChain(retriever, generator)
