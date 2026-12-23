# Probability Distribution Learning System (PDLS)

Platform belajar, hitung, visualisasi, dan simulasi 8 distribusi probabilitas (Flask + SciPy + SQLite).

## Menjalankan (Python 3.10+)

    python -m venv .venv
    source .venv/bin/activate          # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env               # Windows: copy .env.example .env
    python app.py

Buka http://127.0.0.1:5000. Database dibuat otomatis di `database/`. Pustaka frontend sudah disertakan
di `static/vendor/`, sehingga aplikasi berjalan tanpa CDN.

## Mengaktifkan AI
Isi `AI_API_KEY` di `.env`. `AI_PROVIDER` = `anthropic` atau `openai` (termasuk API kompatibel OpenAI,
atur `AI_BASE_URL` dan `AI_MODEL`). Tanpa key, semua fitur non-AI tetap berjalan dan studi kasus
dibuat dari templat bawaan.

## Pengujian

    python -m pytest

## API
- `POST /api/calculate/<distribusi>`  `{"parameters":{"n":20,"p":0.1},"query":{"type":"eq","x":2},"save":true}`
- `POST /api/simulation/<distribusi>` `{"parameters":{...},"query":{...},"count":1000,"seed":42}`
- `POST /api/visualize/<distribusi>`
- `POST /api/ai/summary|explanation|case-study`
- `GET /api/history`, `GET|DELETE /api/history/<id>`, `GET /api/history/<id>/pdf`, `GET /api/history/export.csv`

Distribusi: binomial, hypergeometric, geometric, poisson (parameter `lam`), normal, uniform, gamma, beta.
Jenis peluang: eq, lt, le, gt, ge, between (kontinu: le, ge, between).

## Struktur
`backend/distributions` (rumus per distribusi), `calculations`, `simulation`, `visualization`, `ai`, `reports`;
`templates/`, `static/`, `tests/`.

## Catatan
- Untuk penggunaan lokal/kelas: belum ada login, jadi riwayat dipakai bersama. Sebelum dipasang di internet,
  tambahkan autentikasi, pembatasan laju (terutama endpoint AI), dan server WSGI (gunicorn/waitress).
- Batas: simulasi 100.000 percobaan; grafik diskrit maksimal 201 batang.
# BINOMIAL
# BINOMIAL
