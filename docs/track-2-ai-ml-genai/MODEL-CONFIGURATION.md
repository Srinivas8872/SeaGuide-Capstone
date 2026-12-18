# SeaGuide – Model Configuration (Track 2)

From `backend/app/core/config.py` and `.env.example`:
- **`GROQ_MODEL`:** `openai/gpt-oss-20b`
- **`GROQ_TIMEOUT_SECONDS`:** `20.0`
- **`EMBEDDING_MODEL`:** `all-MiniLM-L6-v2` (SentenceTransformer, normalized cosine embeddings)
- **`CHROMA_PERSIST_DIRECTORY`:** `./storage/chroma` (collection `seaguide_knowledge`)
- **`RAG_CHUNK_SIZE`:** `500`
- **`RAG_CHUNK_OVERLAP`:** `100`
- **`RAG_TOP_K`:** `4` (expands up to `8` for multi-topic queries)
- **`RAG_RELEVANCE_THRESHOLD`:** `0.35`
