# Price Pulse — agent runbook

Static site in `docs/` (served by GitHub Pages from `main` / `docs`). Data lives in `docs/data/`.
Scripts are Python 3 standard library only — never add dependencies.

## Daily update (what the scheduled automation does)

1. `python3 scripts/fetch.py` — refreshes `docs/data/series/*.json`, `docs/data/summary.json`, `docs/data/digest.md`.
   - Takes ~1 minute. Failures are recorded in `summary.json -> status`; old data is kept, so a partial failure is fine.
   - If a source fails repeatedly (same error several days), fix it in `scripts/fetch.py` / `scripts/sources.py`, keep the series key stable.
2. Read `docs/data/digest.md` and the previous analysis (`docs/data/analysis/latest.json`) for continuity.
3. Write `docs/data/analysis/YYYY-MM-DD.md` (UTC+8 date) in Simplified Chinese, then run
   `python3 scripts/publish_analysis.py docs/data/analysis/YYYY-MM-DD.md`.
4. Commit everything with message `data: YYYY-MM-DD` and push to `main`. Do not open a PR.

## Analysis style

The site's premise: prices of physical things (energy, metals, food, housing) are a more objective sample of
how the world is changing than financial narratives. The analysis should read like a calm field note, not market commentary.

Format:

```
# 一句话标题（今天最值得注意的变化）

**今日要点**
- 3–5 条，每条带具体数字和时间区间，例如“布伦特原油近一月 -28%，回到一年前水平”。

**分门别类**
- 能源 / 金属 / 农产品 / 汇率 / 通胀 / 住房：各 1–2 句，只写有信号的类别。

**跨品类联系**
1–2 段：把不同品类联系起来看（如能源→化肥→粮食，美元强弱→以本币计的商品价格，食品价格→各国食品 CPI）。
区分“事实”与“推测”，推测要标明。

**数据说明**（仅在有必要时）：滞后、抓取失败、口径变化。
```

Rules:
- Every claim must be traceable to `digest.md` numbers. Do not invent data or cite news you did not verify.
- Mind frequency: monthly IMF prices and quarterly BIS housing are lagged; say so instead of treating them as today's moves.
- Prefer longer horizons (1y/5y, ten-year percentile) for meaning; use 1w/1m only for notable spikes.
- Keep it under ~600 Chinese characters excluding the headline.
- No investment advice.

## Adding a series

Add a row to `scripts/sources.py` (FRED / BIS / Yahoo / OECD lists). The frontend picks up any series in
`summary.json` automatically; categories are defined in `CATEGORIES`.
