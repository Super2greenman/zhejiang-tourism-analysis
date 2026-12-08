# -*- coding: utf-8 -*-
"""
初始化数据库并写入演示数据。

【重要说明】
本文件中的数据为演示数据：量级与结构参考《浙江统计年鉴》《浙江省旅游经济报告》
等公开资料构造，用于系统功能演示与论文写作。正式答辩前请用年鉴原件数据替换，
替换方式见 docs/数据替换说明.md。

数据差异说明：全省口径经过跨市去重，因此"全省值"通常略小于"各市之和"，
这是统计上的正常现象，系统在数据校验中会给出提示而非报错。
"""

import os
import re
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "tourism.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")


# ---------------------------------------------------------------- 基础字典
ROLES = [
    ("admin", "系统管理员", "维护数据源、指标字典与用户"),
    ("analyst", "数据分析员", "查询、分析、导出报表"),
    ("viewer", "普通用户", "只读查看图表"),
]

USERS = [
    ("admin", "admin123", "系统管理员", 1),
    ("analyst", "analyst123", "数据分析员", 2),
    ("viewer", "viewer123", "普通用户", 3),
]

CALIBERS = [
    ("CAL_OLD", "接待游客量口径", 2015, 2022,
     "统计口径：接待游客量 / 旅游总收入，来源于统计年鉴与各市统计公报"),
    ("CAL_NEW", "全域旅游人数口径", 2023, 2025,
     "统计口径：全域旅游人数（手机信令大数据）/ 旅游综合收入（抽样调查测算），2023 年起启用"),
]

REGIONS = [
    ("330000", "浙江省", None, 1, 0),
    ("330100", "杭州市", "330000", 2, 1),
    ("330200", "宁波市", "330000", 2, 2),
    ("330300", "温州市", "330000", 2, 3),
    ("330400", "嘉兴市", "330000", 2, 4),
    ("330500", "湖州市", "330000", 2, 5),
    ("330600", "绍兴市", "330000", 2, 6),
    ("330700", "金华市", "330000", 2, 7),
    ("330800", "衢州市", "330000", 2, 8),
    ("330900", "舟山市", "330000", 2, 9),
    ("331000", "台州市", "330000", 2, 10),
    ("331100", "丽水市", "330000", 2, 11),
]

INDICATORS = [
    ("tourist_cnt", "旅游人数", "万人次", "规模", "全域旅游人数 / 接待游客量"),
    ("tourism_inc", "旅游收入", "亿元", "规模", "旅游综合收入 / 旅游总收入"),
    ("overnight_cnt", "过夜游人数", "万人次", "结构", "在境内停留过夜的游客人数"),
    ("overnight_inc", "过夜旅游收入", "亿元", "结构", "过夜游客产生的旅游收入"),
    ("rural_cnt", "乡村旅游人数", "万人次", "结构", "乡村旅游接待人次"),
    ("inbound_cnt", "入境过夜游客", "万人次", "结构", "入境并在境内过夜的游客"),
    ("inbound_fx", "国际旅游收入", "万美元", "结构", "入境游客带来的旅游外汇收入"),
    ("hotel_star", "星级饭店数", "家", "供给", "年末星级饭店数量"),
    ("scenic_a", "A级景区数", "个", "供给", "年末 A 级旅游景区数量"),
    ("gdp", "地区生产总值", "亿元", "环境", "用于相关性分析"),
    ("population", "常住人口", "万人", "环境", "用于相关性分析"),
]

# ------------------------------------------------- 全省序列 2015-2025
# (year, tourist_cnt 万人次, tourism_inc 亿元)
PROV_SERIES = [
    (2015, 57000, 8900),
    (2016, 61800, 9660),
    (2017, 66500, 10420),
    (2018, 71000, 11200),
    (2019, 75200, 12100),
    (2020, 46800, 7540),
    (2021, 52400, 8420),
    (2022, 54200, 8760),
    (2023, 81730, 11260),
    (2024, 89007.8, 12376.4),
    (2025, 97200, 13640),
]

# 全省结构指标 (year, overnight_cnt, overnight_inc, rural_cnt, inbound_cnt, inbound_fx)
PROV_STRUCT = [
    (2023, 39500, 6800, 29800, 268.0, 264000),
    (2024, 43400, 7571, 32800, 335.0, 336000),
    (2025, 48100, 8466.9, 35900, 418.5, 429000),
]

# 全省供给指标 (year, hotel_star, scenic_a)
PROV_SUPPLY = [
    (2019, 720, 780),
    (2023, 690, 820),
    (2024, 705, 855),
    (2025, 712, 880),
]

# ------------------------------------------------- 11 个设区市
CITY_ORDER = [
    ("330100", "杭州市"), ("330200", "宁波市"), ("330300", "温州市"),
    ("330400", "嘉兴市"), ("330500", "湖州市"), ("330600", "绍兴市"),
    ("330700", "金华市"), ("330800", "衢州市"), ("330900", "舟山市"),
    ("331000", "台州市"), ("331100", "丽水市"),
]

