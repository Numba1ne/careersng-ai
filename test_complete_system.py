"""
Test script to verify complete system functionality
"""
import sys
import io
from pathlib import Path

# Fix Windows encoding issues
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 60)
print("Testing Complete CareersNG AI System")
print("=" * 60)

# Test 1: RAG Retriever
print("\n[1/5] Testing RAG Retriever...")
try:
    from rag.retriever import create_retriever
    retriever = create_retriever()
    chunks = retriever.query("career advice", k=3)
    print(f"[OK] Retriever working - Found {len(chunks)} chunks")
    categories = retriever.get_categories()
    print(f"[OK] Categories available: {len(categories)}")
except Exception as e:
    print(f"[FAIL] Retriever failed: {e}")
    sys.exit(1)

# Test 2: RAG Generator (without API call)
print("\n[2/5] Testing RAG Generator initialization...")
try:
    from rag.generator import create_generator
    generator = create_generator()
    print(f"[OK] Generator initialized with provider: {generator.provider}")
except Exception as e:
    print(f"[FAIL] Generator failed: {e}")
    sys.exit(1)

# Test 3: RAG Chain
print("\n[3/5] Testing RAG Chain...")
try:
    from rag.chain import create_chain
    chain = create_chain()
    print("[OK] RAG Chain created successfully")
    categories = chain.get_categories()
    print(f"[OK] Chain can retrieve {len(categories)} categories")
except Exception as e:
    print(f"[FAIL] Chain failed: {e}")
    sys.exit(1)

# Test 4: API Models
print("\n[4/5] Testing API Models...")
try:
    from api.models import ChatRequest, ChatResponse, HealthResponse
    request = ChatRequest(message="test")
    print("[OK] API models imported successfully")
except Exception as e:
    print(f"[FAIL] API models failed: {e}")
    sys.exit(1)

# Test 5: API App
print("\n[5/5] Testing API Application...")
try:
    from api.main import app
    print("[OK] FastAPI app created successfully")
    print(f"[OK] App has {len(app.routes)} routes")
except Exception as e:
    print(f"[FAIL] API app failed: {e}")
    sys.exit(1)

print("\n" + "=" * 60)
print("[SUCCESS] ALL TESTS PASSED!")
print("=" * 60)
print("\nSystem is ready to use!")
print("\nTo start:")
print("  1. API: uvicorn api.main:app --reload")
print("  2. Frontend: streamlit run frontend/app.py")
print("  3. Or use Docker: docker-compose up")
