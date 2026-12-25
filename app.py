import streamlit as st
import sqlite3
import chromadb
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction
from pypdf import PdfReader
import ollama
from datetime import datetime
import time
import csv
import io

# --- SAYFA AYARLARI ---
st.set_page_config(
    page_title="PDF Bilgi Asistanı | Yerel RAG",
    page_icon="📕",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Kullanılacak yerel Ollama modelleri
OLLAMA_MODEL = "qwen2.5:3b"
EMBED_MODEL = "nomic-embed-text"

# --- RENK PALETLERİ (CANLI TEMA SEÇİCİ) ---
# --- SAF SİYAH & GRİ RENK PALETLERİ (LACİVERT TONU YOK) ---
TEMALAR = {
    "⚡ Saf Siyah & Altın Sarısı": {
        "bg": "#000000",
        "card_bg": "#0D0D0D",
        "nav_bg": "#0A0A0A",
        "primary": "#FACC15",
        "primary_hover": "#EAB308",
        "btn_text": "#000000",
        "text": "#FFFFFF",
        "muted": "#A3A3A3",
        "border": "#262626",
        "hero_grad": "linear-gradient(135deg, rgba(250, 204, 21, 0.12) 0%, #080808 100%)",
        "source_bg": "rgba(250, 204, 21, 0.08)",
        "svg_fill": "#1A1A1A",
        "svg_stroke": "#FACC15"
    },
    "🔥 Saf Siyah & Kırmızı": {
        "bg": "#000000",
        "card_bg": "#0D0D0D",
        "nav_bg": "#0A0A0A",
        "primary": "#EF4444",
        "primary_hover": "#DC2626",
        "btn_text": "#FFFFFF",
        "text": "#FFFFFF",
        "muted": "#A3A3A3",
        "border": "#262626",
        "hero_grad": "linear-gradient(135deg, rgba(239, 68, 68, 0.14) 0%, #080808 100%)",
        "source_bg": "rgba(239, 68, 68, 0.09)",
        "svg_fill": "#1A1A1A",
        "svg_stroke": "#EF4444"
    },
    "🛠️ Koyu Gri & Sarı": {
        "bg": "#171717",
        "card_bg": "#212121",
        "nav_bg": "#1C1C1C",
        "primary": "#FACC15",
        "primary_hover": "#EAB308",
        "btn_text": "#171717",
        "text": "#F5F5F5",
        "muted": "#A3A3A3",
        "border": "#333333",
        "hero_grad": "linear-gradient(135deg, rgba(250, 204, 21, 0.12) 0%, #1F1F1F 100%)",
        "source_bg": "rgba(250, 204, 21, 0.09)",
        "svg_fill": "#262626",
        "svg_stroke": "#FACC15"
    }
}

# Üst sağda tema seçici bar
_, tema_kolon = st.columns([4.2, 1.3])
with tema_kolon:
    secili_tema_adi = st.selectbox(
        "🎨 Renk Teması",
        options=list(TEMALAR.keys()),
        index=0,
        label_visibility="collapsed"
    )

T = TEMALAR[secili_tema_adi]

# --- DİNAMİK CSS (STREAMLIT'İN TÜM KATMANLARINI EZEREK TAM SİYAH YAPAR) ---
# --- DİNAMİK CSS (TÜM BİLEŞENLERİ SEÇİLEN TEMAYA UYARLAR) ---
st.markdown(f"""
    <style>
    /* Ana arka plan ve üst bar */
    .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stHeader"],
    [data-testid="stMain"] {{
        background-color: {T['bg']} !important;
        color: {T['text']} !important;
    }}
    
    /* Üst Navigasyon Çubuğu */
    .top-nav {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 14px 24px;
        background-color: {T['nav_bg']} !important;
        border-radius: 14px;
        margin-bottom: 20px;
        border: 1px solid {T['border']};
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.6);
    }}
    .brand-title {{
        font-size: 1.35rem;
        font-weight: 800;
        color: {T['text']};
        display: flex;
        align-items: center;
        gap: 10px;
    }}
    .badge-local {{
        background-color: {T['source_bg']};
        color: {T['primary']};
        padding: 5px 14px;
        border-radius: 20px;
        font-size: 0.82rem;
        font-weight: 700;
        border: 1px solid {T['primary']};
    }}

    /* Merkezi Kesikli Çizgili Dropzone Kartı */
    [data-testid="stVerticalBlockBorderWrapper"]:has(.hero-anchor) {{
        background: {T['hero_grad']} !important;
        border: 2px dashed {T['primary']} !important;
        border-radius: 18px !important;
        padding: 26px 30px !important;
        margin-bottom: 16px;
    }}
    .hero-title {{
        font-size: 1.95rem;
        font-weight: 800;
        color: {T['text']};
        margin-bottom: 6px;
        line-height: 1.2;
    }}
    .hero-desc {{
        font-size: 0.98rem;
        color: {T['muted']};
        margin-bottom: 16px;
    }}

    /* Tüm Primary Butonlar + Form Submit ("Sor" butonu dahil) */
    button[kind="primary"],
    button[kind="primaryFormSubmit"],
    [data-testid="stFormSubmitButton"] > button {{
        background-color: {T['primary']} !important;
        color: {T['btn_text']} !important;
        border: none !important;
        font-weight: 700 !important;
        border-radius: 10px !important;
        transition: all 0.2s ease;
    }}
    button[kind="primary"]:hover,
    button[kind="primaryFormSubmit"]:hover,
    [data-testid="stFormSubmitButton"] > button:hover {{
        background-color: {T['primary_hover']} !important;
        color: {T['btn_text']} !important;
        transform: translateY(-1px);
    }}

    /* Multiselect içindeki seçili PDF etiketleri (Kırmızı hapları tema rengine çevirir) */
    [data-baseweb="tag"] {{
        background-color: {T['primary']} !important;
        color: {T['btn_text']} !important;
        font-weight: 700 !important;
        border-radius: 6px !important;
    }}
    [data-baseweb="tag"] span,
    [data-baseweb="tag"] svg {{
        color: {T['btn_text']} !important;
        fill: {T['btn_text']} !important;
    }}

    /* Input, Selectbox ve Multiselect kutularının arka planı ve odak kenarlığı */
    [data-baseweb="input"] > div,
    [data-baseweb="select"] > div {{
        background-color: {T['card_bg']} !important;
        border-color: {T['border']} !important;
        color: {T['text']} !important;
    }}
    [data-baseweb="input"] > div:focus-within,
    [data-baseweb="select"] > div:focus-within {{
        border-color: {T['primary']} !important;
        box-shadow: 0 0 0 1px {T['primary']} !important;
    }}

    /* Mavi st.info bilgi kutularını tema rengine çevirme */
    [data-testid="stAlert"] {{
        background-color: {T['source_bg']} !important;
        border: 1px solid {T['primary']} !important;
        border-left: 4px solid {T['primary']} !important;
        color: {T['text']} !important;
        border-radius: 10px !important;
    }}
    [data-testid="stAlert"] p,
    [data-testid="stAlert"] svg {{
        color: {T['text']} !important;
        fill: {T['primary']} !important;
    }}

    /* Kaynak kutusu */
    .source-box {{
        background-color: {T['source_bg']};
        border-left: 4px solid {T['primary']};
        padding: 12px 15px;
        border-radius: 8px;
        margin-bottom: 10px;
        font-size: 0.92rem;
        color: {T['text']};
    }}

    /* Dosya yükleyici, Form ve Expander çerçeveleri */
    [data-testid="stFileUploader"] section,
    [data-testid="stExpander"],
    [data-testid="stForm"] {{
        background-color: {T['card_bg']} !important;
        border: 1px solid {T['border']} !important;
        border-radius: 12px !important;
    }}

    /* Sekme (Tab) alt çizgisi ve aktif renk */
    button[data-baseweb="tab"][aria-selected="true"] {{
        color: {T['primary']} !important;
    }}
    div[data-baseweb="tab-highlight"] {{
        background-color: {T['primary']} !important;
    }}
    </style>
""", unsafe_allow_html=True)

# --- 1. KLASİK VERİTABANI (SQLITE) İŞLEMLERİ ---
def init_sqlite():
    conn = sqlite3.connect("rag_asistan.db", check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS yuklenen_pdfler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dosya_adi TEXT UNIQUE,
            parca_sayisi INTEGER,
            yukleme_tarihi TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS soru_gecmisi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            soru TEXT,
            cevap TEXT,
            kaynak TEXT,
            tarih TEXT
        )
    """)
    conn.commit()
    return conn

conn = init_sqlite()

def pdf_kaydet_sqlite(dosya_adi, parca_sayisi):
    cursor = conn.cursor()
    tarih = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
        INSERT OR REPLACE INTO yuklenen_pdfler (dosya_adi, parca_sayisi, yukleme_tarihi)
        VALUES (?, ?, ?)
    """, (dosya_adi, parca_sayisi, tarih))
    conn.commit()

