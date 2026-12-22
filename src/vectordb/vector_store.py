from pathlib import Path

import chromadb


class VectorStore:
    def __init__(self, persist_directory: Path, collection_name: str = "ib_science"):
        persist_directory.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(persist_directory))
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def reset(self) -> None:
        name = self.collection.name
        self.client.delete_collection(name)
        self.collection = self.client.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
        )

    def add(self, chunks: list[dict], embeddings: list[list[float]]) -> None:
        ids = []
        documents = []
        metadatas = []
        for index, chunk in enumerate(chunks):
            metadata = {
                "filename": chunk["filename"],
                "topic": chunk["topic"],
                "theme": chunk["theme"],
                "course": chunk["course"],
                "page": chunk["page"],
                "part": chunk["part"],
                "source": chunk["source"],
            }
            ids.append(f"{chunk['filename']}|p{chunk['page']}|c{chunk['part']}|{index}")
            documents.append(chunk["text"])
            metadatas.append(metadata)

        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

    def query(self, query_embedding: list[float], k: int = 8) -> dict:
        return self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(k, max(1, self.collection.count())),
            include=["documents", "metadatas", "distances"],
        )

    def count(self) -> int:
        return self.collection.count()