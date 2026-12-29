# AI 知识闯关学习小程序（M0）

一句话输入想学的主题 → AI 结构化出题 → 逐题作答即时讲解 → 成绩单 + 知识总结 + 逐题回看。

- 文档：`docs/需求分析文档.md`（V3.1）、`docs/方案设计文档.md`
- 原型：`prototype/comic/`（comic v0.7，当前 UI 基准）
- 后端：`server/`（Python 3.11+ / FastAPI / LangChain `ChatDeepSeek` / 本地 JSON 存储）
- 前端：`miniprogram/`（Taro 4.3.3 + React 18 + TypeScript + Sass + Webpack5，微信小程序）

## 快速开始

### 1. 后端

```powershell
cd server
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env    # 编辑 .env：填入 DEEPSEEK_API_KEY、WX_APPID、WX_APPSECRET；无 AppID 时仅 dev 可用 DEV_FAKE_OPENID
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

健康检查：`GET http://127.0.0.1:8000/api/v1/health` → `{"ok":true,...}`
接口文档：`http://127.0.0.1:8000/docs`

### 2. 小程序前端

```powershell
cd miniprogram
npm install
npm run dev:weapp      # 或 npm run build:weapp
```

打开**微信开发者工具**导入 `miniprogram/` 目录（`project.config.json` 已指向 `dist`），详情 → 本地设置 → 勾选「不校验合法域名」即可联调本机 `http://127.0.0.1:8000`。

浏览器快速预览（H5）：`npm run dev:h5`，打开 `http://localhost:10086`（需后端已启动）。

### 3. 数据库（MySQL）

用户系统起后端使用 MySQL 8（本机开发实例）：

```powershell
# 启动本机 MySQL（用户目录数据目录，无需管理员权限）
powershell -File server\scripts\start_mysql_dev.ps1
# 迁移建表（开发库；测试库由 pytest fixture 自动执行）
cd server
.venv\Scripts\python.exe -m alembic upgrade head
# 旧 JSON 数据迁移（M0 遗留，幂等，可先 --dry-run 预检）
.venv\Scripts\python.exe scripts\migrate_json_to_mysql.py
```

`server/.env` 需配置 `DATABASE_URL`（开发库）与 `TEST_DATABASE_URL`（测试库）。

### 4. 测试

```powershell
cd server
.venv\Scripts\python.exe -m pytest      # 单元 + 集成（MySQL 测试库 + mock LLM）
.venv\Scripts\ruff.exe check .
```

真实 LLM 验收脚本（消耗 DeepSeek 额度）：

```powershell
.venv\Scripts\python.exe scripts\s0_probe.py        # S0-B/C：6 次结构化输出探针
.venv\Scripts\python.exe scripts\d2_real_check.py   # D2：10 次真实出题（成功率 / P90 / 无泄漏）
.venv\Scripts\python.exe scripts\d6_acceptance.py   # D6：连续 3 次完整闭环
```

## 接口（M0 5 个）

| 方法与路径 | 作用 |
| --- | --- |
| `POST /api/v1/auth/wx-login` | `code` 换 openid，签发 JWT（dev 走 `DEV_FAKE_OPENID`） |
| `POST /api/v1/quiz/start` | 出题并建会话（幂等 `requestId`，不返回答案） |
| `POST /api/v1/quiz/{sessionId}/answer` | 提交一题，服务端判定，返回解析（幂等） |
| `POST /api/v1/quiz/{sessionId}/report` | 生成复盘报告（代码统计 + LLM 总结 + 规则兜底，幂等） |
| `GET /api/v1/sessions/{sessionId}` | 断点恢复（脱敏） |

统一响应信封：成功 `{ok:true, data}`；失败 `{ok:false, error:{code,message,retryable}}`。

## 配置与安全

- `server/.env` 保存密钥（`DEEPSEEK_API_KEY` / `WX_APPID` / `WX_APPSECRET` / `JWT_SECRET`），已在 `.gitignore` 中忽略，**不要提交**；可提交的 `server/.env.example` 仅含空凭据字段与配置说明。
- `ENV=prod` 时禁用 `DEV_FAKE_OPENID`，登录走微信 `jscode2session`。
- 页内不显示 AI 免责声明（产品决策）；提审前按《人工智能生成合成内容标识办法》统一处理标识。
- 本轮不涉及部署（服务器 / 域名 / HTTPS / 提审后置）。

## 验收状态（D6）

- `pytest`：全部通过；`ruff`：通过
- S0 探针：6/6 成功，P90 8.2s
- 真实出题 10 次：10/10 成功，P90 8.2s，无答案泄漏
- 完整闭环 3 次：见 `server/tests/prompt_eval/d6_acceptance.json`
- tag：`v0.1.0-m0`
