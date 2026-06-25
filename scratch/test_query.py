import os
import certifi
from pymongo import MongoClient
from dotenv import load_dotenv
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_mongodb import MongoDBAtlasVectorSearch

load_dotenv()
uri = os.getenv("MONGODB_URI")
client = MongoClient(uri, tls=True, tlsCAFile=certifi.where(), tlsAllowInvalidCertificates=True)
db = client["redrob"]
collection = db["knowledge"]

print(f"Number of documents in redrob.knowledge: {collection.count_documents({})}")

embeddings = HuggingFaceEmbeddings(
    model_name='sentence-transformers/all-MiniLM-L6-v2',
    model_kwargs={'device': 'cpu'}
)

vector_search = MongoDBAtlasVectorSearch(
    collection=collection,
    embedding=embeddings,
    index_name="vector_index",
    text_key="text"
)

import sys
sys.stdout.reconfigure(encoding='utf-8')

for query in ["tailor", "टेलर", "driver"]:
    print(f"\n--- QUERY: '{query}' ---")
    try:
        docs = vector_search.similarity_search(query, k=2)
        for i, doc in enumerate(docs):
            print(f"Match {i+1}: {doc.page_content}")
    except Exception as e:
        print(f"Failed search: {e}")
