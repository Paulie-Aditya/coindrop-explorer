"""
CoinDrop Explorer
=================

Lightweight interstitial between CoinDrop's "View Transaction" links and the
real chain explorer (Solscan/Etherscan/etc). Renders tx display data the bot
signs into the URL -- no chain RPC or third-party explorer API calls are made.

Run locally:
    uvicorn main:app --reload --port 8002

Production:
    uvicorn main:app --host 127.0.0.1 --port 8002 --workers 2
"""

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles

import chain_cache
import chain_status
from routers.admin import router as admin_router
from routers.tx import router as tx_router

STATIC_MAX_AGE = 30 * 24 * 3600

# Crawlers fetching every icon are expensive egress for images no one searches for.
ROBOTS_TXT = "User-agent: *\nDisallow: /static/coins/\n"


class CachedStaticFiles(StaticFiles):
    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        if response.status_code in (200, 304):
            response.headers["Cache-Control"] = f"public, max-age={STATIC_MAX_AGE}"
        return response


app = FastAPI(
    title="CoinDrop Explorer",
    docs_url=None,
    redoc_url=None,
)

app.mount("/static", CachedStaticFiles(directory="static"), name="static")

app.include_router(admin_router)   # GET /admin/stats
app.include_router(tx_router)      # GET /{coin}/{tx_hash}


@app.on_event("startup")
async def on_startup():
    chain_cache.load()


@app.on_event("shutdown")
async def on_shutdown():
    await chain_status.close()


@app.get("/health", tags=["meta"])
async def health():
    return {"status": "ok", "coins_loaded": len(chain_cache.COINS)}


@app.get("/robots.txt", include_in_schema=False)
async def robots():
    return PlainTextResponse(ROBOTS_TXT)

