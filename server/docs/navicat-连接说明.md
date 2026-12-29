# Navicat 连接本机 MySQL（AI 知识闯关 · 用户系统）

Navicat 已启动。新建连接时填写以下信息（本机开发实例，root 为空密码）：

| 项 | 值 |
| --- | --- |
| 主机 | `127.0.0.1` |
| 端口 | `3306` |
| 用户名 | `root`（密码留空）或 `yuan_ai_learn`（密码在 `server/.env` 的 `DATABASE_URL` 里） |
| 默认库 | `yuan_ai_learn` |

> 注意：主机必须填 `127.0.0.1`，不要填 `localhost`（本实例未配置命名管道/socket）。

## 要看的库与表

- **`yuan_ai_learn`**（开发库，含已迁移的真实数据）
  - `users` 用户档案
  - `sessions` 闯关会话（含 `source_type`：topic/weak_points、额度统计用的 `created_at`/`status`）
  - `questions` 题目（`options` 为 JSON；`answer_key`/`explanation` 仅服务端可见）
  - `answers` 作答记录
  - `reports` 复盘报告（`summary`/`weak_points` JSON）
  - `share_snapshots` 分享快照
  - `ai_call_logs` AI 调用日志
- `yuan_ai_learn_test`（测试库，结构与开发库相同，由 pytest 自动清空）

## 表结构参考文件

`server/docs/schema.sql` —— 带**完整中文注释**的建表 SQL（字段含义、索引用途、业务约束都有说明）。
Navicat 中：选中连接 → 新建查询 → 打开该文件 → 全选运行（表已存在，会提示已存在可忽略），或直接对照阅读。

## 快速核对数据

```sql
USE yuan_ai_learn;
SELECT COUNT(*) AS users FROM users;
SELECT status, COUNT(*) FROM sessions GROUP BY status;
SELECT topic, score_pct, report_generated_at FROM sessions s JOIN reports r USING (session_id) ORDER BY report_generated_at DESC LIMIT 5;
```
