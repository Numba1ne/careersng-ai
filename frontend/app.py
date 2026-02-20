"""
Streamlit frontend for CareersNG AI Chat
"""
import streamlit as st
import requests
import os
from typing import List, Dict

# Page config
st.set_page_config(
    page_title="CareersNG AI — 20 Years of Career Wisdom",
    page_icon="💼",
    layout="wide"
)

# API URL
API_URL = os.getenv("API_URL", "http://localhost:8000/api")

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "session_id" not in st.session_state:
    st.session_state.session_id = None
if "categories" not in st.session_state:
    st.session_state.categories = []


@st.cache_data(ttl=3600)
def get_categories():
    """Get available categories"""
    try:
        response = requests.get(f"{API_URL}/categories", timeout=5)
        if response.status_code == 200:
            return response.json().get("categories", [])
    except Exception as e:
        st.error(f"Error fetching categories: {e}")
    return []


def send_message(message: str, category_filter: str = None):
    """Send message to API and get response"""
    try:
        payload = {
            "message": message,
            "session_id": st.session_state.session_id,
            "category_filter": category_filter,
            "stream": False
        }
        
        response = requests.post(
            f"{API_URL}/chat",
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            st.session_state.session_id = data.get("session_id")
            return data
        else:
            return {"answer": f"Error: {response.status_code}", "sources": []}
    
    except Exception as e:
        return {"answer": f"Error connecting to API: {str(e)}", "sources": []}


# Sidebar
with st.sidebar:
    st.title("💼 CareersNG AI")
    st.markdown("### 20 Years of Career Wisdom")
    st.markdown("---")
    
    # Category filter
    st.session_state.categories = get_categories()
    if st.session_state.categories:
        selected_category = st.selectbox(
            "Filter by Category",
            options=["All"] + st.session_state.categories
        )
    else:
        selected_category = "All"
    
    st.markdown("---")
    
    # Clear conversation button
    if st.button("🗑️ Clear Conversation"):
        st.session_state.messages = []
        st.session_state.session_id = None
        st.rerun()
    
    st.markdown("---")
    st.markdown("### About")
    st.markdown("""
    This AI assistant is powered by 20 years of 
    forum discussions from CareersNG.com, Nigeria's 
    premier career platform.
    """)
    st.markdown("---")
    st.caption("**Use for career & job questions only.** Questions are limited to keep usage fair.")


# Main content
st.title("💼 CareersNG AI Chat")
st.markdown("Ask questions about careers, jobs, and professional advice based on 20 years of forum wisdom!")

# Display chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        
        # Show sources for assistant messages
        if message["role"] == "assistant" and "sources" in message:
            with st.expander("📚 Sources"):
                for source in message.get("sources", []):
                    st.markdown(f"- [{source.get('title', 'Link')}]({source.get('url', '#')})")

# Chat input
if prompt := st.chat_input("Ask a career or job question (e.g. interview tips, salary advice)..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Get response
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            category_filter = None if selected_category == "All" else selected_category
            response = send_message(prompt, category_filter)
            
            answer = response.get("answer", "No response received")
            sources = response.get("sources", [])
            
            st.markdown(answer)
            
            # Show sources
            if sources:
                with st.expander("📚 Sources"):
                    for source in sources:
                        st.markdown(f"- [{source.get('title', 'Link')}]({source.get('url', '#')})")
            
            # Add assistant message to history
            st.session_state.messages.append({
                "role": "assistant",
                "content": answer,
                "sources": sources
            })

# Footer
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: gray;'>Powered by CareersNG.com forum content • Built with Streamlit</div>",
    unsafe_allow_html=True
)
