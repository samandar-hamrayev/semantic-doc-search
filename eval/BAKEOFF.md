# Embedding model comparison

Same corpus (471 chunks), same chunking, normalization and hybrid retrieval; only the embedding
model changes. 33 labelled queries from `eval/queries.yaml`, CPU only (6 vCPU, Docker on arm64).

| Model | Licence | hit@1 | recall@10 | MRR@10 | Median latency, s | Weights |
|---|---|---|---|---|---|---|
| **BAAI/bge-m3** (default) | MIT | **0.667** | **0.970** | **0.813** | 0.30 | 2.27 GB |
| Snowflake/snowflake-arctic-embed-l-v2.0 | Apache-2.0 | 0.606 | **0.970** | 0.766 | **0.21** | 2.27 GB |
| intfloat/multilingual-e5-large-instruct | MIT | 0.606 | **0.970** | 0.761 | 0.22 | 1.12 GB |

Decision: keep **bge-m3**. All three find the answer in the top 10 for 32 of 33 queries; bge-m3 puts
it first more often (22 vs 20 queries) and has the best MRR. The differences are small (one or two
queries), so switching would add a download for no measurable gain. Latency is the median per query;
the first query of a run also loads the model.

Not compared: `Dovud-Asadov/e5-uz-v3` (768-d; the vector column is fixed at 1024) and
domain-specific legal fine-tunes (the target documents are arbitrary).

## Tried and dropped: scoring a chunk by its best sentence

With per-sentence vectors available, the final score was tried as `max(chunk, best sentence)` and
`(chunk + best sentence) / 2`, both over the full candidate pool (bge-m3, same 33 queries):

| Final score | hit@1 | recall@10 | MRR@10 |
|---|---|---|---|
| chunk cosine (kept) | 0.667 | 0.970 | 0.813 |
| max(chunk, best sentence) | 0.576 | 1.000 | 0.754 |
| mean(chunk, best sentence) | 0.697 | 0.970 | 0.816 |

`max` lets short sentences outrank whole passages; `mean` moves 3 queries up and 4 down (net +1),
which is churn rather than an improvement. Sentence vectors therefore only choose the highlighted
sentence; ranking stays on the chunk vector.

## Rank of the first relevant result per query

"—" means the answer was not in the top 10.

| Query | bge-m3 | snowflake | e5-large-instruct |
|---|---|---|---|
| maosh qanday hisoblanadi | 3 | 2 | 1 |
| oylik maosh qachon beriladi | 1 | 1 | 2 |
| eng kam ish haqi qancha | 1 | 3 | 1 |
| maosh | — | 10 | 4 |
| ish haqi | 1 | 2 | 2 |
| Иш ҳақи қачон тўланади | 1 | 1 | 1 |
| ish haqidan qancha ushlab qolish mumkin | 1 | 1 | 1 |
| qo'shimcha ishlagan soatlarim uchun pul to'lanadimi | 1 | 1 | 2 |
| tungi smenada ishlaganlik uchun to'lov | 2 | 2 | 2 |
| yillik ta'til necha kun | 1 | 1 | 1 |
| dam olish kunlari qaysilar | 2 | 1 | 1 |
| bayram kunlari ishlasam qancha haq olaman | 2 | 2 | 2 |
| ish haqi saqlanmaydigan ta'til | 1 | 1 | 1 |
| ta'til | 2 | 1 | 1 |
| haftasiga necha soat ishlash kerak | 1 | 3 | 1 |
| hodimni ishdan bo'shatish | 2 | 2 | 2 |
| o'z xohishim bilan ishdan ketmoqchiman | 1 | — | — |
| ishdan bo'shatilganda qancha pul beriladi | 1 | 1 | 1 |
| sinov muddati necha oy | 1 | 1 | 1 |
| mehnat shartnomasi qanday rasmiylashtiriladi | 1 | 2 | 1 |
| ishga kirishda qanday hujjatlar talab qilinadi | 1 | 1 | 1 |
| komandirovka xarajatlari qoplanadimi | 1 | 2 | 2 |
| intizomiy jazo turlari | 1 | 1 | 1 |
| pensiyaga necha yoshda chiqiladi | 2 | 1 | 6 |
| nogironlik pensiyasi qanday tayinlanadi | 2 | 2 | 2 |
| boquvchisini yo'qotganlik pensiyasi kimlarga beriladi | 1 | 1 | 1 |
| pensiya miqdori qanday hisoblanadi | 1 | 1 | 1 |
| ish staji qanday tasdiqlanadi | 1 | 1 | 1 |
| pensiyadan soliq olinadimi | 1 | 1 | 1 |
| Toshkentda qancha odam yashaydi | 2 | 1 | 2 |
| Toshkentdagi kuchli yer silkinishi | 2 | 1 | 5 |
| metro | 1 | 2 | 1 |
| shaharning qadimgi tarixi | 1 | 1 | 1 |

## Reproduce

```bash
# Download a model into ./models (git-ignored), then re-index and evaluate with it
docker compose run --rm --entrypoint python -e HF_HUB_OFFLINE=0 -e MODELS_DIR=/extra \
  -v "$PWD/models":/extra web /opt/download_models.py Snowflake/snowflake-arctic-embed-l-v2.0
docker compose run --rm -v "$PWD/models":/extra -e MODELS_DIR=/extra \
  -e EMBEDDING_MODEL=Snowflake/snowflake-arctic-embed-l-v2.0 web \
  sh -c "python manage.py reindex_documents --all --sync && python manage.py eval_search"
# e5-large-instruct also needs its query instruction:
#   -e EMBEDDING_QUERY_PREFIX='Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery: '
```
