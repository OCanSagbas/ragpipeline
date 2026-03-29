# 🔍 RAG Pipeline — Türkçe Belge Arama ve Yanıt Servisi

Retrieval-Augmented Generation (RAG) mimarisi üzerine kurulu, Qdrant vektör veritabanı ve Google Gemini LLM'i kullanan bir belge yükleme ve akıllı sorgulama servisidir. PDF, CSV ve Excel dosyalarını destekler.

---

## 📁 Proje Yapısı

```
RagPipeline/
├── app/
│   ├── main.py                  # FastAPI uygulama giriş noktası
│   ├── api/
│   │   ├── ingest.py            # Belge yükleme endpoint'i (/api/ingest)
│   │   └── query.py             # Sorgulama endpoint'i (/api/query)
│   ├── core/
│   │   └── rbac.py              # Rol tabanlı erişim kontrolleri (RBAC)
│   └── services/
│       ├── pdf_parser.py        # PDF → metin çıkarma
│       ├── chunking.py          # Metni parçalara bölme (chunking)
│       ├── structured_parser.py # CSV/Excel → yapılandırılmış chunk'lara dönüştürme
│       ├── embedding.py         # Metin vektörleştirme (Sentence Transformers)
│       ├── qdrant_client.py     # Qdrant vektör veritabanı işlemleri
│       ├── reranker.py          # Jina Reranker v2 entegrasyonu
│       └── llm.py               # Google Gemini LLM entegrasyonu
├── .env                         # Ortam değişkenleri (API anahtarları)
├── requirements.txt             # Python bağımlılıkları
└── README.md
```

---

## ⚙️ Kurulum

### 1. Gereksinimler

- Python 3.10+
- Docker (Qdrant için)

### 2. Sanal Ortam ve Bağımlılıklar

```bash
python -m venv venv_ragpipeline
source venv_ragpipeline/bin/activate
pip install -r requirements.txt
```

### 3. Ortam Değişkenleri

Proje kök dizininde `.env` dosyası oluşturun:

```env
GEMINI_API_KEY="sizin_gemini_api_anahtariniz"
```

### 4. Qdrant Vektör Veritabanını Başlatma

```bash
docker run -p 6333:6333 qdrant/qdrant
```

### 5. Uygulamayı Çalıştırma

```bash
uvicorn app.main:app --reload
```

Uygulama `http://127.0.0.1:8000` adresinde ayağa kalkar.  
Swagger arayüzüne `http://127.0.0.1:8000/docs` adresinden ulaşabilirsiniz.

---

## 🔌 API Endpoint'leri

### `GET /api/health` — Servis Sağlık Kontrolü

Uygulamanın ve Qdrant bağlantısının durumunu döner.

```bash
curl http://127.0.0.1:8000/api/health
```

**Örnek Yanıt:**
```json
{
  "status": "ok",
  "qdrant": "ok"
}
```

---

### `POST /api/ingest` — Belge Yükleme

PDF, CSV veya Excel dosyasını sisteme yükler. Dosyayı parçalar, vektörleştirir ve Qdrant'a kaydeder.

**Parametreler (form-data):**

| Parametre | Tip | Varsayılan | Açıklama |
|-----------|-----|------------|----------|
| `file` | Dosya | — | Yüklenecek dosya (`.pdf`, `.csv`, `.xlsx`) |
| `department` | string | `maintenance` | Belgenin ait olduğu departman |
| `collection_name` | string | `rag_docs` | Qdrant koleksiyon adı |

```bash
curl -X POST "http://127.0.0.1:8000/api/ingest?department=maintenance&collection_name=rag_docs" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@belge.pdf"
```

**Örnek Yanıt:**
```json
{
  "doc_id": "f4a3d2e1-...",
  "filename": "belge.pdf",
  "page_count": 12,
  "chunk_count": 28,
  "status": "success",
  "processing_time_sec": 4.21
}
```

> **CSV/Excel Notu:** Yapılandırılmış dosyalar `Sütun: Değer | Sütun2: Değer2` formatında satır satır chunk'lara dönüştürülür. Her 5 satır bir chunk oluşturur.

---

### `POST /api/query` — Akıllı Sorgulama

Sisteme yüklenen belgelerden ilgili bağlamları bulur ve Gemini LLM ile yanıt üretir.

