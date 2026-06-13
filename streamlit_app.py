"""
streamlit_app.py — Streamlit Chat UI for RAG Documentation Assistant
Run with: streamlit run streamlit_app.py
"""
import streamlit as st
import requests
import uuid

API_BASE = "http://localhost:8000"

# ── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="RAG Doc Assistant",
    page_icon="📚",
    layout="wide",
)

# ── Session State Init ────────────────────────────────────────────────────────
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []
if "feedback_given" not in st.session_state:
    st.session_state.feedback_given = {}

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("📚 RAG Doc Assistant")
    st.markdown("---")

    # Server status
    try:
        r = requests.get(f"{API_BASE}/", timeout=3)
        data = r.json()
        st.success(f"✅ Server running")
        st.metric("Indexed Chunks", data.get("total_chunks", 0))
    except Exception:
        st.error("❌ Server not running\nStart with: `python main.py`")

    st.markdown("---")

    # Ingest documents
    st.subheader("📥 Ingest Documents")

    url_input = st.text_area(
        "URLs (one per line)",
        placeholder="https://docs.python.org/3/...",
        height=100,
    )

    uploaded_files = st.file_uploader(
        "Upload files (.md, .txt, .html)",
        accept_multiple_files=True,
        type=["md", "txt", "html"],
    )

    if st.button("🚀 Ingest", use_container_width=True):
        with st.spinner("Ingesting documents..."):
            try:
                files_data = []
                for f in (uploaded_files or []):
                    files_data.append(("files", (f.name, f.read(), "text/plain")))

                data = {}
                if url_input.strip():
                    urls = ",".join(
                        u.strip() for u in url_input.strip().splitlines() if u.strip()
                    )
                    data["urls"] = urls

                response = requests.post(
                    f"{API_BASE}/ingest",
                    data=data if data else None,
                    files=files_data if files_data else None,
                    timeout=60,
                )
                result = response.json()
                st.success(f"✅ Ingested {result.get('chunks_added', '?')} chunks")
            except Exception as e:
                st.error(f"Ingestion failed: {e}")

    st.markdown("---")

    # Session info
    st.subheader("💬 Session")
    st.code(st.session_state.session_id[:8] + "...", language=None)
    st.caption(f"{len(st.session_state.messages)} messages in history")

    if st.button("🗑️ Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.feedback_given = {}
        try:
            requests.delete(f"{API_BASE}/memory/{st.session_state.session_id}")
        except Exception:
            pass
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()

# ── Main Chat Area ────────────────────────────────────────────────────────────
st.title("💬 Ask Your Documentation")
st.caption("Powered by RAG + LangGraph + Groq · Conversation memory enabled")

# Display chat history
for i, msg in enumerate(st.session_state.messages):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

        # Show metadata for assistant messages
        if msg["role"] == "assistant" and "meta" in msg:
            meta = msg["meta"]
            cols = st.columns(4)

            with cols[0]:
                if meta.get("web_search_used"):
                    st.caption("🌐 Web search used")
                else:
                    st.caption("📚 From local docs")

            with cols[1]:
                st.caption(f"🏷️ {meta.get('query_type', 'general')}")

            with cols[2]:
                sources = meta.get("sources", [])
                if sources:
                    with st.expander(f"📎 {len(sources)} source(s)"):
                        for s in sources:
                            st.markdown(f"- `{s}`")

            with cols[3]:
                # Feedback buttons
                feedback_key = f"feedback_{i}"
                if feedback_key not in st.session_state.feedback_given:
                    col_a, col_b = st.columns(2)
                    with col_a:
                        if st.button("👍", key=f"up_{i}"):
                            _send_feedback(msg, "thumbs_up")
                            st.session_state.feedback_given[feedback_key] = "👍"
                            st.rerun()
                    with col_b:
                        if st.button("👎", key=f"down_{i}"):
                            _send_feedback(msg, "thumbs_down")
                            st.session_state.feedback_given[feedback_key] = "👎"
                            st.rerun()
                else:
                    st.caption(f"You rated: {st.session_state.feedback_given[feedback_key]}")


def _send_feedback(msg: dict, rating: str):
    try:
        requests.post(f"{API_BASE}/feedback", json={
            "question": msg.get("question", ""),
            "answer": msg["content"],
            "rating": rating,
        }, timeout=5)
    except Exception:
        pass


# ── Chat Input ────────────────────────────────────────────────────────────────
if prompt := st.chat_input("Ask a question about your documentation..."):
    # Show user message immediately
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Call API
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                response = requests.post(
                    f"{API_BASE}/query",
                    json={
                        "question": prompt,
                        "session_id": st.session_state.session_id,
                    },
                    timeout=60,
                )
                result = response.json()
                answer = result.get("answer", "No answer returned.")
                sources = result.get("sources", [])
                query_type = result.get("query_type", "general")
                web_used = result.get("web_search_used", False)
                error = result.get("error")

                st.markdown(answer)

                # Metadata row
                cols = st.columns(4)
                with cols[0]:
                    if web_used:
                        st.caption("🌐 Web search used")
                    else:
                        st.caption("📚 From local docs")
                with cols[1]:
                    st.caption(f"🏷️ {query_type}")
                with cols[2]:
                    if sources:
                        with st.expander(f"📎 {len(sources)} source(s)"):
                            for s in sources:
                                st.markdown(f"- `{s}`")
                with cols[3]:
                    st.caption("Rate this answer:")
                    c1, c2 = st.columns(2)

                if error:
                    st.warning(f"⚠️ {error}")

                # Save to session
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "question": prompt,
                    "meta": {
                        "sources": sources,
                        "query_type": query_type,
                        "web_search_used": web_used,
                    }
                })

            except requests.exceptions.ConnectionError:
                st.error("❌ Cannot connect to server. Make sure `python main.py` is running.")
            except Exception as e:
                st.error(f"Error: {e}")
