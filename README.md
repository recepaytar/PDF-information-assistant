[🇹🇷 Türkçe](#türkçe) | [🇬🇧 English](#english)

---

<a name="türkçe"></a>
# PDF Bilgi Asistanı - Yerel RAG Chatbot

Görsel Programlama dersi kapsamında geliştirilmiş, tamamen yerel çalışan bir RAG (Retrieval-Augmented Generation) uygulamasıdır. Hiçbir bulut API'si kullanılmaz.

## Kullanılan Teknolojiler
* **Programlama Dili:** Python 3.10+
* **Görsel Arayüz:** Streamlit
* **Yerel LLM Motoru:** Ollama (`qwen2.5:3b`)
* **Embedding Modeli:** Ollama (`nomic-embed-text`)
* **Vektör Veritabanı:** ChromaDB
* **Klasik Veritabanı:** SQLite
* **PDF Okuma:** pypdf

## Kurulum

### 1. Ollama
1. [ollama.com](https://ollama.com/) adresinden işletim sisteminize uygun sürümü kurun.
2. Terminalde iki modeli indirin:
   ```bash
   ollama pull qwen2.5:3b
   ollama pull nomic-embed-text
