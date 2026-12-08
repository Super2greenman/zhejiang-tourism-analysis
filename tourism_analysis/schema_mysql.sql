-- ============================================================
-- 浙江省旅游产业数据分析与可视化系统  MySQL 8.0 建表脚本
-- 与 schema.sql（SQLite 版）结构完全一致
-- 使用：CREATE DATABASE tourism_analysis DEFAULT CHARSET utf8mb4;
--       USE tourism_analysis; SOURCE schema_mysql.sql;
-- ============================================================

CREATE TABLE IF NOT EXISTS sys_role (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    role_code   VARCHAR(32) NOT NULL UNIQUE,
    role_name   VARCHAR(64) NOT NULL,
    remark      VARCHAR(255)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS sys_user (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    username    VARCHAR(64) NOT NULL UNIQUE,
    password    VARCHAR(128) NOT NULL,
    real_name   VARCHAR(64),
    role_id     INT NOT NULL,
    status      TINYINT DEFAULT 1,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_user_role FOREIGN KEY (role_id) REFERENCES sys_role(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS sys_log (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT,
    username    VARCHAR(64),
    action      VARCHAR(128),
    detail      VARCHAR(512),
    ip          VARCHAR(64),
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS sys_config (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    config_key  VARCHAR(64) NOT NULL UNIQUE,
    config_value VARCHAR(255),
    remark      VARCHAR(255)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS dict_region (
    region_code VARCHAR(12) PRIMARY KEY,
    region_name VARCHAR(64) NOT NULL,
    parent_code VARCHAR(12),
    level       TINYINT,
    sort_no     INT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS dict_indicator (
    indicator_code VARCHAR(32) PRIMARY KEY,
    indicator_name VARCHAR(64) NOT NULL,
    unit           VARCHAR(16),
    category       VARCHAR(32),
    remark         VARCHAR(255)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS dict_caliber (
    caliber_code VARCHAR(32) PRIMARY KEY,
    caliber_name VARCHAR(64) NOT NULL,
    year_from    SMALLINT,
    year_to      SMALLINT,
    remark       VARCHAR(512)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS dataset (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    ds_name     VARCHAR(128) NOT NULL,
    source_org  VARCHAR(128),
    source_ref  VARCHAR(255),
    publish_date VARCHAR(32),
    caliber_code VARCHAR(32),
    row_count   INT DEFAULT 0,
    status      VARCHAR(16) DEFAULT 'valid',
    uploader    VARCHAR(64),
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS tourism_data (
    id            BIGINT AUTO_INCREMENT PRIMARY KEY,
    year          SMALLINT NOT NULL,
    region_code   VARCHAR(12) NOT NULL,
    indicator_code VARCHAR(32) NOT NULL,
    value         DOUBLE,
    caliber_code  VARCHAR(32) NOT NULL,
    dataset_id    INT,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_td (year, region_code, indicator_code, caliber_code),
    KEY idx_td_year (year),
    KEY idx_td_region (region_code),
    KEY idx_td_indicator (indicator_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS data_check_log (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    dataset_id  INT,
    check_type  VARCHAR(64),
    check_result VARCHAR(16),
    message     VARCHAR(512),
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS chart_config (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    chart_code  VARCHAR(16) NOT NULL UNIQUE,
    chart_name  VARCHAR(64) NOT NULL,
    chart_type  VARCHAR(32),
    dimension   VARCHAR(32),
    config_json TEXT,
    sort_no     INT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS report_record (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    report_name VARCHAR(128),
    report_type VARCHAR(32),
    params      VARCHAR(255),
    user_id     INT,
    file_path   VARCHAR(255),
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS analysis_note (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    dimension   VARCHAR(32) NOT NULL,
    year        SMALLINT,
    content     TEXT,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS data_version (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    version_no  VARCHAR(32) NOT NULL,
    description VARCHAR(255),
    row_count   INT,
    operator    VARCHAR(64),
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
