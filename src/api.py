from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.rag.llm import generate_answer
from src.rag.retriever import retrieve_documents

FALLBACK_ANSWER = "I don't know based on the provided document."

app = FastAPI(
    title="AI Document Assistant",
    description="RAG-based company document assistant",
    version="1.0",
)


class QuestionRequest(BaseModel):
    question: str


app.mount(
    "/static",
    StaticFiles(directory="frontend"),
    name="static",
)


@app.get("/")
def home():
    return FileResponse("frontend/index.html")


@app.post("/ask")
def ask_question(request: QuestionRequest):
    """Retrieve matching document chunks and return a grounded LLM answer."""
    query = request.question.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Question must not be empty.")

    try:
        results = retrieve_documents(query)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Document retrieval service is unavailable.",
        ) from exc

    documents = results.get("documents") or []
    retrieved_documents = documents[0] if documents else []

    if not retrieved_documents:
        return {
            "question": query,
            "answer": FALLBACK_ANSWER,
            "sources": [],
        }

    context = "\n\n".join(retrieved_documents)

    try:
        answer = generate_answer(query, context)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="LLM service is currently unavailable.",
        ) from exc

    sources = []
    metadatas = results.get("metadatas") or []
    if metadatas and metadatas[0]:
        for source in metadatas[0]:
            if source:
                filename = source.get("source", "Unknown")
                if filename not in sources:
                    sources.append(filename)

    return {
        "question": query,
        "answer": answer,
        "sources": sources,
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "AI Document Assistant",
    }