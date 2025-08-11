"""
API Service for Airdrop Harvester

This small FastAPI application exposes endpoints that mirror the helper
functions used by the Telegram harvesting bot.  It exposes a list of
configured airdrops, a watch list of wallets to monitor, a simple
eligibility checker and a claim builder.  You can run this API
locally alongside the bot or on a separate host.  The n8n workflow
communicates with this service to fetch drops, watchlists and
eligibility information.

For demonstration purposes, this implementation keeps its data in
memory and implements a trivial eligibility check.  Replace the
contents of the data structures and eligibility logic with your own
drop definitions and proof verification routines as needed.

To run the service:

    python api_service.py

The server listens on http://0.0.0.0:8000 by default.  You can
override the port by setting the ``PORT`` environment variable.

Dependencies: FastAPI and uvicorn are required.  They are already
installed in this environment.  If running elsewhere, install them
with ``pip install fastapi uvicorn``.
"""

from fastapi import FastAPI, Query, HTTPException
from pydantic import BaseModel
import os

app = FastAPI(title="Airdrop Helper API")


class Drop(BaseModel):
    id: str
    name: str
    type: str
    chain_id: int


class WatchItem(BaseModel):
    user_id: int
    address: str


# ---------------------------------------------------------------------------
# Dummy in‑memory data
# ---------------------------------------------------------------------------
# In a real deployment these would be loaded from a database or a JSON
# configuration file.  The Telegram bot watches addresses for a user and
# persists them, but for this demonstration we simply hardcode a single
# watch entry.
drops_data = [
    Drop(
        id="demo_merkle",
        name="Demo Token Airdrop",
        type="merkle-airdrop",
        chain_id=1,
    ).dict()
]

watchlist_data = [
    WatchItem(user_id=547963290, address="0x000000000000000000000000000000000000dEaD").dict()
]


@app.get("/drops")
async def get_drops(status: str | None = Query(None)):
    """Return a list of all known airdrops.

    The optional ``status`` query parameter is ignored in this dummy
    implementation but included for API compatibility.  You can filter
    drops based on their current state (e.g. ``claim-live``) in your
    own implementation.
    """
    return drops_data


@app.get("/watchlist")
async def get_watchlist():
    """Return a list of watched addresses.

    This endpoint returns the current list of addresses being
    monitored.  In a full implementation you would load this from a
    persistent store such as SQLite or Postgres.  The ``user_id`` can
    be used by the n8n workflow to send notifications to the correct
    chat via Telegram.
    """
    return watchlist_data


@app.get("/check")
async def check_eligibility(drop_id: str, address: str):
    """Check whether ``address`` is eligible for the drop ``drop_id``.

    The eligibility logic here is intentionally simplistic: an address
    is considered eligible if its last hexadecimal digit is even.  If
    eligible, the function returns details about the claim, including
    a dummy amount and a proof length.  Otherwise it returns a
    response indicating the address is not eligible.  Replace this
    logic with real on‑chain or Merkle proof checks as required.
    """
    # Validate drop ID
    if not any(d["id"] == drop_id for d in drops_data):
        raise HTTPException(status_code=404, detail="Unknown drop")

    # Determine eligibility using a trivial heuristic
    last_char = address.strip().lower()[-1]
    eligible = last_char in "02468ace"
    if eligible:
        return {
            "eligible": True,
            "amount": "1000000000000000000",  # 1 token in wei
            "proof_len": 3,
        }
    return {"eligible": False}


@app.post("/build-claim")
async def build_claim(drop_id: str, address: str):
    """Build unsigned call data for claiming a drop.

    In this stub implementation we simply return a placeholder payload.
    A production service would construct the calldata required to call
    the airdrop smart contract using Web3 and the proof data from the
    eligibility check.
    """
    # Validate drop ID
    if not any(d["id"] == drop_id for d in drops_data):
        raise HTTPException(status_code=404, detail="Unknown drop")
    return {"data": "0x"}


def run():
    """Launch the API server.

    The service binds to 0.0.0.0 on the port specified by the
    ``PORT`` environment variable (default 8000).  It uses Uvicorn's
    ASGI server to run FastAPI.  Note that the server is blocking;
    running this function will take over the current process.
    """
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)


if __name__ == "__main__":
    run()