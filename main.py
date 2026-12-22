import argparse
from pathlib import Path

import json
import uvicorn
import yaml
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from src.api.routes import create_router
from src.chunking.chunker import chunk_pages
from src.embeddings.embedder import Embedder
from src.ingestion.loader import load_pdf_pages
from src.llm.llm_client import LLMClient
from src.prompts.prompt_templates import build_rag_prompt
from src.retrieval.retriever import Retriever
from src.utils.helpers import resolve_path
from src.vectordb.vector_store import VectorStore


class ScienceRAG:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        with (base_dir / "config.yaml").open("r", encoding="utf-8") as config_file:
            self.config = yaml.safe_load(config_file)

        self.embedder = Embedder(self.config["embedding_model"])
        vector_dir = resolve_path(base_dir, self.config["vector_dir"])
        self.vector_store = VectorStore(
            vector_dir,
            collection_name=self.config["collection_name"],
        )
        self.retriever = Retriever(self.embedder, self.vector_store)
        self.llm = LLMClient()

    def build_index(self) -> dict:
        repository_dir = resolve_path(self.base_dir, self.config["repository_dir"])
        pdf_paths = sorted(repository_dir.rglob("*.pdf"))
        if not pdf_paths:
            return {"status": "error", "error": f"No PDFs found in {repository_dir}"}

        all_chunks = []
        pages_loaded = 0
        for pdf_path in pdf_paths:
            pages = list(load_pdf_pages(pdf_path))
            pages_loaded += len(pages)
            all_chunks.extend(chunk_pages(
                pages,
                chunk_size=self.config["chunk_size"],
                overlap=self.config["chunk_overlap"],
            ))

        if not all_chunks:
            return {"status": "error", "error": "PDF extraction produced no text"}

        self.vector_store.reset()
        batch_size = 64
        for start in range(0, len(all_chunks), batch_size):
            batch = all_chunks[start:start + batch_size]
            embeddings = self.embedder.encode([chunk["text"] for chunk in batch])
            self.vector_store.add(batch, embeddings)

        return {
            "status": "ok",
            "pdf_count": len(pdf_paths),
            "page_count": pages_loaded,
            "chunk_count": len(all_chunks),
        }

    def query(self, question: str, k: int = 6) -> dict:
        sources = self.retriever.retrieve(question, k=k)
        prompt = build_rag_prompt(question, sources)
        answer = self.llm.generate(prompt)
        return {
            "question": question,
            "answer": answer,
            "sources": [
                {
                    "filename": source["metadata"]["filename"],
                    "theme": source["metadata"]["theme"],
                    "topic": source["metadata"]["topic"],
                    "page": source["metadata"]["page"],
                    "distance": round(source["distance"], 4),
                    "text": source["text"],
                }
                for source in sources
            ],
        }


def parse_args():
    parser = argparse.ArgumentParser(description="IB Biology HL RAG")
    parser.add_argument("--build", action="store_true", help="Build or rebuild the vector index")
    parser.add_argument("--query", type=str, help="Ask one question and exit")
    parser.add_argument("--serve", action="store_true", help="Start the FastAPI server")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--k", type=int, default=6)
    return parser.parse_args()


def main():
    load_dotenv()
    base_dir = Path(__file__).resolve().parent
    args = parse_args()
    rag = ScienceRAG(base_dir)

    if args.build:
        print(json.dumps(rag.build_index(), ensure_ascii=True))

    if args.query:
        print(json.dumps(rag.query(args.query, k=args.k), ensure_ascii=True))

    if args.serve:
        app = FastAPI(
            title="IB Science RAG",
            version="1.0.0",
        )
        app.mount(
            "/ui",
            StaticFiles(directory=base_dir / "src" / "ui"),
            name="ui",
        )
        app.include_router(create_router(rag))
        uvicorn.run(app, host="127.0.0.1", port=args.port)

    if not (args.build or args.query or args.serve):
        print("Use --build, --query \"...\", or --serve.")


if __name__ == "__main__":
    main()