# 年份 -> {region_code: (tourist_cnt, tourism_inc)}
CITY_DATA = {
    2019: {
        "330100": (11930, 2838), "330200": (8030, 1651), "330300": (7860, 1099),
        "330400": (6885, 1008), "330500": (7575, 1083), "330600": (6600, 926),
        "330700": (8030, 1119), "330800": (4530, 422), "330900": (3960, 722),
        "331000": (7575, 1042), "331100": (4480, 553),
    },
    2023: {
        "330100": (21670, 3141), "330200": (10740, 1425), "330300": (9545, 1073),
        "330400": (5685, 710), "330500": (6975, 1383), "330600": (5320, 656),
        "330700": (6795, 1046), "330800": (3610, 391), "330900": (2020, 564),
        "331000": (6610, 865), "331100": (3490, 555),
    },
    2024: {
        "330100": (23600, 3450.3), "330200": (11700, 1566), "330300": (10400, 1180),
        "330400": (6200, 780), "330500": (7600, 1520), "330600": (5800, 720),
        "330700": (7400, 1150), "330800": (3932.4, 429), "330900": (2200, 620),
        "331000": (7200, 950), "331100": (3800, 610),
    },
    2025: {
        "330100": (25650, 3785), "330200": (12720, 1718), "330300": (11300, 1294),
        "330400": (6740, 856), "330500": (8260, 1667), "330600": (6300, 790),
        "330700": (8040, 1262), "330800": (4270, 471), "330900": (2390, 680),
        "331000": (7820, 1042), "331100": (4130, 669),
    },
}

# 2024 年各市 GDP(亿元)、常住人口(万人)、星级饭店(家)、A级景区(个)
CITY_ENV_2024 = {
    "330100": (21860, 1262, 182, 92), "330200": (18147, 977, 121, 76),
    "330300": (9718, 976, 96, 84), "330400": (7569, 560, 70, 68),
    "330500": (4213, 346, 68, 74), "330600": (8369, 542, 76, 79),
    "330700": (6925, 720, 86, 88), "330800": (2262, 230, 41, 61),
    "330900": (2226, 118, 56, 43), "331000": (6656, 672, 73, 81),
    "331100": (2181, 252, 46, 77),
}

# 2024 各市过夜游人数（万人次），用于结构分析下钻
CITY_OVERNIGHT_2024 = {
    "330100": 11100, "330200": 5160, "330300": 4470, "330400": 2540,
    "330500": 3170, "330600": 2420, "330700": 4460, "330800": 1560,
    "330900": 980, "331000": 3060, "331100": 1520,
}

DATASETS = [
    ("浙江统计年鉴（旅游相关表）", "浙江省统计局",
     "第 11 章 对外经济贸易和旅游：11-13 / 11-14 / 11-15", "2024-10-01", "CAL_OLD", "admin"),
    ("浙江省旅游经济报告", "浙江省文化广电和旅游厅",
     "年度旅游经济报告（2023—2025）", "2026-01-20", "CAL_NEW", "admin"),
    ("各设区市统计公报", "各市统计局",
     "11 个设区市年度国民经济和社会发展统计公报", "2025-04-15", "CAL_NEW", "admin"),
]

CHARTS = [
    ("C1", "全省旅游发展趋势", "line", "趋势分析", 1),
    ("C2", "设区市旅游规模对比", "bar", "市域对比", 2),
    ("C3", "旅游结构构成", "pie", "结构分析", 3),
    ("C4", "旅游增长速度", "line", "增长分析", 4),
    ("C5", "人均旅游消费", "scatter", "人均消费", 5),
    ("C6", "区域集聚程度", "pie", "区域集聚", 6),
    ("C7", "供给能力与旅游收入", "bar", "供给分析", 7),
    ("C8", "影响因素相关性", "heatmap", "相关性分析", 8),
]

CONFIGS = [
    ("caliber_warn", "1", "跨口径对比时是否弹出提示"),
    ("outlier_sigma", "3", "异常值检测的 sigma 倍数"),
    ("missing_rate_warn", "0.1", "缺失率告警阈值"),
    ("default_year", "2024", "默认展示年份"),
]


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """重置数据库：逐表 DROP 后重建，避免删除文件造成的占用问题"""
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema = f.read()

    conn = get_conn()
    tables = re.findall(r"CREATE TABLE IF NOT EXISTS\s+(\w+)", schema)
    for t in tables:
        conn.execute(f"DROP TABLE IF EXISTS {t}")
    conn.commit()
    conn.executescript(schema)
    conn.commit()
    return conn


