# AI 知识闯关学习小程序 · M0 服务端

## 运行

```bash
cd server
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # 填入 DEEPSEEK_API_KEY、WX_APPID、WX_APPSECRET 等（不入库）
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

健康检查：`GET http://127.0.0.1:8000/api/v1/health`

## 测试

```bash
pytest
ruff check .
```

## 约定

- 分层：`api`（HTTP/鉴权）→ `services`（编排）→ `domain`（纯函数）+ `llm`（LangChain）+ `storage`（接口）
- `domain/` 不 import FastAPI / LangChain / storage，保证纯函数可单测
- 统一响应信封：成功 `{ok:true, data:...}`；失败 `{ok:false, error:{code,message,retryable}}`
- `.env` 不入库；在本地 `.env` 配置 `WX_APPID` 和 `WX_APPSECRET`，不要把真实值填入 `.env.example`；`DEV_FAKE_OPENID` 仅在 `ENV=dev` 时可用
