from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer

MODEL_ID = "Qwen/Qwen3-Embedding-0.6B"
_model: SentenceTransformer | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _model
    _model = SentenceTransformer(MODEL_ID)
    yield


app = FastAPI(lifespan=lifespan)


class EmbedRequest(BaseModel):
    model: str
    input: list[str]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/v1/embeddings")
def embed(req: EmbedRequest):
    vecs = _model.encode(req.input, normalize_embeddings=True, batch_size=32)
    return {
        "data": [{"index": i, "embedding": v.tolist()} for i, v in enumerate(vecs)],
        "model": req.model,
    }
