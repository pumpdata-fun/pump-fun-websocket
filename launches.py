# Every new pump.fun launch, live, over a WebSocket. No key.
# pip install websockets   then:  python launches.py
# Guide: https://pumpdata.fun/pump-fun-new-launches-websocket
import asyncio, json, time, urllib.request
from datetime import datetime
import websockets

STREAM = "wss://pumpdata.fun/stream?types=create"
SINCE = "https://pumpdata.fun/launches/since.json?t="
RETRY_S = 5  # first wait before a backfill is tried again; doubles up to a minute
seen, last_ts, tasks = set(), int(time.time()), set()  # last_ts: the newest launch seen (or the start)

def on_launch(mint, ts, deployer, symbol="(backfill)"):
    global last_ts
    if mint in seen:  # a backfill can repeat a live launch: keep each mint once
        return
    seen.add(mint)
    last_ts = max(last_ts, ts)
    print(time.strftime("%H:%M:%S", time.gmtime(ts)), symbol, mint, "dev", deployer, flush=True)

def backfill(frm, up_to):
    """One pass over /launches/since.json from frm. True only when a fresh answer (not x-stale) reached at least a
    minute past up_to, the moment the socket came back: the newest launches can take up to a minute to appear there."""
    t = frm - 10
    while True:
        with urllib.request.urlopen(SINCE + str(int(t))) as r:  # an error status raises, and is tried again
            if r.headers.get("x-stale"):
                return False
            page = json.load(r)
        for row in page["launches"]:
            o = dict(zip(page["columns"], row))
            on_launch(o["mint"], o["created"], o["creator"])
        if page.get("more"):
            t = page["next_since"]
            continue
        return datetime.fromisoformat(page["to"].replace("Z", "+00:00")).timestamp() >= up_to + 60

async def recover(frm, up_to):
    """The launches sent while the socket was down: from the newest one seen before it went down to the reconnect.
    It keeps its own cursor (live launches after the reconnect do not move it) and tries again until a pass completes."""
    wait = RETRY_S
    while time.time() - frm <= 86400:
        try:
            if await asyncio.to_thread(backfill, frm, up_to):
                return
        except Exception as e:
            print("backfill:", type(e).__name__, flush=True)
        await asyncio.sleep(wait)
        wait = min(wait * 2, 60)
    print("gap older than 24 hours: read it from the bulk files", flush=True)

async def main():
    gap_from = None  # where the next recovery starts: the newest launch seen when a connection closed
    while True:
        opened = False
        try:
            async with websockets.connect(STREAM, ping_interval=None) as ws:
                opened = True
                if gap_from is not None:
                    task = asyncio.create_task(recover(gap_from, time.time()))
                    tasks.add(task)
                    task.add_done_callback(tasks.discard)
                while True:
                    # The stream pings every 15 s: 30 s of silence means the connection is gone.
                    m = json.loads(await asyncio.wait_for(ws.recv(), 30))
                    if m.get("type") == "create":
                        on_launch(m["mint"], m["ts"], m["deployer"], m.get("symbol", ""))
        except Exception as e:  # keyless sessions end every 15 minutes: reconnect at once
            print("reconnecting:", type(e).__name__, flush=True)
        if opened or gap_from is None:  # a connect that never opened keeps the older gap
            gap_from = last_ts
        await asyncio.sleep(1)

asyncio.run(main())
