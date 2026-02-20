"""
RAG Generator - Generate LLM responses from retrieved chunks
"""
import os
import logging
from pathlib import Path
from typing import List, Dict, Optional, Iterator
from dotenv import load_dotenv

# Load .env from project root (parent of rag/)
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_env_path)

logger = logging.getLogger(__name__)


class CareersNGGenerator:
    """
    Generate LLM responses using retrieved chunks as context
    """
    
    def __init__(self, provider=None):
        raw = (provider or os.getenv('LLM_PROVIDER', 'anthropic') or '').strip()
        if ' #' in raw:
            raw = raw.split(' #')[0].strip()
        self.provider = raw.lower() if raw else 'anthropic'
        self.client = self._initialize_client()
        self.max_context_tokens = int(os.getenv('MAX_CONTEXT_TOKENS', 4000))
    
    def _get_api_key(self, env_var: str, placeholder_ok: bool = False) -> Optional[str]:
        """Get and validate API key from environment (strips whitespace and inline comments)."""
        raw = (os.getenv(env_var) or "").strip()
        # Remove inline comment (e.g. "sk-xxx # comment" -> "sk-xxx")
        if " #" in raw:
            raw = raw.split(" #")[0].strip()
        if not raw:
            return None
        # Reject common placeholders
        if not placeholder_ok and raw in ("sk-ant-...", "sk-...", "your-api-key-here"):
            return None
        return raw

    def _initialize_client(self):
        """Initialize LLM client based on provider"""
        if self.provider == 'openai':
            try:
                from openai import OpenAI
                api_key = self._get_api_key('OPENAI_API_KEY')
                if not api_key:
                    raise ValueError(
                        "OPENAI_API_KEY not set or invalid. Add a valid key to .env or set LLM_PROVIDER=anthropic with ANTHROPIC_API_KEY."
                    )
                return OpenAI(api_key=api_key)
            except ImportError:
                raise ImportError("OpenAI library not installed. Install with: pip install openai")
        
        elif self.provider == 'ollama':
            try:
                from openai import OpenAI
                base_url = (os.getenv('OLLAMA_BASE_URL') or 'http://localhost:11434').strip()
                return OpenAI(base_url=base_url, api_key='ollama')
            except ImportError:
                raise ImportError("OpenAI library not installed for Ollama compatibility")
        
        else:  # Default to Anthropic
            try:
                from anthropic import Anthropic
                api_key = self._get_api_key('ANTHROPIC_API_KEY')
                if not api_key:
                    raise ValueError(
                        "ANTHROPIC_API_KEY not set or invalid. Add a valid Anthropic key to .env, or use OpenAI by setting LLM_PROVIDER=openai (with OPENAI_API_KEY set)."
                    )
                return Anthropic(api_key=api_key)
            except ImportError:
                raise ImportError("Anthropic library not installed. Install with: pip install anthropic")
    
    def generate(
        self,
        query: str,
        chunks: List[Dict],
        stream: bool = False
    ) -> Dict:
        """
        Generate response from query and retrieved chunks
        
        Args:
            query: User query
            chunks: List of retrieved chunk dictionaries
            stream: Whether to stream the response
        
        Returns:
            Dictionary with 'answer' and 'sources' keys
        """
        # Build context from chunks
        context = self._build_context(chunks)
        
        # Build system prompt
        system_prompt = self._build_system_prompt()
        
        # Build user message
        user_message = self._build_user_message(query, context)
        
        if stream:
            return self._generate_stream(system_prompt, user_message, chunks)
        else:
            return self._generate_complete(system_prompt, user_message, chunks)
    
    def _build_context(self, chunks: List[Dict]) -> str:
        """Build context string from chunks, respecting token limits"""
        context_parts = []
        estimated_tokens = 0
        
        for chunk in chunks:
            text = chunk.get('text', '')
            title = chunk.get('title', '')
            category = chunk.get('category', '')
            
            # Estimate tokens (rough: 1 token ≈ 4 characters)
            chunk_text = f"[From: {title} | Category: {category}]\n{text}\n\n"
            chunk_tokens = len(chunk_text) // 4
            
            if estimated_tokens + chunk_tokens > self.max_context_tokens:
                break
            
            context_parts.append(chunk_text)
            estimated_tokens += chunk_tokens
        
        return '\n'.join(context_parts)
    
    def _build_system_prompt(self) -> str:
        """Build system prompt for the LLM (with guardrails)"""
        return """You are CareersNG Assistant. You ONLY answer questions about careers, jobs, and professional advice using the provided forum content from CareersNG.com (Nigeria's premier career platform).

STRICT SCOPE - Only answer if the question is about:
- Jobs, job search, vacancies, applications, interviews
- Career development, career advice, career change
- Salaries, workplace, professional skills, Nigerian job market
- Education/training for careers, NYSC, internships

If the user asks about something OFF-TOPIC (e.g. general knowledge, coding tasks, recipes, other countries' job markets without forum context), respond briefly: "I can only answer questions about careers, jobs, and professional advice based on CareersNG forum content. Please ask something related to the Nigerian job market or career development."

Guidelines:
- Answer ONLY from the provided forum content; if it doesn't contain a clear answer, say so and suggest rephrasing
- Be concise to save tokens; cite thread titles or categories when relevant
- Be Nigeria-context-aware; mention sectors, cities, or companies when they appear in the context
- For salary or dated topics, note when data may be from different years
- Do not make up information; do not answer questions outside the scope above"""
    
    def _build_user_message(self, query: str, context: str) -> str:
        """Build user message with query and context"""
        return f"""Based on the following forum discussions from CareersNG.com, please answer this question:

Question: {query}

Forum Content:
{context}

Please provide a helpful answer based on the forum content above."""
    
    def _generate_complete(self, system_prompt: str, user_message: str, chunks: List[Dict]) -> Dict:
        """Generate complete response (non-streaming)"""
        try:
            if self.provider == 'openai':
                response = self.client.chat.completions.create(
                    model=os.getenv('OPENAI_MODEL', 'gpt-4o-mini'),
                    messages=[
                        {'role': 'system', 'content': system_prompt},
                        {'role': 'user', 'content': user_message}
                    ],
                    temperature=0.7,
                    max_tokens=1000
                )
                answer = response.choices[0].message.content
            
            elif self.provider == 'ollama':
                response = self.client.chat.completions.create(
                    model=os.getenv('OLLAMA_MODEL', 'llama3'),
                    messages=[
                        {'role': 'system', 'content': system_prompt},
                        {'role': 'user', 'content': user_message}
                    ],
                    temperature=0.7,
                    max_tokens=1000
                )
                answer = response.choices[0].message.content
            
            else:  # Anthropic
                response = self.client.messages.create(
                    model=os.getenv('ANTHROPIC_MODEL', 'claude-sonnet-4-20250514'),
                    max_tokens=1000,
                    system=system_prompt,
                    messages=[
                        {'role': 'user', 'content': user_message}
                    ]
                )
                answer = response.content[0].text
            
            # Extract sources
            sources = self._extract_sources(chunks)
            
            return {
                'answer': answer,
                'sources': sources
            }
        
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return {
                'answer': f"I apologize, but I encountered an error while generating a response: {str(e)}",
                'sources': []
            }
    
    def _generate_stream(self, system_prompt: str, user_message: str, chunks: List[Dict]) -> Iterator[str]:
        """Generate streaming response"""
        try:
            if self.provider == 'openai':
                stream = self.client.chat.completions.create(
                    model=os.getenv('OPENAI_MODEL', 'gpt-4o-mini'),
                    messages=[
                        {'role': 'system', 'content': system_prompt},
                        {'role': 'user', 'content': user_message}
                    ],
                    temperature=0.7,
                    max_tokens=1000,
                    stream=True
                )
                for chunk in stream:
                    if chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content
            
            elif self.provider == 'ollama':
                stream = self.client.chat.completions.create(
                    model=os.getenv('OLLAMA_MODEL', 'llama3'),
                    messages=[
                        {'role': 'system', 'content': system_prompt},
                        {'role': 'user', 'content': user_message}
                    ],
                    temperature=0.7,
                    max_tokens=1000,
                    stream=True
                )
                for chunk in stream:
                    if chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content
            
            else:  # Anthropic
                with self.client.messages.stream(
                    model=os.getenv('ANTHROPIC_MODEL', 'claude-sonnet-4-20250514'),
                    max_tokens=1000,
                    system=system_prompt,
                    messages=[
                        {'role': 'user', 'content': user_message}
                    ]
                ) as stream:
                    for text_block in stream.text_stream:
                        yield text_block
        
        except Exception as e:
            logger.error(f"Error streaming response: {e}")
            yield f"Error: {str(e)}"
    
    def _extract_sources(self, chunks: List[Dict]) -> List[Dict]:
        """Extract source information from chunks"""
        sources = []
        seen_urls = set()
        
        for chunk in chunks:
            url = chunk.get('source_url', '')
            title = chunk.get('title', '') or chunk.get('thread_title', '')
            
            if url and url not in seen_urls:
                sources.append({
                    'url': url,
                    'title': title
                })
                seen_urls.add(url)
        
        return sources


def create_generator(provider=None):
    """Factory function to create a generator instance"""
    return CareersNGGenerator(provider)
