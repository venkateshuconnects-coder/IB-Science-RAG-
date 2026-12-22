from io import BytesIO
from pathlib import Path

from fastapi import APIRouter
from fastapi import HTTPException
from fastapi.responses import StreamingResponse, FileResponse
from pydantic import BaseModel, Field
from docx import Document


class QueryRequest(BaseModel):
    query: str = Field(min_length=1)
    k: int = Field(default=6, ge=1, le=20)


class Source(BaseModel):
    filename: str
    theme: str
    topic: str
    page: int
    text: str


class DownloadRequest(BaseModel):
    question: str
    answer: str
    sources: list[Source] = Field(default_factory=list)


def create_answer_document(request: DownloadRequest) -> BytesIO:
    document = Document()
    document.add_heading("IB Science RAG Answer", level=0)
    document.add_heading("Question", level=1)
    document.add_paragraph(request.question)
    document.add_heading("Answer", level=1)
    for paragraph in request.answer.splitlines():
        document.add_paragraph(paragraph)

    document.add_heading("Sources", level=1)
    if request.sources:
        for source in request.sources:
            document.add_paragraph(
                f"{source.filename} - {source.theme}, page {source.page}",
                style="List Bullet",
            )
            document.add_paragraph(source.text)
    else:
        document.add_paragraph("No source passages were returned.")

    output = BytesIO()
    document.save(output)
    output.seek(0)
    return output


def create_router(rag):
    router = APIRouter()

    @router.get("/")
    def home():
        ui_path = Path(__file__).resolve().parents[1] / "ui" / "index.html"
        return FileResponse(ui_path)

    @router.get("/health")
    def health():
        return {"status": "ok"}

    @router.get("/stats")
    def stats():
        return {"documents": rag.vector_store.count()}

    @router.post("/build")
    def build():
        return rag.build_index()

    @router.post("/query")
    def query(request: QueryRequest):
        try:
            return rag.query(request.query, k=request.k)
        except TimeoutError as error:
            raise HTTPException(status_code=504, detail=str(error)) from error
        except Exception as error:
            raise HTTPException(status_code=502, detail=f"LLM or retrieval provider error: {error}") from error

    @router.post("/download")
    def download(request: DownloadRequest):
        output = create_answer_document(request)
        return StreamingResponse(
            output,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": 'attachment; filename="ib-science-rag-answer.docx"'},
        )

    return router