# pump.fun WebSocket: new token launches, live

Listen for every new pump.fun launch over a WebSocket, in Node or Python. No API key, no signup.

```
wss://pumpdata.fun/stream?types=create
```

## Node (22 or newer, nothing to install)

```bash
node launches.mjs
```

## Python

```bash
pip install websockets
python launches.py
```

Each prints one line per launch: time, ticker, mint, and the wallet that launched it.

Both scripts reconnect on their own. Keyless sessions end every 15 minutes, so the scripts reconnect, then fill the gap from `https://pumpdata.fun/launches/since.json` so that no launch is skipped.

## A launch message

```json
{
  "type": "create",
  "slot": 486021348,
  "idx": 227,
  "ts": 1798250159,
  "mint": "7jYN8Ts3aSZq4Pesz6GuFRXE1MbiUeosAhtujwX8pump",
  "deployer": "3YAogQxcfaHY9gZsWN82dveX78b24mCEvMPa4XB6kvzp",
  "name": "Exponential Jelly",
  "symbol": "Eˣjelly",
  "seen_ms": 1798250160145,
  "block_time": 1798250159,
  "same_name_before": 0,
  "same_name_ci_before": 1,
  "same_name_dep_before": 0
}
```

The fields are explained in the [how-to](https://pumpdata.fun/pump-fun-new-launches-websocket).

## More than launches

The same socket also sends trades, curve completions and migrations:

```
wss://pumpdata.fun/stream?types=create,trade,complete,migrate
```

It can filter by coin (`mints=`) or by trade size (`min_sol=`), and it can send transactions before the block lands (`commitment=shred`). Every trade is free during the beta. A free key ([pumpdata.fun/keys](https://pumpdata.fun/keys)) removes the 15-minute session end and adds `since_slot`, which replays up to 24 hours after a disconnect. All the options are on [the stream page](https://pumpdata.fun/pump-fun-stream).

## How it compares with PumpPortal

We ran a 24-hour test (December 27 to 28, 2026) with both sockets open side by side in Germany, Seoul and St. Louis. Of the 54,286 pump.fun launches that landed on chain and any of the test's sockets sent, PumpPortal's free WebSocket sent 46.3%. This stream sent 99.97% from Seoul and St. Louis, and 98.1% from Germany. PumpPortal charges 0.01 SOL per 10,000 messages for trades. The counts, the costs and the method are on [the comparison page](https://pumpdata.fun/pump-fun-stream-vs-pumpportal).

## History

pumpdata.fun keeps every pump.fun trade, ever. Past launches and trades are available from [the API](https://pumpdata.fun/llms.txt) and as [bulk files](https://pumpdata.fun/pump-fun-bulk-data).

MIT licensed.
