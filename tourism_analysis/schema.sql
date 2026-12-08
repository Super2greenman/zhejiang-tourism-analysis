-- ============================================================
-- 浙江省旅游产业数据分析与可视化系统  数据库表结构 (SQLite)
-- 共 14 张表
-- ============================================================

-- 1. 角色表
CREATE TABLE IF NOT EXISTS sys_role (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    role_code   TEXT NOT NULL UNIQUE,
    role_name   TEXT NOT NULL,
    remark      TEXT
);

-- 2. 用户表
CREATE TABLE IF NOT EXISTS sys_user (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    username    TEXT NOT NULL UNIQUE,
    password    TEXT NOT NULL,
    real_name   TEXT,
    role_id     INTEGER NOT NULL,
    status      INTEGER DEFAULT 1,
    created_at  TEXT DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (role_id) REFERENCES sys_role(id)
);

-- 3. 操作日志表
CREATE TABLE IF NOT EXISTS sys_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER,
    username    TEXT,
    action      TEXT,
    detail      TEXT,
    ip          TEXT,
    created_at  TEXT DEFAULT (datetime('now','localtime'))
);

-- 4. 系统配置表
CREATE TABLE IF NOT EXISTS sys_config (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    config_key  TEXT NOT NULL UNIQUE,
    config_value TEXT,
    remark      TEXT
);

-- 5. 地区字典表
CREATE TABLE IF NOT EXISTS dict_region (
    region_code TEXT PRIMARY KEY,
    region_name TEXT NOT NULL,
    parent_code TEXT,
    level       INTEGER,
    sort_no     INTEGER
);

-- 6. 指标字典表
CREATE TABLE IF NOT EXISTS dict_indicator (
    indicator_code TEXT PRIMARY KEY,
    indicator_name TEXT NOT NULL,
    unit           TEXT,
    category       TEXT,
    remark         TEXT
);

-- 7. 统计口径字典表
CREATE TABLE IF NOT EXISTS dict_caliber (
    caliber_code TEXT PRIMARY KEY,
    caliber_name TEXT NOT NULL,
    year_from    INTEGER,
    year_to      INTEGER,
    remark       TEXT
);

-- 8. 数据集表
CREATE TABLE IF NOT EXISTS dataset (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ds_name     TEXT NOT NULL,
    source_org  TEXT,
    source_ref  TEXT,
    publish_date TEXT,
    caliber_code TEXT,
    row_count   INTEGER DEFAULT 0,
    status      TEXT DEFAULT 'valid',
    uploader    TEXT,
    created_at  TEXT DEFAULT (datetime('now','localtime'))
);

-- 9. 旅游主数据表（长表设计：一行一个 年份-地区-指标-口径 组合）
CREATE TABLE IF NOT EXISTS tourism_data (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    year          INTEGER NOT NULL,
    region_code   TEXT NOT NULL,
    indicator_code TEXT NOT NULL,
    value         REAL,
    caliber_code  TEXT NOT NULL,
    dataset_id    INTEGER,
    created_at    TEXT DEFAULT (datetime('now','localtime')),
    UNIQUE (year, region_code, indicator_code, caliber_code)
);

-- 10. 数据校验日志表
CREATE TABLE IF NOT EXISTS data_check_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_id  INTEGER,
    check_type  TEXT,
    check_result TEXT,
    message     TEXT,
    created_at  TEXT DEFAULT (datetime('now','localtime'))
);

-- 11. 图表配置表
CREATE TABLE IF NOT EXISTS chart_config (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    chart_code  TEXT NOT NULL UNIQUE,
    chart_name  TEXT NOT NULL,
    chart_type  TEXT,
    dimension   TEXT,
    config_json TEXT,
    sort_no     INTEGER
);

-- 12. 报表导出记录表
CREATE TABLE IF NOT EXISTS report_record (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    report_name TEXT,
    report_type TEXT,
    params      TEXT,
    user_id     INTEGER,
    file_path   TEXT,
    created_at  TEXT DEFAULT (datetime('now','localtime'))
);

-- 13. 分析结论表
CREATE TABLE IF NOT EXISTS analysis_note (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    dimension   TEXT NOT NULL,
    year        INTEGER,
    content     TEXT,
    created_at  TEXT DEFAULT (datetime('now','localtime'))
);

-- 14. 数据版本表
CREATE TABLE IF NOT EXISTS data_version (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    version_no  TEXT NOT NULL,
    description TEXT,
    row_count   INTEGER,
    operator    TEXT,
    created_at  TEXT DEFAULT (datetime('now','localtime'))
);

CREATE INDEX IF NOT EXISTS idx_td_year ON tourism_data(year);
CREATE INDEX IF NOT EXISTS idx_td_region ON tourism_data(region_code);
CREATE INDEX IF NOT EXISTS idx_td_indicator ON tourism_data(indicator_code);
