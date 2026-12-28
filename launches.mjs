// Every new pump.fun launch, live, over a WebSocket. No key, no npm install.
// Node 22 or newer (WebSocket and fetch are built in):  node launches.mjs
// Guide: https://pumpdata.fun/pump-fun-new-launches-websocket
const STREAM = "wss://pumpdata.fun/stream?types=create";
const SINCE = "https://pumpdata.fun/launches/since.json?t=";
const RETRY_MS = 5000; // first wait before a backfill is tried again; doubles up to a minute
const seen = new Set();
let lastTs = Math.floor(Date.now() / 1000); // the newest launch seen (or the start)

function onLaunch(l) {
  if (seen.has(l.mint)) return; // a backfill can repeat a live launch: keep each mint once
  seen.add(l.mint);
  lastTs = Math.max(lastTs, l.ts);
  console.log(new Date(l.ts * 1000).toISOString(), l.symbol ?? "(backfill)", l.mint, "dev", l.deployer);
}

// One pass over /launches/since.json from `from`. True only when a fresh answer (not x-stale) reached at least a
// minute past `upTo`, the moment the socket came back: the newest launches can take up to a minute to appear there.
async function backfill(from, upTo) {
  let t = from - 10;
  for (;;) {
    const r = await fetch(SINCE + Math.floor(t));
    if (!r.ok || r.headers.get("x-stale")) return false;
    const page = await r.json();
    for (const row of page.launches) {
      const o = Object.fromEntries(page.columns.map((c, i) => [c, row[i]]));
      onLaunch({ mint: o.mint, ts: o.created, deployer: o.creator });
    }
    if (page.more) { t = page.next_since; continue; }
    return Date.parse(page.to) / 1000 >= upTo + 60;
  }
}

// The launches sent while the socket was down: from the newest one seen before it went down to the reconnect. It
// keeps its own cursor (live launches after the reconnect do not move it) and tries again until a pass completes.
async function recover(from, upTo) {
  for (let wait = RETRY_MS; ; wait = Math.min(wait * 2, 60000)) {
    if (Date.now() / 1000 - from > 86400) return console.error("gap older than 24 hours: read it from the bulk files");
    try {
      if (await backfill(from, upTo)) return;
    } catch (e) {
      console.error("backfill:", e.message);
    }
    await new Promise((r) => setTimeout(r, wait));
  }
}

function connect(gapFrom) {
  const ws = new WebSocket(STREAM);
  let heard = Date.now();
  let opened = false;
  // The stream pings every 15 s: 30 s of silence means the connection is gone.
  const watchdog = setInterval(() => { if (Date.now() - heard > 30000) ws.close(); }, 5000);
  ws.onopen = () => {
    opened = true;
    if (gapFrom !== undefined) recover(gapFrom, Date.now() / 1000);
  };
  ws.onmessage = (e) => {
    heard = Date.now();
    const m = JSON.parse(e.data);
    if (m.type === "create") onLaunch(m);
  };
  ws.onerror = () => ws.close();
  ws.onclose = () => { // keyless sessions end every 15 minutes: reconnect, and recover the gap once it is open
    clearInterval(watchdog);
    const from = opened || gapFrom === undefined ? lastTs : gapFrom;
    setTimeout(() => connect(from), 1000);
  };
}

connect();