def yuklu_pdfleri_getir():
    cursor = conn.cursor()
    cursor.execute("SELECT dosya_adi, parca_sayisi, yukleme_tarihi FROM yuklenen_pdfler ORDER BY id DESC")
    return cursor.fetchall()

def pdf_sil_veritabanindan(dosya_adi):
    cursor = conn.cursor()
    cursor.execute("DELETE FROM yuklenen_pdfler WHERE dosya_adi = ?", (dosya_adi,))
    conn.commit()
    try:
        collection.delete(where={"dosya": dosya_adi})
    except Exception:
        pass

def tum_veritabanini_temizle():
    cursor = conn.cursor()
    cursor.execute("DELETE FROM yuklenen_pdfler")
    conn.commit()
    try:
        mevcut = collection.get()
        if mevcut and mevcut["ids"]:
            collection.delete(ids=mevcut["ids"])
    except Exception:
        pass

def gecmis_kaydet_sqlite(soru, cevap, kaynak):
    cursor = conn.cursor()
    tarih = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
        INSERT INTO soru_gecmisi (soru, cevap, kaynak, tarih)
        VALUES (?, ?, ?, ?)
    """, (soru, cevap, kaynak, tarih))
    conn.commit()

def gecmisi_getir_sqlite():
    cursor = conn.cursor()
    cursor.execute("SELECT id, soru, cevap, kaynak, tarih FROM soru_gecmisi ORDER BY id DESC")
    return cursor.fetchall()

def gecmis_kayit_sil(kayit_id):
    cursor = conn.cursor()
    cursor.execute("DELETE FROM soru_gecmisi WHERE id = ?", (kayit_id,))
    conn.commit()

def tum_gecmisi_temizle():
    cursor = conn.cursor()
    cursor.execute("DELETE FROM soru_gecmisi")
    conn.commit()

# --- 2. VEKTÖR VERİTABANI (CHROMADB) İŞLEMLERİ ---
@st.cache_resource
def init_chroma():
    ollama_ef = OllamaEmbeddingFunction(
        url="http://localhost:11434/api/embeddings",
        model_name=EMBED_MODEL
    )
    client = chromadb.PersistentClient(path="./chroma_db")
    collection = client.get_or_create_collection(
        name="pdf_bilgi_tabani",
        embedding_function=ollama_ef
    )
    return collection

collection = init_chroma()

# --- 3. PDF OKUMA VE PARÇALAMA (CHUNKING) ---
def pdf_parcala(uploaded_file, chunk_size=1200, overlap=150):
    reader = PdfReader(uploaded_file)
    parcalar = []
    
    for sayfa_no, page in enumerate(reader.pages, start=1):
        metin = page.extract_text()
        if not metin:
            continue
        metin = " ".join(metin.split())
        
        baslangic = 0
        while baslangic < len(metin):
            bitis = baslangic + chunk_size
            parca_metni = metin[baslangic:bitis]
            parcalar.append({
                "metin": parca_metni,
                "dosya": uploaded_file.name,
                "sayfa": sayfa_no
            })
            baslangic += (chunk_size - overlap)
            
    return parcalar

def pdf_vektor_kaydet(uploaded_file):
    parcalar = pdf_parcala(uploaded_file)
    if not parcalar:
        return 0
    
    pdf_sil_veritabanindan(uploaded_file.name)
    
    batch_size = 50
    for i in range(0, len(parcalar), batch_size):
        grup = parcalar[i:i + batch_size]
        ids = [f"{p['dosya']}_s{p['sayfa']}_p{i+idx}" for idx, p in enumerate(grup)]
        documents = [p["metin"] for p in grup]
        metadatas = [{"dosya": p["dosya"], "sayfa": p["sayfa"]} for p in grup]
        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
        
    pdf_kaydet_sqlite(uploaded_file.name, len(parcalar))
    return len(parcalar)

# --- 4. RAG (RETRIEVAL-AUGMENTED GENERATION) SORGULAMA ---
def rag_sorgula(soru, secili_pdfler=None):
    where_filtresi = None
    if secili_pdfler and len(secili_pdfler) > 0:
        if len(secili_pdfler) == 1:
            where_filtresi = {"dosya": secili_pdfler[0]}
        else:
            where_filtresi = {"dosya": {"$in": secili_pdfler}}

    try:
        sonuclar = collection.query(
            query_texts=[soru],
            n_results=3,
            where=where_filtresi
        )
    except Exception:
        return "Seçili PDF dokümanlarında yeterli veri bulunamadı.", []
    
    if not sonuclar["documents"] or not sonuclar["documents"][0]:
        return "Sistemde (veya seçili PDF'lerde) yüklü doküman bulunmuyor. Lütfen PDF yükleyin veya seçiminizi kontrol edin.", []
        
    bulunan_metinler = sonuclar["documents"][0]
    bulunan_kaynaklar = sonuclar["metadatas"][0]
    uzakliklar = sonuclar["distances"][0] if "distances" in sonuclar and sonuclar["distances"] else [0]*len(bulunan_metinler)
    
    baglam = ""
    kaynak_ozet_listesi = []
    for i, (metin, meta, dist) in enumerate(zip(bulunan_metinler, bulunan_kaynaklar, uzakliklar), start=1):
        benzerlik_yuzdesi = max(0, min(100, round((1 / (1 + dist)) * 100, 1)))
        kaynak_bilgisi = f"{meta['dosya']} (Sayfa {meta['sayfa']})"
        baglam += f"\n--- PARÇA {i} [{kaynak_bilgisi}] ---\n{metin}\n"
        kaynak_ozet_listesi.append({
            "baslik": kaynak_bilgisi,
            "icerik": metin,
            "benzerlik": benzerlik_yuzdesi
        })
        
    prompt = f"""Sen bir doküman okuma asistanısın. Aşağıdaki metin parçalarını oku ve soruyu bu metinlere göre Türkçe cevapla.

