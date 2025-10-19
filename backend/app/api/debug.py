"""
调试接口
提供运行时环境信息（Python解释器、版本、conda环境等）
"""

from fastapi import APIRouter
import sys, os, platform, shutil
from app.config import settings

router = APIRouter()

@router.get("/env")
async def get_env_info():
    return {
        "python_version": platform.python_version(),
        "python_full_version": sys.version,
        "python_executable": sys.executable,
        "which_python": shutil.which("python"),
        "conda_default_env": os.environ.get("CONDA_DEFAULT_ENV"),
        "pip_executable": shutil.which("pip"),
        "cwd": os.getcwd(),
    }

@router.get("/config")
async def get_config_info():
    return {
        "mcp_server_url": settings.mcp_server_url,
        "mcp_api_key_present": bool(settings.mcp_api_key),
        "mcp_amap_sse_url": settings.mcp_amap_sse_url,
        "mcp_amap_streamable_url": settings.mcp_amap_streamable_url,
    }