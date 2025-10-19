"""
MCP SSE客户端
用于连接和消费采用SSE(Server-Sent Events)协议的MCP服务，例如高德MCP
"""

import asyncio
import json
from typing import AsyncGenerator, Dict, Any, Optional

import httpx
from urllib.parse import urlparse, urljoin, urlencode, urlunparse, parse_qsl

import logging

class MCPSSEClient:
    """MCP SSE客户端类"""

    def __init__(self, sse_url: str, api_key: Optional[str] = None, timeout: float = 30.0):
        """初始化SSE客户端
        Args:
            sse_url: SSE服务的地址，例如 https://mcp.amap.com/sse?key=xxxx
            api_key: 可选的鉴权token（如果SSE需要额外鉴权）
            timeout: 超时秒数
        """
        self.sse_url = sse_url
        self.api_key = api_key
        self.timeout = timeout
        self._stop = False
        # 保存SSE握手返回的Cookie，用于后续JSON-RPC请求维持会话
        self._cookies: Dict[str, str] = {}
        # 保存服务端下发的sessionId与消息端点
        self._session_id: Optional[str] = None
        self._endpoint_url: Optional[str] = None
        # 创建日志记录器（中文日志）
        self.logger = logging.getLogger("mcp_sse_client")

    async def _event_stream(self) -> AsyncGenerator[str, None]:
        """建立SSE连接并按行生成事件数据
        Returns:
            逐行返回SSE事件原始文本
        """
        headers = {
            "Accept": "text/event-stream",
        }
        # 如果提供了api_key，放到Authorization头
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        else:
            # 若未提供api_key，但sse_url的query包含key，尝试使用该key作为Bearer
            try:
                parsed = urlparse(self.sse_url)
                query = dict(parse_qsl(parsed.query))
                url_key = query.get("key")
                if url_key:
                    headers["Authorization"] = f"Bearer {url_key}"
            except Exception:
                pass

        while not self._stop:
            try:
                # 使用httpx的流式请求
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    # 重要：使用GET打开SSE流
                    async with client.stream("GET", self.sse_url, headers=headers) as response:
                        response.raise_for_status()
                        # 保存服务端返回的Cookie
                        try:
                            jar = response.cookies
                            if jar:
                                self._cookies = {k: v for k, v in jar.items()}
                                self.logger.debug(f"握手Cookie捕获：{self._cookies}")
                            else:
                                set_cookie = response.headers.get("Set-Cookie")
                                if set_cookie:
                                    parts = set_cookie.split(";")
                                    kv = parts[0].split("=", 1)
                                    if len(kv) == 2:
                                        self._cookies[kv[0]] = kv[1]
                                        self.logger.debug(f"Set-Cookie兜底捕获：{self._cookies}")
                        except Exception:
                            pass
                        async for line in response.aiter_lines():
                            if line.startswith(":"):
                                continue
                            yield line
            except httpx.TimeoutException:
                self.logger.warning("SSE连接超时，重试中...")
                await asyncio.sleep(1.0)
            except httpx.HTTPError as e:
                self.logger.error(f"SSE HTTP错误：{e}")
                await asyncio.sleep(2.0)
            except Exception as e:
                self.logger.exception(f"SSE其他错误：{e}")
                await asyncio.sleep(2.0)

    async def _parse_sse_event(self, raw_lines: AsyncGenerator[str, None]) -> AsyncGenerator[Dict[str, Any], None]:
        """解析SSE事件，将多行组合为一个完整事件
        SSE事件通常形如：
            event: message
            data: {"foo": "bar"}
        或仅有data行：
            data: ...
        Returns:
            解析后的事件字典，例如 {"event": "message", "data": {...}}
        """
        event_type: Optional[str] = None
        data_buf: list[str] = []
        async for line in raw_lines:
            if line.startswith("event:"):
                # 收到新的event类型
                event_type = line[len("event:"):].strip()
            elif line.startswith("data:"):
                # 收集data片段（可能多行）
                data_buf.append(line[len("data:"):].strip())
            elif line == "":
                # 空行表示一个事件结束
                if data_buf:
                    raw_data = "\n".join(data_buf)
                    try:
                        parsed = json.loads(raw_data)
                    except json.JSONDecodeError:
                        parsed = {"raw": raw_data}
                    # 捕获可能的sessionId字段（JSON或原始字符串）
                    if isinstance(parsed, dict):
                        sid = parsed.get("sessionId") or parsed.get("session_id") or parsed.get("session") or None
                        if isinstance(sid, str) and sid:
                            self._session_id = sid
                            self.logger.info(f"捕获sessionId：{sid}")
                    else:
                        # 非dict时，尝试从raw字符串识别sessionId
                        text = str(parsed)
                        if "sessionId" in text:
                            # 简单提取：sessionId=xxxx 或 "sessionId":"xxxx"
                            import re
                            m = re.search(r"sessionId\s*[=:]\s*\"?([A-Za-z0-9_-]+)\"?", text)
                            if m:
                                self._session_id = m.group(1)
                                self.logger.info(f"正则提取sessionId：{self._session_id}")
                        elif (event_type or "").lower() in ("session", "init", "handshake"):
                            # 事件名暗示会话，尝试将文本作为sid
                            if isinstance(parsed, str) and parsed:
                                self._session_id = parsed
                                self.logger.info(f"事件名提取sessionId：{self._session_id}")
                    yield {"event": event_type or "message", "data": parsed}
                # 重置缓冲
                event_type = None
                data_buf = []
            else:
                # 其他情况，直接忽略或追加
                # 这里我们将非标准行也作为data的一部分
                data_buf.append(line)
        # 流结束时，如果有缓冲也尝试输出
        if data_buf:
            raw_data = "\n".join(data_buf)
            try:
                parsed = json.loads(raw_data)
            except json.JSONDecodeError:
                parsed = {"raw": raw_data}
            # 捕获可能的sessionId字段
            if isinstance(parsed, dict):
                sid = parsed.get("sessionId") or parsed.get("session_id") or parsed.get("session") or None
                if isinstance(sid, str) and sid:
                    self._session_id = sid
                    self.logger.info(f"结束缓冲提取sessionId：{self._session_id}")
            yield {"event": event_type or "message", "data": parsed}

    async def streamEvents(self) -> AsyncGenerator[Dict[str, Any], None]:
        """对外暴露的事件流接口
        逐个返回解析后的SSE事件
        """
        raw = self._event_stream()
        async for evt in self._parse_sse_event(raw):
            yield evt

    def stop(self) -> None:
        """停止SSE连接"""
        self._stop = True

    # ====== 新增：SSE会话与工具调用辅助方法 ======
    async def getMessageEndpoint(self) -> Optional[str]:
        """获取消息端点URL
        说明：当SSE连接建立后，服务会推送 event:endpoint，data为消息端点路径
        返回完整可POST的消息端点URL
        """
        # 已缓存则直接返回
        if self._endpoint_url:
            return self._endpoint_url
        # 解析基础域名
        parsed = urlparse(self.sse_url)
        base = f"{parsed.scheme}://{parsed.netloc}"
        # 保留原query（如key）以传播到消息端点
        base_query_pairs = dict(parse_qsl(parsed.query))
        raw = self._event_stream()
        async for evt in self._parse_sse_event(raw):
            # 捕获并缓存可能的sessionId事件
            data = evt.get("data")
            if isinstance(data, dict):
                sid = data.get("sessionId") or data.get("session_id")
                if isinstance(sid, str) and sid:
                    self._session_id = sid
            if evt.get("event") == "endpoint":
                # 端点事件
                data = evt.get("data")
                if isinstance(data, dict) and "raw" in data:
                    path = data["raw"]
                elif isinstance(data, str):
                    path = data
                else:
                    path = str(data)
                # 拼接完整URL并附加query参数
                full = urljoin(base + "/", path.lstrip("/"))
                full_parsed = urlparse(full)
                merged_query = {**dict(parse_qsl(full_parsed.query)), **base_query_pairs}
                # 若端点未携带sessionId，而我们已缓存，则追加
                if self._session_id and "sessionId" not in merged_query:
                    merged_query["sessionId"] = self._session_id
                full_with_query = urlunparse((
                    full_parsed.scheme,
                    full_parsed.netloc,
                    full_parsed.path,
                    full_parsed.params,
                    urlencode(merged_query),
                    full_parsed.fragment,
                ))
                # 缓存端点
                self._endpoint_url = full_with_query
                self.logger.info(f"消息端点构造完成：{self._endpoint_url}")
                return full_with_query
        # 未获取到端点
        return None

    async def postJsonRpc(self, endpoint_url: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """发送JSON-RPC请求到消息端点
        参数：
            endpoint_url: 消息端点完整URL
            payload: JSON-RPC请求体，例如 {"jsonrpc":"2.0","id":"1","method":"tools/list","params":{}}
        返回：响应JSON字典
        """
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "gowhere-backend/1.0"
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        else:
            # 若未提供api_key，但endpoint的query包含key，尝试使用该key作为Bearer
            try:
                parsed = urlparse(endpoint_url)
                query = dict(parse_qsl(parsed.query))
                url_key = query.get("key")
                if url_key:
                    headers["Authorization"] = f"Bearer {url_key}"
            except Exception:
                pass
        # 自动注入sessionId到payload.params（如果端点URL包含该查询参数或已缓存）
        try:
            parsed = urlparse(endpoint_url)
            query = dict(parse_qsl(parsed.query))
            session_id = query.get("sessionId") or self._session_id
            api_key = query.get("key")
            if not isinstance(payload.get("params"), dict):
                payload["params"] = {}
            if session_id and "sessionId" not in payload["params"]:
                payload["params"]["sessionId"] = session_id
            if api_key and "key" not in payload["params"]:
                payload["params"]["key"] = api_key
        except Exception:
            pass
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                # 携带Cookie与X-Session-Id（若可用）
                extra_headers = headers.copy()
                try:
                    parsed = urlparse(endpoint_url)
                    query = dict(parse_qsl(parsed.query))
                    sid = query.get("sessionId") or self._session_id
                    if sid:
                        extra_headers["X-Session-Id"] = sid
                except Exception:
                    pass
                cookies = self._cookies if hasattr(self, "_cookies") else None
                resp = await client.post(endpoint_url, json=payload, headers=extra_headers, cookies=cookies)
                # 日志：记录JSON-RPC请求
                self.logger.info(f"JSON-RPC请求：url={endpoint_url}, method={payload.get('method')}")
                self.logger.debug(f"JSON-RPC载荷={payload}")
                # 记录状态码与X-Session-Id头
                self.logger.info(f"JSON-RPC响应状态：{resp.status_code}")
                self.logger.debug(f"请求头X-Session-Id={extra_headers.get('X-Session-Id')}")
                resp.raise_for_status()
                try:
                    body = resp.json()
                    self.logger.debug(f"JSON-RPC响应体={body}")
                    return body
                except json.JSONDecodeError:
                    raw_bytes = await resp.aread()
                    # 优先按UTF-8解码，失败则替换非法字符
                    try:
                        raw_text = raw_bytes.decode("utf-8")
                    except Exception:
                        raw_text = raw_bytes.decode("utf-8", errors="replace")
                    # 二次尝试解析为JSON
                    try:
                        body = json.loads(raw_text)
                        self.logger.debug(f"JSON-RPC响应体(二次解析)={body}")
                        return body
                    except Exception:
                        self.logger.warning("JSON-RPC响应非JSON，返回raw文本")
                        return {"raw": raw_text}
            except httpx.HTTPStatusError as e:
                body = e.response.text if e.response is not None else str(e)
                self.logger.error(f"JSON-RPC状态错误：code={e.response.status_code if e.response else None}, body={body}")
                return {"error": "HTTPStatusError", "status": e.response.status_code if e.response else None, "body": body}
            except httpx.HTTPError as e:
                self.logger.error(f"JSON-RPC HTTP错误：{str(e)}")
                return {"error": "HTTPError", "message": str(e)}

    async def listTools(self) -> Dict[str, Any]:
        """列出可用工具（JSON-RPC: tools/list）"""
        endpoint = await self.getMessageEndpoint()
        if not endpoint:
            raise RuntimeError("未获取到消息端点，SSE会话可能未建立")
        payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
        return await self.postJsonRpc(endpoint, payload)

    async def callTool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """调用指定工具（JSON-RPC: tools/call）
        参数：
            name: 工具名称，例如 'maps_geo' 或 'maps_geocode'
            arguments: 工具参数字典
        返回：响应结果
        """
        endpoint = await self.getMessageEndpoint()
        if not endpoint:
            raise RuntimeError("未获取到消息端点，SSE会话可能未建立")
        payload = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        }
        return await self.postJsonRpc(endpoint, payload)