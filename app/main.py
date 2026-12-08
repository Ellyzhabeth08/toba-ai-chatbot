from pathlib import Path
import json
import uuid

from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from app.services.retrieval_service import build_retrieval_context
from app.services.ollama_service import generate_all_models
from app.services.load_dataset import load_datasets, load_ground_truth
from app.evaluate import evaluate_answer


# ==========================================
# LOKASI FOLDER APLIKASI
# ==========================================

BASE_DIR = Path(__file__).resolve().parent


# ==========================================
# MEMBUAT APLIKASI FASTAPI
# ==========================================

app = FastAPI(
    title="Toba AI",
    description="Chatbot Informasi Wisata Kabupaten Toba",
    version="1.0.0"
)


# ==========================================
# STATIC FILES
# ==========================================

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static"
)


# ==========================================
# TEMPLATE HTML
# ==========================================

templates = Jinja2Templates(
    directory=BASE_DIR / "templates"
)


# ==========================================
# FORMAT PERTANYAAN
# ==========================================

class ChatRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=1000
    )

    category: str = Field(
        pattern="^(wisata|penginapan)$"
    )


# ==========================================
# PENYIMPANAN PENGUJIAN BACKGROUND
# ==========================================

chat_jobs = {}


# ==========================================
# HALAMAN UTAMA
# ==========================================

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"request": request}
    )


# ==========================================
# STATUS BACKEND
# ==========================================

@app.get("/api/health")
async def health_check():

    return {
        "status": "success",
        "message": "Backend Toba AI berhasil dijalankan"
    }



# ==========================================
# DATASET GROUND TRUTH
# ==========================================

@app.get("/api/datasets")
async def get_datasets():

    datasets = load_datasets()

    # Memuat dataset Ground Truth
    ground_truth = load_ground_truth()

    # Menggabungkan seluruh dataset
    all_datasets = {
        **datasets,
        "ground_truth": ground_truth
    }

    return {
        "status": "success",

        "datasets": {
            name: json.loads(
                df.to_json(
                    orient="records",
                    force_ascii=False
                )
            )
            for name, df in all_datasets.items()
        },

        "summary": {
            name: {
                "total_records": len(df),
                "columns": list(df.columns)
            }
            for name, df in all_datasets.items()
        }
    }



# ==========================================
# PROSES EVALUASI BACKGROUND
# ==========================================

async def process_chat_job(
    job_id,
    question,
    category
):

    chat_jobs[job_id]["status"] = "processing"

    try:

        # Mengambil informasi dari dataset penelitian
        knowledge = build_retrieval_context(
            question,
            category=category,
            top_k=5
        )

        # Menjalankan empat model
        results = await generate_all_models(
            question,
            knowledge["context"]
        )

        # Evaluasi setiap jawaban model
        for result in results:

            if (
                result.get("answer")
                and result.get("status") == "success"
            ):

                evaluation = evaluate_answer(
                    question=question,
                    category=category,
                    answer_llm=result["answer"],
                    model_name=result["label"]
                )

                result["evaluation"] = evaluation

            else:

                result["evaluation"] = {
                    "ground_truth": None,
                    "cosine_similarity": None,
                    "similarity_percentage": None,
                    "factual_verification": "Belum diverifikasi",
                    "status": "Tidak dapat dievaluasi"
                }

        # Menyimpan hasil lengkap
        chat_jobs[job_id]["result"] = {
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

        chat_jobs[job_id]["status"] = "completed"

        print(f"[JOB DONE] Pengujian {job_id} selesai.")

    except Exception as error:

        chat_jobs[job_id]["status"] = "failed"
        chat_jobs[job_id]["error"] = repr(error)

        print(f"[JOB ERROR] {job_id}: {repr(error)}")


# ==========================================
# MEMULAI PENGUJIAN CHATBOT
# ==========================================

@app.post("/api/chat")
async def chat(
    request: ChatRequest,
    background_tasks: BackgroundTasks
):

    question = request.question.strip()
    category = request.category

    if not question:

        raise HTTPException(
            status_code=400,
            detail="Pertanyaan tidak boleh kosong."
        )

    # Membuat ID pengujian
    job_id = str(uuid.uuid4())

    # Menyimpan status awal
    chat_jobs[job_id] = {
        "status": "queued",
        "question": question,
        "result": None,
        "error": None
    }

    # Menjalankan proses di background
    background_tasks.add_task(
        process_chat_job,
        job_id,
        question,
        category
    )

    # Langsung mengembalikan ID ke frontend
    return {
        "status": "accepted",
        "job_id": job_id,
        "question": question,
        "message": "Pengujian 4 model sedang berjalan."
    }


# ==========================================
# MENGECEK STATUS PENGUJIAN
# ==========================================

@app.get("/api/chat/status/{job_id}")
async def get_chat_status(job_id: str):

    job = chat_jobs.get(job_id)

    if not job:

        raise HTTPException(
            status_code=404,
            detail="ID pengujian tidak ditemukan."
        )

    # Jika proses selesai
    if job["status"] == "completed":

        return {
            "status": "completed",
            "job_id": job_id,
            "question": job["question"],
            "result": job["result"]
        }

    # Jika proses gagal
    if job["status"] == "failed":

        return {
            "status": "failed",
            "job_id": job_id,
            "error": job["error"]
        }

    # Jika masih berjalan
    return {
        "status": job["status"],
        "job_id": job_id,
        "question": job["question"],
        "message": "Model sedang memproses pertanyaan."
    }