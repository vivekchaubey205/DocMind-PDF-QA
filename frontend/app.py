import sys
from pathlib import Path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))
import streamlit as st
import requests
from env.config import BACKEND_API_URL

API_URL = BACKEND_API_URL

st.set_page_config(
    page_title="DocuMind - PDF Assistant",
    page_icon="📚",
    layout="wide"
)

# Initialize session state
if "page" not in st.session_state:
    st.session_state.page = "upload"

if "pdf_id" not in st.session_state:
    st.session_state.pdf_id = None

if "filename" not in st.session_state:
    st.session_state.filename = None

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


# -------------------------------
# PAGE 1: PDF UPLOAD
# -------------------------------

def upload_page():

    st.title("📚 DocuMind")
    st.subheader("Upload your PDF")

    uploaded_file = st.file_uploader(
        "Choose a PDF file",
        type=["pdf"],
        accept_multiple_files=False
    )

    if uploaded_file is not None:

        st.info(f"Selected file: {uploaded_file.name}")

        if st.button("Upload PDF", type="primary"):

            with st.spinner("Processing PDF..."):

                try:

                    files = {
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            "application/pdf"
                        )
                    }

                    response = requests.post(
                        f"{API_URL}/upload",
                        files=files,
                        timeout=120
                    )

                    if response.status_code == 200:

                        result = response.json()

                        st.session_state.pdf_id = result["pdf_id"]
                        st.session_state.filename = result["filename"]
                        st.session_state.chat_history = []

                        st.session_state.page = "chat"

                        st.success("PDF uploaded successfully!")

                        st.rerun()

                    else:
                        st.error(response.text)

                except requests.RequestException as e:
                    st.error(f"API Error: {e}")


# -------------------------------
# PAGE 2: ASK QUESTIONS
# -------------------------------



import streamlit as st
import requests
import html

def chat_page():

    st.title("💬 Ask Your PDF")

    st.success(
        f"Currently working with: {st.session_state.filename}"
    )

    st.caption(f"PDF ID: {st.session_state.pdf_id}")

    st.divider()

    # Display previous messages
    for message in st.session_state.chat_history:

        if message["role"] == "user":

            # USER MESSAGE - RIGHT SIDE
            left, right = st.columns([1, 4])

            with right:
                st.markdown(
                    f"""
                    <div style="
                        display: flex;
                        justify-content: flex-end;
                        margin-bottom: 15px;
                    ">
                        <div style="
                            background-color: #DCF8C6;
                            color: #222;
                            padding: 12px 18px;
                            border-radius: 18px 18px 2px 18px;
                            max-width: 85%;
                            overflow-wrap: anywhere;
                        ">
                            {html.escape(message["content"])}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

        else:

            # ASSISTANT MESSAGE - LEFT SIDE
            left, right = st.columns([4, 1])

            with left:
                st.markdown(
                    f"""
                    <div style="
                        display: flex;
                        justify-content: flex-start;
                        margin-bottom: 15px;
                    ">
                        <div style="
                            background-color: #E8E8E8;
                            color: #222;
                            padding: 12px 18px;
                            border-radius: 18px 18px 18px 2px;
                            max-width: 95%;
                            overflow-wrap: anywhere;
                        ">
                            {html.escape(message["content"])}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

    # Chat input
    question = st.chat_input(
        "Ask anything about your PDF..."
    )

    if question:

        # 1. Immediately save user message
        st.session_state.chat_history.append({
            "role": "user",
            "content": question
        })

        # 2. Show user message immediately
        st.rerun()

    # Process question after displaying user message
    if (
        st.session_state.chat_history
        and st.session_state.chat_history[-1]["role"] == "user"
    ):

        question = st.session_state.chat_history[-1]["content"]

        # Prevent duplicate API requests
        if "processing" not in st.session_state:
            st.session_state.processing = False

        if not st.session_state.processing:

            st.session_state.processing = True

            try:

                # 3. Assistant generation on LEFT
                with st.chat_message("assistant"):

                    placeholder = st.empty()

                    placeholder.markdown(
                        "⏳ Generating answer..."
                    )

                    response = requests.post(
                        f"{API_URL}/ask/question",
                        json={
                            "pdf_id": st.session_state.pdf_id,
                            "question": question
                        },
                        timeout=120
                    )

                    if response.status_code == 200:

                        result = response.json()

                        answer = result.get(
                            "answer",
                            "No answer returned by API."
                        )

                    else:

                        answer = f"API Error: {response.text}"

                    placeholder.markdown(answer)

                # 4. Save assistant answer
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": answer
                })

            except requests.RequestException as e:

                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": f"Connection Error: {e}"
                })

            finally:

                st.session_state.processing = False

            st.rerun()

    st.divider()

    # Upload another PDF
    if st.button("⬅ Upload Another PDF"):

        st.session_state.page = "upload"
        st.session_state.pdf_id = None
        st.session_state.filename = None
        st.session_state.chat_history = []
        st.session_state.processing = False

        st.rerun()




# -------------------------------
# PAGE NAVIGATION
# -------------------------------

if st.session_state.page == "upload":
    upload_page()

elif st.session_state.page == "chat":
    chat_page()
