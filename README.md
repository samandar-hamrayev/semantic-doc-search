# Semantic Doc Search

[![CI](https://github.com/samandar-hamrayev/semantic-doc-search/actions/workflows/ci.yml/badge.svg)](https://github.com/samandar-hamrayev/semantic-doc-search/actions/workflows/ci.yml)
[![Smoke (amd64)](https://github.com/samandar-hamrayev/semantic-doc-search/actions/workflows/smoke.yml/badge.svg)](https://github.com/samandar-hamrayev/semantic-doc-search/actions/workflows/smoke.yml)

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

Linux (x86_64) serverda ishlashi CI'da tekshiriladi: har push'da GitHub Actions to'liq image'ni (model bilan) build qiladi, `make up` bilan ishga tushiradi, PDF yuklab, indekslanishini kutadi va JSON API orqali qidiradi ([Smoke (amd64)](.github/workflows/smoke.yml)).

Tekshirish: `curl http://localhost:8000/health/` → `{"db": "ok", "model_loaded": true}`

### Foydalanish

1. Sahifaning pastki qismidagi «Hujjatlar» bo'limida bir yoki bir nechta PDF faylni belgilangan maydonga tashlang yoki tanlang — yuklash darhol boshlanadi.
2. Hujjat holati avtomatik yangilanadi: `Navbatda` → `Qayta ishlanmoqda 15/40` (progress chizig'i bilan) → `Tayyor`. Matn qatlami bo'lmagan (skanerlangan) PDF `Matn topilmadi` deb belgilanadi.
3. Yuqoridagi maydonga savol yozib, **Qidirish** ni bosing yoki misol so'rovlardan birini tanlang. Har bir natijada so'rovga ma'nosi eng yaqin jumla «Eng mos jumla» bloki sifatida ajratib ko'rsatiladi; foiz yonida daraja so'zi va rangi (Juda mos / Mos / Qisman mos); «PDF'da ochish» tugmasi faylni aynan shu sahifada ochadi. Eng yaxshi natija ham zaif bo'lsa yoki biror hujjat hali indekslanayotgan bo'lsa, ro'yxat tepasida ogohlantirish chiqadi.

Yangilangandan keyin (jumla vektorlari qo'shilgan versiya) mavjud hujjatlar uchun bir marta `make reindex` bajaring.

![Hujjatlar ro'yxati](docs/screenshots/00-hujjatlar.png)

### Resurslar

| Ko'rsatkich | Qiymat |
|---|---|
| RAM | **8 GB tavsiya etiladi**, kamida 4 GB |
| Disk | ~4 GB image + PostgreSQL ma'lumotlari |
| CPU | GPU shart emas; 4+ yadro tavsiya etiladi |
| Indekslash tezligi | ~4–5 daqiqa / 100 sahifa (6 CPU; parcha + jumla vektorlari) |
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
| `SENTENCE_MAX_CHARS` / `EVIDENCE_DELTA` | `400` / `0.02` | Jumla uzunligi chegarasi; yondosh jumla ham ajratilishi uchun ball farqi |
| `MAX_UPLOAD_MB` | `50` | Fayl hajmi chegarasi |
| `TORCH_NUM_THREADS` | bo'sh (barcha yadrolar) | Umumiy serverda CPU ni cheklash |
| `RERANK_ENABLED` | `false` | Cross-encoder reranker (pastga qarang); o'zgartirgach `make up` |
| `RERANK_CANDIDATES` | `20` | Reranker baholaydigan eng yaxshi cosine nomzodlar soni |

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
                                              PDF → tozalash → bo'laklash → jumlalar → embedding
```

- **`web`** — Django, foydalanuvchi interfeysi va qidiruv. gunicorn bitta jarayon × 4 thread: model jarayonga faqat bir marta yuklanadi va ishga tushishda «isitiladi».
- **`worker`** — Celery, PDF'larni fonda indekslaydi. 100 sahifali hujjat bir necha daqiqa oladi; bu web so'rovini bloklamasligi va timeout'ga tushmasligi kerak.
- **`db`** — PostgreSQL + pgvector. Hujjatlar, parchalar, vektorlar va full-text indeks bitta bazada: tranzaksiyalar, kaskad o'chirish va bitta servis kamroq.
- **`redis`** — faqat Celery broker. Vazifa holati `Document.status` da saqlanadi, shuning uchun result backend kerak emas.

Kod qatlamlari: `views` (so'rovni o'qish) → `services` (use-case, tranzaksiya) → `repositories` (ORM so'rovlar) va `core/` (Django'siz sof funksiyalar: normalizatsiya, transliteratsiya, bo'laklash, scoring). `core/` ma'lumotlar bazasisiz test qilinadi.

### Nima uchun `bge-m3`

- Ochiq (MIT litsenziya), 100+ til, jumladan o'zbek tili; ko'p tilli retrieval benchmark'larida (MIRACL, MKQA) kuchli.
- 1024 o'lchamli vektor, query prefiksi kerak emas, CPU'da ishlaydi.
- **O'lchab tanlangan:** `Snowflake/snowflake-arctic-embed-l-v2.0` va `intfloat/multilingual-e5-large-instruct` bilan bir xil o'zbekcha baholash to'plamida solishtirildi (4-bo'lim) — `bge-m3` eng yuqori hit@1 va MRR ko'rsatdi.
- Model `.env` orqali almashtiriladi (`EMBEDDING_MODEL`); so'rov prefiksi model konfiguratsiyasidan olinadi, kerak bo'lsa `EMBEDDING_QUERY_PREFIX` bilan beriladi. Vektor o'lchami 1024 dan farq qiladigan model (masalan, 768) yangi baza talab qiladi.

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

### Eng mos jumlani ajratib ko'rsatish

Har bir natijada parchaning so'rovga **ma'no jihatdan** eng yaqin jumlasi ajratib ko'rsatiladi. Indekslashda har bir parcha jumlalarga bo'linadi (nuqta/undov/so'roqdan keyin bosh harf yoki raqam; `2026.07.01`, `631.29`, «A. Navoiy» kabi holatlar bo'linmaydi, 25 belgidan qisqa bo'laklar keyingi jumlaga qo'shiladi, 400 belgidan uzunlari `;` yoki `,` bo'yicha bo'linadi) va har bir jumla ham `bge-m3` bilan alohida vektorga aylantirilib, `documents_sentence` jadvalida saqlanadi. Qidiruvda so'rov vektori bilan faqat ko'rsatilayotgan 10 ta parchaning jumla vektorlari orasida cosine hisoblanadi (bitta SQL so'rov, bir necha millisekund); eng yuqori qiymatli jumla — unga yondosh jumla farqi 0.02 dan kichik bo'lsa, u ham — «eng mos jumla» sifatida belgilanadi va snippet oynasi shu jumla atrofida kesiladi.

So'rov so'zlarini harfma-harf belgilash ataylab olib tashlandi: u so'z mosligini ko'rsatadi, ma'no yaqinligini emas — «maosh» so'rovi «ish haqi» jumlasini topganda bitta so'z ham mos kelmaydi, «yer silkinishi» so'rovida esa «O'rta yer dengizi» belgilanib qolardi. Jumla vektorlari indekslash vaqtida hisoblanadi, shuning uchun qidiruv javobi tezligicha qoladi (har so'rovda ~100 jumlani CPU'da embed qilish 3–6 soniya qo'shardi).

### Nima uchun HNSW

Taqriban eng yaqin qo'shnilarni topadigan graf indeks: millisekundlarda javob. Bizning hajmda (bir necha ming vektor) to'liq skanerlash ham yetardi, lekin HNSW qo'shimcha xarajatsiz 100 barobar kattaroq korpusda ham ishlaydi. Parametrlar pgvector standarti: `m=16, ef_construction=64`.

### Ixtiyoriy reranker (`RERANK_ENABLED=true`)

Cross-encoder (`BAAI/bge-reranker-v2-m3`) so'rov va parchani **birga** o'qiydi va ularning mosligini to'g'ridan-to'g'ri baholaydi — ikki mustaqil vektorni solishtirishdan aniqroq. U ikkinchi bosqich: cosine bo'yicha eng yaxshi `RERANK_CANDIDATES` (20) ta nomzodni qayta baholaydi, qolganlari tashlanadi — natijalarning hammasi bitta shkalada bo'lishi uchun.

O'lchangan natijalar (6 CPU, dastlabki kichik sinov to'plami):

| | Cosine (standart) | Reranker bilan |
|---|---|---|
| Javob vaqti | 0.2–0.6 s | **14–18 s** (~0.8 s har bir parcha uchun) |
| Web RAM | ~0.8 GB | ~1.7 GB (+ ~2.3 GB weights page cache'da) |
| Image | ~4 GB | ~6.3 GB |
| «pensiyaga necha yoshda chiqiladi» | to'g'ri sahifa 71%, keyingisi 63% | to'g'ri sahifa **95%**, keyingisi 13% |
| «maosh qachon beriladi» | to'g'ri sahifa 54% (1-o'rin) | to'g'ri sahifa 2% (1-o'rin, lekin past ishonch) |

Xulosa: reranker mos va mos bo'lmagan natijalarni keskin ajratadi (95–100% va 0–15%), birinchi o'rindagi natija esa bu to'plamda o'zgarmadi. CPU'da har bir qidiruvga 15 soniyagacha qo'shgani uchun u **standart holatda o'chiq**; GPU bo'lsa yoki aniq foiz muhim bo'lsa, `.env` da `RERANK_ENABLED=true` qilib `make up` bilan yoqiladi (model build vaqtida image'ga qo'shiladi).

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
- Misol (4-bo'limdagi korpus): «pensiyaga necha yoshda chiqiladi» → pensiya yoshi haqidagi moddalar 69%; bitta so'z «maosh» esa mos sahifani topa olmaydi va hamma natijalar 34–37% atrofida — aniq javob yo'qligining belgisi.

Reranker yoqilganda foiz = `round(sigmoid(cross_encoder(q, p)) × 100)` — modelning (so'rov, parcha) juftligi uchun moslik bahosi. U 0–100% bo'ylab keng tarqaladi, lekin u ham kalibrlangan ehtimollik emas. Ikkala rejimda ham saralash va foiz bitta sondan olinadi.

Jumla vektorlari faqat ko'rsatish uchun ishlatiladi: qaysi jumlani ajratishni belgilaydi, lekin natijalar tartibiga va foizga ta'sir qilmaydi. Tartib ham, foiz ham parcha (chunk) vektori bilan so'rov vektori orasidagi bitta cosine qiymatidan olinadi. Interfeysda foiz yonida uchta daraja ko'rsatiladi: «Juda mos» (≥60%, yashil), «Mos» (45–59%, sariq), «Qisman mos» (<45%, kulrang) — bu ham yuqoridagi tor diapazonni o'qishni osonlashtirish uchun, ehtimollik emas.

---

## 4. Sinov so'rovlari va natijalar

### Sinov korpusi

| Hujjat | Yozuv | Sahifa | Manba |
|---|---|---|---|
| Oʻzbekiston Respublikasining Mehnat kodeksi, 12–18-boblar | lotin | 63 | lex.uz |
| Fuqarolarning davlat pensiya taʼminoti toʻgʻrisidagi qonun | **kirill** | 15 | lex.uz |
| «Toshkent» maqolasi (huquqiy bo'lmagan matn) | lotin | 16 | uz.wikipedia.org |

PDF'lar manba matnidan yaratilgan (matn qatlami bor), repoga kiritilmagan.

### Namuna so'rovlar

Har bir natijada: fayl nomi, sahifa raqami, eng mos jumlasi ajratilgan parcha va o'xshashlik foizi; natijalar foiz bo'yicha kamayish tartibida.

Ko'k ramkadagi «Eng mos jumla» — parchaning so'rovga ma'nosi eng yaqin jumlasi (jumla vektori bo'yicha tanlangan, so'z mosligi bo'yicha emas). Foiz yonidagi daraja: «Juda mos» ≥60%, «Mos» 45–59%, «Qisman mos» <45%.

**1. «ish haqi qanday hisoblanadi»** — 44-sahifa (71%): «Ish haqining asosiy (bazaviy) qismi uning doimiy tarkibiy qismi boʻlib, xodimga belgilangan mehnat normalariga (tarif stavkalariga, maoshlarga) koʻra…»; keyingi natijalar — ish haqi tushunchasi (42-sahifa) va o'rtacha ish haqini hisoblash (47-sahifa).

![ish haqi qanday hisoblanadi](docs/screenshots/01-ish-haqi.png)

**2. «oylik maosh qachon beriladi» (sinonim)** — matnda «maosh» so'zi yo'q, lekin birinchi natija aynan javob (46-sahifa, 64%): «Xodimlarga ish haqi toʻlash muddatlari … har yarim oyda bir martadan kam boʻlishi mumkin emas. Xodimlarga oylik ish haqi … ikki qismga boʻlingan holda … toʻlanadi».

![oylik maosh qachon beriladi](docs/screenshots/02-maosh-sinonim.png)

**3. «pensiyaga necha yoshda chiqiladi» (lotin so'rov → kirill hujjat)** — imtiyozli pensiya yoshi (3-sahifa, 69%) va asosiy javob (2-sahifa, 69%): «Ёшга доир пенсия олиш ҳуқуқига: эркаклар — 60 ёшга тўлганда ва иш стажлари камида 25 йил бўлган тақдирда; аёллар — 55 ёшга…».

![pensiyaga necha yoshda chiqiladi](docs/screenshots/03-pensiya-kirill.png)

**4. «yillik ta'til necha kun»** — har yilgi mehnat taʼtili moddalari: uzaytirilgan taʼtil (36-sahifa, 61%), taʼtilni keyingi yilga ko'chirish (40-sahifa) va birinchi ish yili uchun taʼtil (39-sahifa).

![yillik ta'til necha kun](docs/screenshots/04-tatil.png)

**5. «hodimni ishdan bo'shatish» (imlo xatosi: «xodim»)** — birinchi o'rinda «Xodimni ishdan chetlashtirish» (16-sahifa, 68%) — yaqin, lekin boshqa tushuncha; ikkinchisi to'g'ri mavzu (21-sahifa, 66%): «Ish beruvchining xodimlarni ishdan boʻshatish toʻgʻrisidagi axborotni taqdim etishi».

![hodimni ishdan bo'shatish](docs/screenshots/05-hodim-xato.png)

**6. «Toshkentdagi kuchli yer silkinishi» (huquqiy bo'lmagan matn, sinonim)** — 12-sahifa kartasidagi eng mos jumla: «1966-yil 26-aprelda Toshkentda yuz bergan zilzila natijasida shahar jiddiy shikastlandi» — «yer silkinishi» va «zilzila» bir xil so'z emas, ma'no bo'yicha topildi. Birinchi karta (9-sahifa, 53%) iqlim haqidagi parcha — unda zilzila haqida jumla yo'q va foiz ham past (sariq): bu holda tizim to'g'ri javobni 3-o'ringa qo'ygan.

![Toshkentdagi kuchli yer silkinishi](docs/screenshots/06-toshkent.png)

**Zaif natija.** Semantik qidiruv har doim eng yaqin parchalarni qaytaradi — ma'nosiz so'rovga ham. Shuning uchun eng yaxshi natija «Qisman mos» bo'lsa, tizim buni ochiq aytadi:

![Zaif natija haqida ogohlantirish](docs/screenshots/08-zaif-natija.png)

### Baholash (`make eval`)

`eval/queries.yaml` — 33 ta so'rov, har biri uchun to'g'ri javob turgan hujjat va sahifa qo'lda belgilangan. So'rovlar ataylab qiyin: sinonimlar (maosh / oylik / ish haqi), imlo xatosi («hodim»), bitta so'z, og'zaki ifoda, lotin so'rov → kirill hujjat va aksincha, huquqiy bo'lmagan matn.

- **hit@1** — to'g'ri sahifa birinchi o'rinda bo'lgan so'rovlar ulushi;
- **recall@10** — to'g'ri sahifa birinchi 10 ta natija ichida bo'lgan so'rovlar ulushi;
- **MRR@10** — birinchi to'g'ri natija o'rnining teskari qiymati o'rtachasi (1-o'rin = 1, 2-o'rin = 0.5, …).

| Model | hit@1 | recall@10 | MRR@10 | Javob (mediana), s |
|---|---|---|---|---|
| **BAAI/bge-m3** (standart) | **0.667** | **0.970** | **0.813** | 0.30 |
| Snowflake/snowflake-arctic-embed-l-v2.0 | 0.606 | **0.970** | 0.766 | **0.21** |
| intfloat/multilingual-e5-large-instruct | 0.606 | **0.970** | 0.761 | 0.22 |

`bge-m3` bilan 33 ta so'rovdan 32 tasida to'g'ri sahifa birinchi 10 ta ichida, 22 tasida birinchi o'rinda. Uchala model farqi 1–2 so'rov; eng yuqori hit@1 va MRR `bge-m3` da, shuning uchun u standart bo'lib qoldi (boshqa model qo'shimcha yuklab olishni talab qiladi, sezilarli foyda bermaydi). Har bir so'rov bo'yicha natijalar va boshqa modelni sinash buyruqlari: [`eval/BAKEOFF.md`](eval/BAKEOFF.md). Model `.env` dagi `EMBEDDING_MODEL` orqali almashtiriladi.

Jumla vektorlari bilan reytingni yaxshilash ham sinab ko'rildi (parcha balini eng yaxshi jumla bali bilan `max` yoki o'rtacha qilib birlashtirish): `max` MRR'ni 0.754 ga tushirdi, o'rtacha esa 3 ta so'rovni ko'tarib, 4 tasini tushirdi (MRR 0.816 — farq shovqin darajasida). Shuning uchun reyting parcha vektorida qoldi, jumla vektorlari faqat eng mos jumlani ko'rsatish uchun ishlatiladi; batafsil — [`eval/BAKEOFF.md`](eval/BAKEOFF.md).

Diagnostika: HNSW indeksi aniq (to'liq) qidiruvga nisbatan birorta nomzodni yo'qotmadi (990 tadan 0), ya'ni xatolar qidiruv mexanizmida emas, modelning o'zbek tilini tushunishida.

Qiyin holatlar:

- **bitta so'z «maosh»** — huquqiy matnda deyarli «ish haqi» ishlatiladi; `bge-m3` uni birinchi 10 ta ichida topa olmadi, Snowflake 10-, e5 4-o'rinda topdi. Bitta so'z kam kontekst beradi — «maosh qanday hisoblanadi» kabi to'liq savol to'g'ri sahifani topadi;
- **og'zaki ifoda «o'z xohishim bilan ishdan ketmoqchiman»** — qonunda «xodimning tashabbusiga ko'ra mehnat shartnomasini bekor qilish» deyilgan; `bge-m3` buni 1-o'rinda topdi, qolgan ikki model topa olmadi.

---

## 5. Cheklovlar va yaxshilash yo'llari

| Cheklov | Sababi | Yaxshilash yo'li |
|---|---|---|
| Skanerlangan PDF'lar (matn qatlami yo'q) `Matn topilmadi` deb belgilanadi | PyMuPDF faqat matn qatlamini o'qiydi | Tesseract OCR (`uzb`, `uzb_cyrl`) |
| Jadvallar, ko'p ustunli sahifalar, kolontitullar parchalarni ifloslantiradi | Oddiy matn chiqarish tartibi | Layout'ni hisobga oluvchi ekstraksiya, takrorlanuvchi header/footer filtri |
| Kirill kitoblardagi ruscha matn ham lotinga o'giriladi | Bitta translit jadvali | Har sahifada tilni aniqlash, ruscha matnni o'girmaslik |
| Ma'nosiz yoki mavzudan tashqari so'rovga ham 10 ta natija qaytadi (past foiz bilan) | Vektor qidiruv har doim eng yaqinlarini topadi, minimal chegara yo'q | Kalibrlangan minimal foiz chegarasi |
| Bitta so'zli va og'zaki so'rovlar zaifroq (yuqoriga qarang) | Ochiq modellar o'zbek tilida kam o'qitilgan | O'zbekcha savol–matn juftliklarida fine-tuning; eval to'plami bilan o'lchab borish |
| Jumlalarga bo'lish oddiy qoidalar bilan | Nuqta + bosh harf; ro'yxatlar va qisqartmalar ba'zan noto'g'ri bo'linadi | Tilga xos sentence tokenizer |
| Imlo xatolari foizni pasaytiradi («hodim» → 44%, «xodim» → 56%) | Model xato yozilgan so'zni boshqa token sifatida ko'radi | Ko'p uchraydigan xatolar lug'ati yoki fuzzy full-text (`pg_trgm`) |
| Bitta so'z, raqam yoki sana bo'yicha so'rovlar | Dense vektorlar aniq tokenlarda kuchsiz | Full-text yo'li yordam beradi; aniq moslik uchun bonus qo'shish mumkin |
| Yaxshi natijalar ham ~60–70% ko'rinadi | `bge-m3` cosine qiymatlari siqilgan | Reranker (lekin CPU'da sekin) yoki belgilangan to'plamda kalibrlash |
| Reranker CPU'da sekin (~0.8 s / parcha) | 568M parametrli cross-encoder har bir juftlikni to'liq o'qiydi | GPU, ONNX/int8, kichikroq reranker yoki `RERANK_CANDIDATES` ni kamaytirish |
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
     "score": 0.6912, "text": "Ish haqi xodimning malakasi…",
     "evidence": "Ish haqi xodimning malakasi…", "url": "/documents/3/file/#page=2"}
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
