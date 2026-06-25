import os
import json
from pymongo import MongoClient
import certifi
from dotenv import load_dotenv
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_mongodb import MongoDBAtlasVectorSearch
from langchain_core.documents import Document

# Load environment variables
load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")
DB_NAME = "redrob"
COLLECTION_NAME = "knowledge"
ATLAS_VECTOR_SEARCH_INDEX_NAME = "vector_index"
JOBS_JSON_PATH = "knowledge_base/redrob_aawaz_jobs.json"

def ingest_jobs():
    print("--- [INGEST] Starting Job Ingestion for RedRob Awaz Vector Search ---")
    
    if not MONGODB_URI:
        print("--- [ERROR] MONGODB_URI not found in .env file ---")
        return

    if not os.path.exists(JOBS_JSON_PATH):
        print(f"--- [ERROR] Jobs file {JOBS_JSON_PATH} not found ---")
        return

    print(f"--- [INGEST] Loading jobs from {JOBS_JSON_PATH} ---")
    with open(JOBS_JSON_PATH, "r", encoding="utf-8") as f:
        jobs_data = json.load(f)

    if not jobs_data:
        print("--- [ERROR] No jobs found in the JSON file ---")
        return

    print(f"--- [INGEST] Loaded {len(jobs_data)} jobs ---")

    # Construct Document objects for LangChain Vector Search
    documents = []
    for job in jobs_data:
        # Create a text representation for semantic similarity search
        text_representation = (
            f"Job Title: {job.get('title')} ({job.get('title_hi')})\n"
            f"Role/Skill: {job.get('skill')}\n"
            f"Location: {job.get('location')}\n"
            f"Employer Type: {job.get('employer_type')}\n"
            f"Salary: {job.get('salary')} INR\n"
            f"Timing: {job.get('timing')}\n"
            f"Experience Needed: {job.get('experience_needed')}\n"
            f"License Required: {'Yes' if job.get('license_required') else 'No'}"
        )
        
        # Meta dictionary
        metadata = {
            "job_id": job.get("job_id"),
            "skill": job.get("skill"),
            "location": job.get("location"),
            "title": job.get("title"),
            "salary": job.get("salary"),
            "experience_needed": job.get("experience_needed"),
            "license_required": job.get("license_required"),
            "source": "simulated"
        }
        
        doc = Document(page_content=text_representation, metadata=metadata)
        documents.append(doc)

    # Load Embeddings
    print("--- [INGEST] Generating embeddings using sentence-transformers/all-MiniLM-L6-v2 ---")
    embeddings = HuggingFaceEmbeddings(
        model_name='sentence-transformers/all-MiniLM-L6-v2',
        model_kwargs={'device': 'cpu'}
    )

    # Connect to MongoDB Atlas
    print("--- [INGEST] Connecting to MongoDB Atlas ---")
    try:
        client = MongoClient(
            MONGODB_URI,
            tls=True,
            tlsCAFile=certifi.where(),
            tlsAllowInvalidCertificates=True,
            serverSelectionTimeoutMS=5000
        )
        client.admin.command('ping')
        collection = client[DB_NAME][COLLECTION_NAME]
        
        # Clear existing knowledge base for clean seed
        print(f"--- [INGEST] Clearing existing documents in {DB_NAME}.{COLLECTION_NAME} ---")
        collection.delete_many({})
        
        print("--- [INGEST] Uploading vector documents to MongoDB Atlas... ---")
        vector_search = MongoDBAtlasVectorSearch.from_documents(
            documents=documents,
            embedding=embeddings,
            collection=collection,
            index_name=ATLAS_VECTOR_SEARCH_INDEX_NAME
        )
        print(f"--- [SUCCESS] Uploaded {len(documents)} jobs to {DB_NAME}.{COLLECTION_NAME} ---")
        print("--- [SUCCESS] Ingestion completed. Make sure you have created the Vector Search Index 'vector_index' in the Atlas UI! ---")

    except Exception as e:
        print(f"--- [ERROR] Ingestion failed: {e} ---")

if __name__ == "__main__":
    ingest_jobs()
