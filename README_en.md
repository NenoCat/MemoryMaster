# MemoryMaster (背书侠)

An intelligent memory assistant powered by the Ebbinghaus forgetting curve and AI large language models, helping you efficiently memorize any learning content.

## Features

### Core Features

- **Smart Content Import** - Supports text and PDF import with AI-powered chunking, keyword extraction, and tag generation
- **Multiple Training Modes** - Fill-in-the-blank, multiple choice, recall, and voice recitation for comprehensive memory consolidation
- **Ebbinghaus Review Schedule** - Automatically schedules optimal review times based on the forgetting curve
- **Learning Profile Analysis** - Analyzes your learning style, memory speed, and weak points with personalized recommendations
- **Voice Recognition & Synthesis** - Supports voice input for answers and AI voice reading

### Technical Highlights

- **Multi-Agent Architecture** - Master Agent, Content Agent, Training Agent, Profile Agent, and Memory Agent working in coordination
- **Vector Semantic Retrieval** - Chroma-based vector database for similarity-based content recommendations
- **Real-time Training** - WebSocket support for real-time answer feedback and progress sync
- **Local PDF Conversion** - PDF converted locally to images to protect privacy

## Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | Vue 3 + TypeScript + Vite + Element Plus + Pinia + ECharts |
| Backend | Python FastAPI + LangChain + Chroma |
| Database | SQLite |
| AI | Supports OpenAI / SiliconFlow and other API-compatible LLMs |

## Project Structure

```
MemoryMaster/
├── backend/                  # FastAPI backend
│   ├── app/
│   │   ├── agents/          # AI agents
│   │   ├── api/             # API routes
│   │   ├── core/            # Core config
│   │   ├── models/          # Data models
│   │   └── services/        # Business services
│   └── requirements.txt
│
├── frontend/                 # Vue 3 frontend
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── views/
│   │   ├── stores/
│   │   ├── composables/
│   │   └── types/
│   ├── package.json
│   └── vite.config.ts
│
└── AGENTS.md                 # Detailed architecture documentation
```

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- LLM API Key (OpenAI / SiliconFlow compatible)

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# or .venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit .env with your API key

# Start server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

Open browser at `http://localhost:5173`

## Environment Variables

Configure in `backend/.env`:

```env
# LLM Config (required)
LLM_API_KEY=your_api_key
LLM_BASE_URL=https://api.siliconflow.cn/v1
LLM_MODEL=Qwen/Qwen2.5-7B-Instruct

# STT Voice Recognition
STT_MODEL=iic/sensevoice_small

# OCR Text Recognition
OCR_MODEL=gpt-4o-mini

# Embedding Vector Model
EMBEDDING_MODEL=text-embedding-v3

# TTS Voice Synthesis
TTS_MODEL=fishaudio/fish-speech-2.0
```

## License

MIT License
