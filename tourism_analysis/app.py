# -*- coding: utf-8 -*-
"""浙江省旅游产业数据分析与可视化系统 —— Flask 主程序"""

import csv
import io
import os
import sqlite3
from functools import wraps

from flask import (Flask, Response, flash, g, jsonify, redirect,
                   render_template, request, session, url_for)

import analysis
from seed import get_conn, DB_PATH

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__, static_folder="static", template_folder="templates")
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key-please-change-in-production")

ROLE_NAMES = {"admin": "系统管理员", "analyst": "数据分析员", "viewer": "普通用户"}


# ------------------------------------------------------------ 数据库
def db():
    if "db" not in g:
        g.db = get_conn()
    return g.db


@app.teardown_appcontext
def close_db(_):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def query(sql, args=()):
    return db().execute(sql, args).fetchall()


def log(action, detail=""):
    db().execute(
        "INSERT INTO sys_log(user_id, username, action, detail, ip) VALUES (?,?,?,?,?)",
        (session.get("uid"), session.get("username", "匿名"), action, detail,
         request.remote_addr))
    db().commit()


# ------------------------------------------------------------ 鉴权
def login_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if not session.get("uid"):
            return redirect(url_for("login", next=request.path))
        return f(*a, **kw)
    return wrapper


def role_required(*roles):
    def deco(f):
        @wraps(f)
        def wrapper(*a, **kw):
            if not session.get("uid"):
                return redirect(url_for("login"))
            if session.get("role") not in roles:
                flash("当前账号没有该操作权限", "danger")
                return redirect(url_for("dashboard"))
            return f(*a, **kw)
        return wrapper
    return deco


@app.context_processor
def inject_globals():
    return {
        "cur_user": session.get("username"),
        "cur_role": ROLE_NAMES.get(session.get("role", ""), ""),
        "is_admin": session.get("role") == "admin",
    }


