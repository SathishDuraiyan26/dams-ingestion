import streamlit as st
import requests
import pandas as pd

import os

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="SmartDocs Platform", page_icon="📚", layout="wide")

# --- Helper Functions ---

def fetch_documents():
    try:
        response = requests.get(f"{API_URL}/documents/")
        response.raise_for_status()
        return response.json().get("documents", [])
    except requests.exceptions.RequestException as e:
        st.error(f"Error fetching documents: {e}")
        return []

def upload_document(file):
    try:
        files = {"file": (file.name, file.getvalue(), file.type)}
        response = requests.post(f"{API_URL}/documents/upload", files=files)
        response.raise_for_status()
        st.success(f"Document '{file.name}' uploaded successfully!")
        return True
    except requests.exceptions.RequestException as e:
        error_detail = str(e)
        if e.response is not None:
            try:
                error_detail = e.response.json().get("detail", error_detail)
            except ValueError:
                pass
        st.error(f"Error uploading document: {error_detail}")
        return False

def ask_question(document_id, question):
    try:
        payload = {"document_id": document_id, "question": question}
        response = requests.post(f"{API_URL}/documents/ask", json=payload)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"Error asking question: {e}")
        return None

# --- UI Setup ---
st.title("📚 SmartDocs Platform")
st.markdown("Welcome to the intelligent document interaction platform.")

# Sidebar Navigation
app_mode = st.sidebar.selectbox("Choose a mode", ["Documents (RAG Q&A)"])

# --- Documents View ---
if app_mode == "Documents (RAG Q&A)":
    st.header("📄 Document Intelligence")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("1. Document Library")
        uploaded_file = st.file_uploader("Upload a new document", type=["pdf", "docx", "txt"])
        if uploaded_file is not None:
             if st.button("Upload Document"):
                 with st.spinner("Parsing and embedding document..."):
                     if upload_document(uploaded_file):
                         st.rerun()
        
        st.divider()
        st.markdown("**Available Documents:**")
        docs = fetch_documents()
        
        if not docs:
            st.info("No documents uploaded yet.")
            selected_doc_id = None
        else:
            # Create a dictionary for the selectbox to map friendly names to IDs
            doc_options = {f"{d['filename']} ({d['total_characters']} chars)": d['document_id'] for d in docs}
            selected_doc_name = st.selectbox("Select a document to query", list(doc_options.keys()))
            selected_doc_id = doc_options[selected_doc_name]
            
            # Display document tabular info
            if selected_doc_id:
                selected_doc = next(d for d in docs if d['document_id'] == selected_doc_id)
                st.caption(f"**Type:** {selected_doc['file_type']} | **Chunks:** {selected_doc['total_chunks']} | **Uploaded:** {selected_doc['uploaded_at'][:10]}")

    with col2:
        st.subheader("2. AI Q&A")
        if not selected_doc_id:
            st.warning("Please upload and select a document from the library first.")
        else:
            # Setup session state for chat history per document
            if "chat_history" not in st.session_state:
                st.session_state.chat_history = {}
            if selected_doc_id not in st.session_state.chat_history:
                st.session_state.chat_history[selected_doc_id] = []
                
            # Render chat history
            for chat in st.session_state.chat_history[selected_doc_id]:
                with st.chat_message("user"):
                    st.markdown(chat["question"])
                with st.chat_message("assistant"):
                    st.markdown(chat["answer"])
                    st.caption(f"⚡ Answered by {chat['provider']} ({chat['model']}) using {chat['chunks']} chunks.")
            
            # Chat input
            if question := st.chat_input("Ask a question about this document..."):
                with st.chat_message("user"):
                    st.markdown(question)
                
                with st.chat_message("assistant"):
                    with st.spinner("AI is thinking..."):
                        response = ask_question(selected_doc_id, question)
                        if response:
                            st.markdown(response["answer"])
                            st.caption(f"⚡ Answered by {response['llm_provider']} ({response['llm_model']}) using {response['chunks_used']} context chunks.")
                            
                            # Save to history
                            st.session_state.chat_history[selected_doc_id].append({
                                "question": question,
                                "answer": response["answer"],
                                "provider": response["llm_provider"],
                                "model": response["llm_model"],
                                "chunks": response["chunks_used"]
                            })
