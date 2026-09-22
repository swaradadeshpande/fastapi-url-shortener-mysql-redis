from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl
from app.database import get_db_connection
from app.redis_client import get_redis_client
from app.bloom_filter import SimpleBloomFilter
from app.utils import encode_base62
from app.config import APP_BASE_URL

app = FastAPI(title="URL Shortener with Bloom Filter & Redis")

bloom_filter = SimpleBloomFilter(expected_elements=100000, false_positive_rate=0.01)
redis_client = get_redis_client()

class ShortenRequest(BaseModel):
    url: HttpUrl

@app.on_event("startup")
def startup_event():
    """Warm up Bloom Filter from MySQL on startup."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT short_code FROM urls WHERE short_code IS NOT NULL;")
            rows = cursor.fetchall()
            for row in rows:
                if row['short_code']:
                    bloom_filter.add(row['short_code'])
    finally:
        conn.close()

@app.post("/shorten")
def shorten_url(payload: ShortenRequest):
    long_url = str(payload.url)
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("INSERT INTO urls (long_url) VALUES (%s);", (long_url,))
            row_id = cursor.lastrowid
            
            short_code = encode_base62(row_id)
            cursor.execute("UPDATE urls SET short_code = %s WHERE id = %s;", (short_code, row_id))
        
        bloom_filter.add(short_code)
        redis_client.setex(f"url:{short_code}", 86400, long_url)
        
        return {
            "short_code": short_code,
            "short_url": f"{APP_BASE_URL}/{short_code}",
            "long_url": long_url
        }
    finally:
        conn.close()

@app.get("/{short_code}")
def redirect_url(short_code: str):
    # Step 1: Bloom Filter Check
    if not bloom_filter.contains(short_code):
        raise HTTPException(status_code=404, detail="Short URL not found (Bloom Filter Blocked)")

    # Step 2: Redis L1 Cache Check
    cache_key = f"url:{short_code}"
    cached_url = redis_client.get(cache_key)
    if cached_url:
        return RedirectResponse(url=cached_url.decode('utf-8'), status_code=302)

    # Step 3: MySQL DB Fallback
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT long_url FROM urls WHERE short_code = %s;", (short_code,))
            record = cursor.fetchone()
            if record:
                long_url = record['long_url']
                redis_client.setex(cache_key, 86400, long_url)
                return RedirectResponse(url=long_url, status_code=302)
            else:
                raise HTTPException(status_code=404, detail="Short URL not found")
    finally:
        conn.close()