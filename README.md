# 价格脉搏 · Price Pulse

用衣食住行的真实价格，抽样理解世界的变化。

价格是统一的度量衡。能源、金属、粮食、住房这些东西有物理属性，比股市里的概念更接近世界的事实层面。
本站每日自动抓取、整理、分析并展示这些数据。

## 覆盖内容

| 类别 | 内容 | 频率 |
|---|---|---|
| 能源 | WTI / 布伦特原油、美国 / 欧洲 / 亚洲天然气、美国汽油 | 日 / 周 / 月 |
| 金属 | 黄金、白银、铂金、铜、铝 | 日 / 月 |
| 农产品 | 小麦、玉米、大豆、大米、棕榈油、糖、咖啡、可可、棉花、猪肉、牛肉、禽肉 | 日（期货）/ 月（IMF） |
| 汇率 | 美元兑 9 种主要货币、美元广义指数 | 日 |
| 通胀 | 12 国 CPI 与食品 CPI 同比 | 月 |
| 住房 | 12 个经济体实际房价（BIS）、美国 Case-Shiller | 季 / 月 |

数据源全部免费且无需 API key：FRED（含 IMF 商品价格、BIS 房价）、OECD、欧洲央行（Frankfurter）、Yahoo Finance、gold-api.com。

## 运行

```bash
python3 scripts/fetch.py                     # 抓取数据（仅标准库）
python3 -m http.server -d docs 8000          # 本地预览 http://localhost:8000
```

## 自动更新

每天由 Cursor Automation 定时启动云端 Agent：运行抓取脚本 → 阅读数据摘要写当日观察 → 提交并推送到 `main`，
GitHub Pages（`main` 分支 `docs/` 目录）随即发布。具体流程见 [`AGENTS.md`](AGENTS.md)。
