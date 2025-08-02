import os
import io
import docx
import pdfplumber
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer
from transformers import pipeline
from pinecone import Pinecone, ServerlessSpec # <-- Import new classes
import torch

# Load environment variables
load_dotenv()

# --- Configuration ---
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_ENVIRONMENT = os.getenv("PINECONE_ENVIRONMENT")
HUGGING_FACE_HUB_TOKEN = os.getenv("HUGGING_FACE_HUB_TOKEN")
PINECONE_INDEX_NAME = "clausewise" 

app = FastAPI(title="clauseWise API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

processed_documents = []

class QueryRequest(BaseModel):
    question: str

# --- Load Models on Startup ---
@app.on_event("startup")
def load_models():
    global embedding_model, generator, index
    print("--- Loading models and connecting to DB... ---")
    
    embedding_model = SentenceTransformer('all-MiniLM-L6-v2', device=DEVICE)
    
    generator = pipeline(
        "text-generation",
        model="ibm-granite/granite-7b-instruct",
        token=HUGGING_FACE_HUB_TOKEN,
        torch_dtype=torch.bfloat16,
        device_map="auto"
    )
    
    # --- Connect to Pinecone (NEW SYNTAX) ---
    pc = Pinecone(api_key=PINECONE_API_KEY)
    
    if PINECONE_INDEX_NAME not in pc.list_indexes().names():
        pc.create_index(
            name=PINECONE_INDEX_NAME, 
            dimension=384, 
            metric='cosine',
            spec=ServerlessSpec(cloud='aws', region=PINECONE_ENVIRONMENT) # Use ServerlessSpec
        )
    index = pc.Index(PINECONE_INDEX_NAME) # Get index object from Pinecone instance
    
    print("--- Startup complete. ---")

# --- Helper Functions ---
def parse_document(file: UploadFile):
    content = file.file.read()
    if file.filename.endswith(".pdf"):
        with pdfplumber.open(io.BytesIO(content)) as pdf:
            return "\n".join(page.extract_text() for page in pdf.pages if page.extract_text())
    elif file.filename.endswith(".docx"):
        doc = docx.Document(io.BytesIO(content))
        return "\n".join(para.text for para in doc.paragraphs)
    return content.decode("utf-8")

def split_text(text: str):
    return text.split('\n\n')

# --- API Endpoints ---
@app.post("/upload/")
async def upload_document_endpoint(file: UploadFile = File(...)):
    try:
        text = parse_document(file)
        chunks = split_text(text)
        embeddings = embedding_model.encode(chunks).tolist()
        
        vectors = [{"id": f"{file.filename}-{i}", "values": emb, "metadata": {"text": chunk, "filename": file.filename}} for i, (chunk, emb) in enumerate(zip(chunks, embeddings))]
        index.upsert(vectors=vectors)

        if file.filename not in [doc['name'] for doc in processed_documents]:
            processed_documents.append({"name": file.filename, "status": "Processed"})

        return {"filename": file.filename, "status": "Successfully indexed."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/query/")
async def query_endpoint(request: QueryRequest):
    try:
        question_embedding = embedding_model.encode([request.question])[0].tolist()
        query_results = index.query(vector=question_embedding, top_k=4, include_metadata=True)
        context = "\n---\n".join([match['metadata']['text'] for match in query_results['matches']])
        
        prompt = f"Based on the following document context, answer the question.\n\nContext:\n{context}\n\nQuestion: {request.question}\n\nAnswer:"
        llm_response = generator(prompt, max_new_tokens=250, temperature=0.7)
        answer = llm_response[0]['generated_text'].split("Answer:")[1].strip()
        
        return {"question": request.question, "answer": answer}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/documents/")
async def list_documents_endpoint():
    return {"documents": processed_documents}