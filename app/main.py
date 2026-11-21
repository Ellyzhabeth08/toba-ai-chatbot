from pathlib import Path
import json
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from app.services.knowledge_base import build_knowledge_context
from app.services.ollama_service import generate_all_models
from app.services.load_dataset import load_datasets

# Lokasi folder aplikasi
BASE_DIR = Path(__file__).resolve().parent


# Membuat aplikasi FastAPI
app = FastAPI(
    title="Toba AI",
    description="Chatbot Informasi Wisata Kabupaten Toba",
    version="1.0.0"
)


# Menghubungkan folder CSS dan JavaScript
app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static"
)


# Menghubungkan folder HTML
templates = Jinja2Templates(
    directory=BASE_DIR / "templates"
)


# Format pertanyaan dari pengguna
class ChatRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=1000
    )

    category: str = Field(
        pattern="^(wisata|penginapan)$"
    )


# Halaman utama website
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"request": request}
    )


# Memeriksa status backend
@app.get("/api/health")
async def health_check():
    return {
        "status": "success",
        "message": "Backend Toba AI berhasil dijalankan"
    }

# API untuk menampilkan seluruh dataset Ground Truth
@app.get("/api/datasets")
async def get_datasets():

    datasets = load_datasets()

    return {
        "status": "success",

        "datasets": {
            name: json.loads(
                df.to_json(
                    orient="records",
                    force_ascii=False
                )
            )
            for name, df in datasets.items()
        },

        "summary": {
            name: {
                "total_records": len(df),
                "columns": list(df.columns)
            }
            for name, df in datasets.items()
        }
    }

# API untuk memproses pertanyaan chatbot
@app.post("/api/chat")
async def chat(request: ChatRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Pertanyaan tidak boleh kosong."
        )

    # Mengambil informasi dari dataset penelitian
    knowledge = build_knowledge_context(
    question,
    category=request.category
    )   

    # Menjalankan empat model secara bergantian
    results = await generate_all_models(
        question,
        knowledge["context"]
    )

    return {
        "status": "success",
        "question": question,
        "knowledge": {
            "matched_records": knowledge["matched_records"],
            "sources": knowledge["sources"],
            "has_match": knowledge["has_match"],
            "detected_location": knowledge["detected_location"]
        },
        "results": results
    }
