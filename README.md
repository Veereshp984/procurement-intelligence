# Procurement Intelligence Platform

An AI-powered procurement platform that automates vendor document analysis, extracts procurement requirements, evaluates vendor compliance, and helps buyers compare suppliers through intelligent document processing and AI-assisted analysis.

## Overview

Evaluating multiple vendor proposals manually can be time-consuming and difficult, especially when procurement documents contain different formats, measurement units, technical specifications, and commercial terms.

The Procurement Intelligence Platform aims to simplify this process by combining Large Language Models (LLMs), Retrieval-Augmented Generation (RAG), and structured evaluation logic.

Buyers can manage procurement sessions, upload vendor documents, extract relevant information, define requirements, and compare vendors based on extracted evidence.

## Key Features

- **Vendor Document Analysis:** Upload and process vendor documents to extract relevant information.
- **AI-Powered Data Extraction:** Extract structured vendor information and technical specifications using LLMs.
- **Requirement Extraction:** Identify procurement requirements from documents.
- **Requirement Evaluation:** Compare extracted vendor information against buyer-defined requirements.
- **Vendor Comparison:** Organize and compare vendor information and evaluation results.
- **AI Assistant:** Interact with procurement information using an AI-powered chat interface.
- **RAG-Based Retrieval:** Retrieve relevant document content to support contextual responses.
- **Data Normalization:** Normalize measurement values and units to support consistent comparisons.
- **Evaluation Reports:** Present procurement analysis and comparison results through the frontend.

## Architecture

The application follows a frontend-backend architecture.

```text
                 BUYER
                   |
                   v
          React Frontend
                   |
                   v
             FastAPI
                   |
        +----------+----------+
        |          |          |
        v          v          v
   Document    Requirement   Vendor
   Processing  Extraction    Evaluation
        |          |          |
        v          v          v
       LLM       RAG /       Comparison
                 Retrieval
        |          |          |
        +----------+----------+
                   |
                   v
             PostgreSQL
              + pgvector
```

## Technology Stack

### Frontend
- React
- Vite
- Tailwind CSS
- React Router
- Zustand
- Axios
- Recharts

### Backend
- Python
- FastAPI
- SQLAlchemy
- Pydantic
- Alembic

### AI and Retrieval
- Large Language Models (LLMs)
- Retrieval-Augmented Generation (RAG)
- Embeddings
- Vector Search
- BM25 Retrieval
- Hybrid Search
- Document Chunking
- Groq API

### Database and Storage
- PostgreSQL
- pgvector

## Project Structure

```text
procurement-intelligence/
│
├── backend/
│   ├── alembic/                 # Database migrations
│   ├── app/
│   │   ├── ai/
│   │   │   ├── embeddings/      # Embedding services
│   │   │   ├── extraction/      # Document and data extraction
│   │   │   └── retrieval/       # RAG and retrieval components
│   │   ├── api/                 # FastAPI routes
│   │   ├── core/                # Configuration and database setup
│   │   ├── models/              # SQLAlchemy models
│   │   ├── schemas/             # Pydantic schemas
│   │   ├── services/            # Business logic
│   │   └── utils/
│   ├── scripts/                 # Utility scripts
│   ├── tests/                   # Backend tests
│   ├── requirements.txt
│   └── alembic.ini
│
├── procurement-frontend/
│   ├── public/
│   ├── src/
│   │   ├── api/                 # Backend API integration
│   │   ├── data/                # Application data and transformers
│   │   ├── hooks/               # Custom React hooks
│   │   ├── state/               # Zustand stores
│   │   └── ui/
│   │       ├── components/
│   │       ├── layouts/
│   │       └── pages/
│   ├── package.json
│   └── vite.config.js
│
└── .gitignore
```

## Getting Started

### Prerequisites

Install the following before running the application:

- Python 3.10+
- Node.js and npm
- PostgreSQL
- pgvector PostgreSQL extension
- Git
- Required LLM API credentials

### 1. Clone the Repository

```bash
git clone https://github.com/Veereshp984/procurement-intelligence.git
cd procurement-intelligence
```

### 2. Backend Setup

Navigate to the backend:

```bash
cd backend
```

Create and activate a virtual environment:

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Database Configuration

Create a PostgreSQL database and ensure the pgvector extension is installed and enabled.

Enable the extension in your database:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

Configure the database connection and required API credentials using the environment variables expected by the backend configuration.

Create a local `.env` file inside the `backend` directory. Never commit API keys, passwords, or other secrets.

### 4. Run Database Migrations

From the `backend` directory:

```bash
alembic upgrade head
```

### 5. Start the Backend

```bash
uvicorn app.main:app --reload
```

The API should be available at:

```text
http://127.0.0.1:8000
```

FastAPI interactive documentation:

```text
http://127.0.0.1:8000/docs
```

### 6. Frontend Setup

Open another terminal and navigate to the frontend:

```bash
cd procurement-intelligence/procurement-frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Open the local URL displayed by Vite in your terminal.

## Development Notes

- Keep backend credentials and environment variables in local `.env` files.
- Do not commit uploaded documents or generated runtime data.
- Use Alembic migrations to manage database schema changes.
- Configure frontend API connectivity according to the backend URL and frontend configuration.
- Ensure PostgreSQL and the required AI services are available before using document-processing features.

## Future Improvements

- Advanced vendor ranking and recommendation mechanisms.
- Improved evaluation accuracy for complex and compound requirements.
- Enhanced evidence traceability and explainability.
- More comprehensive procurement analytics.
- Deployment and production monitoring.

## Repository

GitHub: https://github.com/Veereshp984/procurement-intelligence

---

**Built with Python, FastAPI, React, PostgreSQL, and AI-powered document intelligence.**
