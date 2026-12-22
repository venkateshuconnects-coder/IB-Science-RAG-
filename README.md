# IB Science RAG

A local retrieval-augmented generation system for the IB Biology HL 2025
repository PDFs.

Put your PDF source materials under `Repository/`. That folder, the local
Chroma index, and `.env` are intentionally excluded from Git; configure your
own API credentials in `.env`.

## Setup

```powershell
python -m pip install -r requirements.txt
python main.py --build
python main.py --serve
```

Open `http://127.0.0.1:8000` for the question-and-answer UI, or
`http://127.0.0.1:8000/docs` for the API.

Ask a question in the UI, review the answer and source passages, then choose
**Download answer (.docx)** to save the answer and citations as a Word document.

## CLI

```powershell
python main.py --query "What is the role of photosynthesis?"
python main.py --build --query "Explain natural selection"
```

Copy `.env.example` to `.env` and set `LLM_API_KEY` to enable answer generation
through the Gemini API. `LLM_TIMEOUT_SECONDS` defaults to 180; increase it for
slow model responses. Retrieval and cited source snippets still work without
an LLM.

## API

- `GET /health`
- `GET /stats`
- `POST /query` with `{"query": "...", "k": 6}`
- `POST /download` to download an answer and its sources as a Word document
- `POST /build`
