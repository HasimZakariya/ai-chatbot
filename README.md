# AI FAQ Chatbot

Intelligent chatbot with semantic search, hybrid intent classification and caching.

## How it works

1. User sends a message
2. Hybrid classifier determines intent (keyword + semantic)
3. Semantic search finds closest FAQ match via ChromaDB embeddings
4. If confidence is low — falls back to GPT/Groq for a generated answer
5. Responses are cached to reduce API calls

## Features

- Semantic search with ChromaDB vector embeddings
- Hybrid classification (rule-based + ML)
- Fallback to OpenAI / Groq for unknown questions
- Response caching with TTL
- SQLite database for users and analytics

## Stack

- Python 3.10+
- ChromaDB (vector store)
- OpenAI / Groq API
- SQLAlchemy + SQLite
- pyTelegramBotAPI

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
python main.py
```

## Architecture

```
User Message
    ↓
[Hybrid Classifier] → intent + confidence
    ↓
[Semantic Search] → ChromaDB vector match
    ↓ (low confidence)
[GPT/Groq Fallback] → generated answer
    ↓
[Cache Manager] → store for reuse
    ↓
Response to user
```
