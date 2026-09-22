# FastAPI URL Shortener with Bloom Filters & Redis

A high-concurrency URL shortener built with FastAPI, MySQL, Redis, and a custom Bloom Filter.

## Features
- **Base62 Encoding:** Converts auto-increment IDs to unique short codes.
- **In-Memory Bloom Filter:** Filters out invalid short codes before hitting the cache or DB.
- **Redis L1 Cache:** Caches hot URL lookups with 24-hour TTL.
- **MySQL Persistence:** Relational database for durable mapping storage.

## Architecture & Read Path
1. **Request -> Bloom Filter:** Instantly rejects non-existent short codes ($O(k)$ time, 0 DB/Cache overhead).
2. **Bloom Filter -> Redis L1 Cache:** Returns cached long URL on hit ($O(1)$).
3. **Redis Miss -> MySQL Database:** Fallback lookup, populates Redis cache, and redirects.

## Local Setup
1. Import `schema.sql` into MySQL.
2. Ensure Redis server is running locally on port 6379.
3. Configure credentials in `.env`.
4. Install dependencies: `pip install -r requirements.txt`.
5. Run application: `uvicorn app.main:app --reload`.