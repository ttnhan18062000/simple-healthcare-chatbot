import streamlit as st
from openai import OpenAI
import os
import re
import uuid
import time
from dotenv import load_dotenv
from io import BytesIO

# Load variables from .env
load_dotenv()

# Initialize OpenAI client
client = OpenAI()
assistant_id = os.getenv("ASSISTANT_ID")

# --- UI CONFIG ---
st.set_page_config(page_title="Healthcare Assistant+", layout="wide", page_icon="🏥")

# --- PREMIUM CSS ---
st.markdown("""
    <style>
    /* Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@100;300;400;500;600;700&display=swap');
    
    html, body, [class*="st-"] {
        font-family: 'Outfit', sans-serif;
    }

    /* Main Background */
    .stApp {
        background: radial-gradient(circle at top right, #f0f7ff, #ffffff);
    }

    /* Glassmorphism Chat Bubbles */
    .stChatMessage {
        background: rgba(255, 255, 255, 0.7) !important;
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.3) !important;
        border-radius: 20px !important;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.05) !important;
        padding: 1.5rem !important;
        margin-bottom: 1.2rem !important;
    }

    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background: rgba(255, 255, 255, 0.9) !important;
        border-right: 1px solid #e0e0e0 !important;
    }

    /* Custom Headers */
    .premium-header {
        background: linear-gradient(90deg, #1A73E8, #4285F4);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 700;
        font-size: 2.5rem;
        margin-bottom: 2rem;
    }

    /* Buttons */
    .stButton>button {
        border-radius: 12px !important;
        transition: all 0.3s ease !important;
        font-weight: 500 !important;
    }
    
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
    }

    /* References Section */
    .references-box {
        background: #f1f8ff;
        border-left: 4px solid #1A73E8;
        padding: 1rem;
        border-radius: 8px;
        margin-top: 1rem;
        font-size: 0.9rem;
    }

    /* Document Card */
    .doc-card {
        background: white;
        padding: 1rem;
        border-radius: 15px;
        border: 1px solid #eee;
        margin-bottom: 10px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        transition: transform 0.2s;
    }
    .doc-card:hover {
        transform: scale(1.01);
        border-color: #1A73E8;
    }
    </style>
    """, unsafe_allow_html=True)

if not assistant_id:
    st.error("ASSISTANT_ID not found in .env file. Please run setup_assistant.py first.")
    st.stop()

# --- UTILS ---
@st.cache_data(ttl=600)
def get_assistant_vector_store():
    assistant = client.beta.assistants.retrieve(assistant_id)
    if assistant.tool_resources and assistant.tool_resources.file_search:
        vs_ids = assistant.tool_resources.file_search.vector_store_ids
        if vs_ids:
            return vs_ids[0]
    return None

def list_documents(vector_store_id):
    if not vector_store_id: return []
    vs_files = client.vector_stores.files.list(vector_store_id=vector_store_id)
    docs = []
    for vs_file in vs_files.data:
        try:
            file_details = client.files.retrieve(vs_file.id)
            docs.append({
                "id": vs_file.id,
                "name": file_details.filename,
                "status": vs_file.status,
            })
        except Exception:
            docs.append({"id": vs_file.id, "name": "Unknown File", "status": vs_file.status})
    return docs

def get_file_content(file_id):
    """Retrieve file content from OpenAI."""
    try:
        content = client.files.content(file_id)
        return content.read()
    except Exception as e:
        st.error(f"Error fetching document: {e}")
        return None

def delete_document(vector_store_id, file_id):
    client.vector_stores.files.delete(vector_store_id=vector_store_id, file_id=file_id)
    client.files.delete(file_id=file_id)

def upload_document(vector_store_id, uploaded_file):
    temp_name = f"temp_{uuid.uuid4()}_{uploaded_file.name}"
    with open(temp_name, "wb") as f:
        f.write(uploaded_file.getbuffer())
    with open(temp_name, "rb") as f:
        openai_file = client.files.create(file=f, purpose="assistants")
    client.vector_stores.files.create_and_poll(vector_store_id=vector_store_id, file_id=openai_file.id)
    os.remove(temp_name)

# --- SESSION MGMT ---
if "sessions" not in st.session_state: st.session_state.sessions = {}
if "current_session_id" not in st.session_state:
    sid = str(uuid.uuid4())
    thread = client.beta.threads.create()
    st.session_state.sessions[sid] = {"name": f"Chat {time.strftime('%H:%M')}", "thread_id": thread.id, "messages": []}
    st.session_state.current_session_id = sid

