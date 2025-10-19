"""
旅游规划AI Agent
集成OpenAI和MCP服务，提供智能旅游规划功能
"""

import openai
import json
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime
from app.config import settings
# 已移除自研 MCPSSEClient 回退逻辑
from app.models.schemas import (
    ChatRequest, ChatResponse, Trip, Guide, UserPreferences,
    TripSuggestion, ItineraryItem
)
import logging
import time
import uuid
from app.agents.mcp_client import mcp_client

# 尝试引入 OpenAI Agents SDK 的 MCPServerSse
try:
    from agents.mcp import MCPServerSse
except Exception:
    MCPServerSse = None

# 新增：尝试引入 Agent 对象（OpenAI Agents SDK）
try:
    from agents import Agent
except Exception:
    Agent = None

class TravelAgent:
    """旅行规划智能体"""

    def __init__(self, settings):
        """初始化旅游规划Agent"""
        base_url = settings.openai_base_url or settings.openai_api_base_url
        if base_url:
            self.client = openai.AsyncOpenAI(api_key=settings.openai_api_key, base_url=base_url)
        else:
            self.client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.conversation_history: Dict[str, List[Dict[str, str]]] = {}
        self.settings = settings
        self.logger = logging.getLogger("travel_agent")
        # 新增：SDK Agent占位，按需初始化
        self.sdk_agent = None

    def _get_system_prompt(self) -> str:
        """获取系统提示词"""
        return """
        你是一个专业的旅游规划助手，具备以下能力：
        
        1. 根据用户需求提供个性化的旅游建议
        2. 帮助用户规划详细的行程安排
        3. 提供目的地的实用信息和建议
        4. 考虑用户的预算、时间和偏好
        5. 推荐合适的住宿、交通和餐饮选项
        
        回复要求：
        - 使用友好、专业的语气
        - 提供具体、实用的建议
        - 考虑用户的实际情况
        - 可以询问更多信息以提供更好的建议
        - 使用中文回复
        """

    def isSseEnabled(self) -> bool:
        """检测是否启用SSE调用MCP服务"""
        if self.settings.mcp_amap_sse_url:
            return True
        if self.settings.mcp_server_url and "sse" in self.settings.mcp_server_url.lower():
            return True
        return False

    async def _waitToolResult(self, event_iter, timeout: float = 8.0) -> Dict[str, Any]:
        """等待工具的SSE事件结果，支持 SDK/自研两种事件源"""
        async def _consume() -> Dict[str, Any]:
            async for evt in event_iter:
                et = evt.get("event")
                data = evt.get("data")
                self.logger.debug(f"SSE事件：event={et}, type={type(data)}")
                if isinstance(data, dict):
                    if "result" in data:
                        return data
                    inner = data.get("data")
                    if isinstance(inner, dict) and ("result" in inner or "address" in inner or "location" in inner):
                        return {"result": inner}
                    if "raw" in data:
                        raw_text = data["raw"]
                        try:
                            parsed = json.loads(raw_text)
                            return parsed if isinstance(parsed, dict) else {"raw": raw_text}
                        except Exception:
                            if isinstance(raw_text, str) and "Accepted" in raw_text:
                                continue
                            return {"raw": raw_text}
                if isinstance(data, str):
                    try:
                        parsed = json.loads(data)
                        return parsed if isinstance(parsed, dict) else {"raw": data}
                    except Exception:
                        if "Accepted" in data:
                            continue
                        return {"raw": data}
            return {"raw": "timeout or no result"}
        try:
            return await asyncio.wait_for(_consume(), timeout=timeout)
        except asyncio.TimeoutError:
            return {"raw": "timeout"}

    async def _listToolsViaSdk(self, server: Any) -> Dict[str, Any]:
        """使用 Agents SDK 列出工具（若不可用返回空结果）"""
        try:
            tools = await server.list_tools()
            return {"result": {"tools": tools}}
        except Exception as e:
            self.logger.error(f"SDK 列出工具失败：{e}")
            return {"result": {"tools": []}}

    async def _callToolViaSdk(self, server: Any, name: str, args: Dict[str, Any]) -> Any:
        """使用 Agents SDK 调用指定工具名"""
        try:
            start = time.perf_counter()
            self.logger.info(f"调用 MCP 工具：name={name}, args={args}")
            # 修正：SDK 采用位置参数调用
            result = await server.call_tool(name, args)
            elapsed_ms = (time.perf_counter() - start) * 1000
            self.logger.info(f"MCP 工具调用完成：name={name}, 用时={elapsed_ms:.1f}ms")
            self.logger.debug(f"MCP 工具返回类型={type(result)}")
            return result
        except Exception as e:
            raise RuntimeError(f"SDK 调用工具失败：{name}，错误={e}")

    async def _amapSseGeocode(self, address: str, city: Optional[str] = None) -> Dict[str, Any]:
        """优先使用 Agents SDK 的 MCPServerSse 调用高德地理编码，失败则回退自研客户端"""
        call_id = str(uuid.uuid4())
        # 记录最近一次调用到共享 mcp_client，便于 /api/mcp/debug/last-call 调试
        try:
            mcp_client.last_call = {
                "mode": "sse",
                "call_id": call_id,
                "tool": None,
                "args": {"address": address, **({"city": city} if city else {})}
            }
        except Exception:
            pass
        self.logger.info(f"SSE地理编码调用开始：call_id={call_id}, address={address}, city={city}")
        if not self.isSseEnabled():
            raise RuntimeError("未配置SSE地址，无法使用Amap MCP SSE")
        sse_url = self.settings.mcp_amap_sse_url or self.settings.mcp_server_url

        # 优先：使用 Agents SDK MCPServerSse
        if MCPServerSse is not None:
            self.logger.info("优先使用 Agents SDK 的 MCPServerSse 进行工具调用")
            try:
                # 统一构建SSE URL，兼容官方?key=形式
                sse_url_new = sse_url or ""
                if self.settings.mcp_api_key and sse_url_new and "key=" not in sse_url_new:
                    sep = "&" if "?" in sse_url_new else "?"
                    sse_url_new = f"{sse_url_new}{sep}key={self.settings.mcp_api_key}"
                # 打印去敏的URL
                try:
                    masked = sse_url_new
                    if "key=" in masked:
                        parts = masked.split("key=")
                        if len(parts) > 1:
                            tail = parts[1]
                            # 截断到下一个&或字符串末尾
                            end_idx = tail.find("&")
                            tail_masked = (tail[:end_idx] if end_idx != -1 else tail)
                            masked = masked.replace(tail_masked, "***")
                    self.logger.info(f"SSE URL：{masked}, call_id={call_id}")
                except Exception:
                    self.logger.info(f"SSE URL 打印失败，call_id={call_id}")

                start_all = time.perf_counter()
                async with MCPServerSse(
                    params={
                        "url": sse_url_new,
                        "headers": {"Authorization": f"Bearer {self.settings.mcp_api_key}"} if self.settings.mcp_api_key else {},
                    },
                    cache_tools_list=True,
                    max_retry_attempts=2,
                    retry_backoff_seconds_base=1.0,
                ) as server:
                    tools_resp = await self._listToolsViaSdk(server)
                    candidates = []
                    if isinstance(tools_resp, dict):
                        result = tools_resp.get("result")
                        if isinstance(result, dict):
                            candidates = result.get("tools") or []
                    normalized = []
                    for item in candidates:
                        try:
                            name = getattr(item, "name", None) or (isinstance(item, dict) and item.get("name")) or ""
                            # 某些 SDK 版本参数结构不同，容错处理
                            params_obj = getattr(item, "parameters", None)
                            if isinstance(params_obj, dict):
                                keys = set(params_obj.keys())
                            else:
                                # 尝试从可能的 json_schema 中提取 keys
                                maybe_schema = getattr(params_obj, "json_schema", None)
                                keys = set((maybe_schema or {}).keys()) if isinstance(maybe_schema, dict) else set()
                            normalized.append({"name": str(name), "arg_keys": keys, "raw": item})
                        except Exception:
                            normalized.append({"name": str(item), "arg_keys": set(), "raw": item})
                    chosen_name: Optional[str] = None
                    chosen_keys: Optional[set] = None
                    name_priority = ["maps_geo", "maps_geocode", "geocode", "maps_geocode_v2", "geo"]
                    for it in normalized:
                        nm = it.get("name", "")
                        for p in name_priority:
                            if p in nm:
                                chosen_name = nm
                                chosen_keys = it.get("arg_keys") or set()
                                break
                        if chosen_name:
                            break
                    # 强制与maps_geo兼容：仅使用address与可选city
                    args: Dict[str, Any] = {"address": address}
                    if city:
                        args["city"] = city
                    # 记录最终参数，便于调试
                    try:
                        self.logger.info(f"最终参数：{json.dumps(args, ensure_ascii=False)}, call_id={call_id}")
                    except Exception:
                        self.logger.info(f"最终参数（回退打印）：{args}, call_id={call_id}")

                    if chosen_name:
                        self.logger.info(f"SDK 调用工具：name={chosen_name}, args={args}, call_id={call_id}")
                        try:
                            mcp_client.last_call["tool"] = chosen_name
                            mcp_client.last_call["args"] = args
                        except Exception:
                            pass
                        res = await self._callToolViaSdk(server, chosen_name, args)
                        elapsed_all_ms = (time.perf_counter() - start_all) * 1000
                        self.logger.info(f"SSE地理编码调用完成：call_id={call_id}, 用时={elapsed_all_ms:.1f}ms")
                        # 直接解析 call_tool 返回结果
                        try:
                            payload: Any
                            if hasattr(res, "model_dump"):
                                payload = res.model_dump()
                            elif isinstance(res, dict):
                                payload = res
                            elif isinstance(res, (list, tuple)):
                                payload = {"items": res}
                            elif isinstance(res, str):
                                try:
                                    payload = json.loads(res)
                                except Exception:
                                    payload = {"raw": res}
                            else:
                                payload = {"raw": str(res)}
                            self.logger.debug(f"MCP 返回解析：type={type(res)}, keys={list(payload.keys()) if isinstance(payload, dict) else 'N/A'}, call_id={call_id}")
                            try:
                                mcp_client.last_call["response"] = payload
                            except Exception:
                                pass
                            return {"result": payload}
                        except Exception as e:
                            self.logger.error(f"解析 MCP 返回失败：{e}")
                    else:
                        self.logger.warning("未在 SDK 工具列表中匹配到地理编码工具")
            except Exception as e:
                self.logger.error(f"SDK MCPServerSse 调用异常：{e}")

        raise RuntimeError("SDK MCPServerSse 调用失败或未匹配到地理编码工具")

    # 新增：初始化并注册Agent与工具
    async def _init_sdk_agent(self) -> bool:
        """初始化Agents SDK的Agent并注册工具，失败返回False"""
        try:
            if Agent is None:
                return False
            if self.sdk_agent is not None:
                return True
            # 创建真正的Agent对象
            self.sdk_agent = Agent(
                name="Travel Planner",
                instructions=(
                    self._get_system_prompt() +
                    "\n\n重要：当需要获取地理位置或坐标时，请调用工具 `geo_lookup`，并避免直接展示原始JSON。"
                )
            )
            # 包装地理编码调用为Agent工具
            async def geo_lookup(address: str, city: Optional[str] = None):
                return await self._amapSseGeocode(address, city)
            input_schema = {
                "type": "object",
                "properties": {
                    "address": {"type": "string", "description": "地理查询的地址或地点名称"},
                    "city": {"type": "string", "description": "可选，限定城市以提高准确性"}
                },
                "required": ["address"]
            }
            desc = "使用高德MCP地理编码服务查询地点的结构化信息（地址与坐标）。"
            # 兼容不同注册方法
            registered = False
            try:
                if hasattr(self.sdk_agent, "register_tool"):
                    self.sdk_agent.register_tool(name="geo_lookup", description=desc, input_schema=input_schema, handler=geo_lookup)
                    registered = True
                elif hasattr(self.sdk_agent, "add_tool"):
                    # 某些版本可能是 (name, handler, description, input_schema)
                    self.sdk_agent.add_tool("geo_lookup", geo_lookup, description=desc, input_schema=input_schema)
                    registered = True
                elif hasattr(self.sdk_agent, "add_tools"):
                    self.sdk_agent.add_tools([
                        {"name": "geo_lookup", "description": desc, "input_schema": input_schema, "handler": geo_lookup}
                    ])
                    registered = True
            except Exception as e:
                self.logger.error(f"注册Agent工具失败：{e}")
            if not registered:
                self.logger.warning("未找到可用的工具注册方法，Agent将以无工具模式运行")
            return True
        except Exception as e:
            self.logger.error(f"初始化Agent失败：{e}")
            self.sdk_agent = None
            return False

    # 新增：通过Agent优先处理消息
    async def _process_via_agent(self, request: ChatRequest) -> Optional[ChatResponse]:
        """尝试使用Agents SDK的Agent处理消息，成功则返回ChatResponse，否则返回None"""
        try:
            ok = await self._init_sdk_agent()
            if not ok or self.sdk_agent is None:
                return None
            # 尝试统一运行接口
            result = None
            content = request.message.strip()
            # 附带简单上下文提示，帮助Agent决策工具调用
            hint = (
                "请根据对话上下文自主决定是否需要地理信息，若需要请调用 geo_lookup。"
            )
            run_ok = False
            try:
                if hasattr(self.sdk_agent, "run"):
                    result = await self.sdk_agent.run(content + "\n\n" + hint)
                    run_ok = True
                elif hasattr(self.sdk_agent, "respond"):
                    result = await self.sdk_agent.respond(content + "\n\n" + hint)
                    run_ok = True
            except Exception as e:
                self.logger.error(f"Agent处理失败：{e}")
                run_ok = False
            if not run_ok or result is None:
                return None
            # 归一化Agent输出
            if isinstance(result, str):
                reply_text = result
            elif isinstance(result, dict):
                reply_text = result.get("content") or json.dumps(result, ensure_ascii=False)
            else:
                reply_text = getattr(result, "content", None) or str(result)
            reply_text = (reply_text or "").strip()
            if not reply_text:
                return None
            # 写入历史与生成建议
            self.conversation_history.setdefault(request.user_id, [])
            self.conversation_history[request.user_id].extend([
                {"role": "user", "content": request.message},
                {"role": "assistant", "content": reply_text}
            ])
            suggestions = await self._generate_suggestions(request.message, reply_text)
            return ChatResponse(response=reply_text, suggestions=suggestions, context={"conversation_id": request.user_id, "agent": True})
        except Exception as e:
            self.logger.error(f"Agent消息处理异常：{e}")
            return None

    async def process_chat_message(self, request: ChatRequest) -> ChatResponse:
        """处理聊天消息"""
        try:
            if request.user_id not in self.conversation_history:
                self.conversation_history[request.user_id] = []
            msg = request.message.strip()
            # 新增：优先尝试通过Agent处理（包含自主工具调用能力）
            agent_response = await self._process_via_agent(request)
            if agent_response is not None:
                return agent_response
            lower = msg.lower()
            has_map_keyword = any(k in msg for k in ["位置", "地图", "在哪里", "地址", "坐标"]) or any(k in lower for k in ["where", "location", "map"])            
            self.logger.info(f"聊天消息接收：user={request.user_id}, 命中地图关键词={has_map_keyword}")
            self.logger.debug(f"SSE启用状态={self.isSseEnabled()}")
            if has_map_keyword and self.isSseEnabled():
                try:
                    cleaned = msg.replace("在哪里", "").replace("位置", "").replace("地图", "").replace("地址", "").strip("？? ")
                    if not cleaned:
                        cleaned = msg
                    # 详细日志：触发MCP服务
                    self.logger.info("正在调用MCP服务...")
                    self.logger.info(f"触发MCP地理编码：query='{cleaned}'")
                    amap_result = await self._amapSseGeocode(cleaned)
                    # 结果摘要日志与容错解析
                    try:
                        def _extract_fields(payload: Any) -> Dict[str, Any]:
                            res = {"name": None, "address": None, "coordinates": None}
                            d = payload
                            # 解包常见结构
                            if isinstance(d, dict) and "data" in d and isinstance(d["data"], dict):
                                d = d["data"]
                            # 选择主记录
                            record = None
                            if isinstance(d, dict):
                                for key in ["geocodes", "pois", "items", "results"]:
                                    arr = d.get(key)
                                    if isinstance(arr, (list, tuple)) and arr and isinstance(arr[0], dict):
                                        record = arr[0]
                                        break
                                if not record and isinstance(d.get("result"), dict):
                                    record = d.get("result")
                                if not record:
                                    record = d
                            else:
                                return res
                            # 名称字段
                            for k in ["name", "title", "poiName", "poi", "place", "formatted_name"]:
                                val = record.get(k)
                                if val:
                                    res["name"] = val
                                    break
                            # 地址字段
                            for k in ["address", "formatted_address", "formattedAddress", "detail", "addr", "full_address"]:
                                val = record.get(k)
                                if val:
                                    res["address"] = val
                                    break
                            # 坐标字段
                            for k in ["location", "coordinates", "lnglat", "point", "coord"]:
                                val = record.get(k)
                                if val:
                                    if isinstance(val, dict):
                                        lng = val.get("lng") or val.get("lon") or val.get("longitude")
                                        lat = val.get("lat") or val.get("latitude")
                                        if lng is not None and lat is not None:
                                            res["coordinates"] = f"{lng},{lat}"
                                        else:
                                            x = val.get("x"); y = val.get("y")
                                            if x is not None and y is not None:
                                                res["coordinates"] = f"{x},{y}"
                                    else:
                                        res["coordinates"] = val
                                    break
                            # 组合经纬度字段
                            if not res["coordinates"]:
                                lng = record.get("lng") or record.get("lon") or record.get("longitude")
                                lat = record.get("lat") or record.get("latitude")
                                if (lng is not None) and (lat is not None):
                                    res["coordinates"] = f"{lng},{lat}"
                            # 地址拼装回退
                            if not res["address"]:
                                comp = []
                                for k in ["province", "city", "district", "township", "street", "street_number"]:
                                    v = record.get(k)
                                    if v:
                                        comp.append(v)
                                if comp:
                                    res["address"] = "".join(comp)
                            return res

                        summary = {}
                        if isinstance(amap_result, dict):
                            payload = amap_result.get("result") or amap_result.get("data") or {}
                            fields = _extract_fields(payload)
                            if not fields.get("name"):
                                fields["name"] = cleaned
                            summary = fields
                            self.logger.info(f"返回结果摘要：{json.dumps(summary, ensure_ascii=False)}")
                            # 额外调试信息：展示可用字段
                            if isinstance(payload, dict):
                                self.logger.debug(f"可用字段：{list(payload.keys())}")
                        else:
                            self.logger.info(f"返回结果(raw)：{amap_result}")
                    except Exception as e:
                        self.logger.warning(f"返回结果解析失败，已回退原始输出：{e}")
                    self.logger.debug(f"MCP返回类型={type(amap_result)}, keys={list(amap_result.keys()) if isinstance(amap_result, dict) else 'N/A'}")

                    # 友好格式化回复，避免原始JSON暴露
                    def _format_deg(lnglat: Any) -> Optional[str]:
                        """将经纬度字符串或对象格式化为度表示"""
                        try:
                            if isinstance(lnglat, str):
                                parts = lnglat.split(",")
                                if len(parts) == 2:
                                    lng = float(parts[0].strip())
                                    lat = float(parts[1].strip())
                                    return f"{lng:.2f}°E, {lat:.2f}°N"
                            if isinstance(lnglat, dict):
                                lng = lnglat.get("lng") or lnglat.get("lon") or lnglat.get("longitude")
                                lat = lnglat.get("lat") or lnglat.get("latitude")
                                if lng is not None and lat is not None:
                                    return f"{float(lng):.2f}°E, {float(lat):.2f}°N"
                        except Exception:
                            return None
                        return None

                    # 意图识别函数（小驼峰命名），根据用户输入判断查询类型
                    def detectIntent(text: str) -> str:
                        """识别查询意图：位置/景点/交通"""
                        t = text.lower()
                        scenic_keywords = ["景点", "玩什么", "看什么", "必去", "有什么景点"]
                        transport_keywords = ["怎么去", "交通", "路线", "车次", "航班", "高铁", "地铁", "公交", "自驾"]
                        if any(k in text for k in scenic_keywords):
                            return "attraction"
                        if any(k in text for k in transport_keywords):
                            return "transport"
                        return "location"

                    # 构造LLM上下文的辅助函数（小驼峰命名），由模型生成自然语言回复
                    async def buildSmartReplyViaLlm(context: Dict[str, Any]) -> Optional[str]:
                        """调用大模型，根据上下文生成自然语言回复，避免原始JSON"""
                        try:
                            # 系统提示：限制输出风格为中文、简洁且不包含代码/原始JSON
                            sys_prompt = (
                                "你是一个专业的中文旅行顾问。根据提供的上下文，以简洁、自然的方式回答。"
                                "不要显示任何原始JSON或代码块。根据意图选择表达：\n"
                                "- location：用1-2句总结位置 + 可选坐标（度表示），不赘述。\n"
                                "- attraction：给出5个热门景点的短列表（中文名+一句亮点），避免长段落。\n"
                                "- transport：概述到达方式（高铁/飞机/自驾等），给出1-2条实用建议。\n"
                                "统一中文，避免多余寒暄。"
                            )
                            user_ctx = json.dumps(context, ensure_ascii=False)
                            messages = [
                                {"role": "system", "content": sys_prompt},
                                {"role": "user", "content": f"请基于以下上下文生成答复：\n{user_ctx}"},
                            ]
                            completion = await self.client.chat.completions.create(
                                model=self.model,
                                messages=messages,
                                max_tokens=500,
                                temperature=0.4,
                            )
                            content = completion.choices[0].message.content.strip()
                            return content if content else None
                        except Exception as e:
                            # 大模型调用失败时，记录调试日志并回退
                            self.logger.debug(f"LLM智能回复生成失败：{e}")
                            return None

                    # 组装上下文并通过LLM生成回复
                    intent = detectIntent(msg)  # 识别用户意图（中文关键词）
                    smart_reply: Optional[str] = None

                    if isinstance(amap_result, dict) and "result" in amap_result:
                        payload = amap_result.get("result")
                        fields = _extract_fields(payload) if isinstance(payload, (dict, list)) else {"name": cleaned}
                        name = fields.get("name") or cleaned
                        addr = fields.get("address")
                        loc = fields.get("coordinates")

                        # 成功日志：地图查询成功（关键业务信息）
                        if loc:
                            self.logger.info(f"地图查询成功，位置：{name}，坐标：{loc}")

                        # 将经纬度格式化为度数，方便用户理解
                        fmt_coord = _format_deg(loc) if loc else None
                        # 构建供大模型参考的上下文（中文键名，避免展示原始JSON）
                        ctx = {
                            "query": cleaned,
                            "intent": intent,
                            "name": name,
                            "address": addr,
                            "coordinates": fmt_coord or (str(loc) if loc else None),
                        }
                        # 可选：加入行政区辅助信息以提高模型可读性
                        try:
                            if isinstance(payload, dict):
                                rec = payload.get("result") or payload.get("data") or payload
                                if isinstance(rec, dict):
                                    district = rec.get("district") or rec.get("city") or rec.get("province")
                                    if district and not ctx.get("address"):
                                        ctx["address"] = district
                        except Exception:
                            pass

                        # 调用大模型生成自然语言回复
                        smart_reply = await buildSmartReplyViaLlm(ctx)
                    else:
                        # MCP返回结构异常的情况下，也尝试让模型基于最少上下文生成回复
                        ctx = {"query": cleaned, "intent": intent}
                        smart_reply = await buildSmartReplyViaLlm(ctx)

                    if smart_reply:
                        # 使用模型生成的智能回复
                        reply = smart_reply
                    else:
                        # 回退：保留简洁且不暴露原始JSON的固定格式
                        reply_lines: List[str] = []
                        if isinstance(amap_result, dict) and "result" in amap_result:
                            payload = amap_result.get("result")
                            fields = _extract_fields(payload) if isinstance(payload, (dict, list)) else {"name": cleaned}
                            name = fields.get("name") or cleaned
                            addr = fields.get("address")
                            loc = fields.get("coordinates")
                            reply_lines.append(f"已定位：{name}")  # 基础名称信息
                            if addr:
                                reply_lines.append(f"位于：{addr}")  # 位置描述更口语化
                            if loc:
                                fmt = _format_deg(loc) or str(loc)
                                reply_lines.append(f"坐标：{fmt}")  # 友好度数显示
                            if not (addr or loc):
                                reply_lines.append("未能提取详细地址或坐标，但已定位名称。")
                        else:
                            reply_lines.append(f"未能解析出结构化位置，但已收到查询：{cleaned}")
                        reply = "\n".join(reply_lines)

                    # 写入对话历史并生成建议（关键：保证后续上下文连贯）
                    self.conversation_history[request.user_id].extend([
                        {"role": "user", "content": request.message},
                        {"role": "assistant", "content": reply}
                    ])
                    suggestions = await self._generate_suggestions(request.message, reply)
                    return ChatResponse(response=reply, suggestions=suggestions, context={"conversation_id": request.user_id, "map": True})
                except Exception as e:
                    # 错误处理日志
                    self.logger.error(f"MCP调用失败：{e}")
                    fallback = f"地图服务暂不可用（{e}），我将继续为您提供文字建议。"
                    self.conversation_history[request.user_id].extend([
                        {"role": "user", "content": request.message},
                        {"role": "assistant", "content": fallback}
                    ])
                    suggestions = await self._generate_suggestions(request.message, fallback)
                    return ChatResponse(response=fallback, suggestions=suggestions, context={"conversation_id": request.user_id, "map": False, "error": str(e)})
            messages = [
                {"role": "system", "content": self._get_system_prompt()},
                *self.conversation_history[request.user_id][-10:],
                {"role": "user", "content": request.message}
            ]
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=1000,
                temperature=0.7
            )
            ai_response = response.choices[0].message.content
            self.conversation_history[request.user_id].extend([
                {"role": "user", "content": request.message},
                {"role": "assistant", "content": ai_response}
            ])
            if len(self.conversation_history[request.user_id]) > 20:
                self.conversation_history[request.user_id] = self.conversation_history[request.user_id][-20:]
            suggestions = await self._generate_suggestions(request.message, ai_response)
            return ChatResponse(
                response=ai_response,
                suggestions=suggestions,
                context={"conversation_id": request.user_id}
            )
        except Exception as e:
            print(f"处理聊天消息时出错: {e}")
            return ChatResponse(
                response="抱歉，我暂时无法处理您的请求。请稍后再试。",
                suggestions=["重新尝试", "联系客服"],
                context={"error": str(e)}
            )

    async def _generate_suggestions(self, user_message: str, ai_response: str) -> List[str]:
        """生成建议选项"""
        suggestions = []
        message_lower = user_message.lower()
        response_lower = ai_response.lower()
        if any(word in message_lower for word in ["目的地", "去哪里", "推荐"]):
            suggestions.extend(["查看更多目的地", "获取详细攻略"])
        if any(word in message_lower for word in["行程", "安排", "计划"]):
            suggestions.extend(["生成详细行程", "查看行程模板"])
        if any(word in message_lower for word in ["预算", "费用", "价格"]):
            suggestions.extend(["预算计算器", "省钱攻略"])
        if any(word in message_lower for word in ["住宿", "酒店", "民宿"]):
            suggestions.extend(["推荐住宿", "住宿对比"])
        if any(word in message_lower for word in ["交通", "怎么去", "出行"]):
            suggestions.extend(["交通方式推荐", "路线规划"])
        if any(word in response_lower for word in ["建议", "推荐", "安排"]):
            suggestions.extend(["查看推荐详情", "保存建议"])
        return list(dict.fromkeys(suggestions))

    async def generate_trip_plan(self, user_preferences: UserPreferences, destination: str, duration: int, budget: Optional[float] = None) -> Trip:
        """生成旅行计划"""
        try:
            prompt = (
                f"请为以下用户生成{duration}天的{destination}旅行计划：\n"
                f"用户偏好：{json.dumps(user_preferences.model_dump(), ensure_ascii=False)}\n"
                f"预算：{budget if budget is not None else '未指定'}\n"
                "请以JSON格式返回，包含每日的行程安排、景点推荐、餐饮建议以及交通方案。"
            )
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是一个专业的旅游规划助手，请根据用户偏好提供详细行程。"},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=2000,
                temperature=0.7
            )
            ai_response = response.choices[0].message.content
            try:
                itinerary_data = json.loads(ai_response)
                itinerary_items = []
                for day in itinerary_data.get("itinerary", []):
                    item = ItineraryItem(**day)
                    itinerary_items.append(item)
                return Trip(
                    id=f"trip_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    user_id=user_preferences.user_id,
                    title=f"{duration}天{destination}之旅",
                    description=f"根据您的偏好定制的{destination}旅行计划",
                    destination=destination,
                    start_date=datetime.now(),
                    end_date=datetime.now(),
                    budget=budget or 0,
                    itinerary=itinerary_items
                )
            except json.JSONDecodeError:
                return Trip(
                    id=f"trip_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    user_id=user_preferences.user_id,
                    title=f"{duration}天{destination}之旅",
                    description="由于AI返回格式无法解析，提供一个简化的行程计划",
                    destination=destination,
                    start_date=datetime.now(),
                    end_date=datetime.now(),
                    budget=budget or 0,
                    itinerary=[]
                )
        except Exception as e:
            print(f"生成行程规划时出错: {e}")
            self.logger.info(f"生成行程规划：user={user_preferences.user_id}, destination={destination}, duration={duration}, budget={budget}")
            self.logger.debug(f"MCP SSE启用状态={self.isSseEnabled()}, 当前行程规划使用OpenAI，不调用MCP")
            return Trip(
                id=f"trip_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                user_id=user_preferences.user_id,
                title=f"{duration}天{destination}之旅",
                description=f"根据您的偏好定制的{destination}旅行计划",
                destination=destination,
                start_date=datetime.now(),
                end_date=datetime.now(),
                budget=budget,
                itinerary=[]
            )

    async def get_travel_suggestions(self, preferences: UserPreferences) -> List[TripSuggestion]:
        """获取旅行建议"""
        try:
            prompt = (
                "请根据以下用户偏好，推荐5个适合的旅行目的地，并为每个目的地提供简要说明：\n" +
                json.dumps(preferences.model_dump(), ensure_ascii=False)
            )
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是一个旅游专家，请基于用户偏好推荐旅行目的地。"},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1500,
                temperature=0.7
            )
            ai_response = response.choices[0].message.content
            try:
                suggestions_data = json.loads(ai_response)
                return [TripSuggestion(**item) for item in suggestions_data[:5]]
            except json.JSONDecodeError:
                return self._get_default_suggestions()
        except Exception as e:
            print(f"获取旅行建议时出错: {e}")
            return self._get_default_suggestions()
    
    def _get_default_suggestions(self) -> List[TripSuggestion]:
        """获取默认旅行建议"""
        return [
            TripSuggestion(
                destination="北京",
                title="古都文化之旅",
                description="探索中国历史文化，游览故宫、长城等著名景点",
                duration="3-5天",
                budget_estimate=2000,
                best_time_to_visit="春秋季节",
                highlights=["故宫", "长城", "天坛", "胡同文化"]
            ),
            TripSuggestion(
                destination="上海",
                title="现代都市体验",
                description="感受国际化大都市的魅力，体验现代与传统的融合",
                duration="2-4天",
                budget_estimate=1500,
                best_time_to_visit="春秋季节",
                highlights=["外滩", "东方明珠", "豫园", "南京路"]
            ),
            TripSuggestion(
                destination="杭州",
                title="江南风光游",
                description="欣赏江南水乡美景，体验诗意般的慢生活",
                duration="2-3天",
                budget_estimate=1000,
                best_time_to_visit="春夏季节",
                highlights=["西湖", "灵隐寺", "千岛湖", "龙井茶园"]
            )
        ]

travel_agent = TravelAgent(settings=settings)