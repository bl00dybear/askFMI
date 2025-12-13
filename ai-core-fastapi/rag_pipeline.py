import sys
import torch
import os
import warnings
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig, pipeline
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain.retrievers import ParentDocumentRetriever
from langchain.storage import InMemoryStore
from langchain_text_splitters import RecursiveCharacterTextSplitter

warnings.filterwarnings("ignore")

MODEL_DIR = "./model/merged_model"
DATA_FOLDER = "./data_facultate" 
DB_PATH = "./chroma_db_parent"
QUANTIZATION = "4bit"
DEVICE_EMBEDDINGS = "cuda" 
_RAG_STATE = {"retriever": None, "pipe": None}

def get_bnb_config():
    if QUANTIZATION == "4bit":
        return BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16,
        )
    return BitsAndBytesConfig(load_in_8bit=True)

def load_generation_pipeline():
    print(f"Loading Mistral from {MODEL_DIR}...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR, use_fast=True)
    if tokenizer.pad_token is None: tokenizer.pad_token = tokenizer.eos_token
    
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_DIR, low_cpu_mem_usage=True, device_map="auto",
        quantization_config=get_bnb_config()
    )

    return pipeline(
        "text-generation", model=model, tokenizer=tokenizer,
        max_new_tokens=1024,
        temperature=0.1, top_p=0.95, repetition_penalty=1.15, return_full_text=False
    )

def get_retriever():
    embeddings = HuggingFaceEmbeddings(
        model_name="intfloat/multilingual-e5-large",
        model_kwargs={'device': DEVICE_EMBEDDINGS}
    )

    child_splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=50)
    parent_splitter = RecursiveCharacterTextSplitter(chunk_size=2000, chunk_overlap=200)

    vectorstore = Chroma(
        collection_name="split_parents",
        embedding_function=embeddings,
        persist_directory=DB_PATH
    )

    store = InMemoryStore()

    retriever = ParentDocumentRetriever(
        vectorstore=vectorstore,
        docstore=store,
        child_splitter=child_splitter,
        parent_splitter=parent_splitter,
    )
    return retriever

def index_documents(retriever):
    print(f"Loading files from {DATA_FOLDER}...")
    if not os.path.exists(DATA_FOLDER):
        os.makedirs(DATA_FOLDER)
        print(f"Creat folder {DATA_FOLDER}. Pune fișierele .txt acolo!")
        return

    loader = DirectoryLoader(DATA_FOLDER, glob="**/*.txt", loader_cls=TextLoader)
    docs = loader.load()
    
    if not docs:
        print("Folderul e gol. Nu am ce să indexez.")
        return

    print(f"Indexing {len(docs)} documents... (Creating Parent-Child links)")
    retriever.add_documents(docs, ids=None)
    print("Indexing complete.")


def init_rag(index_if_empty: bool = True):
    if _RAG_STATE["retriever"] is None:
        retriever = get_retriever()
        # Dacă directorul Chroma e gol, indexează
        try:
            has_db = os.path.isdir(DB_PATH) and any(os.scandir(DB_PATH))
        except Exception:
            has_db = False
        if index_if_empty and not has_db:
            index_documents(retriever)
        _RAG_STATE["retriever"] = retriever
    if _RAG_STATE["pipe"] is None:
        _RAG_STATE["pipe"] = load_generation_pipeline()

def query_rag(query: str) -> str:
    init_rag(index_if_empty=False)
    retriever = _RAG_STATE["retriever"]
    pipe = _RAG_STATE["pipe"]

    try:
        relevant_docs = retriever.invoke(query)
    except Exception as e:
        return f"Eroare la retrieval: {e}"

    best_doc = relevant_docs[0] if relevant_docs else None
    if not best_doc:
        return "Nu am găsit context relevant."

    context_text = best_doc.page_content
    source = best_doc.metadata.get('source', 'Unknown')

    prompt = f"""[INST] Ești un asistent universitar.\nFolosește URMĂTORUL CONTEXT (care provine din fișierul {best_doc.metadata.get('source')}) pentru a răspunde.\n\nCONTEXT:\n{context_text}\n\nÎNTREBARE: {query}\n\nRăspuns în română: [/INST]"""

    try:
        out = pipe(prompt, return_full_text=False)
        return out[0]["generated_text"]
    except Exception as e:
        return f"Eroare la generare: {e}"



def main():
    try:
        retriever = get_retriever()
        index_documents(retriever)
        pipe = load_generation_pipeline()
    except Exception as e:
        print(f"Error init: {e}")
        return

    print("\nSystem Ready (Parent Document Retrieval). Type 'exit' to quit.\n")
    
    while True:
        query = input(">> ")
        if query.lower() in ["exit", "quit"]: break
        
        relevant_docs = retriever.invoke(query)
        
        print(f"\n--- Am găsit {len(relevant_docs)} documente relevante ---")
        best_doc = relevant_docs[0] if relevant_docs else None
        
        if not best_doc:
            print("Nu am găsit nimic relevant.")
            continue
            
        print(f"Sursă identificată: {best_doc.metadata.get('source', 'Unknown')}")
        
        context_text = best_doc.page_content
        
        prompt = f"""[INST] Ești un asistent universitar.\nFolosește URMĂTORUL CONTEXT (care provine din fișierul {best_doc.metadata.get('source')}) pentru a răspunde.\n\nCONTEXT:\n{context_text}\n\nÎNTREBARE: {query}\n\nRăspuns în română: [/INST]"""

        output = pipe(prompt)
        print(f"\nRăspuns:\n{output[0]['generated_text']}\n")

if __name__ == "__main__":
    main()