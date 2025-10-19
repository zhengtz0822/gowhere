"""
MCP 调试接口
查看服务状态、工具列表、最近一次调用记录
"""

from fastapi import APIRouter, HTTPException
from typing import Any, Dict
import logging

from app.agents.mcp_client import mcp_client

router = APIRouter()
logger = logging.getLogger("mcp_debug_api")

@router.get("/status")
async def mcp_status():
    """返回MCP服务健康状态"""
    try:
        healthy = await mcp_client.health_check()
        mode = "SSE" if mcp_client.isSseEnabled() else ("Streamable" if mcp_client.isStreamableEnabled() else "HTTP")
        return {
            "success": True,
            "message": "MCP服务状态",
            "data": {"healthy": healthy, "mode": mode}
        }
    except Exception as e:
        logger.error(f"MCP健康检查失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tools")
async def mcp_tools():
    """列出可用工具（SSE模式下通过SDK）"""
    if not mcp_client.isSseEnabled():
        return {"success": True, "message": "未启用SSE，无法列出工具", "data": []}
    try:
        from agents.mcp import MCPServerSse
        # 统一构建SSE URL，兼容官方?key=形式
        sse_url = (mcp_client.sse_url or mcp_client.base_url) or ""
        if mcp_client.api_key and sse_url and "key=" not in sse_url:
            sep = "&" if "?" in sse_url else "?"
            sse_url = f"{sse_url}{sep}key={mcp_client.api_key}"
        async with MCPServerSse(
            name="Amap SSE Server",
            params={
                "url": sse_url,
                "headers": {"Authorization": f"Bearer {mcp_client.api_key}"} if mcp_client.api_key else {},
            },
            cache_tools_list=True,
        ) as server:
            tools = await server.list_tools()
            # 提取简要信息
            tools_brief = []
            for t in (tools or []):
                try:
                    name = getattr(t, "name", None) or getattr(t, "id", None) or (isinstance(t, dict) and t.get("name")) or ""
                    tools_brief.append({"name": str(name)})
                except Exception:
                    tools_brief.append({"name": str(t)})
            return {"success": True, "message": "工具列表", "data": tools_brief}
    except Exception as e:
        logger.error(f"工具列表获取失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/last-call")
async def mcp_last_call():
    """查看最近一次MCP调用记录"""
    try:
        return {"success": True, "message": "最近调用记录", "data": mcp_client.last_call}
    except Exception as e:
        logger.error(f"获取最近调用记录失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))