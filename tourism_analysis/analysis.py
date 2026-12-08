# -*- coding: utf-8 -*-
"""八个分析维度的计算逻辑（纯 Python + SQLite，不依赖 pandas）"""

import math
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "tourism.db")

PROV = "330000"

# 趋势分段：年份区间 + 说明
SEGMENTS = [
    (2015, 2019, "常态化增长期", "#8FB8DE"),
    (2020, 2022, "疫情冲击期", "#E8A87C"),
    (2023, 2025, "口径调整后恢复期", "#8FCFAE"),
]


def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


# ------------------------------------------------------------ 基础查询
def series(indicator, region=PROV):
    """返回 [(year, value, caliber)]"""
    with conn() as c:
        rows = c.execute(
            "SELECT year, value, caliber_code FROM tourism_data "
            "WHERE region_code=? AND indicator_code=? ORDER BY year",
            (region, indicator)).fetchall()
    return [(r["year"], r["value"], r["caliber_code"]) for r in rows]


def value_at(year, indicator, region=PROV):
    with conn() as c:
        r = c.execute(
            "SELECT value FROM tourism_data WHERE year=? AND region_code=? "
            "AND indicator_code=?", (year, region, indicator)).fetchone()
    return r["value"] if r else None


def cities():
    with conn() as c:
        rows = c.execute(
            "SELECT region_code, region_name FROM dict_region "
            "WHERE level=2 ORDER BY sort_no").fetchall()
    return [(r["region_code"], r["region_name"]) for r in rows]


def city_values(year, indicator):
    with conn() as c:
        rows = c.execute(
            "SELECT d.region_name, t.region_code, t.value FROM tourism_data t "
            "JOIN dict_region d ON d.region_code = t.region_code "
            "WHERE t.year=? AND t.indicator_code=? AND d.level=2 ORDER BY t.value DESC",
            (year, indicator)).fetchall()
    return [(r["region_name"], r["region_code"], r["value"] or 0) for r in rows]


def available_years():
    with conn() as c:
        rows = c.execute(
            "SELECT DISTINCT year FROM tourism_data ORDER BY year").fetchall()
    return [r["year"] for r in rows]


# ------------------------------------------------------------ 1 趋势分析
def dim_trend():
    cnt = series("tourist_cnt")
    inc = series("tourism_inc")
    years = [x[0] for x in cnt]
    return {
        "dimension": "趋势分析",
        "years": years,
        "tourist_cnt": [x[1] for x in cnt],
        "tourism_inc": [x[1] for x in inc],
        "calibers": [x[2] for x in cnt],
        "segments": [{"from": a, "to": b, "label": l, "color": col}
                     for a, b, l, col in SEGMENTS],
        "unit_cnt": "万人次",
        "unit_inc": "亿元",
    }


# ------------------------------------------------------------ 2 市域对比
def dim_compare(year=None):
    years = [y for y in available_years() if y >= 2019]
    year = year or (2024 if 2024 in years else years[-1])
    rows = city_values(year, "tourist_cnt")
    names = [r[0] for r in rows]
    cnt = [r[2] for r in rows]
    inc_map = {r[1]: r[2] for r in city_values(year, "tourism_inc")}
    inc = [inc_map.get(r[1], 0) for r in rows]
    return {
        "dimension": "市域对比",
        "year": year,
        "years": years,
        "cities": names,
        "codes": [r[1] for r in rows],
        "tourist_cnt": cnt,
        "tourism_inc": inc,
        # 地图用：[{name, value}]
        "map_data": [{"name": r[0], "value": r[2]} for r in rows],
        "map_data_inc": [{"name": r[0], "value": inc_map.get(r[1], 0)} for r in rows],
    }


