"""
MCP streamableHTTP 客户端
用于连接和消费采用 streamableHTTP 协议的MCP服务，例如高德MCP
"""

import asyncio
import json
from typing import AsyncGenerator, Dict, Any, Optional

import httpx

class MCPStreamableClient:
    """MCP streamableHTTP 客户端类"""

    def __init__(self, stream_url: str, api_key: Optional[str] = None, timeout: float = 30.0):
        """初始化streamableHTTP客户端
        Args:
            stream_url: streamableHTTP 服务地址，例如 https://mcp.amap.com/mcp?key=xxxx
            api_key: 可选的鉴权token
            timeout: 超时秒数
        """
        self.stream_url = stream_url
        self.api_key = api_key
        self.timeout = timeout
        self._stop = False

    async def _chunk_stream(self) -> AsyncGenerator[bytes, None]:
        """建立HTTP流并逐块读取原始数据
        Returns:
            返回原始字节块
        """
        headers = {
            "Accept": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        while not self._stop:
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    async with client.stream("GET", self.stream_url, headers=headers) as response:
                        response.raise_for_status()
                        async for chunk in response.aiter_bytes():
                            if chunk:
                                yield chunk
            except httpx.TimeoutException:
                # 超时后稍等重试
                await asyncio.sleep(1.0)
            except httpx.HTTPError:
                # HTTP错误稍等重试
                await asyncio.sleep(2.0)
            except Exception:
                # 其他错误稍等重试
                await asyncio.sleep(2.0)

    async def _parse_streamable_event(self, raw: AsyncGenerator[bytes, None]) -> AsyncGenerator[Dict[str, Any], None]:
        """解析streamableHTTP事件格式
        假设返回的内容为按行分隔的JSON或JSONL，每个块可能包含多行，需要按换行切分。
        """
        buffer = b""
        async for chunk in raw:
            buffer += chunk
            while b"\n" in buffer:
                line, buffer = buffer.split(b"\n", 1)
                text = line.decode("utf-8", errors="ignore").strip()
                if not text:
                    continue
                try:
                    obj = json.loads(text)
                except json.JSONDecodeError:
                    # 如果不是完整JSON，则作为原始文本输出
                    obj = {"raw": text}
                # 统一事件结构
                yield {"event": obj.get("event") or "message", "data": obj}
        # 结束时如果有残留缓冲，尝试解析
        tail = buffer.decode("utf-8", errors="ignore").strip()
        if tail:
            try:
                obj = json.loads(tail)
            except json.JSONDecodeError:
                obj = {"raw": tail}
            yield {"event": obj.get("event") or "message", "data": obj}

    async def streamEvents(self) -> AsyncGenerator[Dict[str, Any], None]:
        """对外暴露的事件流接口（streamableHTTP）"""
        raw = self._chunk_stream()
        async for evt in self._parse_streamable_event(raw):
            yield evt

    def stop(self) -> None:
        """停止HTTP流"""
        self._stop = True