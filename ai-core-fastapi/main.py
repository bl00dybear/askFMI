from fastapi import FastAPI, Body
from pydantic import BaseModel
from rag_pipeline import init_rag, query_rag

app = FastAPI()
retriever = None
pipe = None

class QueryRequest(BaseModel):
    query: str

@app.on_event("startup")
def startup():
    global retriever, pipe
    retriever, pipe = init_rag()

@app.post("/query")
def query_endpoint(payload: QueryRequest):
    return {"answer": query_rag(payload.query, retriever, pipe)}