"""
tools.py — Agent B 的底层工具函数 / Low-level tool functions for Agent B

[ZH] 包含三个工具：薪资解析、城市名清洗、生活成本查询（内置数据）
[EN] Contains three tools: salary parsing, city cleaning, cost of living lookup (built-in data)
"""

import re


# ============================================================
# [ZH] 工具 1：薪资字符串解析器
# [EN] Tool 1: Salary String Parser
# ============================================================

# [ZH] 只认 "$40/hr"、"$80k - $100k" 这样的：一个数或一个区间，加上周期。
#      还有别的数字，或者数目说不通，就不猜，用市场平均。
# [EN] Reads text like "$40/hr" or "$80k - $100k": one amount or one range, and its period.
#      If there is any other number, or the amount is unlikely, the market average is used instead.
_NUM = r"\d+(?:,\d{3})*(?:\.\d+)?"
_PER = (r"\s*(?:(?:/|\bper\b|\ban?\b)\s*(?:h|hr|hour|wk|week|mo|month|yr|year|annum)s?\b"
        r"|\(?(?:hourly|weekly|monthly|annual|annually|yearly)\b)")
_PAY = re.compile(
    rf"(?P<before>\D*)(?P<low>{_NUM})(?:\s*(?P<k1>k\b))?\+?(?P<per1>{_PER})?[.)]*"
    rf"(?:\s*(?:[-–—]|to\b)\s*\$?\s*(?P<high>{_NUM})(?:\s*(?P<k2>k\b))?\+?(?P<per2>{_PER})?)?(?P<after>\D*)")
# "Hourly rate: $30"
_LABEL = re.compile(r"(?<![\w-])(hourly|weekly|monthly|annual|yearly)"
                    r"(?:\s+(?:base|gross|pay|salary|wage|rate|stipend|range))*\s*:?\s*\$?\s*$")
# [ZH] 类型、一年几次、说得通的最低和最高
# [EN] Type, payments per year, lowest and highest likely amount
_PERIODS = {
    "h": ("hourly", 40 * 52, 7, 300),
    "w": ("weekly", 52, 200, 10_000),
    "m": ("monthly", 12, 500, 30_000),
    "y": ("annual", 1, 20_000, 1_000_000),
}


def _number(digits: str, thousands: bool) -> float:
    n = float(digits.replace(",", ""))
    return n * 1000 if thousands and n < 1000 else n


def parse_salary(estimated_salary: str) -> dict:
    """
    [ZH] 按薪资周期换算月薪 / [EN] Convert pay periods to monthly amounts:
      - 时薪 Hourly:  "$30 - $35/hr"   → × 40 × 52 ÷ 12
      - 周薪 Weekly:  "$900/week"      → × 52 ÷ 12
      - 月薪 Monthly: "$5,000/month"   → 不变 / unchanged
      - 年薪 Annual:  "$80k - $100k"   → ÷ 12
      - 无数据 None:  "Not Specified"  → 返回 None / Returns None
    """
    unknown = {"min": None, "max": None, "type": "not_specified"}
    text = re.sub(r"\busd?(?![a-z])", " ", (estimated_salary or "").lower()).strip()
    if not text or "not specified" in text:
        return {**unknown, "note": "Salary not specified. Using market average."}
    pay = _PAY.fullmatch(text)
    if not pay:
        return unknown

    low = _number(pay["low"], pay["k1"] or pay["k2"])  # "$80-100k"
    high = _number(pay["high"], pay["k2"]) if pay["high"] else low
    if pay["high"] and not pay["per2"]:
        # [ZH] "$25/hr - 40 hrs/week" 里的 40 不是薪水 / [EN] The 40 in "$25/hr - 40 hrs/week" is not pay
        if pay["per1"] or high < 1000 and re.match(r"\s*[a-z%]", pay["after"]):
            return unknown
    if not pay["per1"] and not pay["per2"] and re.match(r"\s*(?:/|(?:per|an?|for)\b)", pay["after"]):
        return unknown  # "$300/day"

    label = _LABEL.search(pay["before"])
    # [ZH] 最后一个词的头一个字母就够分 / [EN] The first letter of the last word tells the periods apart
    kinds = {re.findall(r"[a-z]+", p)[-1][0].replace("a", "y")
             for p in (label and label[1], pay["per1"], pay["per2"]) if p} or {"y"}
    if len(kinds) != 1:
        return unknown
    salary_type, per_year, lowest, highest = _PERIODS[kinds.pop()]
    if not lowest <= low <= high <= highest:
        return unknown
    return {"min": round(low * per_year / 12), "max": round(high * per_year / 12), "type": salary_type}


