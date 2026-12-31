-- ============================================================
-- AI 知识闯关学习小程序 · 用户系统 MySQL 表结构
-- 库：yuan_ai_learn（开发）/ yuan_ai_learn_test（测试，结构相同）
-- 在 Navicat 中：文件 → 运行 SQL 文件，或直接粘贴到查询窗口执行
-- （表已由 Alembic 创建，本文件仅供 Navicat 中查看/重建参考）
-- ============================================================

USE yuan_ai_learn;

-- 1. 用户表：openid 一对一映射用户档案
CREATE TABLE IF NOT EXISTS `users` (
  `id`            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`       CHAR(32)        NOT NULL COMMENT '业务主键（uuid hex）',
  `openid`        VARCHAR(64)     NOT NULL COMMENT '微信 openid（唯一）',
  `nickname`      VARCHAR(64)     NOT NULL DEFAULT '微信用户' COMMENT '昵称（本轮不做编辑）',
  `avatar_url`    VARCHAR(512)    NOT NULL DEFAULT '' COMMENT '头像（本轮不做编辑）',
  `created_at`    DATETIME(6)     NOT NULL COMMENT '建档时间（UTC）',
  `last_login_at` DATETIME(6)     NOT NULL COMMENT '最近登录时间（UTC）',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_users_user_id` (`user_id`),
  UNIQUE KEY `uk_users_openid` (`openid`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='用户档案';

-- 2. 会话表：一次"输入 → 出题 → 答题 → 报告"的完整记录
CREATE TABLE IF NOT EXISTS `sessions` (
  `id`                      BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `session_id`              CHAR(32)        NOT NULL COMMENT '会话唯一 ID',
  `user_id`                 CHAR(32)        NOT NULL COMMENT '归属用户',
  `request_id`              VARCHAR(64)     NULL COMMENT '出题幂等键（客户端 uuid）；软删除后置 NULL 释放',
  `topic`                   VARCHAR(500)    NOT NULL COMMENT '主题（再练时为「薄弱点再练：…」）',
  `difficulty`              VARCHAR(16)     NOT NULL COMMENT 'easy/medium/hard',
  `requested_count`         SMALLINT UNSIGNED NOT NULL COMMENT '请求题量 5/10',
  `actual_count`            SMALLINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '实际合格题量',
  `status`                  VARCHAR(16)     NOT NULL COMMENT 'generating/ready/completed/reported/failed',
  `source_type`             VARCHAR(16)     NOT NULL DEFAULT 'topic' COMMENT 'topic=普通闯关 / weak_points=薄弱点再练',
  `source_knowledge_points` JSON            NULL COMMENT '再练所选知识点（1–3 个）',
  `duration_ms`             INT UNSIGNED    NULL COMMENT '作答总用时',
  `model`                   VARCHAR(64)     NOT NULL DEFAULT '' COMMENT '使用的模型',
  `prompt_version`          VARCHAR(32)     NOT NULL DEFAULT '' COMMENT '提示词版本',
  `prompt_tokens`           INT UNSIGNED    NOT NULL DEFAULT 0,
  `completion_tokens`       INT UNSIGNED    NOT NULL DEFAULT 0,
  `total_tokens`            INT UNSIGNED    NOT NULL DEFAULT 0,
  `failure_stage`           VARCHAR(32)     NULL COMMENT '失败阶段',
  `failure_code`            VARCHAR(32)     NULL COMMENT '失败错误码',
  `failure_message`         VARCHAR(500)    NULL COMMENT '失败信息',
  `created_at`              DATETIME(6)     NOT NULL COMMENT '创建时间（UTC；额度按北京时间日界统计）',
  `updated_at`              DATETIME(6)     NOT NULL,
  `completed_at`            DATETIME(6)     NULL COMMENT '答完时间',
  `report_generated_at`     DATETIME(6)     NULL COMMENT '报告生成时间（列表/趋势的完成时间）',
  `deleted_at`              DATETIME(6)     NULL COMMENT '软删除时间（UTC）；不展示/不计统计，但仍占当日额度',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_sessions_session_id` (`session_id`),
  UNIQUE KEY `uk_sessions_user_request` (`user_id`, `request_id`),
  KEY `idx_sessions_user_created` (`user_id`, `created_at`),
  KEY `idx_sessions_user_status_created` (`user_id`, `status`, `created_at`),
  KEY `idx_sessions_user_reported` (`user_id`, `report_generated_at`),
  CONSTRAINT `fk_sessions_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='闯关会话';

-- 3. 题目表：答案与解析仅服务端可见（未作答不下发）
CREATE TABLE IF NOT EXISTS `questions` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `session_id`      CHAR(32)        NOT NULL,
  `question_id`     VARCHAR(16)     NOT NULL COMMENT '会话内 q1..qN',
  `seq`             INT UNSIGNED    NOT NULL COMMENT '0 起题序',
  `type`            VARCHAR(8)      NOT NULL COMMENT 'single/judge',
  `stem`            VARCHAR(1000)   NOT NULL COMMENT '题干',
  `options`         JSON            NOT NULL COMMENT '[{key,text}]（服务端已洗牌）',
  `answer_key`      CHAR(1)         NOT NULL COMMENT '正确选项 key',
  `explanation`     VARCHAR(1000)   NOT NULL COMMENT '解析 ≤200 字',
  `knowledge_point` VARCHAR(64)     NOT NULL COMMENT '知识点标签（薄弱点统计）',
  `source`          JSON            NULL COMMENT 'M2 预留：来源',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_questions_session_q` (`session_id`, `question_id`),
  KEY `idx_questions_session_seq` (`session_id`, `seq`),
  KEY `idx_questions_kp` (`knowledge_point`),
  CONSTRAINT `fk_questions_session` FOREIGN KEY (`session_id`) REFERENCES `sessions` (`session_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='题目';

-- 4. 作答表：每题最多一条（唯一键幂等）
CREATE TABLE IF NOT EXISTS `answers` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `session_id`   CHAR(32)        NOT NULL,
  `question_id`  VARCHAR(16)     NOT NULL,
  `selected_key` CHAR(1)         NOT NULL COMMENT '用户所选选项',
  `elapsed_ms`   INT UNSIGNED    NOT NULL COMMENT '本题用时（≤600000）',
  `correct`      TINYINT(1)      NOT NULL COMMENT '服务端判定',
  `answered_at`  DATETIME(6)     NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_answers_session_q` (`session_id`, `question_id`),
  KEY `idx_answers_session_correct` (`session_id`, `correct`),
  CONSTRAINT `fk_answers_session` FOREIGN KEY (`session_id`) REFERENCES `sessions` (`session_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='作答记录';

-- 5. 报告表：一个会话最多一份（幂等）
CREATE TABLE IF NOT EXISTS `reports` (
  `id`             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `session_id`     CHAR(32)        NOT NULL,
  `summary`        JSON            NOT NULL COMMENT '知识总结 ≤5 条',
  `summary_source` VARCHAR(16)     NOT NULL COMMENT 'ai / fallback（规则兜底）',
  `weak_points`    JSON            NOT NULL COMMENT '[{knowledgePoint,wrongCount}]',
  `correct_count`  SMALLINT UNSIGNED NOT NULL,
  `score_pct`      SMALLINT UNSIGNED NOT NULL COMMENT '正确率 0–100',
  `duration_ms`    INT UNSIGNED    NOT NULL,
  `generated_at`   DATETIME(6)     NOT NULL,
  `prompt_version` VARCHAR(32)     NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_reports_session` (`session_id`),
  CONSTRAINT `fk_reports_session` FOREIGN KEY (`session_id`) REFERENCES `sessions` (`session_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='复盘报告';

-- 6. 分享快照表：公开只读白名单字段（不含 openid/答案/解析）
CREATE TABLE IF NOT EXISTS `share_snapshots` (
  `id`            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `share_id`      CHAR(32)        NOT NULL COMMENT '分享标识（公开）',
  `session_id`    CHAR(32)        NOT NULL COMMENT '一会话最多一份',
  `user_id`       CHAR(32)        NOT NULL COMMENT '分享者（不对外）',
  `nickname`      VARCHAR(64)     NOT NULL COMMENT '分享者昵称（快照）',
  `topic`         VARCHAR(500)    NOT NULL,
  `difficulty`    VARCHAR(16)     NOT NULL,
  `total`         SMALLINT UNSIGNED NOT NULL,
  `correct_count` SMALLINT UNSIGNED NOT NULL,
  `score_pct`     SMALLINT UNSIGNED NOT NULL,
  `duration_ms`   INT UNSIGNED    NOT NULL,
  `summary`       JSON            NOT NULL COMMENT '报告摘要（AI 总结）',
  `summary_source` VARCHAR(16)    NOT NULL COMMENT '报告摘要来源：ai / fallback',
  `finished_at`   DATETIME(6)     NOT NULL COMMENT '完成时间',
  `created_at`    DATETIME(6)     NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_share_share_id` (`share_id`),
  UNIQUE KEY `uk_share_session` (`session_id`),
  CONSTRAINT `fk_share_session` FOREIGN KEY (`session_id`) REFERENCES `sessions` (`session_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='分享快照';

-- 7. AI 调用日志表：运维摘要（不存完整 prompt / 完整 openid）
CREATE TABLE IF NOT EXISTS `ai_call_logs` (
  `id`                BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `session_id`        CHAR(32)        NOT NULL,
  `user_id`           CHAR(32)        NULL,
  `owner_openid_tail` VARCHAR(8)      NOT NULL DEFAULT '' COMMENT 'openid 尾号',
  `purpose`           VARCHAR(16)     NOT NULL COMMENT 'generate / report',
  `attempt`           SMALLINT UNSIGNED NOT NULL COMMENT '第几次尝试',
  `model`             VARCHAR(64)     NOT NULL,
  `prompt_version`    VARCHAR(32)     NOT NULL,
  `latency_ms`        INT UNSIGNED    NOT NULL,
  `prompt_tokens`     INT UNSIGNED    NOT NULL DEFAULT 0,
  `completion_tokens` INT UNSIGNED    NOT NULL DEFAULT 0,
  `total_tokens`      INT UNSIGNED    NOT NULL DEFAULT 0,
  `outcome`           VARCHAR(32)     NOT NULL COMMENT 'ok/invalid_json/schema_invalid/timeout/http_error',
  `error_code`        VARCHAR(32)     NULL,
  `created_at`        DATETIME(6)     NOT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_ai_logs_session` (`session_id`),
  KEY `idx_ai_logs_created` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='AI 调用日志';

-- 8. 错题本移除表：仅隐藏错题本卡片，不删除学习记录、报告或学习分析数据
CREATE TABLE IF NOT EXISTS `wrongbook_dismissals` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`      CHAR(32)        NOT NULL COMMENT '所属用户',
  `stem_hash`    CHAR(64)        NOT NULL COMMENT 'trim 后题干文本的 sha256',
  `dismissed_at` DATETIME(6)     NOT NULL COMMENT '移除时间（UTC）；再次答错时间晚于此值则重新出现',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_wrongbook_user_stem` (`user_id`, `stem_hash`),
  KEY `idx_wrongbook_user_time` (`user_id`, `dismissed_at`),
  CONSTRAINT `fk_wrongbook_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='错题本移除记录';
