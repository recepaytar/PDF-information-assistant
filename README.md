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
   ```
3. Ollama'nın çalıştığından emin olun (Windows'ta genellikle arka planda otomatik çalışır).

### 2. Python Paketleri
```bash
pip install -r requirements.txt
```

### 3. Uygulamayı Çalıştırma
Proje klasöründe:
```bash
streamlit run app.py
```
Tarayıcıda açılmazsa `http://localhost:8501` adresine gidin.

## Kullanım
1. PDF dosyalarını yükleyip **Seçili PDF'leri Vektör Veritabanına Kaydet** butonuna basın.
2. **Doküman Sorgulama** sekmesinden tek soru sorun veya **Chat** sekmesinde sohbet edin.
3. Cevabın hangi PDF ve sayfadan geldiğini kaynak alanından kontrol edebilirsiniz.
4. **Geçmiş** sekmesinden önceki soruları görüntüleyip CSV olarak indirebilirsiniz.

## Notlar
* İlk çalıştırmada `rag_asistan.db` ve `chroma_db/` klasörleri otomatik oluşturulur.
* Küçük model (`qwen2.5:3b`) karmaşık Türkçe sorularda zayıf kalabilir.