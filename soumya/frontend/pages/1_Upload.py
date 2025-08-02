import streamlit as st
import requests
import time

BACKEND_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Upload Documents", page_icon="📄", layout="wide")

st.title("Upload Legal Documents")
st.markdown("Upload your legal documents for AI-powered analysis. Supported formats: PDF, DOCX, and TXT.")

with st.container(border=True):
    uploaded_files = st.file_uploader(
        "Drop your legal documents here",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
        label_visibility="collapsed"
    )

    if st.button("Process Documents", use_container_width=True, type="primary") and uploaded_files:
        with st.spinner("Processing documents... This may take a moment."):
            for file in uploaded_files:
                files = {'file': (file.name, file.getvalue(), file.type)}
                try:
                    response = requests.post(f"{BACKEND_URL}/upload/", files=files)
                    if response.status_code == 200:
                        st.toast(f"✅ Successfully processed {file.name}", icon="🎉")
                    else:
                        st.error(f"❌ Failed to process {file.name}: {response.text}")
                except requests.exceptions.RequestException as e:
                    st.error(f"Connection error: Could not reach the backend. Is it running?")
        
        st.success("All documents processed! You can now ask questions in the Q&A section.")
        time.sleep(2)
        st.switch_page("pages/2_Q&A.py")

st.markdown("---")
col1, col2, col3 = st.columns(3)
col1.info("**Automatic Classification**\nThe AI identifies the type of your legal document.")
col2.info("**Plain English Translation**\nComplex clauses are translated into simple terms.")
col3.info("**Instant Analysis**\nGet immediate insights from your documents.")