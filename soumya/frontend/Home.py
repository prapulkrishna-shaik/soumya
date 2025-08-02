import streamlit as st

st.set_page_config(
    page_title="clauseWise - Dashboard",
    page_icon="⚖️",
    layout="wide"
)

st.title("Welcome to clauseWise ⚖️")
st.markdown("AI-powered legal document analysis that transforms complex legal language into plain English. Upload, analyze, and query your documents with ease.")

col1, col2, col3 = st.columns(3)

with col1:
    with st.container(border=True):
        st.header("Upload Documents")
        st.write("Upload PDF, DOCX, or TXT files for AI analysis.")
        if st.button("Upload New Document", use_container_width=True, type="primary"):
            st.switch_page("pages/1_Upload.py")

with col2:
    with st.container(border=True):
        st.header("Simplify Legal Text")
        st.write("Get plain English explanations of complex clauses.")
        st.button("View Simplified Docs", use_container_width=True, disabled=True) # Feature placeholder

with col3:
    with st.container(border=True):
        st.header("Ask Questions")
        st.write("Query your documents using natural language.")
        if st.button("Start Q&A Session", use_container_width=True):
             st.switch_page("pages/2_Q&A.py")

st.markdown("---")
st.header("Recent Documents")
st.info("The document list will appear here after you upload files.")
# In a real app, you would fetch and display the document list here.