METİN PARÇALARI:
{baglam}

SORU: {soru}

GÖREV:
Yukarıdaki metin parçalarında sorunun cevabı yer alıyorsa cevabı doğrudan Türkçe olarak yaz. Eğer metin parçaları sorulan konuyla tamamen alakasızsa sadece "Bu bilgi dokümanlarda bulunamadı." yaz.

CEVAP:"""

    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[{"role": "user", "content": prompt}],
            options={
                "num_predict": 250,
                "temperature": 0.2
            }
        )
        cevap = response["message"]["content"].strip()
    except Exception as e:
        cevap = f"Hata: Yerel Ollama servisine bağlanılamadı. Arka planda Ollama'nın açık olduğundan ve '{OLLAMA_MODEL}' modelinin yüklü olduğundan emin olun. (Detay: {e})"
        
    return cevap, kaynak_ozet_listesi

# ==========================================
# --- 5. GÖRSEL ARAYÜZ ---
# ==========================================

kayitli_pdfler = yuklu_pdfleri_getir()
pdf_isim_listesi = [p[0] for p in kayitli_pdfler]
toplam_pdf = len(kayitli_pdfler)
toplam_parca = sum([p[1] for p in kayitli_pdfler]) if kayitli_pdfler else 0
gecmis_kayitlar = gecmisi_getir_sqlite()
toplam_soru = len(gecmis_kayitlar)

# Üst Navigasyon Çubuğu
st.markdown(f"""
<div class="top-nav">
    <div class="brand-title">
        <span>📕</span>
        <span>PDF Bilgi Asistanı <span style="font-weight:400; color:{T['muted']}; font-size:0.95rem;">| Yerel RAG Chatbot</span></span>
    </div>
    <div style="display:flex; gap:12px; align-items:center;">
        <span class="badge-local">● Yerel LLM: {OLLAMA_MODEL}</span>
        <span class="badge-local">📄 {toplam_pdf} PDF | 🧩 {toplam_parca} Parça</span>
    </div>