# ------------------------------------------------------------ 3 结构分析
def dim_structure(year=None):
    years = [y for y in available_years() if y >= 2023]
    year = year or years[-1]
    total = value_at(year, "tourist_cnt") or 0
    overnight = value_at(year, "overnight_cnt") or 0
    rural = value_at(year, "rural_cnt") or 0
    inbound = value_at(year, "inbound_cnt") or 0
    day_trip = max(total - overnight, 0)

    inc_total = value_at(year, "tourism_inc") or 0
    inc_over = value_at(year, "overnight_inc") or 0

    city_over = city_values(year, "overnight_cnt") if year == 2024 else []
    return {
        "dimension": "结构分析",
        "year": year,
        "years": years,
        "overnight": round(overnight, 1),
        "day_trip": round(day_trip, 1),
        "rural": round(rural, 1),
        "inbound": round(inbound, 2),
        "inbound_share": round(inbound / total * 100, 3) if total else 0,
        "overnight_share": round(overnight / total * 100, 2) if total else 0,
        "rural_share": round(rural / total * 100, 2) if total else 0,
        "inc_over_share": round(inc_over / inc_total * 100, 2) if inc_total else 0,
        "city_overnight": [{"name": r[0], "value": r[2]} for r in city_over],
    }


# ------------------------------------------------------------ 4 增长分析
def _yoy(s):
    out = []
    for i in range(1, len(s)):
        prev = s[i - 1][1]
        cur = s[i][1]
        out.append((s[i][0], round((cur - prev) / prev * 100, 2) if prev else 0))
    return out


def dim_growth():
    cnt = series("tourist_cnt")
    inc = series("tourism_inc")
    yoy_cnt = _yoy(cnt)
    yoy_inc = _yoy(inc)

    def cagr(s, a, b):
        d = dict((y, v) for y, v, *_ in s)
        if a not in d or b not in d or d[a] <= 0:
            return None
        n = b - a
        return round(((d[b] / d[a]) ** (1 / n) - 1) * 100, 2)

    # 各市 2024 同比
    city_yoy = []
    for code, name in cities():
        v23 = value_at(2023, "tourist_cnt", code)
        v24 = value_at(2024, "tourist_cnt", code)
        if v23 and v24:
            city_yoy.append({"name": name, "value": round((v24 - v23) / v23 * 100, 2)})
    city_yoy.sort(key=lambda x: x["value"], reverse=True)

    return {
        "dimension": "增长分析",
        "years": [x[0] for x in yoy_cnt],
        "yoy_cnt": [x[1] for x in yoy_cnt],
        "yoy_inc": [x[1] for x in yoy_inc],
        "cagr_2015_2019": cagr(cnt, 2015, 2019),
        "cagr_2019_2024": cagr(cnt, 2019, 2024),
        "cagr_2023_2025": cagr(cnt, 2023, 2025),
        "city_yoy_2024": city_yoy,
    }


# ------------------------------------------------------------ 5 人均消费
def dim_per_capita(year=None):
    years = [y for y in available_years() if y >= 2023]
    year = year or (2024 if 2024 in years else years[-1])
    prov_inc = value_at(year, "tourism_inc") or 0
    prov_cnt = value_at(year, "tourist_cnt") or 0
    prov_avg = prov_inc * 10000 / prov_cnt if prov_cnt else 0

    pts = []
    for code, name in cities():
        c = value_at(year, "tourist_cnt", code) or 0
        i = value_at(year, "tourism_inc", code) or 0
        if c:
            pts.append({"name": name, "cnt": round(c, 1),
                        "per": round(i * 10000 / c, 1), "inc": round(i, 1)})
    pts.sort(key=lambda x: x["per"], reverse=True)
    return {
        "dimension": "人均消费",
        "year": year,
        "years": years,
        "prov_avg": round(prov_avg, 1),
        "points": pts,
        "max": max([p["per"] for p in pts], default=0),
        "min": min([p["per"] for p in pts], default=0),
    }


# ------------------------------------------------------------ 6 区域集聚
def dim_agglomeration(year=None):
    years = [y for y in available_years() if y >= 2023]
    year = year or (2024 if 2024 in years else years[-1])
    rows = city_values(year, "tourist_cnt")
    total = sum(r[2] for r in rows) or 1
    shares = [{"name": r[0], "value": round(r[2] / total * 100, 2),
               "raw": round(r[2], 1)} for r in rows]
    cr3 = round(sum(s["value"] for s in shares[:3]), 2)
    cr5 = round(sum(s["value"] for s in shares[:5]), 2)
    hhi = round(sum((s["value"] / 100) ** 2 for s in shares) * 10000, 1)

    # 位序变化 2019 -> 2024
    r19 = {r[0]: i + 1 for i, r in enumerate(city_values(2019, "tourist_cnt"))}
    r24 = {r[0]: i + 1 for i, r in enumerate(rows)}
    rank_change = [{"name": k, "from": r19.get(k), "to": r24.get(k),
                    "delta": (r19.get(k, 0) - r24.get(k, 0))} for k in r24]

    return {
        "dimension": "区域集聚",
        "year": year,
        "years": years,
        "shares": shares,
        "cr3": cr3,
        "cr5": cr5,
        "hhi": hhi,
        "rank_change": rank_change,
    }


