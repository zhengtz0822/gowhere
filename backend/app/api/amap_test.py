"""
高德地图MCP SSE测试路由
用于验证在聊天中可调用的地理编码能力
"""

from fastapi import APIRouter, HTTPException
from typing import Optional, Any, Dict

from app.agents.mcp_client import mcp_client
from app.models.schemas import ApiResponse
from agents.mcp import MCPServerSse  # 使用官方Agents SDK连接SSE服务器

# 创建路由
router = APIRouter()

@router.get("/test", response_model=ApiResponse)
async def amapTest(query: str = "北京天安门", city: Optional[str] = None, inspect: Optional[bool] = False, inspectRaw: Optional[bool] = False, inspectEndpoint: Optional[bool] = False):
    """高德MCP SSE地理编码测试端点
    - 路径：GET /api/mcp/amap/test
    - 参数：
      - query 查询地址或地标；city 可选城市
      - inspect 为True时返回工具列表
      - inspectRaw 为True时返回前3个工具名作为“原始事件”替代
      - inspectEndpoint 为True时返回SSE配置的URL
    - 返回：解析后的结果与原始响应
    """
    # 友好检查：SSE是否启用
    if not mcp_client.isSseEnabled():
        return ApiResponse(
            success=False,
            message="SSE未启用，请检查MCP_AMAP_SSE_URL配置",
            error="SSE_DISABLED"
        )
    try:
        # 调试：返回“原始事件”替代（前3个工具名）
        if inspectRaw:
            async with MCPServerSse(
                name="Amap SSE Server",
                params={
                    "url": mcp_client.sse_url or mcp_client.base_url,
                    "headers": {"Authorization": f"Bearer {mcp_client.api_key}"} if mcp_client.api_key else {},
                },
                cache_tools_list=True,
            ) as server:
                tools = await server.list_tools()
                names = []
                for t in tools[:3] if isinstance(tools, list) else []:
                    try:
                        names.append(getattr(t, "name", getattr(t, "id", str(t))))
                    except Exception:
                        names.append(str(t))
                return ApiResponse(
                    success=True,
                    message="SSE工具名(前3条)",
                    data={
                        "toolNames": names
                    }
                )
        # 调试：返回SSE端点URL
        if inspectEndpoint:
            return ApiResponse(
                success=True,
                message="SSE服务URL",
                data={
                    "endpoint": mcp_client.sse_url or mcp_client.base_url
                }
            )
        # 检查：如需调试，列出可用工具
        if inspect:
            async with MCPServerSse(
                name="Amap SSE Server",
                params={
                    "url": mcp_client.sse_url or mcp_client.base_url,
                    "headers": {"Authorization": f"Bearer {mcp_client.api_key}"} if mcp_client.api_key else {},
                },
                cache_tools_list=True,
            ) as server:
                tools = await server.list_tools()
                serial = []
                for t in tools or []:
                    try:
                        serial.append({
                            "name": getattr(t, "name", getattr(t, "id", None)),
                            "description": getattr(t, "description", None)
                        })
                    except Exception:
                        serial.append({"raw": str(t)})
                return ApiResponse(
                    success=True,
                    message="工具列表",
                    data=serial
                )
        # 调用Amap地理编码工具（SSE优先）
        result: Dict[str, Any] = await mcp_client.amapGeocode(query, city)

        # 解析常见返回结构：优先提取result/data/content
        parsed: Any = None
        if isinstance(result, dict):
            if "result" in result:
                r = result.get("result")
                if isinstance(r, dict):
                    parsed = r.get("data") or r.get("content") or r
                else:
                    parsed = r
            else:
                parsed = result
        else:
            parsed = {"raw": result}

        return ApiResponse(
            success=True,
            message="高德MCP SSE地理编码测试成功",
            data={
                "query": query,
                "city": city,
                "parsed": parsed,
                "rawResponse": result
            }
        )
    except Exception as e:
        # 统一错误处理，保持聊天流程连续性
        return ApiResponse(
            success=False,
            message="地图服务调用失败，请稍后再试",
            error=str(e)
        )