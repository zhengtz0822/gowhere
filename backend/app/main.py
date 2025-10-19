"""
FastAPI后端主应用入口
旅游规划App的后端服务
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn
import os
from dotenv import load_dotenv
import logging

# 加载环境变量
load_dotenv()

# 配置统一日志级别与格式（DEBUG=true 则为DEBUG，否则为INFO）
_debug_env = os.getenv("DEBUG", "true").lower() == "true"
logging.basicConfig(
    level=logging.DEBUG if _debug_env else logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s"
)

# 导入路由模块
from app.api import chat, trips, guides, preferences, amap_test, debug, mcp_debug

# 应用生命周期管理
@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动和关闭时的生命周期管理"""
    # 启动时的操作
    print("🚀 旅游规划App后端服务启动中...")
    
    # 检查必要的环境变量
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  警告: 未设置OPENAI_API_KEY环境变量")
    
    yield
    
    # 关闭时的操作
    print("🛑 旅游规划App后端服务关闭中...")

# 创建FastAPI应用实例
app = FastAPI(
    title="旅游规划App后端API",
    description="基于AI Agent的旅游规划服务后端API",
    version="1.0.0",
    lifespan=lifespan
)

# 配置CORS中间件，允许前端跨域请求
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 在生产环境中应该设置具体的域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 健康检查端点
@app.get("/")
async def root():
    """根路径，返回服务状态"""
    return {
        "message": "旅游规划App后端服务运行正常",
        "version": "1.0.0",
        "status": "healthy"
    }

@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {
        "status": "healthy",
        "service": "travel-app-backend",
        "timestamp": "2024-01-01T00:00:00Z"
    }

# 注册API路由
app.include_router(chat.router, prefix="/api/chat", tags=["对话"])
app.include_router(trips.router, prefix="/api/trips", tags=["行程"])
app.include_router(guides.router, prefix="/api/guides", tags=["攻略"])
app.include_router(preferences.router, prefix="/api/preferences", tags=["用户偏好"])
app.include_router(amap_test.router, prefix="/api/mcp/amap", tags=["地图测试"])
app.include_router(debug.router, prefix="/api/debug", tags=["调试"])
# 新增：MCP 调试接口
app.include_router(mcp_debug.router, prefix="/api/mcp/debug", tags=["MCP调试"])

# 全局异常处理
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """HTTP异常处理"""
    return {
        "success": False,
        "error": exc.detail,
        "status_code": exc.status_code
    }

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """通用异常处理"""
    print(f"未处理的异常: {exc}")
    return {
        "success": False,
        "error": "服务器内部错误",
        "message": str(exc)
    }

# 启动函数
if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    debug = os.getenv("DEBUG", "true").lower() == "true"
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=debug,
        log_level="info"
    )