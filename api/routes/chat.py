"""
Chat endpoint routes
"""
import logging
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from api.models import ChatRequest, ChatResponse
from api.guardrails import check_message
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from rag.chain import create_chain
import json

logger = logging.getLogger(__name__)

router = APIRouter()
chain = create_chain()

# In-memory session storage (for MVP)
sessions = {}


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Chat endpoint - answer questions using RAG (with guardrails)
    """
    try:
        # Guardrails: avoid LLM call for greetings, off-topic, or too long
        should_call_llm, canned = check_message(request.message)
        if not should_call_llm:
            session_id = request.session_id or "default"
            return ChatResponse(
                answer=canned,
                sources=[],
                session_id=session_id
            )

        # Get or create session
        session_id = request.session_id or "default"
        if session_id not in sessions:
            sessions[session_id] = []
        
        # Add user message to session history
        sessions[session_id].append({"role": "user", "content": request.message})
        
        # Get response from RAG chain
        result = chain.ask(
            query=request.message,
            category=request.category_filter,
            k=6,
            stream=False
        )
        
        # Add assistant response to session history
        sessions[session_id].append({"role": "assistant", "content": result['answer']})
        
        # Keep only last 10 messages
        if len(sessions[session_id]) > 10:
            sessions[session_id] = sessions[session_id][-10:]
        
        return ChatResponse(
            answer=result['answer'],
            sources=result['sources'],
            session_id=session_id
        )
    
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    Streaming chat endpoint - SSE streaming responses (with guardrails)
    """
    try:
        should_call_llm, canned = check_message(request.message)
        if not should_call_llm:
            def generate_canned():
                yield f"data: {json.dumps({'type': 'start'})}\n\n"
                yield f"data: {json.dumps({'type': 'chunk', 'content': canned})}\n\n"
                yield f"data: {json.dumps({'type': 'sources', 'sources': []})}\n\n"
                yield f"data: {json.dumps({'type': 'end'})}\n\n"
            return StreamingResponse(
                generate_canned(),
                media_type="text/event-stream",
                headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
            )

        def generate():
            try:
                # Send initial event
                yield f"data: {json.dumps({'type': 'start'})}\n\n"
                
                # Stream response
                for chunk in chain.ask_stream(
                    query=request.message,
                    category=request.category_filter,
                    k=6
                ):
                    yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"
                
                # Send sources at the end
                chunks = chain.retriever.query(
                    request.message,
                    k=6,
                    category=request.category_filter
                )
                sources = []
                seen_urls = set()
                for chunk in chunks:
                    url = chunk.get('source_url', '')
                    title = chunk.get('title', '') or chunk.get('thread_title', '')
                    if url and url not in seen_urls:
                        sources.append({'url': url, 'title': title})
                        seen_urls.add(url)
                
                yield f"data: {json.dumps({'type': 'sources', 'sources': sources})}\n\n"
                yield f"data: {json.dumps({'type': 'end'})}\n\n"
            
            except Exception as e:
                logger.error(f"Error in stream: {e}")
                yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
        
        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            }
        )
    
    except Exception as e:
        logger.error(f"Error in chat_stream endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))