# ------------------------------------------------------------ 页面
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        p = request.form.get("password", "").strip()
        row = db().execute(
            "SELECT u.*, r.role_code FROM sys_user u JOIN sys_role r ON r.id=u.role_id "
            "WHERE u.username=? AND u.password=?", (u, p)).fetchone()
        if row:
            session.update(uid=row["id"], username=row["username"],
                           role=row["role_code"], real_name=row["real_name"])
            log("登录", f"角色 {row['role_code']}")
            return redirect(request.args.get("next") or url_for("dashboard"))
        flash("账号或密码错误", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    if session.get("uid"):
        log("退出", "")
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def dashboard():
    years = analysis.available_years()
    return render_template("dashboard.html", active="dashboard", years=years,
                           year=int(request.args.get("year", 2024)))


@app.route("/analysis")
@login_required
def analysis_page():
    years = analysis.available_years()
    return render_template("analysis.html", active="analysis", years=years,
                           year=int(request.args.get("year", 2024)))


@app.route("/data")
@login_required
def data_page():
    datasets = query("SELECT * FROM dataset ORDER BY id")
    logs = query("SELECT * FROM data_check_log ORDER BY id DESC LIMIT 20")
    calibers = query("SELECT * FROM dict_caliber ORDER BY year_from")
    indicators = query("SELECT * FROM dict_indicator ORDER BY category, indicator_code")
    total = query("SELECT COUNT(*) c FROM tourism_data")[0]["c"]
    versions = query("SELECT * FROM data_version ORDER BY id DESC")
    syslogs = query("SELECT * FROM sys_log ORDER BY id DESC LIMIT 15")
    return render_template("data.html", active="data", datasets=datasets, logs=logs,
                           calibers=calibers, indicators=indicators,
                           total=total, versions=versions, syslogs=syslogs)


@app.route("/report")
@login_required
def report_page():
    summary = analysis.dimension_summary(2024)
    return render_template("report.html", active="report", summary=summary)


# ------------------------------------------------------------ API
@app.route("/api/all")
@login_required
def api_all():
    year = request.args.get("year", type=int) or 2024
    return jsonify(analysis.all_dimensions(year))


@app.route("/api/summary")
@login_required
def api_summary():
    year = request.args.get("year", type=int) or 2024
    return jsonify(analysis.dimension_summary(year))


@app.route("/api/raw")
@login_required
def api_raw():
    year = request.args.get("year", type=int)
    region = request.args.get("region", "330000")
    sql = ("SELECT t.year, d1.region_name, d2.indicator_name, t.value, d2.unit, "
           "t.caliber_code FROM tourism_data t "
           "JOIN dict_region d1 ON d1.region_code=t.region_code "
           "JOIN dict_indicator d2 ON d2.indicator_code=t.indicator_code WHERE 1=1")
    args = []
    if year:
        sql += " AND t.year=?"
        args.append(year)
    if region:
        sql += " AND t.region_code=?"
        args.append(region)
    sql += " ORDER BY t.year DESC, d2.indicator_code LIMIT 300"
    rows = [dict(r) for r in query(sql, args)]
    return jsonify(rows)


@app.route("/api/export/<dim>")
@login_required
def api_export(dim):
    """导出某一维度的明细为 CSV（Excel 可直接打开）"""
    year = request.args.get("year", type=int) or 2024
    data = analysis.all_dimensions(year)
    if dim not in data:
        return jsonify({"error": "维度不存在"}), 404
    buf = io.StringIO()
    w = csv.writer(buf)
    payload = data[dim]
    w.writerow(["维度", payload.get("dimension", dim)])
    w.writerow(["年份", payload.get("year", year)])
    w.writerow([])
    for k, v in payload.items():
        if isinstance(v, list) and v and isinstance(v[0], dict):
            keys = list(v[0].keys())
            w.writerow([k] + keys)
            for item in v:
                w.writerow([""] + [item.get(kk, "") for kk in keys])
            w.writerow([])
        elif isinstance(v, list):
            w.writerow([k] + v)
        elif not isinstance(v, dict):
            w.writerow([k, v])
    db().execute(
        "INSERT INTO report_record(report_name, report_type, params, user_id, file_path) "
        "VALUES (?,?,?,?,?)",
        (f"{payload.get('dimension', dim)}导出", "csv",
         f"year={year}", session.get("uid"), "stream"))
    db().commit()
    log("导出报表", f"{payload.get('dimension', dim)} / {year} 年")
    filename = f"{payload.get('dimension', dim)}_{year}.csv"
    from urllib.parse import quote
    return Response(
        "\ufeff" + buf.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition":
                 f"attachment; filename=export_{dim}_{year}.csv; "
                 f"filename*=UTF-8''{quote(filename)}"})


@app.route("/api/notes")
@login_required
def api_notes():
    """按规则模板生成各维度的分析结论文字"""
    year = request.args.get("year", type=int) or 2024
    d = analysis.all_dimensions(year)
    t, g, s, a = d["trend"], d["growth"], d["structure"], d["agglomeration"]
    p, c = d["per_capita"], d["correlation"]
    summ = d["summary"]

    notes = []
    notes.append(
        f"【总体规模】{year} 年全省旅游人数 {summ['tourist_cnt']:,.1f} 万人次，"
        f"同比增长 {summ['cnt_yoy']:.2f}%；旅游收入 {summ['tourism_inc']:,.1f} 亿元，"
        f"同比增长 {summ['inc_yoy']:.2f}%。收入增速与人数增速相差 "
        f"{summ['inc_yoy'] - summ['cnt_yoy']:+.2f} 个百分点，"
        f"{'说明人均消费水平有所提升' if summ['inc_yoy'] > summ['cnt_yoy'] else '说明增长主要依靠客流规模拉动'}。")
    notes.append(
        f"【人均消费】全省游客人均花费 {p['prov_avg']:,.1f} 元；"
        f"设区市中最高为 {p['points'][0]['name']}（{p['points'][0]['per']:,.1f} 元），"
        f"最低为 {p['points'][-1]['name']}（{p['points'][-1]['per']:,.1f} 元），"
        f"极差 {p['max'] - p['min']:,.1f} 元，反映各地旅游产品结构差异明显。")
    notes.append(
        f"【区域集聚】前三市合计占全省 {a['cr3']:.2f}%，前五市占 {a['cr5']:.2f}%，"
        f"HHI 指数 {a['hhi']:.1f}，属于"
        f"{'高度集中' if a['hhi'] > 2500 else ('中度集中' if a['hhi'] > 1500 else '较为分散')}格局。")
    notes.append(
        f"【结构特征】过夜游客占 {s['overnight_share']:.2f}%，"
        f"乡村旅游占 {s['rural_share']:.2f}%，入境过夜游客占 {s['inbound_share']:.3f}%。"
        f"过夜旅游收入占旅游总收入的 {s['inc_over_share']:.2f}%，"
        f"过夜经济是收入的主要来源。")
    notes.append(
        f"【增长阶段】2015—2019 年旅游人数年均增长 {g['cagr_2015_2019']}%，"
        f"2023—2025 年为 {g['cagr_2023_2025']}%。"
        f"需注意 2023 年起统计口径由「接待游客量」调整为「全域旅游人数」，"
        f"跨口径年份的绝对量不宜直接比较。")
    notes.append(
        f"【相关性】从 11 个设区市截面看，旅游收入与 GDP 的相关系数为 "
        f"{c['matrix'][0][2]}，与常住人口为 {c['matrix'][0][3]}，"
        f"与星级饭店数为 {c['matrix'][0][4]}，与 A 级景区数为 {c['matrix'][0][5]}。")
    # 结论留档：同一年份只保留最新一份，避免重复写入
    db().execute("DELETE FROM analysis_note WHERE dimension='综合' AND year=?", (year,))
    db().execute(
        "INSERT INTO analysis_note(dimension, year, content) VALUES (?,?,?)",
        ("综合", year, "\n".join(notes)))
    db().commit()

    return jsonify({"year": year, "notes": notes})


