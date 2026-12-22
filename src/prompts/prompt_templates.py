def build_rag_prompt(question: str, sources: list[dict]) -> str:
    context = "\n\n".join(
        f"[Source {index}] {item['metadata']['filename']} | "
        f"{item['metadata']['theme']} | page {item['metadata']['page']}\n"
        f"{item['text']}"
        for index, item in enumerate(sources, start=1)
    )
    return (
        "You are an IB Biology HL tutor. Answer only from the supplied sources. "
        "Explain concepts clearly for a high-school student. If the sources do not "
        "contain enough evidence, say that explicitly. Cite sources by filename "
        "and page number, and do not invent facts.\n\n"
        f"QUESTION:\n{question}\n\n"
        f"SOURCES:\n{context}"
    )