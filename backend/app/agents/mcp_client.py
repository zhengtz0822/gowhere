"""
MCP客户端
封装SSE与Streamable HTTP两种MCP调用方式
"""

import httpx
import json
from typing import Dict, Any, Optional, AsyncGenerator
from app.config import settings
import asyncio

from app.agents.mcp_streamable_client import MCPStreamableClient
import logging
from agents.mcp import MCPServerSse  # 使用官方Agents SDK的SSE客户端

class MCPClient:
    """MCP客户端类"""
    def __init__(self, settings):
        self.base_url = settings.mcp_server_url
        self.api_key = settings.mcp_api_key
        self.timeout = 30.0  # 请求超时时间（秒）
        # 高德streamableHTTP地址（如配置则优先使用）
        self.streamable_url = settings.mcp_amap_streamable_url
        # 高德SSE地址（备选）
        self.sse_url = settings.mcp_amap_sse_url
        # 创建日志记录器（中文日志）
        self.logger = logging.getLogger("mcp_client")
        # 记录最近一次调用（用于调试接口）
        self.last_call: Dict[str, Any] = {}

    def isStreamableEnabled(self) -> bool:
        """检测是否启用streamableHTTP
        当配置了mcp_amap_streamable_url或base_url包含mcp关键字时启用
        """
        if self.streamable_url:
            return True
        if self.base_url and "mcp" in self.base_url.lower():
            return True
        return False

    def isSseEnabled(self) -> bool:
        """检测是否启用SSE
        当配置了mcp_amap_sse_url或base_url中包含sse字样时启用
        """
        if self.sse_url:
            return True
        if self.base_url and "sse" in self.base_url.lower():
            return True
        return False

    async def _make_request(self, method: str, endpoint: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """发送HTTP请求到MCP服务（非SSE）"""
        if not self.base_url:
            raise ValueError("MCP服务器URL未配置")
            
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}" if self.api_key else ""
        }
        # 记录最近一次调用
        self.last_call = {"mode": "http", "method": method, "url": url, "endpoint": endpoint, "data": data}
        # 日志：记录HTTP请求详细信息
        self.logger.info(f"HTTP请求：method={method}, endpoint={endpoint}")
        self.logger.debug(f"HTTP请求URL={url}")
        self.logger.debug(f"HTTP请求数据={json.dumps(data, ensure_ascii=False) if data else '{}'}")
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                if method.upper() == "POST":
                    response = await client.post(url, json=data, headers=headers)
                elif method.upper() == "GET":
                    response = await client.get(url, headers=headers)
                else:
                    raise ValueError(f"不支持的HTTP方法: {method}")
                    
                response.raise_for_status()
                # 日志：记录响应概况
                self.logger.info(f"HTTP响应成功：status={response.status_code}")
                self.logger.debug(f"HTTP响应体={response.text[:500]}...")
                # 更新最近调用结果
                try:
                    self.last_call["response"] = response.json()
                except Exception:
                    self.last_call["response_text"] = response.text
                return response.json()
                
            except httpx.TimeoutException:
                self.logger.error("HTTP请求超时")
                self.last_call["error"] = "timeout"
                raise Exception("MCP服务请求超时")
            except httpx.HTTPError as e:
                self.logger.error(f"HTTP错误：{str(e)}")
                self.last_call["error"] = str(e)
                raise Exception(f"MCP服务HTTP错误: {str(e)}")
            except json.JSONDecodeError:
                self.logger.error("响应JSON解析失败")
                self.last_call["error"] = "invalid_json"
                raise Exception("MCP服务返回无效的JSON数据")
            except Exception as e:
                self.logger.exception(f"HTTP请求失败：{str(e)}")
                self.last_call["error"] = str(e)
                raise Exception(f"MCP服务请求失败: {str(e)}")

    async def streamAmapEvents(self) -> AsyncGenerator[Dict[str, Any], None]:
        """建立事件流（优先SSE，备选streamableHTTP）
        说明：官方Agents SDK不再暴露原始SSE事件流；此方法提供兼容占位。
        """
        # 优先使用SSE
        if self.isSseEnabled():
            self.logger.info(f"建立SSE事件流（SDK模式）：url={self.sse_url or self.base_url}")
            try:
                async with MCPServerSse(
                    name="Amap SSE Server",
                    params={
                        "url": self.sse_url or self.base_url,
                        "headers": {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {},
                    },
                    cache_tools_list=True,
                ) as server:
                    # 作为兼容替代：列出工具并发送一次事件
                    tools = await server.list_tools()
                    count = len(tools) if isinstance(tools, (list, tuple)) else 0
                    self.last_call = {"mode": "sse", "event": "tools_list", "count": count}
                    self.logger.info(f"SSE工具数量={count}")
                    yield {"event": "tools_list", "count": count}
                    return
            except Exception as e:
                self.logger.error(f"SSE事件占位流失败：{e}")
                raise Exception(f"SSE事件流不可用：{e}")
        # 其次使用streamableHTTP
        if self.isStreamableEnabled():
            self.logger.info(f"建立streamableHTTP事件流：url={self.streamable_url or self.base_url}")
            stream_client = MCPStreamableClient(self.streamable_url or self.base_url, api_key=self.api_key, timeout=self.timeout)
            async for evt in stream_client.streamEvents():
                self.logger.debug(f"Stream事件：keys={list(evt.keys())}")
                yield evt
            return
        self.logger.error("未启用任何MCP流式模式，请检查配置")
        raise Exception("未启用任何MCP流式模式，请检查配置")

    # ====== 新增：通过SSE调用高德地图工具 ======
    async def amapGeocode(self, address: str, city: Optional[str] = None) -> Dict[str, Any]:
        """高德地理编码（优先SSE，使用Agents SDK）"""
        # 入口日志
        self.logger.info(f"amapGeocode调用：address={address}, city={city}")
        if not self.isSseEnabled():
            raise RuntimeError("未配置SSE地址，无法使用Amap MCP SSE")
        # 记录最近一次调用模式
        self.last_call = {"mode": "sse", "tool": None, "args": {"address": address, **({"city": city} if city else {})}}

        # 辅助：从工具定义中提取可能的参数键
        def _collect_arg_keys(tool_def: Any) -> set:
            keys = set()
            try:
                # 对象风格（Agents SDK Tool对象）
                schema = None
                if hasattr(tool_def, "input_schema"):
                    schema = getattr(tool_def, "input_schema")
                elif hasattr(tool_def, "params_json_schema"):
                    schema = getattr(tool_def, "params_json_schema")
                # 字典风格兜底
                if schema is None and isinstance(tool_def, dict):
                    schema = tool_def.get("inputSchema") or tool_def.get("parameters") or tool_def.get("args") or tool_def.get("arguments")
                if isinstance(schema, dict):
                    props = schema.get("properties") or schema.get("props") or {}
                    if isinstance(props, dict):
                        keys.update([str(k) for k in props.keys()])
                    keys.update([str(k) for k in schema.keys()])
            except Exception:
                pass
            return keys

        async def _call_with_server(tool_name: str, args: Dict[str, Any]) -> Dict[str, Any]:
            """封装创建SSE服务并调用工具，带日志与错误处理"""
            # 统一构建SSE URL，兼容官方?key=形式
            sse_url = (self.sse_url or self.base_url) or ""
            if self.api_key and sse_url and "key=" not in sse_url:
                sep = "&" if "?" in sse_url else "?"
                sse_url = f"{sse_url}{sep}key={self.api_key}"
            async with MCPServerSse(
                name="Amap SSE Server",
                params={
                    "url": sse_url,
                    "headers": {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {},
                },
                cache_tools_list=True,
                max_retry_attempts=1,
                retry_backoff_seconds_base=0.5,
            ) as server:
                self.logger.info(f"调用工具：name={tool_name}, args={args}")
                # 记录最近一次调用
                self.last_call["tool"] = tool_name
                self.last_call["args"] = args
                result = await server.call_tool(tool_name, args)
                # 统一返回字典结构，尽量提取常见字段
                if isinstance(result, dict):
                    self.last_call["response"] = result
                    return result
                # 对象结果兜底序列化
                try:
                    safe_result = json.loads(json.dumps(result, default=lambda o: getattr(o, "__dict__", str(o))))
                    self.last_call["response"] = safe_result
                    return safe_result
                except Exception:
                    self.last_call["response_raw"] = str(result)
                    return {"result": str(result)}

        # 1) 列出工具并选择候选
        try:
            # 统一构建SSE URL，兼容官方?key=形式
            sse_url_list = (self.sse_url or self.base_url) or ""
            if self.api_key and sse_url_list and "key=" not in sse_url_list:
                sep = "&" if "?" in sse_url_list else "?"
                sse_url_list = f"{sse_url_list}{sep}key={self.api_key}"
            async with MCPServerSse(
                name="Amap SSE Server",
                params={
                    "url": sse_url_list,
                    "headers": {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {},
                },
                cache_tools_list=True,
            ) as server:
                tools = await server.list_tools()
        except Exception as e:
            self.logger.error(f"tools/list失败：{e}")
            raise RuntimeError(f"无法列出工具：{e}")

        candidates = []
        for item in (tools or []):
            try:
                name = None
                if hasattr(item, "name"):
                    name = getattr(item, "name")
                elif hasattr(item, "id"):
                    name = getattr(item, "id")
                elif isinstance(item, dict):
                    name = item.get("name") or item.get("id")
                arg_keys = _collect_arg_keys(item)
                candidates.append({"name": str(name or ""), "arg_keys": arg_keys, "raw": item})
            except Exception:
                continue

        def _score(name: str) -> int:
            n = (name or "").lower()
            score = 0
            for kw in ["geocode", "geo", "maps_geo", "maps_geocode", "amap", "map"]:
                if kw in n:
                    score += 1
            return score
        candidates.sort(key=lambda x: _score(x["name"]), reverse=True)
        chosen = candidates[0] if candidates else None
        chosen_name = chosen["name"] if chosen else None
        chosen_keys = chosen["arg_keys"] if chosen else set()

        # 3) 构造参数映射（强制与maps_geo兼容）：仅使用address与可选city
        try:
            self.logger.info(f"选择工具：name={chosen_name}, keys={sorted(list(chosen_keys)) if chosen_keys else []}")
        except Exception:
            pass
        args: Dict[str, Any] = {"address": address}
        if city:
            args["city"] = city
        # 参数映射详细日志
        try:
            self.logger.info(f"参数映射：{json.dumps(args, ensure_ascii=False)}")
        except Exception:
            self.logger.info(f"参数映射（回退打印）：{args}")

        # 4) 调用工具（优先选择发现的工具）
        call_errors = []
        if chosen_name:
            try:
                return await _call_with_server(chosen_name, args)
            except Exception as e:
                self.logger.error(f"工具调用失败：{chosen_name}，错误={e}")
                self.last_call["error"] = str(e)
                call_errors.append(f"{chosen_name}失败: {e}")
        
        # 5) 回退尝试常见工具名与参数组合
        fallback_variants = [
            ("maps_geo", {"address": address, "city": city or ""}),
            ("maps_geocode", {"address": address, "city": city or ""}),
            ("geocode", {"query": address, "city": city or ""}),
            ("maps_geocode", {"keywords": address, "city": city or ""}),
        ]
        for name, params in fallback_variants:
            try:
                self.logger.info(f"回退调用：name={name}, args={params}")
                self.last_call["tool_fallback"] = name
                self.last_call["args_fallback"] = params
                return await _call_with_server(name, params)
            except Exception as e:
                self.logger.error(f"回退调用失败：{name}，错误={e}")
                call_errors.append(f"{name}失败: {e}")
                self.last_call["error"] = str(e)
                continue
        # 全部失败，抛出详细错误
        self.logger.error(f"Amap工具调用失败，尝试记录：{'; '.join(call_errors)}")
        self.last_call["error"] = "; ".join(call_errors)
        raise RuntimeError(f"Amap工具调用失败，尝试记录：{'; '.join(call_errors)}")

    async def health_check(self) -> bool:
        """检查MCP服务健康状态（支持SSE/streamableHTTP/HTTP三种模式，SSE优先）"""
        self.logger.info("执行MCP健康检查")
        try:
            # 1) 优先尝试 SSE（Agents SDK）
            if self.isSseEnabled():
                self.logger.debug("健康检查优先SSE(Agents SDK)")
                try:
                    async with MCPServerSse(
                        name="Amap SSE Server",
                        params={
                            "url": self.sse_url or self.base_url,
                            "headers": {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {},
                        },
                        cache_tools_list=True,
                    ) as server:
                        tools = await server.list_tools()
                        return bool(tools)
                except Exception:
                    pass  # 回退到streamableHTTP或HTTP
            
            # 2) 其次尝试 streamableHTTP
            if self.isStreamableEnabled():
                self.logger.debug("健康检查次选streamableHTTP")
                stream_client = MCPStreamableClient(self.streamable_url or self.base_url, api_key=self.api_key, timeout=5.0)
                async def _first_stream_event():
                    async for evt in stream_client.streamEvents():
                        return True
                    return False
                try:
                    return await asyncio.wait_for(_first_stream_event(), timeout=5.0)
                except Exception:
                    pass  # 回退到HTTP
            
            # 3) 回退到HTTP健康检查
            if not self.base_url:
                return False
            response = await self._make_request("GET", "/health")
            return response.get("status") == "healthy"
        except Exception:
            return False

    async def get_travel_suggestions(self, preferences: Dict[str, Any]) -> Dict[str, Any]:
        """获取旅行建议"""
        """
        向MCP服务发送用户偏好，获取个性化的旅行建议
        
        Args:
            preferences: 用户偏好设置，包含目的地、预算、兴趣等
            
        Returns:
            包含旅行建议的响应数据
        """
        request_data = {
            "type": "travel_suggestions",
            "preferences": preferences,
            "timestamp": "2024-01-01T00:00:00Z"
        }
        return await self._make_request("POST", "/api/suggestions", request_data)

    async def get_destination_info(self, destination: str) -> Dict[str, Any]:
        """获取目的地信息"""
        """
        获取特定目的地的详细信息
        
        Args:
            destination: 目的地名称
            
        Returns:
            包含目的地信息的响应数据
        """
        request_data = {
            "type": "destination_info",
            "destination": destination,
            "timestamp": "2024-01-01T00:00:00Z"
        }
        return await self._make_request("POST", "/api/destination", request_data)

    async def get_itinerary_recommendations(self, trip_details: Dict[str, Any]) -> Dict[str, Any]:
        """获取行程推荐"""
        """
        基于行程详情获取个性化的行程推荐
        
        Args:
            trip_details: 行程详情，包含目的地、时间、预算等
            
        Returns:
            包含行程推荐的响应数据
        """
        request_data = {
            "type": "itinerary_recommendations",
            "trip_details": trip_details,
            "timestamp": "2024-01-01T00:00:00Z"
        }
        return await self._make_request("POST", "/api/itinerary", request_data)

    async def get_travel_guide(self, destination: str, style: str = "comprehensive") -> Dict[str, Any]:
        """获取旅行攻略"""
        """
        获取特定目的地的旅行攻略
        
        Args:
            destination: 目的地名称
            style: 攻略风格（comprehensive/detailed/concise）
            
        Returns:
            包含旅行攻略的响应数据
        """
        request_data = {
            "type": "travel_guide",
            "destination": destination,
            "style": style,
            "timestamp": "2024-01-01T00:00:00Z"
        }
        return await self._make_request("POST", "/api/guide", request_data)

# 创建全局MCP客户端实例
mcp_client = MCPClient(settings)