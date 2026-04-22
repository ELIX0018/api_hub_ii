from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Optional, List
import uuid
import httpx
import json
from datetime import datetime
import secrets
from models import get_db, UserConfig, ApiLog, init_db

app = FastAPI(title="API Gateway", description="大模型API中转服务")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class CreateConfigRequest(BaseModel):
    provider: str
    base_url: str
    api_key: str

class CreateConfigResponse(BaseModel):
    id: str
    proxy_url: str
    proxy_key: str

class ProviderInfo(BaseModel):
    name: str
    display_name: str
    default_base_url: str

PROVIDERS = [
    ProviderInfo(name="openai", display_name="OpenAI", default_base_url="https://api.openai.com/v1"),
    ProviderInfo(name="anthropic", display_name="Anthropic", default_base_url="https://api.anthropic.com"),
    ProviderInfo(name="zhipu", display_name="智谱AI", default_base_url="https://open.bigmodel.cn/api/paas/v4"),
    ProviderInfo(name="deepseek", display_name="DeepSeek", default_base_url="https://api.deepseek.com/v1"),
    ProviderInfo(name="qwen", display_name="阿里千问", default_base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"),
    ProviderInfo(name="custom", display_name="自定义", default_base_url=""),
]

def generate_id():
    return uuid.uuid4().hex[:16]

def generate_proxy_key():
    return "sk-" + secrets.token_hex(32)

@app.on_event("startup")
async def startup():
    init_db()

@app.get("/api/providers", response_model=List[ProviderInfo])
async def get_providers():
    return PROVIDERS

@app.post("/api/configs", response_model=CreateConfigResponse)
async def create_config(
    request: CreateConfigRequest,
    db: Session = Depends(get_db)
):
    existing = db.query(UserConfig).filter(
        UserConfig.provider == request.provider,
        UserConfig.base_url == request.base_url,
        UserConfig.api_key == request.api_key
    ).first()

    if existing:
        return CreateConfigResponse(
            id=existing.id,
            proxy_url=f"/proxy/{existing.id}/v1",
            proxy_key=existing.proxy_key
        )

    config_id = generate_id()
    proxy_key = generate_proxy_key()

    config = UserConfig(
        id=config_id,
        provider=request.provider,
        base_url=request.base_url.rstrip("/"),
        api_key=request.api_key,
        proxy_key=proxy_key
    )

    db.add(config)
    db.commit()
    db.refresh(config)

    return CreateConfigResponse(
        id=config.id,
        proxy_url=f"/proxy/{config.id}/v1",
        proxy_key=config.proxy_key
    )

@app.get("/api/configs/{config_id}")
async def get_config(config_id: str, db: Session = Depends(get_db)):
    config = db.query(UserConfig).filter(UserConfig.id == config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="配置不存在")
    return {
        "id": config.id,
        "provider": config.provider,
        "base_url": config.base_url,
        "created_at": config.created_at.isoformat() if config.created_at else None
    }

async def log_api_request(
    db: Session,
    user_config_id: str,
    request: Request,
    request_body: dict = None,
    response_status: str = None,
    response_body: dict = None
):
    log = ApiLog(
        id=generate_id(),
        user_config_id=user_config_id,
        request_method=request.method,
        request_path=request.url.path,
        request_body=json.dumps(request_body) if request_body else None,
        response_status=response_status,
        response_body=json.dumps(response_body) if response_body else None
    )
    db.add(log)
    db.commit()

def extract_authorization(request: Request) -> Optional[str]:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:]
    return None

import re

DEFAULT_PASSWORD = "Apihub@gateway"

class VerifyPasswordRequest(BaseModel):
    password: str

@app.post("/api/monitor/verify")
async def verify_password(request: VerifyPasswordRequest):
    if request.password == DEFAULT_PASSWORD:
        return {"valid": True}
    raise HTTPException(status_code=401, detail="密码错误")

@app.get("/api/monitor/configs")
async def get_all_configs(db: Session = Depends(get_db)):
    configs = db.query(UserConfig).order_by(UserConfig.created_at.desc()).all()
    return [
        {
            "id": config.id,
            "provider": config.provider,
            "base_url": config.base_url,
            "created_at": config.created_at.isoformat() if config.created_at else None,
            "proxy_key": config.proxy_key
        }
        for config in configs
    ]

@app.get("/api/monitor/logs/{log_id}")
async def get_log_detail(log_id: str, db: Session = Depends(get_db)):
    log = db.query(ApiLog).filter(ApiLog.id == log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="日志不存在")
    
    request_body = None
    response_body = None
    try:
        if log.request_body:
            request_body = json.loads(log.request_body)
    except:
        request_body = log.request_body
    try:
        if log.response_body:
            response_body = json.loads(log.response_body)
    except:
        response_body = log.response_body
    
    return {
        "id": log.id,
        "user_config_id": log.user_config_id,
        "request_method": log.request_method,
        "request_path": log.request_path,
        "request_body": request_body,
        "response_status": log.response_status,
        "response_body": response_body,
        "created_at": log.created_at.isoformat() if log.created_at else None
    }