# --- SIDEBAR ---
with st.sidebar:
    st.markdown("### 🏥 Caregiver Assistant")
    st.markdown("---")
    if st.button("➕ New Conversation", use_container_width=True, type="primary"):
        sid = str(uuid.uuid4())
        thread = client.beta.threads.create()
        st.session_state.sessions[sid] = {"name": f"Chat {time.strftime('%H:%M')}", "thread_id": thread.id, "messages": []}
        st.session_state.current_session_id = sid
        st.rerun()

    st.write("Recent Chats")
    for sid, sdata in list(st.session_state.sessions.items())[::-1]:
        active = sid == st.session_state.current_session_id
        cols = st.columns([0.8, 0.2])
        if cols[0].button(f"🗨️ {sdata['name']}", key=f"s_{sid}", use_container_width=True, type="primary" if active else "secondary"):
            st.session_state.current_session_id = sid
            st.rerun()
        if cols[1].button("🗑️", key=f"d_{sid}"):
            del st.session_state.sessions[sid]
            if not st.session_state.sessions: st.session_state.current_session_id = None
            elif st.session_state.current_session_id == sid: st.session_state.current_session_id = list(st.session_state.sessions.keys())[0]
            st.rerun()

if not st.session_state.current_session_id:
    st.info("Start a new conversation to get started!")
    st.stop()

# --- MAIN UI ---
st.markdown("<h1 class='premium-header'>Healthcare Support AI 🏥</h1>", unsafe_allow_html=True)
tab_chat, tab_docs = st.tabs(["💬 Chat Assistant", "📚 Knowledge base"])

# --- DOCUMENTS TAB ---
with tab_docs:
    st.subheader("Manage Medical Knowledge")
    vs_id = get_assistant_vector_store()
    
    if vs_id:
        with st.expander("⬆️ Upload New Study/Manual"):
            up_file = st.file_uploader("Upload PDF", type="pdf", label_visibility="collapsed")
            if up_file and st.button("Add to Knowledge Base"):
                with st.spinner("Indexing file..."):
                    upload_document(vs_id, up_file)
                    st.success("Document Added!")
                    st.rerun()

        docs = list_documents(vs_id)
        for d in docs:
            with st.container():
                cols = st.columns([0.1, 0.5, 0.2, 0.2])
                cols[0].markdown("📄")
                cols[1].markdown(f"**{d['name']}**")
                
                # Fetch content for viewing
                file_bytes = get_file_content(d['id'])
                if file_bytes:
                    cols[2].download_button("Open/Save", data=file_bytes, file_name=d['name'], key=f"v_{d['id']}", use_container_width=True)
                
                if cols[3].button("Delete", key=f"del_doc_{d['id']}", type="secondary", use_container_width=True):
                    delete_document(vs_id, d['id'])
                    st.rerun()
        if st.button("Refresh List", key="refresh_docs"): st.rerun()

# --- CHAT TAB ---
with tab_chat:
    curr = st.session_state.sessions[st.session_state.current_session_id]
    
    for msg in curr["messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"], unsafe_allow_html=True)
            if "cited_files" in msg and msg["cited_files"]:
                for cf in msg["cited_files"]:
                    file_data = get_file_content(cf['id'])
                    if file_data:
                        st.download_button(f"📄 View Source: {cf['name']}", data=file_data, file_name=cf['name'], key=str(uuid.uuid4()))

    if prompt := st.chat_input("How can I help you today?"):
        if not curr["messages"]: curr["name"] = prompt[:20] + "..."
        curr["messages"].append({"role": "user", "content": prompt})
        with st.chat_message("user"): st.markdown(prompt)

        client.beta.threads.messages.create(thread_id=curr["thread_id"], role="user", content=prompt)

        with st.chat_message("assistant"):
            ph = st.empty()
            full_ans = ""
            cited_files = []
            
            # Start Run
            stream = client.beta.threads.runs.create(thread_id=curr["thread_id"], assistant_id=assistant_id, stream=True)
            
            for event in stream:
                if event.event == 'thread.message.delta':
                    for block in event.data.delta.content:
                        if block.type == 'text':
                            full_ans += block.text.value
                            ph.markdown(full_ans + "▌")
                elif event.event == 'thread.message.completed':
                    msg = event.data.content[0].text
                    full_ans = msg.value
                    
                    # Process citations
                    for i, anno in enumerate(msg.annotations):
                        full_ans = full_ans.replace(anno.text, f" **[[{i+1}]](file-id-{anno.file_citation.file_id})**")
                        if fc := getattr(anno, 'file_citation', None):
                            try:
                                fobj = client.files.retrieve(fc.file_id)
                                cited_files.append({"id": fc.file_id, "name": fobj.filename, "index": i+1})
                            except: pass

                    # UI Polishing for References
                    if cited_files:
                        ref_html = "<div class='references-box'><b>Sources:</b><br>"
                        for cf in cited_files:
                            ref_html += f"[{cf['index']}] {cf['name']}<br>"
                        ref_html += "</div>"
                        full_ans += ref_html
                    
                    ph.markdown(full_ans, unsafe_allow_html=True)
                    
                    # Show viewable documents at the end of the message
                    for cf in cited_files:
                        fd = get_file_content(cf['id'])
                        if fd:
                            st.download_button(f"🔗 Open Reference: {cf['name']}", data=fd, file_name=cf['name'], key=str(uuid.uuid4()))

            curr["messages"].append({"role": "assistant", "content": full_ans, "cited_files": cited_files})
            st.rerun()