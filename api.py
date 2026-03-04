"""
StreamKar Training Bot - FastAPI backend.
- POST /add_faq: add a question/answer pair (training).
- POST /ask: ask a question, get an LLM-generated answer using stored FAQs (RAG).
"""
import os
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

# LangChain / Gemini (lazy import to avoid loading before env is set)
faiss = None
embeddings_model = None
chat_model = None

app = FastAPI(
    title="StreamKar Training Bot API",
    description="Add FAQs and ask questions about StreamKar (streamkar.com)",
    version="1.0.0",
)

# ─────────────────────────────────────────────
# FAQ store (JSON file)
# ─────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
FAQS_FILE = BASE_DIR / "faqs.json"
_vector_store = None
_faqs_list = []


def _load_faqs() -> list:
    """Load FAQs from faqs.json."""
    global _faqs_list
    if FAQS_FILE.exists():
        with open(FAQS_FILE, "r", encoding="utf-8") as f:
            _faqs_list = json.load(f)
    else:
        _faqs_list = []
    return _faqs_list


def _save_faqs(faqs: list) -> None:
    """Save FAQs to faqs.json."""
    with open(FAQS_FILE, "w", encoding="utf-8") as f:
        json.dump(faqs, f, indent=2, ensure_ascii=False)


def _rebuild_vector_store():
    """Build or rebuild FAISS index from current FAQs. Call after add_faq or on startup."""
    global _vector_store, faiss, embeddings_model
    if faiss is None:
        from langchain_community.vectorstores import FAISS
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        faiss = FAISS  # type: ignore
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY not set in .env")
        embeddings_model = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")

    faqs = _load_faqs()
    if not faqs:
        _vector_store = None
        return

    # Each FAQ as one document: "Question: ... Answer: ..." for retrieval + context
    texts = [
        f"Question: {item['question']}\nAnswer: {item['answer']}"
        for item in faqs
    ]
    _vector_store = faiss.from_texts(texts, embedding=embeddings_model)


def get_vector_store():
    """Return current FAISS store; rebuild if needed."""
    global _vector_store
    if _vector_store is None and _load_faqs():
        _rebuild_vector_store()
    return _vector_store


# ─────────────────────────────────────────────
# Request/Response models
# ─────────────────────────────────────────────
class AddFaqRequest(BaseModel):
    question: str
    answer: str


class AddFaqResponse(BaseModel):
    success: bool
    message: str
    total_faqs: int


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str
    sources_used: int


# ─────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────
@app.on_event("startup")
def startup():
    """Load FAQs and build index on startup."""
    _load_faqs()
    if _faqs_list:
        try:
            _rebuild_vector_store()
        except Exception:
            pass  # no key or network; will fail on first /ask


@app.post("/add_faq", response_model=AddFaqResponse)
def add_faq(body: AddFaqRequest):
    """Add a single FAQ (training)."""
    q = (body.question or "").strip()
    a = (body.answer or "").strip()
    if not q or not a:
        raise HTTPException(status_code=400, detail="question and answer are required")
    faqs = _load_faqs()
    faqs.append({"question": q, "answer": a})
    _save_faqs(faqs)
    try:
        _rebuild_vector_store()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"FAQ saved but index rebuild failed: {e}")
    return AddFaqResponse(success=True, message="FAQ added.", total_faqs=len(faqs))


@app.get("/faqs")
def list_faqs():
    """List all stored FAQs (for debugging)."""
    return {"faqs": _load_faqs(), "count": len(_faqs_list)}


@app.post("/ask", response_model=AskResponse)
def ask(body: AskRequest):
    """Ask a question; returns answer using RAG over stored FAQs + LLM."""
    question = (body.question or "").strip()
    if not question:
        raise HTTPException(status_code=400, detail="question is required")

    store = get_vector_store()
    if store is None:
        return AskResponse(
            answer="No FAQs have been added yet. Please add some FAQs using POST /add_faq first.",
            sources_used=0,
        )

    # Retrieve top-k similar FAQs
    docs = store.similarity_search(question, k=4)
    if not docs:
        return AskResponse(
            answer="I couldn't find relevant information in the training data. Please add more FAQs or rephrase your question.",
            sources_used=0,
        )

    # Build context from retrieved docs
    context = "\n\n".join(doc.page_content for doc in docs)

    # LLM answer
    global chat_model
    if chat_model is None:
        from langchain_google_genai import ChatGoogleGenerativeAI
        if not os.getenv("GOOGLE_API_KEY"):
            raise HTTPException(status_code=500, detail="GOOGLE_API_KEY not set")
        chat_model = ChatGoogleGenerativeAI(model="models/gemma-3-27b-it", temperature=0.3)

    # Use a single human message (Gemma doesn't support system/developer instruction)
    from langchain_core.prompts import ChatPromptTemplate
    prompt = ChatPromptTemplate.from_messages([
        ("human", "You are a helpful assistant for StreamKar (streamkar.com). "
         "Answer ONLY using the FAQ context below. Be concise and friendly. "
         "If the context doesn't contain the answer, say you don't have that information.\n\n"
         "Context from StreamKar FAQs:\n\n{context}\n\nUser question: {question}\n\nAnswer:"),
    ])
    chain = prompt | chat_model
    response = chain.invoke({"context": context, "question": question})
    answer_text = response.content if hasattr(response, "content") else str(response)

    return AskResponse(answer=answer_text.strip(), sources_used=len(docs))


@app.get("/health")
def health():
    """Health check."""
    return {"status": "ok", "faqs_loaded": len(_load_faqs())}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