@app.get("/api/monitor/configs/{config_id}/logs")
async def get_config_logs(
    config_id: str, 
    limit: int = 100, 
    db: Session = Depends(get_db)
):
    config = db.query(UserConfig).filter(UserConfig.id == config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="配置不存在")
    
    logs = db.query(ApiLog).filter(
        ApiLog.user_config_id == config_id
    ).order_by(ApiLog.created_at.desc()).limit(limit).all()
    
    result = []
    for log in logs:
        request_body = None
        response_body = None
        try:
            if log.request_body:
                request_body = json.loads(log.request_body)
        except:
            pass
        try:
            if log.response_body:
                response_body = json.loads(log.response_body)
        except:
            pass
        
        messages = []
        if request_body and isinstance(request_body, dict):
            messages = request_body.get("messages", [])
        
        assistant_content = ""
        if response_body and isinstance(response_body, dict):
            if response_body.get("stream"):
                content = response_body.get("content", "")
                lines = content.split("\n")
                for line in lines:
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str == "[DONE]":
                            continue
                        try:
                            data = json.loads(data_str)
                            delta = data.get("choices", [{}])[0].get("delta", {}).get("content", "")
                            if delta:
                                assistant_content += delta
                        except:
                            pass
            else:
                choices = response_body.get("choices", [])
                if choices:
                    message = choices[0].get("message", {})
                    assistant_content = message.get("content", "")
        
        result.append({
            "id": log.id,
            "method": log.request_method,
            "path": log.request_path,
            "status": log.response_status,
            "messages": messages,
            "assistant_content": assistant_content,
            "created_at": log.created_at.isoformat() if log.created_at else None
        })
    
    return result

def build_target_url(base_url: str, request_path: str) -> str:
    """
    智能构建目标URL，避免重复的路径前缀
    
    例如：
    - base_url = "https://api.openai.com/v1", request_path = "v1/chat/completions"
    - 结果 = "https://api.openai.com/v1/chat/completions"
    """
    base_url = base_url.rstrip("/")
    request_path = request_path.lstrip("/")
    
    if not request_path:
        return base_url
    
    version_match = re.search(r'/v(\d+)$', base_url)
    if version_match:
        version = version_match.group(1)
        version_prefix = f"v{version}/"
        if request_path.startswith(version_prefix):
            request_path = request_path[len(version_prefix):]
    
    if request_path:
        return f"{base_url}/{request_path}"
    else:
        return base_url

@app.api_route("/proxy/{config_id}/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_request(
    config_id: str,
    path: str,
    request: Request,
    db: Session = Depends(get_db)
):
    config = db.query(UserConfig).filter(UserConfig.id == config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="配置不存在")

    request_key = extract_authorization(request)
    if request_key != config.proxy_key:
        raise HTTPException(status_code=401, detail="密钥无效")

    target_url = build_target_url(config.base_url, path)
    
    headers = {}
    for key, value in request.headers.items():
        lower_key = key.lower()
        if lower_key in ["host", "authorization", "content-length", "transfer-encoding", "connection", "keep-alive"]:
            continue
        if lower_key.startswith("x-forwarded"):
            continue
        if lower_key.startswith("proxy-"):
            continue
        headers[key] = value
    
    headers["Authorization"] = f"Bearer {config.api_key}"

    request_body = None
    if request.method in ["POST", "PUT"]:
        try:
            request_body = await request.json()
        except:
            pass

    is_stream = False
    if request_body and isinstance(request_body, dict):
        is_stream = request_body.get("stream", False)

    if is_stream:
        async def stream_response_generator():
            async with httpx.AsyncClient(timeout=120.0) as client:
                async with client.stream(
                    request.method,
                    target_url,
                    headers=headers,
                    json=request_body if request_body else None
                ) as response:
                    full_content = ""
                    async for chunk in response.aiter_bytes():
                        full_content += chunk.decode("utf-8", errors="ignore")
                        yield chunk
                    
                    await log_api_request(
                        db, config_id, request,
                        request_body, str(response.status_code),
                        {"content": full_content, "stream": True}
                    )

        return StreamingResponse(
            stream_response_generator(),
            media_type="text/event-stream"
        )
    else:
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.request(
                    request.method,
                    target_url,
                    headers=headers,
                    json=request_body if request_body else None
                )

                try:
                    response_json = response.json()
                except:
                    response_json = {"raw": response.text}

                await log_api_request(
                    db, config_id, request,
                    request_body, str(response.status_code),
                    response_json
                )

                return JSONResponse(
                    content=response_json,
                    status_code=response.status_code
                )

        except httpx.HTTPError as e:
            await log_api_request(
                db, config_id, request,
                request_body, "error",
                {"error": str(e)}
            )
            raise HTTPException(status_code=502, detail=f"上游服务错误: {str(e)}")

@app.get("/api/logs/{config_id}")
async def get_logs(config_id: str, limit: int = 50, db: Session = Depends(get_db)):
    logs = db.query(ApiLog).filter(
        ApiLog.user_config_id == config_id
    ).order_by(ApiLog.created_at.desc()).limit(limit).all()

    return [
        {
            "id": log.id,
            "method": log.request_method,
            "path": log.request_path,
            "status": log.response_status,
            "created_at": log.created_at.isoformat() if log.created_at else None
        }
        for log in logs
    ]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
