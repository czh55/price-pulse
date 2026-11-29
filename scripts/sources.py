"""Series catalog. Every source here is free and needs no API key."""

CATEGORIES = [
    {"key": "energy", "name": "能源", "desc": "原油、天然气、汽油：工业与出行的血液"},
    {"key": "metals", "name": "金属", "desc": "黄金白银是价值尺度，铜铝是工业温度计"},
    {"key": "agri", "name": "农产品", "desc": "粮食、油脂、肉类、软商品：吃饭的成本"},
    {"key": "fx", "name": "汇率", "desc": "以美元为基准的换算尺度"},
    {"key": "cpi", "name": "通胀", "desc": "各国 CPI 与食品 CPI 同比（OECD 月度）"},
    {"key": "housing", "name": "住房", "desc": "各国实际住宅价格指数（BIS，经通胀调整）"},
]

# kind: "price" -> compare by percent change; "rate" -> compare by percentage-point difference
FRED = [
    # energy
    ("wti", "WTI 原油", "energy", "DCOILWTICO", "美元/桶", "D"),
    ("brent", "布伦特原油", "energy", "DCOILBRENTEU", "美元/桶", "D"),
    ("henry_hub", "美国天然气 (Henry Hub)", "energy", "DHHNGSP", "美元/百万英热", "D"),
    ("us_gasoline", "美国零售汽油", "energy", "GASREGW", "美元/加仑", "W"),
    ("eu_gas", "欧洲天然气 (TTF)", "energy", "PNGASEUUSDM", "美元/百万英热", "M"),
    ("asia_lng", "亚洲 LNG (日本)", "energy", "PNGASJPUSDM", "美元/百万英热", "M"),
    ("energy_index", "IMF 能源价格指数", "energy", "PNRGINDEXM", "2016=100", "M"),
    # metals
    ("copper", "铜", "metals", "PCOPPUSDM", "美元/吨", "M"),
    ("aluminum", "铝", "metals", "PALUMUSDM", "美元/吨", "M"),
    # agri
    ("wheat", "小麦", "agri", "PWHEAMTUSDM", "美元/吨", "M"),
    ("maize", "玉米", "agri", "PMAIZMTUSDM", "美元/吨", "M"),
    ("soybean", "大豆", "agri", "PSOYBUSDM", "美元/吨", "M"),
    ("rice", "大米 (泰国)", "agri", "PRICENPQUSDM", "美元/吨", "M"),
    ("palm_oil", "棕榈油", "agri", "PPOILUSDM", "美元/吨", "M"),
    ("sugar", "糖", "agri", "PSUGAISAUSDM", "美分/磅", "M"),
    ("coffee", "咖啡 (阿拉比卡)", "agri", "PCOFFOTMUSDM", "美分/磅", "M"),
    ("cocoa", "可可", "agri", "PCOCOUSDM", "美元/吨", "M"),
    ("pork", "猪肉", "agri", "PPORKUSDM", "美分/磅", "M"),
    ("beef", "牛肉", "agri", "PBEEFUSDM", "美分/磅", "M"),
    ("poultry", "禽肉", "agri", "PPOULTUSDM", "美分/磅", "M"),
    ("food_index", "IMF 食品价格指数", "agri", "PFOODINDEXM", "2016=100", "M"),
    # fx
    ("usd_broad", "美元广义指数", "fx", "DTWEXBGS", "指数", "D"),
    # housing
    ("us_case_shiller", "美国 Case-Shiller 房价", "housing", "CSUSHPINSA", "2000=100", "M"),
]

BIS_HOUSING = {
    "US": "美国", "CN": "中国", "JP": "日本", "GB": "英国", "DE": "德国", "FR": "法国",
    "CA": "加拿大", "AU": "澳大利亚", "KR": "韩国", "IN": "印度", "HK": "中国香港", "ES": "西班牙",
}

# Daily metals: Yahoo futures for backfill when reachable, gold-api spot appended daily otherwise.
METALS = [
    ("gold", "黄金", "GC=F", "XAU", "美元/盎司"),
    ("silver", "白银", "SI=F", "XAG", "美元/盎司"),
    ("platinum", "铂金", "PL=F", "XPT", "美元/盎司"),
]

# Daily futures from Yahoo (accumulated, so a blocked day only means a missing point).
YAHOO_FUTURES = [
    ("copper_fut", "铜期货 (COMEX)", "metals", "HG=F", "美元/磅"),
    ("wheat_fut", "小麦期货 (CBOT)", "agri", "ZW=F", "美分/蒲式耳"),
    ("corn_fut", "玉米期货 (CBOT)", "agri", "ZC=F", "美分/蒲式耳"),
    ("soy_fut", "大豆期货 (CBOT)", "agri", "ZS=F", "美分/蒲式耳"),
    ("rice_fut", "糙米期货 (CBOT)", "agri", "ZR=F", "美元/英担"),
    ("coffee_fut", "咖啡期货 (ICE)", "agri", "KC=F", "美分/磅"),
    ("sugar_fut", "原糖期货 (ICE)", "agri", "SB=F", "美分/磅"),
    ("cocoa_fut", "可可期货 (ICE)", "agri", "CC=F", "美元/吨"),
    ("cotton_fut", "棉花期货 (ICE)", "agri", "CT=F", "美分/磅"),
    ("hogs_fut", "瘦肉猪期货 (CME)", "agri", "HE=F", "美分/磅"),
    ("cattle_fut", "活牛期货 (CME)", "agri", "LE=F", "美分/磅"),
]

FX_SYMBOLS = {
    "CNY": "人民币", "EUR": "欧元", "JPY": "日元", "GBP": "英镑", "INR": "印度卢比",
    "BRL": "巴西雷亚尔", "TRY": "土耳其里拉", "KRW": "韩元", "MXN": "墨西哥比索",
}

OECD_COUNTRIES = {
    "USA": "美国", "CHN": "中国", "JPN": "日本", "DEU": "德国", "GBR": "英国", "FRA": "法国",
    "IND": "印度", "BRA": "巴西", "KOR": "韩国", "TUR": "土耳其", "MEX": "墨西哥", "ARG": "阿根廷",
}

START = "2000-01-01"