# ============================================================
# [ZH] 工具 2：城市名称清洗器
# [EN] Tool 2: City Name Cleaner
# ============================================================

# [ZH] 兜底映射：小城市 → 最近大城市 / [EN] Fallback: small city → nearest big city
FALLBACK_CITIES = {
    "providence":   "Boston",
    "cambridge":    "Boston",
    "somerville":   "Boston",
    "worcester":    "Boston",
    "newark":       "New York",
    "jersey city":  "New York",
    "brooklyn":     "New York",
    "queens":       "New York",
    "long beach":   "Los Angeles",
    "anaheim":      "Los Angeles",
    "san jose":     "San Francisco",
    "oakland":      "San Francisco",
    "berkeley":     "San Francisco",
    "palo alto":    "San Francisco",
    "henderson":    "Las Vegas",
    "mountain view": "San Francisco",
    "default":      "Boston",
}


CITY_ALIASES = {
    "nyc": "New York",
    "new york city": "New York",
    "san francisco bay": "San Francisco",
    "sf bay": "San Francisco",
    "bay": "San Francisco",  # "Bay Area"
    "sf": "San Francisco",
}

# [ZH] 每个内置城市所在的州 / [EN] The state of each built-in city
CITY_STATES = {
    "Boston": ("ma", "massachusetts"), "New York": ("ny", "new york"), "Los Angeles": ("ca", "california"),
    "Seattle": ("wa", "washington"), "San Francisco": ("ca", "california"), "Austin": ("tx", "texas"),
    "Chicago": ("il", "illinois"), "Denver": ("co", "colorado"), "Atlanta": ("ga", "georgia"),
    "Dallas": ("tx", "texas"), "Houston": ("tx", "texas"), "Miami": ("fl", "florida"),
    "Philadelphia": ("pa", "pennsylvania"), "Phoenix": ("az", "arizona"), "Portland": ("or", "oregon"),
    "Washington": ("dc", "district of columbia"), "Las Vegas": ("nv", "nevada"), "San Diego": ("ca", "california"),
    "Nashville": ("tn", "tennessee"), "Minneapolis": ("mn", "minnesota"),
}


def clean_city_name(location: str) -> str:
    """
    [ZH] 清洗城市名称，去掉 'Greater'、'Area'、州名和国名。别的州的同名城市不算，
         比如 Portland, ME 不是俄勒冈的 Portland
    [EN] Clean city name: remove 'Greater', 'Area', the state and the country. A city of the same
         name in another state does not count: Portland, ME is not Portland, OR
    """
    if not location:
        return "Boston"

    # [ZH] 去掉 "Hybrid"、"+2 others" 这类附注，留下州名
    # [EN] Drops notes like "Hybrid" and "+2 others", keeps the state
    place = re.sub(r"\b(?:hybrid|remote|on-?site|in-?person)\b|\+\s*\d+\s+(?:other|more)\w*", " ", location, flags=re.I)
    place = " ".join(re.sub(r"[()]", " ", place).split()).strip(" ,:;/|-")
    place = re.sub(r"[,\s]+(?:u\.?s\.?(?:a\.?)?|united states(?: of america)?)$", "", place, flags=re.I)
    place = re.sub(r"^greater\s+|\s+(?:metro(?:politan)?\s+)?area\b", "", place, flags=re.I)
    words = " ".join(re.sub(r"[,;/|]", " ", place.lower().replace(".", "")).split())

    known = {name.lower(): name for name in CITY_COST_DATA} | CITY_ALIASES
    for name, city in known.items():
        if re.fullmatch(rf"{name}(?: (?:{'|'.join(CITY_STATES[city])})\b.*)?", words):
            return city

    place = place or location.strip()
    city = place.split(",")[0].strip()
    short = re.sub(r"\s+[a-z]{2}$", "", city, flags=re.I)
    if short.lower() in FALLBACK_CITIES:
        return short
    return place if city.lower() in known else city


