# ROI — Return on Intelligence

> Proof that your $3,000 GPU rig is either a genius move or an extremely expensive paperweight.

**ROI** is a Hermes Desktop plugin that measures what your local AI setup is actually worth: the cloud API cost it avoids, the day your hardware breaks even, and a four-tier sarcastic verdict on your payback — computed live from your own session history.

![Hermes ROI share card](docs/share-m16-x-anim-lv2.gif)

## What you get

- **Recovery %** — how much of your hardware cost your local inference has earned back. Three decimals, because 38.217% is a verdict, not a vibe.
- **Projected break-even** — the date your rig pays for itself at the current pace, with a live countdown.
- **Four-tier verdict** — 🏆 LV1 *paid off* · ⏳ LV2 *almost there* · 🐌 LV3 *still a long way* · 💀 LV4 *payback is a distant dream*.
- **Share cards** — one click exports a pixel-art card + caption for X / Instagram / Xiaohongshu (animated GIF on X).

![The four tiers](docs/share-m16-x.png)

## Install

Hermes Desktop app → **Plugins** → catalog → search **ROI** → **Install here**.

The catalog entry is merged into the official Hermes plugin catalog (NousResearch/hermes-agent). Requires Hermes ≥ 0.21.7.

## The math

```
Recovery% = 100 × (cloud_equivalent_value − modeled_operating_costs) / hardware_cost
```

- Each token class is priced separately — uncached input, billable output, cache read, cache write. Nothing is counted twice.
- Cloud benchmark prices, FX rates, and electricity cost are whatever you type in. The method is auditable (`docs/DATA_CONTRACT.md`).
- **Honest economics:** savings are hypothetical — what the same usage would have cost via cloud APIs. Not money earned, not revenue.

## Privacy

- Reads your profile's `state.db` read-only (SQLite `mode=ro`). Never selects message content.
- Everything is computed locally. No telemetry, no third-party network calls, no credentials read or stored.

## Links

- X: [@Jzarkcn](https://x.com/Jzarkcn) — build-in-public, share cards, and questionable financial optimism.
- Issues and PRs welcome.

## License

MIT (see `plugin.yaml`). The bundled Fusion Pixel font is © TakWolf, SIL OFL 1.1 (`LICENSE-OFL-FUSION-PIXEL.txt`).

---

*Serious engineering. Unserious financial optimism.*