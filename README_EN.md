[Türkçe](README.md)

---

# PDF Knowledge Assistant - Local RAG Chatbot

A fully local RAG (Retrieval-Augmented Generation) application developed for the Visual Programming course. No cloud APIs are used.

## Technologies Used
* **Programming Language:** Python 3.10+
* **User Interface:** Streamlit
* **Local LLM Engine:** Ollama (`qwen2.5:3b`)
* **Embedding Model:** Ollama (`nomic-embed-text`)
* **Vector Database:** ChromaDB
* **Relational Database:** SQLite
* **PDF Parsing:** pypdf

## Installation

### 1. Ollama
1. Download and install the appropriate version for your operating system from [ollama.com](https://ollama.com/).
2. Pull the two required models via terminal:
   ```bash
   ollama pull qwen2.5:3b
   ollama pull nomic-embed-text
