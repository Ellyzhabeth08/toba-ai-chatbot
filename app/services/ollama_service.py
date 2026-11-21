
import time
import httpx


OLLAMA_API_URL = "http://127.0.0.1:11434/api/chat"


# Daftar empat model yang digunakan dalam penelitian
MODEL_CONFIG = [
    {
        "model": "llama3.1:8b",
        "label": "Llama 3.1 8B"
    },
    {
        "model": "gemma3:4b",
        "label": "Gemma 3 4B"
    },
    {
        "model": "qwen3:8b",
        "label": "Qwen 3 8B"
    },
    {
        "model": "ministral-3:8b",
        "label": "Ministral 3 8B"
    }
]


# Instruksi yang sama untuk seluruh model
SYSTEM_PROMPT = """
Kamu adalah chatbot informasi wisata Kabupaten Toba.

Tugasmu adalah menjawab pertanyaan pengguna dalam bahasa Indonesia
dengan jelas, relevan, dan mudah dipahami.

Gunakan informasi dari dataset penelitian yang diberikan sebagai
acuan utama dalam menjawab pertanyaan.

Aturan:
1. Jangan mengarang nama tempat, lokasi, alamat, atau fakta.
2. Jangan menambahkan informasi geografis dan administratif
   yang tidak didukung oleh informasi acuan.
3. Jika informasi tidak ditemukan dalam dataset, sampaikan
   bahwa informasi tersebut tidak tersedia dalam dataset.
4. Jangan menganggap informasi yang tidak tercantum sebagai fakta.
5. Jawab sesuai dengan pertanyaan pengguna.
6. Gunakan bahasa Indonesia yang baik dan mudah dipahami.
7. Jangan menyebutkan bahwa suatu informasi berasal dari dataset
   jika informasi tersebut sebenarnya tidak tersedia di dalamnya.
"""


async def generate_model_response(model_config, question, context):
    start_time = time.perf_counter()

    model_name = model_config["model"]

    user_message = f"""
PERTANYAAN PENGGUNA:
{question}

INFORMASI ACUAN DARI DATASET:
{context}

Berdasarkan pertanyaan dan informasi acuan tersebut,
berikan jawaban yang relevan.
"""

    payload = {
        "model": model_name,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": user_message
            }
        ],
        "stream": False,
        "keep_alive": 0,
        "options": {
            "temperature": 0.2,
            "seed": 42
        }
    }

    timeout = httpx.Timeout(
        600.0,
        connect=10.0
    )

    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(
            OLLAMA_API_URL,
            json=payload
        )

        response.raise_for_status()

        result = response.json()

    answer = result.get("message", {}).get("content", "").strip()

    if not answer:
        raise ValueError(
            f"Model {model_name} tidak menghasilkan jawaban."
        )

    duration = time.perf_counter() - start_time

    return {
        "model": model_name,
        "label": model_config["label"],
        "answer": answer,
        "status": "success",
        "duration_seconds": round(duration, 2)
    }


async def generate_all_models(question, context):
    results = []

    # Model dijalankan secara bergantian
    for model_config in MODEL_CONFIG:
        try:
            result = await generate_model_response(
                model_config,
                question,
                context
            )

            results.append(result)

        except (httpx.HTTPError, ValueError) as error:
            results.append({
                "model": model_config["model"],
                "label": model_config["label"],
                "answer": None,
                "status": "error",
                "error": str(error)
            })

    return results