# ============================================================
# [ZH] 工具 3：生活成本查询（纯内置数据，无外部 API）
# [EN] Tool 3: Cost of Living Lookup (built-in data, no external API)
# ============================================================

# [ZH] 内置城市生活成本数据 / [EN] Built-in city cost data
# Source: Numbeo (2024 estimates) + Bureau of Labor Statistics
CITY_COST_DATA = {
    "Boston":         {"rent_min": 2000, "rent_max": 2800, "food": 600, "commute": 90,  "necessities": 200},
    "New York":       {"rent_min": 2800, "rent_max": 3800, "food": 700, "commute": 127, "necessities": 250},
    "Los Angeles":    {"rent_min": 2200, "rent_max": 3200, "food": 620, "commute": 150, "necessities": 220},
    "Seattle":        {"rent_min": 1900, "rent_max": 2700, "food": 580, "commute": 99,  "necessities": 200},
    "San Francisco":  {"rent_min": 2800, "rent_max": 3900, "food": 700, "commute": 98,  "necessities": 260},
    "Austin":         {"rent_min": 1600, "rent_max": 2300, "food": 520, "commute": 80,  "necessities": 180},
    "Chicago":        {"rent_min": 1700, "rent_max": 2400, "food": 540, "commute": 105, "necessities": 190},
    "Denver":         {"rent_min": 1700, "rent_max": 2300, "food": 530, "commute": 114, "necessities": 190},
    "Atlanta":        {"rent_min": 1500, "rent_max": 2100, "food": 500, "commute": 95,  "necessities": 170},
    "Dallas":         {"rent_min": 1500, "rent_max": 2100, "food": 510, "commute": 95,  "necessities": 180},
    "Houston":        {"rent_min": 1400, "rent_max": 2000, "food": 500, "commute": 85,  "necessities": 170},
    "Miami":          {"rent_min": 2100, "rent_max": 2900, "food": 580, "commute": 112, "necessities": 200},
    "Philadelphia":   {"rent_min": 1500, "rent_max": 2100, "food": 540, "commute": 96,  "necessities": 180},
    "Phoenix":        {"rent_min": 1400, "rent_max": 2000, "food": 490, "commute": 75,  "necessities": 170},
    "Portland":       {"rent_min": 1700, "rent_max": 2300, "food": 560, "commute": 100, "necessities": 190},
    "Washington":     {"rent_min": 2100, "rent_max": 2900, "food": 600, "commute": 134, "necessities": 210},
    "Las Vegas":      {"rent_min": 1400, "rent_max": 1900, "food": 470, "commute": 65,  "necessities": 160},
    "San Diego":      {"rent_min": 2100, "rent_max": 2900, "food": 590, "commute": 80,  "necessities": 210},
    "Nashville":      {"rent_min": 1500, "rent_max": 2100, "food": 510, "commute": 80,  "necessities": 175},
    "Minneapolis":    {"rent_min": 1500, "rent_max": 2100, "food": 510, "commute": 100, "necessities": 180},
}


def get_cost_of_living(city: str) -> dict:
    """
    [ZH] 查询城市生活成本（纯内置数据）。城市未知时回退到最近大城市。
    [EN] Look up cost of living (built-in data only). Falls back to nearest big city if unknown.
    """
    clean_city = clean_city_name(city)
    city_note = None

    if clean_city in CITY_COST_DATA:
        cost = CITY_COST_DATA[clean_city]
        source_city = clean_city
    else:
        # [ZH] 兜底：使用映射表或默认城市 / [EN] Fallback: mapping table or default
        fallback = FALLBACK_CITIES.get(clean_city.lower(), FALLBACK_CITIES["default"])
        cost = CITY_COST_DATA[fallback]
        city_note = f"No data found for {clean_city}. Showing {fallback} data instead."
        source_city = fallback

    return {
        "city": source_city,
        "rent_min": cost["rent_min"],
        "rent_max": cost["rent_max"],
        "food": cost["food"],
        "commute": cost["commute"],
        "necessities": cost["necessities"],
        "city_note": city_note,
        "source": "built-in data",
    }