**İstek Gövdesi (JSON):**

| Alan | Tip | Varsayılan | Açıklama |
|------|-----|------------|----------|
| `question` | string | — | Sorulacak soru |
| `user_role` | string | `technician` | Kullanıcı rolü (RBAC kontrolü için) |
| `use_reranker` | bool | `false` | Jina Reranker v2 ile yeniden sıralama |
| `collection_name` | string | `rag_docs` | Aranacak Qdrant koleksiyonu |

```bash
curl -X POST "http://127.0.0.1:8000/api/query" \
     -H "Content-Type: application/json" \
     -d '{
           "question": "Bakım prosedürü nedir?",
           "user_role": "technician",
           "use_reranker": false,
           "collection_name": "rag_docs"
         }'
```

**Örnek Yanıt:**
```json
{
  "answer": "Bakım prosedürü şu adımları içerir: ...",
  "sources": [
    {
      "filename": "belge.pdf",
      "page_number": 5,
      "chunk_excerpt": "Bakım adımları...",
      "score": 0.92
    }
  ]
}
```

---

### `GET /api/documents` — Yüklenen Belgeleri Listeleme

Sisteme yüklenmiş tüm belgeleri ve metadata bilgilerini döner.

```bash
curl http://127.0.0.1:8000/api/documents
```

**Örnek Yanıt:**
```json
{
  "documents": [
    {
      "doc_id": "f4a3d2e1-...",
      "filename": "belge.pdf",
      "department": "maintenance"
    }
  ]
}
```

---

## 🔐 Rol Tabanlı Erişim Kontrolü (RBAC)

Sorgulama sırasında `user_role` alanına göre kullanıcının yalnızca yetkili olduğu departmanlardaki belgeler aranır.

| Rol | Erişebildiği Departmanlar |
|-----|--------------------------|
| `technician` | maintenance, engineering |
| `hr_user` | hr |
| `admin` | maintenance, engineering, hr |

---

## 🤖 Kullanılan Teknolojiler

| Bileşen | Teknoloji |
|---------|-----------|
| API Çatısı | FastAPI |
| Vektör Veritabanı | Qdrant |
| Embedding Modeli | `newmindai/Mursit-Base-TR-Retrieval` (Türkçe) |
| Reranker Modeli | `jinaai/jina-reranker-v2-base-multilingual` |
| Büyük Dil Modeli (LLM) | Google Gemini 2.5 Flash |
| PDF Ayrıştırma | PyMuPDF / pdfplumber |
| CSV/Excel Ayrıştırma | Pandas, OpenPyXL |

---

## 📝 Loglama

Uygulama her ingest ve query işlemini terminale loglar:

```
2026-03-29 19:44:54 - app.api.ingest - INFO - Ingestion event: doc_id=f4a3..., processing_time=4.21s
2026-03-29 19:45:10 - app.api.query  - INFO - Query event: doc_ids=['f4a3...'], processing_time=1.83s
```

---

## 📌 AI Kullanım Logu

Bu projede yapay zeka, aşağıdaki alanlarda bir **danışman ve hız kazandırıcı** olarak kullanılmıştır. Temel tasarım kararları ve mimari tercihler geliştirici tarafından alınmış; yapay zeka bu kararların değerlendirilmesinde ve iyileştirilmesinde destek sağlamıştır.

| # | Alan | Geliştirici Katkısı | Yapay Zeka Katkısı |
|---|------|--------------------|--------------------|
| 1 | **Proje Klasör Yapısı** | Klasör yapısı bağımsız olarak oluşturuldu | Organizasyonun iyileştirilmesi için yorum ve küçük düzenlemeler yapıldı |
| 2 | **Model Seçimi (Reranker)** | Kendi araştırması sonucu model adayları belirlendi | Alternatif modeller ve performans karşılaştırmaları için teknik destek alındı |
| 3 | **Chunking Stratejisi** | Farklı parametrelerle test kodu yazılıp sonuçlar gözlemlendi | Sonuçların yorumlanması ve chunking parametrelerinin iyileştirilmesi için danışıldı |
| 4 | **Qdrant Metadata Tasarımı** | Tutulacak metadata alanları kendi tasarımına göre belirlendi | Eksik veya gereksiz alanların değerlendirilmesi için geri bildirim alındı |