</div>
""", unsafe_allow_html=True)

# MERKEZİ YÜKLEME ALANI
_, merkez_kolon, _ = st.columns([0.4, 5.2, 0.4])

with merkez_kolon:
    with st.container(border=True):
        st.markdown('<span class="hero-anchor"></span>', unsafe_allow_html=True)
        kart_sol, kart_sag = st.columns([2.3, 1], vertical_alignment="center")
        
        with kart_sol:
            st.markdown('<div class="hero-title">PDF Dokümanlarını Bilgi Tabanına Ekle</div>', unsafe_allow_html=True)
            st.markdown('<div class="hero-desc">Ders notu, makale veya kitap PDF\'lerini sürükleyip bırakın ya da seçin. Sistem metinleri yerel vektör veritabanına kaydeder ve sadece bu belgelere göre cevap üretir.</div>', unsafe_allow_html=True)
            
            yuklenen_dosyalar = st.file_uploader(
                "PDF Seçin",
                type=["pdf"],
                accept_multiple_files=True,
                label_visibility="collapsed"
            )
            
            if st.button("📥 Seçili PDF'leri Vektör Veritabanına Kaydet", type="primary"):
                if yuklenen_dosyalar:
                    with st.spinner("PDF'ler okunuyor, parçalara bölünüyor ve ChromaDB'ye işleniyor..."):
                        for dosya in yuklenen_dosyalar:
                            parca_sayisi = pdf_vektor_kaydet(dosya)
                            st.toast(f"'{dosya.name}' başarıyla eklendi ({parca_sayisi} parça)", icon="✅")
                    st.rerun()
                else:
                    st.warning("Lütfen önce en az bir PDF dosyası seçin.")

        with kart_sag:
            st.markdown(f"""
            <div style="display:flex; justify-content:center; align-items:center; padding:10px;">
                <svg width="160" height="160" viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <rect x="24" y="12" width="72" height="92" rx="12" fill="{T['svg_fill']}" stroke="{T['svg_stroke']}" stroke-width="4"/>
                    <path d="M42 42H78M42 56H78M42 70H62" stroke="{T['svg_stroke']}" stroke-width="4" stroke-linecap="round"/>
                    <circle cx="84" cy="84" r="22" fill="{T['svg_stroke']}"/>
                    <path d="M84 74V94M75 83L84 74L93 83" stroke="{T['btn_text']}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
            </div>
            """, unsafe_allow_html=True)

    # YÜKLÜ PDF LİSTESİ VE SİLME YÖNETİMİ
    with st.expander(f"📑 Veritabanında Kayıtlı PDF Listesini Yönet ({toplam_pdf} Dosya)", expanded=False):
        if kayitli_pdfler:
            pdf_cols = st.columns(3)
            for idx, pdf in enumerate(kayitli_pdfler):
                with pdf_cols[idx % 3]:
                    with st.container(border=True):
                        st.markdown(f"📄 **{pdf[0]}**")
                        st.caption(f"🧩 {pdf[1]} Parça | 🕒 {pdf[2][:16]}")
                        if st.button("🗑️ Kaldır", key=f"sil_{pdf[0]}", use_container_width=True):
                            pdf_sil_veritabanindan(pdf[0])
                            st.toast(f"'{pdf[0]}' veritabanından silindi.", icon="🗑️")
                            st.rerun()
            
            st.divider()
            if st.button("🧹 Tüm PDF'leri Veritabanından Temizle", type="secondary"):
                tum_veritabanini_temizle()
                st.toast("Tüm PDF'ler ve vektör kayıtları temizlendi.", icon="🧹")
                st.rerun()
        else:
            st.caption("Henüz sisteme PDF yüklenmedi. Yukarıdaki alandan en az 5 PDF yükleyebilirsiniz.")

st.divider()

# ALT BÖLÜM: 3 SEKMELİ YAPI
tab_soru, tab_chat, tab_gecmis = st.tabs([
    "🔍 Doküman Sorgulama & Kaynak Analizi",
    "💬 Çoklu PDF Sohbet Odası (Chat)",
    f"📜 Soru-Cevap Geçmişi ({toplam_soru})"
])

# --- SEKME 1: TEK SORU & DETAYLI KAYNAK ANALİZİ ---
with tab_soru:
    col_sol, col_sag = st.columns([1.6, 1.1], gap="large")

    with col_sol:
        st.subheader("❓ Soru Sorma Alanı")
        
        secili_pdfler_tab1 = st.multiselect(
            "🎯 Sadece belirli PDF'lerde ara (Boş bırakılırsa tüm PDF'lerde arar):",
            options=pdf_isim_listesi,
            default=[],
            key="filter_tab1",
            placeholder="Tüm yüklü PDF'ler aktif..."
        )

        with st.form(key="soru_formu", clear_on_submit=False):
            kullanici_sorusu = st.text_input(
                "Yüklenen PDF dokümanlarıyla ilgili sorunuzu yazın:",
                placeholder="Örn: seek() metodu ne işe yarar ve varsayılan referans noktası nedir?"
            )
            gonder_butonu = st.form_submit_button("🔍 Sor", type="primary", use_container_width=True)

        if gonder_butonu:
            if kullanici_sorusu.strip() == "":
                st.warning("Lütfen geçerli bir soru yazın.")
            else:
                with st.spinner("Vektör veritabanında anlam araması yapılıyor ve yerel yapay zeka cevap üretiyor..."):
                    baslangic = time.time()
                    cevap, kaynaklar = rag_sorgula(kullanici_sorusu, secili_pdfler=secili_pdfler_tab1)
                    gecen_sure = round(time.time() - baslangic, 2)
                    
                    st.session_state["son_soru"] = kullanici_sorusu
                    st.session_state["son_cevap"] = cevap
                    st.session_state["son_kaynaklar"] = kaynaklar
                    st.session_state["son_sure"] = gecen_sure
                    
                    kaynak_metni = ", ".join([k["baslik"] for k in kaynaklar]) if kaynaklar else "Kaynak Yok"
                    gecmis_kaydet_sqlite(kullanici_sorusu, cevap, kaynak_metni)

        st.subheader("🤖 Cevap Gösterme Alanı")
        if "son_cevap" in st.session_state:
            with st.chat_message("user"):
                st.write(st.session_state["son_soru"])
            with st.chat_message("assistant"):
                if "Bu bilgi dokümanlarda bulunamadı" in st.session_state["son_cevap"]:
                    st.warning(st.session_state["son_cevap"])
                else:
                    st.write(st.session_state["son_cevap"])
                if "son_sure" in st.session_state:
                    st.caption(f"⚡ Yanıt süresi: {st.session_state['son_sure']} saniye")
        else:
            st.info("Yukarıdaki kutuya sorunuzu yazıp **Sor** butonuna bastığınızda yapay zeka cevabı burada görünecektir.")

    with col_sag:
        st.subheader("📌 Kaynak Gösterme Alanı")
        st.caption("Vektör veritabanından getirilen anlamca en yakın 3 PDF parçası ve benzerlik skoru:")
        if "son_kaynaklar" in st.session_state and st.session_state["son_kaynaklar"]:
            for idx, k in enumerate(st.session_state["son_kaynaklar"], start=1):
                with st.expander(f"Kaynak {idx}: {k['baslik']} — 🎯 %{k['benzerlik']} Eşleşme", expanded=(idx == 1)):
                    st.markdown(f'<div class="source-box">{k["icerik"]}</div>', unsafe_allow_html=True)
        else:
            st.info("Soru sorulduğunda cevabın hangi PDF ve sayfadan alındığı burada listelenecektir.")

# --- SEKME 2: SÜREKLİ CHAT ODASI ---
with tab_chat:
    chat_ust_sol, chat_ust_sag = st.columns([3, 1], vertical_alignment="bottom")
    with chat_ust_sol:
        secili_pdfler_chat = st.multiselect(
            "📚 Sohbet edilecek dokümanları seçin (Silmeden sadece seçtiklerinizden cevap üretir):",
            options=pdf_isim_listesi,
            default=pdf_isim_listesi[:2] if len(pdf_isim_listesi) >= 2 else pdf_isim_listesi,
            key="filter_chat",
            placeholder="Doküman seçin..."
        )
    with chat_ust_sag:
        if st.button("🧹 Sohbet Ekranını Temizle", use_container_width=True):
            st.session_state["chat_mesajlari"] = []
            st.rerun()

    if "chat_mesajlari" not in st.session_state:
        st.session_state["chat_mesajlari"] = []

    chat_kutusu = st.container(height=400, border=True)
    with chat_kutusu:
        if not st.session_state["chat_mesajlari"]:
            st.info("Yukarıdan sohbet etmek istediğiniz PDF'leri seçin ve aşağıdan mesajınızı gönderin. Yapay zeka yalnızca seçtiğiniz dosyalara göre konuşacaktır.")
        for msg in st.session_state["chat_mesajlari"]:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])
                if "kaynak" in msg and msg["kaynak"]:
                    st.caption(f"📎 Kaynaklar: {msg['kaynak']}")

    chat_soru = st.chat_input("Seçili PDF'lerle ilgili mesajınızı yazın ve Enter'a basın...")
    if chat_soru:
        st.session_state["chat_mesajlari"].append({"role": "user", "content": chat_soru})
        with chat_kutusu:
            with st.chat_message("user"):
                st.write(chat_soru)
            with st.chat_message("assistant"):
                with st.spinner("Seçili dokümanlar taranıyor..."):
                    cevap, kaynaklar = rag_sorgula(chat_soru, secili_pdfler=secili_pdfler_chat)
                    kaynak_metni = ", ".join([k["baslik"] for k in kaynaklar]) if kaynaklar else "Kaynak Yok"
                    st.write(cevap)
                    st.caption(f"📎 Kaynaklar: {kaynak_metni}")
                    
                    st.session_state["chat_mesajlari"].append({
                        "role": "assistant",
                        "content": cevap,
                        "kaynak": kaynak_metni
                    })
                    gecmis_kaydet_sqlite(chat_soru, cevap, kaynak_metni)

# --- SEKME 3: GEÇMİŞ YÖNETİMİ VE SİLME (SQLITE) ---
with tab_gecmis:
    g_col1, g_col2, g_col3 = st.columns([2, 1, 1])
    with g_col1:
        st.subheader("🗄️ Kayıtlı Soru-Cevap Logları (SQLite)")
    with g_col2:
        if gecmis_kayitlar:
            csv_buffer = io.StringIO()
            writer = csv.writer(csv_buffer)
            writer.writerow(["ID", "Soru", "Cevap", "Kaynaklar", "Tarih"])
            for k in gecmis_kayitlar:
                writer.writerow(k)
            st.download_button(
                label="📥 Geçmişi CSV İndir",
                data=csv_buffer.getvalue().encode("utf-8-sig"),
                file_name="soru_cevap_gecmisi.csv",
                mime="text/csv",
                use_container_width=True
            )
    with g_col3:
        if gecmis_kayitlar:
            if st.button("🗑️ Tüm Geçmişi Sil", type="secondary", use_container_width=True):
                tum_gecmisi_temizle()
                st.toast("Tüm soru-cevap geçmişi silindi.", icon="🗑️")
                st.rerun()

    if gecmis_kayitlar:
        for kayit in gecmis_kayitlar:
            with st.container(border=True):
                c1, c2, c3 = st.columns([4.2, 1.2, 0.6], vertical_alignment="center")
                c1.markdown(f"**❓ Soru #{kayit[0]}:** {kayit[1]}")
                c2.caption(f"🕒 {kayit[4]}")
                if c3.button("🗑️", key=f"gecmis_sil_{kayit[0]}", help="Bu kaydı sil"):
                    gecmis_kayit_sil(kayit[0])
                    st.toast(f"Soru #{kayit[0]} silindi.", icon="🗑️")
                    st.rerun()
                st.markdown(f"**🤖 Cevap:** {kayit[2]}")
                st.caption(f"📎 **Kaynaklar:** {kayit[3]}")
    else:
        st.info("SQLite veritabanında henüz kayıtlı soru bulunmuyor.")