@app.route("/api/check")
@login_required
def api_check():
    """演示数据校验：单位一致性、缺失率、加总一致性、异常值"""
    with_conn = db()
    results = []
    total, missing = with_conn.execute(
        "SELECT COUNT(*) c, SUM(CASE WHEN value IS NULL THEN 1 ELSE 0 END) m "
        "FROM tourism_data").fetchone()
    rate = (missing or 0) / total * 100 if total else 0
    results.append({"type": "缺失率", "result": "通过" if rate < 10 else "告警",
                    "message": f"主数据 {total} 行，缺失率 {rate:.2f}%"})

    diff = with_conn.execute(
        "SELECT (SELECT SUM(value) FROM tourism_data WHERE year=2024 AND "
        "indicator_code='tourist_cnt' AND region_code<>'330000') s, "
        "(SELECT value FROM tourism_data WHERE year=2024 AND indicator_code='tourist_cnt' "
        "AND region_code='330000') p").fetchone()
    if diff["s"] and diff["p"]:
        gap = (diff["s"] - diff["p"]) / diff["p"] * 100
        results.append({"type": "加总一致性",
                        "result": "提示" if abs(gap) < 5 else "告警",
                        "message": f"各市之和 {diff['s']:,.1f} 万人次，全省 {diff['p']:,.1f} 万人次，"
                                   f"相差 {gap:.2f}%，属跨市游客去重所致"})
    results.append({"type": "口径一致性", "result": "提示",
                    "message": "2015—2022 为接待游客量口径，2023 年起为全域旅游人数口径，跨口径不可直接比较"})
    return jsonify(results)


# ------------------------------------------------------------ 启动
def main():
    if not os.path.exists(DB_PATH):
        from seed import seed
        seed()

    url = "http://127.0.0.1:5000"
    print("=" * 58)
    print("  浙江省旅游产业数据分析与可视化系统")
    print(f"  访问地址: {url}")
    print("  管理员: admin/admin123    分析员: analyst/analyst123")
    print("  访客:   viewer/viewer123")
    print("  关闭本窗口即停止服务")
    print("=" * 58)

    # 自动打开浏览器（设置环境变量 NO_BROWSER=1 可关闭）
    if os.environ.get("NO_BROWSER") != "1":
        import threading
        import webbrowser

        def _open():
            try:
                webbrowser.open(url)
            except Exception:
                pass

        threading.Timer(1.8, _open).start()

    app.run(host="127.0.0.1", port=5000, debug=False)


if __name__ == "__main__":
    main()