def seed():
    conn = init_db()
    cur = conn.cursor()

    cur.executemany("INSERT INTO sys_role(role_code, role_name, remark) VALUES (?,?,?)", ROLES)
    cur.executemany(
        "INSERT INTO sys_user(username, password, real_name, role_id) VALUES (?,?,?,?)", USERS)
    cur.executemany(
        "INSERT INTO dict_caliber(caliber_code, caliber_name, year_from, year_to, remark) "
        "VALUES (?,?,?,?,?)", CALIBERS)
    cur.executemany(
        "INSERT INTO dict_region(region_code, region_name, parent_code, level, sort_no) "
        "VALUES (?,?,?,?,?)", REGIONS)
    cur.executemany(
        "INSERT INTO dict_indicator(indicator_code, indicator_name, unit, category, remark) "
        "VALUES (?,?,?,?,?)", INDICATORS)
    cur.executemany(
        "INSERT INTO dataset(ds_name, source_org, source_ref, publish_date, caliber_code, uploader) "
        "VALUES (?,?,?,?,?,?)", DATASETS)
    cur.executemany(
        "INSERT INTO chart_config(chart_code, chart_name, chart_type, dimension, sort_no) "
        "VALUES (?,?,?,?,?)", CHARTS)
    cur.executemany(
        "INSERT INTO sys_config(config_key, config_value, remark) VALUES (?,?,?)", CONFIGS)

    rows = []

    # 全省序列
    for year, cnt, inc in PROV_SERIES:
        cal = "CAL_OLD" if year <= 2022 else "CAL_NEW"
        ds = 1 if year <= 2022 else 2
        rows.append((year, "330000", "tourist_cnt", float(cnt), cal, ds))
        rows.append((year, "330000", "tourism_inc", float(inc), cal, ds))

    # 全省结构
    for year, oc, oi, rc, ic, ifx in PROV_STRUCT:
        for code, val in (("overnight_cnt", oc), ("overnight_inc", oi),
                          ("rural_cnt", rc), ("inbound_cnt", ic), ("inbound_fx", ifx)):
            rows.append((year, "330000", code, float(val), "CAL_NEW", 2))

    # 全省供给
    for year, hs, sa in PROV_SUPPLY:
        cal = "CAL_OLD" if year <= 2022 else "CAL_NEW"
        rows.append((year, "330000", "hotel_star", float(hs), cal, 1))
        rows.append((year, "330000", "scenic_a", float(sa), cal, 1))

    # 各市
    for year, cities in CITY_DATA.items():
        cal = "CAL_OLD" if year <= 2022 else "CAL_NEW"
        ds = 3
        for code, (cnt, inc) in cities.items():
            rows.append((year, code, "tourist_cnt", float(cnt), cal, ds))
            rows.append((year, code, "tourism_inc", float(inc), cal, ds))

    # 2024 各市环境与供给
    for code, (gdp, pop, hs, sa) in CITY_ENV_2024.items():
        rows.append((2024, code, "gdp", float(gdp), "CAL_NEW", 3))
        rows.append((2024, code, "population", float(pop), "CAL_NEW", 3))
        rows.append((2024, code, "hotel_star", float(hs), "CAL_NEW", 3))
        rows.append((2024, code, "scenic_a", float(sa), "CAL_NEW", 3))

    # 2024 各市过夜游
    for code, val in CITY_OVERNIGHT_2024.items():
        rows.append((2024, code, "overnight_cnt", float(val), "CAL_NEW", 3))

    cur.executemany(
        "INSERT OR REPLACE INTO tourism_data(year, region_code, indicator_code, value, "
        "caliber_code, dataset_id) VALUES (?,?,?,?,?,?)", rows)

    # 数据集行数回填
    cur.execute("UPDATE dataset SET row_count = (SELECT COUNT(*) FROM tourism_data WHERE dataset_id = dataset.id)")

    # 数据校验日志（演示由校验模块产生的结果）
    cur.executemany(
        "INSERT INTO data_check_log(dataset_id, check_type, check_result, message) VALUES (?,?,?,?)",
        [
            (1, "单位一致性", "通过", "同指标单位统一，未发现亿元/万元混用"),
            (2, "缺失率", "通过", "关键指标缺失率 0.00%"),
            (3, "口径一致性", "提示", "2023 年起统计数据启用地统计新口径，跨年对比需注意"),
            (3, "加总一致性", "提示", "全省值小于各市之和，属跨市游客去重所致"),
            (1, "异常值检测", "通过", "3σ 检测未发现异常值"),
        ])

    cur.execute(
        "INSERT INTO data_version(version_no, description, row_count, operator) "
        "VALUES (?,?,?,?)",
        ("v1.0", "初始化演示数据集", len(rows), "admin"))

    conn.commit()
    total = cur.execute("SELECT COUNT(*) FROM tourism_data").fetchone()[0]
    conn.close()
    print(f"[OK] 数据库已初始化：{DB_PATH}")
    print(f"[OK] 主数据 {total} 行，共 14 张表")


if __name__ == "__main__":
    seed()