# ------------------------------------------------------------ 7 供给分析
def dim_supply(year=2024):
    rows = []
    inc_map = {r[1]: r[2] for r in city_values(year, "tourism_inc")}
    for code, name in cities():
        rows.append({
            "name": name,
            "hotel": value_at(year, "hotel_star", code) or 0,
            "scenic": value_at(year, "scenic_a", code) or 0,
            "inc": round(inc_map.get(code, 0), 1),
        })
    rows.sort(key=lambda x: x["inc"], reverse=True)
    return {
        "dimension": "供给分析",
        "year": year,
        "rows": rows,
        "prov_hotel": value_at(year, "hotel_star") or 0,
        "prov_scenic": value_at(year, "scenic_a") or 0,
    }


# ------------------------------------------------------------ 8 相关性
def _pearson(xs, ys):
    n = len(xs)
    if n < 2:
        return 0
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return round(num / (dx * dy), 4) if dx and dy else 0


def dim_correlation(year=2024):
    names = ["旅游收入", "旅游人数", "GDP", "常住人口", "星级饭店", "A级景区"]
    codes = ["tourism_inc", "tourist_cnt", "gdp", "population", "hotel_star", "scenic_a"]
    data = {}
    for code, label in zip(codes, names):
        data[label] = {r[1]: r[2] for r in city_values(year, code)}

    matrix = []
    for a in names:
        row = []
        for b in names:
            xs, ys = [], []
            for code, _ in cities():
                va, vb = data[a].get(code), data[b].get(code)
                if va is not None and vb is not None:
                    xs.append(va)
                    ys.append(vb)
            row.append(_pearson(xs, ys))
        matrix.append(row)

    return {
        "dimension": "相关性分析",
        "year": year,
        "labels": names,
        "matrix": matrix,
        "note": "以 11 个设区市 2024 年截面数据计算 Pearson 相关系数",
    }


# ------------------------------------------------------------ 汇总
def dimension_summary(year=None):
    """用于大屏 KPI 与报表"""
    year = year or 2024
    cnt = value_at(year, "tourist_cnt") or 0
    inc = value_at(year, "tourism_inc") or 0
    prev_cnt = value_at(year - 1, "tourist_cnt") or 0
    prev_inc = value_at(year - 1, "tourism_inc") or 0
    per = round(inc * 10000 / cnt, 1) if cnt else 0
    return {
        "year": year,
        "tourist_cnt": round(cnt, 1),
        "tourism_inc": round(inc, 1),
        "per_capita": per,
        "cnt_yoy": round((cnt - prev_cnt) / prev_cnt * 100, 2) if prev_cnt else 0,
        "inc_yoy": round((inc - prev_inc) / prev_inc * 100, 2) if prev_inc else 0,
        "caliber": "CAL_NEW" if year >= 2023 else "CAL_OLD",
    }


def all_dimensions(year=None):
    return {
        "trend": dim_trend(),
        "compare": dim_compare(year),
        "structure": dim_structure(year),
        "growth": dim_growth(),
        "per_capita": dim_per_capita(year),
        "agglomeration": dim_agglomeration(year),
        "supply": dim_supply(year or 2024),
        "correlation": dim_correlation(year or 2024),
        "summary": dimension_summary(year),
    }


if __name__ == "__main__":
    import json
    d = all_dimensions(2024)
    for k, v in d.items():
        if isinstance(v, dict):
            print(f"--- {k}: {v.get('dimension', '')}")
    print("趋势年份:", d["trend"]["years"])
    print("人均消费(全省):", d["per_capita"]["prov_avg"])
    print("CR3:", d["agglomeration"]["cr3"], "HHI:", d["agglomeration"]["hhi"])
    print("CAGR:", d["growth"]["cagr_2015_2019"], d["growth"]["cagr_2023_2025"])
