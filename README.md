# Semantic Doc Search

O'zbek tilidagi PDF hujjatlar bo'yicha semantik qidiruv tizimi (Django, PostgreSQL + pgvector).

## Ishga tushirish

Talablar: Docker va Docker Compose.

```bash
make up
```

Yoki `make` bo'lmasa:

```bash
cp .env.example .env && docker compose up --build -d
```

So'ng brauzerda oching: http://localhost:8000/
