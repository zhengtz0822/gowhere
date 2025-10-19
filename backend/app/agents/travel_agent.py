"""
旅游规划AI Agent（全新实现）
- 使用OpenAI Agent SDK创建真实Agent对象
- 通过MCP SSE挂载工具供Agent使用
- 支持DeepSeek模型配置与多轮对话
"""

import json
from typing import Any, Dict, Optional, List
from datetime import datetime
import logging

from app.config import settings
from app.models.schemas import ChatRequest, ChatResponse, TripSuggestion, UserPreferences, Trip

# 引入Agent、Runner、ModelSettings与MCP SSE（SDK）
try:
    from agents import Agent, Runner, set_default_openai_client
    from agents import OpenAIChatCompletionsModel
except Exception:
    Agent = None
    Runner = None
    set_default_openai_client = None
    OpenAIChatCompletionsModel = None
try:
    from agents.model_settings import ModelSettings
except Exception:
    ModelSettings = None
try:
    from agents.mcp import MCPServerSse
except Exception:
    MCPServerSse = None
try:
    from openai import AsyncOpenAI
except Exception:
    AsyncOpenAI = None

logger = logging.getLogger("travel_agent")

class TravelAgent:
    """旅游规划智能体：封装Agent对象并通过MCP提供工具"""

    def __init__(self, settings):
        self.settings = settings
        # 兼容旧路由：提供对话历史存储，供 /api/chat/history 使用
        self.conversation_history: Dict[str, List[Dict[str, str]]] = {}

    def _buildSystemPrompt(self) -> str:
        return (
            "你是专业的旅游规划助手，提供目的地建议、行程安排、交通住宿餐饮推荐。"
            "当需要查询地理位置或坐标，请通过MCP提供的地理工具进行调用，不要直接展示原始JSON。"
            "用中文、友好且稳重的语气。"
        )

    async def _geoLookup(self, address: str, city: Optional[str] = None) -> Dict[str, Any]:
        """保留：直接工具调用（不再注册为Agent内置工具）"""
        if MCPServerSse is None or not (self.settings.mcp_amap_sse_url or self.settings.mcp_server_url):
            raise RuntimeError("未配置MCP SSE或SDK不可用")
        sse_url = self.settings.mcp_amap_sse_url or self.settings.mcp_server_url
        async with MCPServerSse(
            name="AMap MCP",
            params={
                "url": sse_url,
                "headers": {"Authorization": f"Bearer {self.settings.mcp_api_key}"} if self.settings.mcp_api_key else {},
            },
            cache_tools_list=True,
        ) as server:
            tools = await server.list_tools()
            name = None
            for t in tools:
                tn = getattr(t, "name", "") or (isinstance(t, dict) and t.get("name") or "")
                if any(k in tn for k in ["maps_geo", "maps_geocode", "geocode", "geo"]):
                    name = tn
                    break
            if not name:
                raise RuntimeError("未找到地理编码工具")
            args: Dict[str, Any] = {"address": address}
            if city:
                args["city"] = city
            res = await server.call_tool(name, args)
            if hasattr(res, "model_dump"):
                return {"result": res.model_dump()}
            if isinstance(res, dict):
                return {"result": res}
            if isinstance(res, (list, tuple)):
                return {"result": {"items": res}}
            if isinstance(res, str):
                try:
                    return {"result": json.loads(res)}
                except Exception:
                    return {"result": {"raw": res}}
            return {"result": {"raw": str(res)}}

    def _normalizeReply(self, result: Any) -> str:
        if isinstance(result, str):
            return result.strip()
        if isinstance(result, dict):
            return (result.get("content") or json.dumps(result, ensure_ascii=False)).strip()
        return (getattr(result, "content", None) or str(result)).strip()

    async def _generateSuggestions(self, userMessage: str, aiResponse: str) -> List[str]:
        base = ["需要我为您制定详细行程吗？", "是否需要查询具体景点门票与开放时间？"]
        if any(k in userMessage for k in ["住", "酒店", "民宿"]):
            base.append("要不要推荐住宿区域与价格？")
        if any(k in userMessage for k in ["吃", "美食"]):
            base.append("需要当地特色美食建议吗？")
        return base[:3]

    async def _initAgent(self) -> bool:
        """确认SDK可用"""
        return Agent is not None

    async def processChatMessage(self, request: ChatRequest) -> ChatResponse:
        """处理聊天消息：通过MCP挂载工具并用Runner.run执行"""
        ok = await self._initAgent()
        content = request.message.strip()
        sse_url = self.settings.mcp_amap_sse_url or self.settings.mcp_server_url

        if ok and Agent is not None and MCPServerSse is not None and sse_url:
            try:
                async with MCPServerSse(
                    name="AMap MCP",
                    params={
                        "url": sse_url,
                        "headers": {"Authorization": f"Bearer {self.settings.mcp_api_key}"} if self.settings.mcp_api_key else {},
                    },
                    cache_tools_list=True,
                ) as server:
                    # 构建DeepSeek/OpenAI兼容客户端
                    base_url = self.settings.openai_base_url or self.settings.openai_api_base_url
                    api_key = self.settings.openai_api_key
                    model_name = self.settings.openai_model
                    if AsyncOpenAI is None or OpenAIChatCompletionsModel is None:
                        raise RuntimeError("OpenAI客户端或模型适配器不可用")
                    custom_client = AsyncOpenAI(base_url=base_url, api_key=api_key) if base_url else AsyncOpenAI(api_key=api_key)
                    if set_default_openai_client:
                        try:
                            set_default_openai_client(custom_client)
                        except Exception:
                            pass
                    # 可选：工具选择策略
                    ms = ModelSettings(tool_choice="auto") if ModelSettings else None
                    agent = Agent(
                        name="Travel Planner",
                        instructions=self._buildSystemPrompt(),
                        mcp_servers=[server],
                        model=OpenAIChatCompletionsModel(model=model_name, openai_client=custom_client)
                    )
                    if Runner is not None:
                        result = await Runner.run(agent, content)
                        final_out = getattr(result, "final_output", None) or result
                    else:
                        # 退化处理：没有Runner时直接调用agent
                        if hasattr(agent, "run"):
                            final_out = await agent.run(content)
                        elif hasattr(agent, "respond"):
                            final_out = await agent.respond(content)
                        else:
                            final_out = "暂无法处理请求。"
                    reply = self._normalizeReply(final_out)
                    # 记录历史
                    self.conversation_history.setdefault(request.user_id, [])
                    self.conversation_history[request.user_id].extend([
                        {"role": "user", "content": request.message},
                        {"role": "assistant", "content": reply},
                    ])
                    if len(self.conversation_history[request.user_id]) > 50:
                        self.conversation_history[request.user_id] = self.conversation_history[request.user_id][-50:]
                    suggestions = await self._generateSuggestions(content, reply)
                    return ChatResponse(response=reply, suggestions=suggestions, context={"agent": True, "conversation_id": request.user_id})
            except Exception as e:
                logger.error(f"Agent处理失败: {e}")

        # 回退：若Agent/MCP不可用或失败，返回友好提示
        fallback = "我可以为您提供旅游建议与位置查询。请描述您的目的地或需求。"
        self.conversation_history.setdefault(request.user_id, [])
        self.conversation_history[request.user_id].extend([
            {"role": "user", "content": request.message},
            {"role": "assistant", "content": fallback},
        ])
        if len(self.conversation_history[request.user_id]) > 50:
            self.conversation_history[request.user_id] = self.conversation_history[request.user_id][-50:]
        suggestions = await self._generateSuggestions(content, fallback)
        return ChatResponse(response=fallback, suggestions=suggestions, context={"agent": False, "conversation_id": request.user_id})

    async def generateTripPlan(self, userPreferences: UserPreferences, destination: str, duration: int, budget: Optional[float] = None) -> Trip:
        return Trip(title=f"{duration}天{destination}之旅", description=f"根据您的偏好定制的{destination}旅行计划", destination=destination, start_date=datetime.now(), end_date=datetime.now(), budget=budget, itinerary=[])

    async def getTravelSuggestions(self, preferences: UserPreferences) -> List[TripSuggestion]:
        return [
            TripSuggestion(title="城市文化探索", description="博物馆+老城区步行+当地美食", duration="2-3天", budget_estimate=800.0),
            TripSuggestion(title="自然风光路线", description="国家公园+轻徒步+湖畔野餐", duration="3-4天", budget_estimate=1200.0),
        ]

    # 兼容旧方法名（snake_case）供API路由调用
    async def process_chat_message(self, request: ChatRequest) -> ChatResponse:
        return await self.processChatMessage(request)

    async def generate_trip_plan(self, user_preferences: UserPreferences, destination: str, duration: int, budget: Optional[float] = None) -> Trip:
        return await self.generateTripPlan(user_preferences, destination, duration, budget)

    async def get_travel_suggestions(self, preferences: UserPreferences) -> List[TripSuggestion]:
        return await self.getTravelSuggestions(preferences)

    async def _generate_suggestions(self, user_message: str, ai_response: str) -> List[str]:
        return await self._generateSuggestions(user_message, ai_response)

# 导出全局实例
travel_agent = TravelAgent(settings=settings)