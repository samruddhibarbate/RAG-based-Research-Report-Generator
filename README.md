# RAG Research Report Generator

A RAG application that extracts text from uploaded PDFs, indexes them in ChromaDB, and generates structured investment research reports (with citations) using Groq Llama 3.3.

## Features
* Multiple PDF text extraction & page-level metadata tracking.
* Vector search with ChromaDB & Sentence Transformers.
* Structured PDF reports export using ReportLab.
* Interactive follow-up Q&A engine with citation reference lists.

## Local Setup

1. Add your Groq API Key to a `.env` file:
   ```env
   GROQ_API_KEY=gsk_your_key_here
   ```

2. Start the Streamlit application:
   ```bash
   .\venv\Scripts\streamlit run app.py
   ```
