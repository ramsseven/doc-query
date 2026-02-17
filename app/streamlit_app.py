import streamlit as st
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from src.vector_store import VectorStore
from src.llm_handler import LLMHandler
from src.config import config


# ============================================================
# LOAD PIPELINE (cached — only runs once per session)
# ============================================================

@st.cache_resource
def load_pipeline():
    """
    Initialise LangChain components once and cache for the session.

    LangChain pipeline:
      VectorStore.load_existing()       → loads ChromaDB + embedding model
      LLMHandler.build_conversation_chain() → wires retriever + LM Studio LLM
                                              + ConversationBufferMemory
    """
    try:
        vector_store = VectorStore(
            persist_directory=config.get("vector_store.persist_directory"),
            collection_name=config.get("vector_store.collection_name"),
            embedding_model_name=config.get("embeddings.model_name")
        )
        vector_store.load_existing()

        llm_handler = LLMHandler()

        # LangChain ConversationalRetrievalChain with memory
        chain = llm_handler.build_conversation_chain(
            retriever=vector_store.as_retriever(
                k=config.get("retrieval.top_k", 5)
            )
        )
        return chain, llm_handler, None

    except Exception as e:
        return None, None, str(e)


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="PDF Q&A — RAG System",
    page_icon="📚",
    layout="centered"
)

# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    st.header("⚙️ System Info")
    st.markdown(f"""
    | Component | Value |
    |-----------|-------|
    | **Embedding** | `all-MiniLM-L6-v2` |
    | **LLM** | LM Studio (local) |
    | **Vector DB** | ChromaDB |
    | **Framework** | LangChain |
    """)

    st.divider()
    st.caption("LangChain pipeline:")
    st.caption("1. Query → all-MiniLM-L6-v2 → vector")
    st.caption("2. Vector → ChromaDB → top-5 chunks")
    st.caption("3. Chunks + question → LM Studio → answer")

    st.divider()

    if st.button("🗑️ Clear Chat History"):
        st.session_state.messages = []
        st.rerun()

# ============================================================
# MAIN UI
# ============================================================

st.title("📚 PDF Question Answering")
st.caption("Powered by LangChain · all-MiniLM-L6-v2 · LM Studio · ChromaDB")

# Load pipeline
chain, llm_handler, error = load_pipeline()

if error:
    st.error(f"[ERROR] Failed to load pipeline: {error}")
    st.info("Make sure you have run: `uv run python scripts/setup_db.py`")
    st.stop()

st.success("[OK] Pipeline ready — ask anything about your PDF")

# ============================================================
# CHAT INTERFACE
# ============================================================

# Initialise message history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display existing chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])
        if message.get("sources"):
            with st.expander("📄 Sources"):
                for s in message["sources"]:
                    st.caption(f"**Page {s['page']}** — {s['source']}")
                    st.caption(s["text"])
                    st.divider()

# Chat input
if question := st.chat_input("Ask a question about your PDF..."):

    # Display user message
    with st.chat_message("user"):
        st.write(question)
    st.session_state.messages.append({
        "role"   : "user",
        "content": question
    })

    # Generate answer using LangChain conversational chain
    with st.chat_message("assistant"):
        with st.spinner("🔍 Searching document and generating answer..."):
            try:
                # LangChain does all of this in one call:
                #   1. Embed question (all-MiniLM-L6-v2)
                #   2. Search ChromaDB (top-5 chunks)
                #   3. Build prompt (context + question + chat history)
                #   4. Call LM Studio (generate answer)
                result = llm_handler.chat(chain, question)
                answer  = result["answer"]
                sources = result["sources"]

            except Exception as e:
                answer  = f"[ERROR] Error generating answer: {str(e)}"
                sources = []
                st.error("Make sure LM Studio is running with a model loaded.")

        st.write(answer)

        if sources:
            with st.expander(f"📄 {len(sources)} Source(s) used"):
                for s in sources:
                    st.caption(f"**Page {s['page']}** — {Path(s['source']).name}")
                    st.caption(s["text"])
                    st.divider()

    # Save assistant message to history
    st.session_state.messages.append({
        "role"   : "assistant",
        "content": answer,
        "sources": sources
    })
