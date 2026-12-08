# Semantic Doc Search

[![CI](https://github.com/samandar-hamrayev/semantic-doc-search/actions/workflows/ci.yml/badge.svg)](https://github.com/samandar-hamrayev/semantic-doc-search/actions/workflows/ci.yml)

O'zbek tilidagi (lotin va kirill) PDF hujjatlar bo'yicha **ma'no bo'yicha qidiruv** tizimi. Foydalanuvchi savol yozadi (masalan, «ish haqi qanday hisoblanadi»), tizim esa barcha yuklangan hujjatlardan ma'nosi eng yaqin 10 ta parchani topib, **fayl nomi, sahifa raqami, matn parchasi va o'xshashlik foizi** bilan, foiz bo'yicha kamayish tartibida ko'rsatadi.

Texnologiyalar: Django 5.2, PostgreSQL 17 + pgvector, Celery + Redis, `BAAI/bge-m3` embedding modeli, HTMX. Hech qanday pullik API yoki kalit talab qilinmaydi, model internetsiz ishlaydi.

---

## 1. Ishga tushirish

### Talablar

- Docker va Docker Compose (v2)
- `make` (ixtiyoriy)
- Birinchi build uchun internet (model ~2.3 GB bir marta yuklanadi va image ichiga joylanadi)

### Bitta buyruq

```bash
make up
```

`make` bo'lmasa:

```bash
cp .env.example .env
docker compose up --build -d
```

So'ng brauzerda oching: **http://localhost:8000/**

Birinchi build internet tezligiga qarab 10–40 daqiqa oladi (model weights yuklanadi). Keyingi build'lar kod o'zgarganda bir necha soniyada tugaydi — model qatlami cache'da qoladi. Agar build model yuklanayotganda uzilib qolsa, `make up` ni qayta ishga tushiring: yuklash to'xtagan joyidan davom etadi.

Tekshirish: `curl http://localhost:8000/health/` → `{"db": "ok", "model_loaded": true}`

### Foydalanish

1. Sahifaning pastki qismidagi «Hujjatlar» bo'limida PDF faylni tanlab, **Yuklash** ni bosing.
2. Hujjat holati avtomatik yangilanadi: `Navbatda` → `Qayta ishlanmoqda 15/40` → `Tayyor`. Matn qatlami bo'lmagan (skanerlangan) PDF `Matn topilmadi` deb belgilanadi.
3. Yuqoridagi maydonga savol yozib, **Qidirish** ni bosing.

### Resurslar

| Ko'rsatkich | Qiymat |
|---|---|
| RAM | **8 GB tavsiya etiladi**, kamida 4 GB |
| Disk | ~4 GB image + PostgreSQL ma'lumotlari |
| CPU | GPU shart emas; 4+ yadro tavsiya etiladi |
| Indekslash tezligi | ~2.5 daqiqa / 100 sahifa (6 CPU, zich matn) |
| Qidiruv javobi | 0.2–0.3 soniya |

O'lchangan qiymatlar: 100 sahifali PDF indekslanayotganda va bir vaqtda qidiruv bajarilganda `web` ~0.8 GB, `worker` ~1.0 GB. Model weights (~2.3 GB) diskdan mmap orqali o'qiladi va operatsion tizim page cache'ida turadi, shuning uchun `docker stats` ularni to'liq ko'rsatmaydi — 8 GB tavsiyasi shu sababli ehtiyotkorlik bilan berilgan.

### Sozlamalar (`.env`)

Barcha o'zgaruvchilar `.env.example` da standart qiymatlari bilan berilgan. Asosiylari:

| O'zgaruvchi | Standart | Vazifasi |
|---|---|---|
| `WEB_PORT` | `8000` | Brauzerdagi port |
| `EMBEDDING_MODEL` | `BAAI/bge-m3` | Embedding modeli (build vaqtida image'ga yuklanadi) |
| `EMBEDDING_DIM` | `1024` | Vektor o'lchami; model bilan mos bo'lishi shart |
| `CHUNK_WORDS` / `CHUNK_OVERLAP_WORDS` | `150` / `30` | Parcha hajmi va ustma-ust tushish |
| `VECTOR_CANDIDATES` / `FTS_CANDIDATES` | `30` / `30` | Har bir qidiruv yo'lidan olinadigan nomzodlar |
| `RESULTS_LIMIT` | `10` | Natijalar soni |
| `DEDUPE_BY_PAGE` | `true` | Bitta sahifadan faqat eng yaxshi parcha |
| `MAX_UPLOAD_MB` | `50` | Fayl hajmi chegarasi |
| `TORCH_NUM_THREADS` | bo'sh (barcha yadrolar) | Umumiy serverda CPU ni cheklash |

### `make` buyruqlari

| Buyruq | Vazifasi |
|---|---|
| `make up` | Build va ishga tushirish |
| `make down` | To'xtatish (ma'lumotlar saqlanadi) |
| `make logs` | `web` va `worker` loglari |
| `make test` | Testlar (container ichida, haqiqiy model talab qilinmaydi) |
| `make lint` / `make fmt` | `ruff` tekshiruvi / formatlash |
| `make reindex` | Barcha hujjatlarni qayta indekslash |
| `make clean` | To'xtatish va bazani, yuklangan fayllarni o'chirish (tasdiq so'raydi) |

---

## 2. Tanlangan yondashuv va nima uchun

### Arxitektura

```
Brauzer (HTMX) ──► web: Django + gunicorn ──► PostgreSQL 17 + pgvector
                     │  qidiruv: so'rovni embed qilish,     ▲
                     │  nomzodlarni olish, saralash          │ chunk + vektor yozish
                     ▼                                       │
                   Redis (faqat broker) ──► worker: Celery ──┘
                                              PDF → tozalash → bo'laklash → embedding
```

- **`web`** — Django, foydalanuvchi interfeysi va qidiruv. gunicorn bitta jarayon × 4 thread: model jarayonga faqat bir marta yuklanadi va ishga tushishda «isitiladi».
- **`worker`** — Celery, PDF'larni fonda indekslaydi. 100 sahifali hujjat bir necha daqiqa oladi; bu web so'rovini bloklamasligi va timeout'ga tushmasligi kerak.
- **`db`** — PostgreSQL + pgvector. Hujjatlar, parchalar, vektorlar va full-text indeks bitta bazada: tranzaksiyalar, kaskad o'chirish va bitta servis kamroq.
- **`redis`** — faqat Celery broker. Vazifa holati `Document.status` da saqlanadi, shuning uchun result backend kerak emas.

Kod qatlamlari: `views` (so'rovni o'qish) → `services` (use-case, tranzaksiya) → `repositories` (ORM so'rovlar) va `core/` (Django'siz sof funksiyalar: normalizatsiya, transliteratsiya, bo'laklash, scoring). `core/` ma'lumotlar bazasisiz test qilinadi.

### Nima uchun `bge-m3`

- Ochiq (MIT litsenziya), 100+ til, jumladan o'zbek tili; ko'p tilli retrieval benchmark'larida (MIRACL, MKQA) kuchli.
- 1024 o'lchamli vektor, query prefiksi kerak emas, CPU'da ishlaydi.
- Ko'rib chiqilgan muqobillar: `intfloat/multilingual-e5-base` (kichikroq, RAM kam bo'lsa `EMBEDDING_MODEL` orqali almashtiriladi, `query:`/`passage:` prefikslari avtomatik qo'shiladi), LaBSE (eskiroq, retrieval uchun kuchsizroq). Ochiq, retrieval uchun o'qitilgan sifatli o'zbekcha model hozircha yo'q.

### Matnni tayyorlash (indekslash va so'rov uchun bir xil funksiya)

| Qadam | Qoida | Nima uchun |
|---|---|---|
| Apostroflar | `‘ ’ ʻ ʼ ` ´ ′` → `'` | O'zbek lotinida «oʻ», «o‘», «o'» kabi variantlar bor; bularsiz «o'rta» ≠ «oʻrta» |
| Kirill → lotin | `ў→o'`, `ғ→g'`, `қ→q`, `ҳ→h`, `ш→sh`, `ч→ch`, `е→ye` (so'z boshida va unlidan keyin) … | So'rovlar odatda lotinda yoziladi, rasmiy hujjatlarning bir qismi kirillda |
| Defis | `hisob-\nlanadi` → `hisoblanadi` | PDF qator oxirida so'zlarni bo'lib yuboradi |
| Bo'shliqlar | ketma-ket bo'shliqlar birlashtiriladi, faqat raqamdan iborat qatorlar (sahifa raqamlari) olib tashlanadi | Shovqinni kamaytirish |

Natijada «Иш ҳақи» va «ish haqi» bir xil matnga aylanadi — lotin so'rov kirillcha sahifani ham topadi.

### Bo'laklash (chunking)

Har bir sahifa ~150 so'zlik parchalarga bo'linadi, qo'shni parchalar 30 so'z bilan ustma-ust tushadi, kesish iloji bo'lsa gap oxiriga to'g'rilanadi. Parcha **hech qachon sahifa chegarasidan o'tmaydi**, shuning uchun natijadagi sahifa raqami doim aniq.

- Butun sahifa juda katta — bir sahifada bir nechta mavzu bo'lib, ma'no «suyulib» ketadi.
- Bitta gap juda kichik — kontekst yetishmaydi.
- 150 so'z ≈ bitta modda yoki paragraf, o'qish uchun qulay snippet beradi; 30 so'zlik overlap muhim gap ikki parcha orasida bo'linib qolishining oldini oladi.

### Gibrid qidiruv

1. So'rov normalizatsiya qilinadi va `bge-m3` bilan vektorga aylantiriladi.
2. **Vektor nomzodlar:** pgvector HNSW indeksi orqali cosine masofa bo'yicha eng yaqin 30 parcha.
3. **Full-text nomzodlar:** PostgreSQL full-text qidiruv, so'rovdagi 3+ harfli so'zlar prefiks bilan (`haqi:* | hisob:*`) — o'zbek qo'shimchalari uchun oddiy «stemming» o'rnida; eng yaxshi 30 parcha.
4. Ikkala ro'yxat birlashtiriladi va **har bir nomzod uchun bitta yakuniy ball** — query va parcha vektorlari orasidagi cosine o'xshashlik — hisoblanadi.
5. Ball bo'yicha saralanadi, bitta sahifadan faqat eng yaxshi parcha qoldiriladi, birinchi 10 tasi ko'rsatiladi.

Nima uchun gibrid: dense vektorlar ma'noni yaxshi tutadi («maosh» ↔ «ish haqi»), lekin aniq tokenlarni (modda raqamlari, kamyob atamalar, qisqartmalar) o'tkazib yuborishi mumkin — full-text ularni nomzodlar ro'yxatiga qo'shadi. Yakuniy tartib esa baribir bitta ball bilan belgilanadi.

### Nima uchun HNSW

Taqriban eng yaqin qo'shnilarni topadigan graf indeks: millisekundlarda javob. Bizning hajmda (bir necha ming vektor) to'liq skanerlash ham yetardi, lekin HNSW qo'shimcha xarajatsiz 100 barobar kattaroq korpusda ham ishlaydi. Parametrlar pgvector standarti: `m=16, ef_construction=64`.

### Model weights image ichida

Model build vaqtida image'ga yuklanadi va konteynerlar `HF_HUB_OFFLINE=1` bilan ishlaydi: ish beruvchining serverida internet bo'lmasa ham `docker compose up` yetarli. CPU-only torch ishlatiladi (CUDA bilan 2+ GB o'rniga ~200 MB).

---

## 3. O'xshashlik foizi qanday hisoblanadi

```
foiz = round(cosine(q, p) × 100)
cosine(q, p) = q · p          (ikkala vektor ham uzunligi 1 ga normallashtirilgan)
```

- `q` — so'rov vektori, `p` — parcha vektori, ikkalasi `bge-m3` dan, L2-normallashtirilgan, shuning uchun cosine o'xshashlik oddiy skalyar ko'paytmaga teng.
- Pgvector `<=>` operatori cosine **masofani** qaytaradi; o'xshashlik = `1 − masofa`.
- **Saralash va ko'rsatiladigan foiz aynan bitta sondan olinadi** — shuning uchun «foiz bo'yicha kamayish tartibida» talabi qat'iy bajariladi. Sahifa bo'yicha takrorlarni olib tashlash saralashdan keyin bajariladi.

Foizni qanday tushunish kerak:

- Bu **ehtimollik emas**, ikki vektorning geometrik yaqinligi. «70%» — «70% ehtimol bilan to'g'ri javob» degani emas.
- `bge-m3` da cosine qiymatlari tor oraliqda to'planadi: mavzuga aloqasi yo'q matn ham ko'pincha **30–45%**, mos keladigan parchalar odatda **55–80%** oralig'ida bo'ladi. Shuning uchun foizni mutlaq baho sifatida emas, natijalar orasidagi **nisbiy yaqinlik** sifatida o'qish kerak.
- Misol (sinov korpusida): «pensiyaga necha yoshda chiqiladi» → kirillcha pensiya sahifasi 71%, boshqa mavzudagi sahifalar 35–50%.

---

## 4. Sinov so'rovlari va natijalar

Haqiqiy o'zbekcha hujjatlar (lex.uz) bo'yicha 5+ so'rov, skrinshotlar va baholash (recall@10, MRR) natijalari shu yerda bo'ladi.

---

## 5. Cheklovlar va yaxshilash yo'llari

| Cheklov | Sababi | Yaxshilash yo'li |
|---|---|---|
| Skanerlangan PDF'lar (matn qatlami yo'q) `Matn topilmadi` deb belgilanadi | PyMuPDF faqat matn qatlamini o'qiydi | Tesseract OCR (`uzb`, `uzb_cyrl`) |
| Jadvallar, ko'p ustunli sahifalar, kolontitullar parchalarni ifloslantiradi | Oddiy matn chiqarish tartibi | Layout'ni hisobga oluvchi ekstraksiya, takrorlanuvchi header/footer filtri |
| Kirill kitoblardagi ruscha matn ham lotinga o'giriladi | Bitta translit jadvali | Har sahifada tilni aniqlash, ruscha matnni o'girmaslik |
| Ma'nosiz yoki mavzudan tashqari so'rovga ham 10 ta natija qaytadi (past foiz bilan) | Vektor qidiruv har doim eng yaqinlarini topadi, minimal chegara yo'q | Kalibrlangan minimal foiz chegarasi |
| Bitta so'z, raqam yoki sana bo'yicha so'rovlar | Dense vektorlar aniq tokenlarda kuchsiz | Full-text yo'li yordam beradi; aniq moslik uchun bonus qo'shish mumkin |
| Yaxshi natijalar ham ~60–70% ko'rinadi | `bge-m3` cosine qiymatlari siqilgan | Cross-encoder reranker yoki belgilangan to'plamda kalibrlash |
| CPU'da indekslash ~2.5 daqiqa / 100 sahifa | 568M parametrli model | ONNX/int8 kvantlash, kichikroq model yoki GPU |
| `EMBEDDING_MODEL`/`EMBEDDING_DIM` ni o'zgartirish yangi baza talab qiladi (`make clean`) | Vektor ustuni o'lchami migratsiyada belgilangan | Har bir model uchun alohida jadval |
| O'zbek tili uchun PostgreSQL stemmer yo'q | Standart PostgreSQL'da mavjud emas | Hozir prefiks moslik; keyinchalik o'zbekcha stemmer yoki `bge-m3` sparse vazn |
| Model web va worker'da alohida yuklanadi (~2× RAM) | Har bir jarayon modelni o'zi yuklaydi | RAM kam bo'lsa umumiy embedding servis yoki `multilingual-e5-base` |
| Autentifikatsiya yo'q | Topshiriqda talab qilinmagan | Django auth, foydalanuvchiga xos hujjatlar |

---

## JSON API

```bash
curl "http://localhost:8000/api/search/?q=ish+haqi+qanday+hisoblanadi&limit=5"
```

```json
{
  "query": "ish haqi qanday hisoblanadi",
  "count": 5,
  "results": [
    {"document_id": 3, "document": "mehnat_kodeksi.pdf", "page": 2, "percent": 69,
     "score": 0.6912, "text": "Ish haqi xodimning malakasi…", "url": "/documents/3/file/#page=2"}
  ]
}
```

`limit` — 1 dan `RESULTS_LIMIT` gacha (standart 10). Xato parametrlarda `400` va o'zbekcha `error` xabari qaytadi.

## Testlar

```bash
make test
```

Testlar container ichida haqiqiy PostgreSQL + pgvector bilan ishlaydi, lekin model yuklamaydi: soxta (hashing) embedder ishlatiladi, Celery vazifalari sinxron bajariladi. Har bir push'da GitHub Actions `ruff` va `pytest` ni ishga tushiradi.

## Litsenziya

MIT — [LICENSE](LICENSE).
