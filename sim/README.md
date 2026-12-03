# Der Volkshomöostat: the sim

One page, [`volkshomeostat.html`](https://sui001.github.io/homeostat/sim/volkshomeostat.html), holds three things:

- **the recreation of Ashby's homeostat**: Prof. Thomas Fischer's four-unit model ([`model/`](model/README.md)),
  with four dials, the uniselector clack, Disturb, and coil D per unit;
- **the link to the hardware**: the pot nodes ([`builds/node`](../builds/node/README.md)) and the TL fader
  ([`builds/fader`](https://github.com/sui001/homeostat/tree/main/builds/fader)) over USB, plus an export that the Kinova strand editor
  ([`kinova/`](../kinova/README.md)) imports;
- **the Der Volkshomöostat view**: the four deflections as one point in 4-D, spinning inside the tesseract.

It runs on its own from GitHub Pages or as a local file. In Chrome or Edge it reaches the pot nodes straight
over USB from there too (v1.15, Web Serial): **Connect a node over USB…** on the Pot nodes card, pick the port, and
ports picked before connect by themselves when plugged in. To reach the fader as well, or from another browser,
serve it from this laptop:

    python sim/serve.py          then open http://localhost:8792/sim

| File | What |
|---|---|
| `volkshomeostat.html` | The page (it was `homeostat-arm/arm/homeostat.html` until 3 Dec 2026) |
| `serve.py` | Serves the page and `/api/node`, `/api/fader`, `/api/version` (needs pyserial) |
| `node.py`, `fader.py` | USB serial bridges to the pot nodes and the fader; the Kinova editor imports them too |
| `fader.html` | The fader's own test page, at `/fader` |
| `model/` | Prof. Fischer's Python originals |
