# 旅游规划App - 前后端分离架构设计

## 1. 架构概览

### 1.1 架构调整说明

**原方案问题**：在前端直接调用MCP服务存在以下问题：
- 🔒 **安全风险**：API密钥暴露在前端
- 🚫 **CORS限制**：跨域请求问题
- 💰 **成本控制**：无法做请求缓存和限流
- 🔄 **状态管理**：复杂的多服务调用状态难以管理
- 📱 **性能问题**：移动端网络环境复杂

**新方案优势**：采用后端Python服务统一处理MCP调用
- ✅ **安全可控**：API密钥安全存储在后端
- ✅ **统一缓存**：后端统一处理数据缓存
- ✅ **错误处理**：统一的错误处理和降级策略
- ✅ **性能优化**：后端可做请求合并和预处理
- ✅ **扩展性强**：易于添加新的MCP服务

### 1.2 新架构图

```mermaid
graph TD
    A[React Native App] --> B[FastAPI Backend]
    B --> C[高德地图MCP Client]
    B --> D[携程MCP Client]
    B --> E[大模型API]
    B --> F[数据库]
    
    subgraph "前端层"
        A
    end
    
    subgraph "后端服务层"
        B
        F
    end
    
    subgraph "MCP服务层"
        C
        D
    end
    
    subgraph "AI服务层"
        E
    end
```

## 2. 前端职责（React Native）

### 2.1 核心职责
- 🎨 **UI展示**：Material Design 3界面渲染
- 📝 **用户交互**：表单输入、按钮点击等交互处理
- 💾 **本地缓存**：用户偏好、历史记录、离线数据
- 🔄 **状态管理**：组件状态、页面导航状态
- 📡 **API通信**：与后端服务的HTTP/WebSocket通信
- 📱 **设备能力**：相机、定位、存储等设备功能

### 2.2 不再负责的内容
- ❌ MCP服务直接调用
- ❌ API密钥管理
- ❌ 复杂的业务逻辑处理
- ❌ 多服务数据整合

### 2.3 前端架构
```typescript
// 前端项目结构
src/
├── components/          # 通用组件
│   ├── ui/             # Material Design 3组件
│   ├── common/         # 业务通用组件
│   └── forms/          # 表单组件
├── screens/            # 页面组件
│   ├── chat/           # 对话页面
│   ├── guide/          # 攻略页面
│   ├── trip/           # 行程页面
│   └── profile/        # 个人中心
├── services/           # API服务
│   ├── api.ts          # HTTP客户端
│   ├── websocket.ts    # WebSocket客户端
│   └── storage.ts      # 本地存储
├── store/              # 状态管理
│   ├── slices/         # Redux切片
│   └── index.ts        # Store配置
├── hooks/              # 自定义Hooks
├── utils/              # 工具函数
└── types/              # TypeScript类型定义
```

## 3. 后端职责（Python FastAPI）

### 3.1 核心职责
- 🔧 **MCP服务管理**：统一管理和调用各个MCP服务
- 🤖 **AI对话处理**：大模型API调用和对话状态管理
- 💼 **业务逻辑**：行程规划算法、数据整合逻辑
- 🔐 **认证授权**：用户认证、API权限管理
- 💾 **数据持久化**：用户数据、行程数据、对话记录存储
- 🚀 **性能优化**：缓存策略、请求合并、异步处理

### 3.2 后端架构
```python
# 后端项目结构
backend/
├── app/
│   ├── api/                    # API路由
│   │   ├── v1/                # API版本控制
│   │   │   ├── auth.py        # 认证相关
│   │   │   ├── chat.py        # 对话API
│   │   │   ├── trip.py        # 行程API
│   │   │   └── user.py        # 用户API
│   ├── core/                   # 核心配置
│   │   ├── config.py          # 配置管理
│   │   ├── security.py        # 安全配置
│   │   └── database.py        # 数据库连接
│   ├── models/                 # 数据模型
│   │   ├── user.py            # 用户模型
│   │   ├── trip.py            # 行程模型
│   │   └── chat.py            # 对话模型
│   ├── services/               # 业务服务
│   │   ├── mcp/               # MCP服务集成
│   │   │   ├── __init__.py
│   │   │   ├── amap_client.py # 高德地图MCP
│   │   │   ├── ctrip_client.py # 携程MCP
│   │   │   └── base.py        # MCP基类
│   │   ├── ai/                # AI服务
│   │   │   ├── __init__.py
│   │   │   ├── agent/         # Agent框架
│   │   │   │   ├── __init__.py
│   │   │   │   ├── base.py    # Agent抽象基类
│   │   │   │   ├── openai_agent.py # OpenAI Agent SDK实现
│   │   │   │   └── travel_agent.py   # 旅游规划专用Agent
│   │   │   ├── tools/         # Agent工具
│   │   │   │   ├── __init__.py
│   │   │   │   ├── mcp_tools.py     # MCP服务工具
│   │   │   │   ├── travel_tools.py  # 旅游专用工具
│   │   │   │   └── utils.py         # 工具函数
│   │   │   ├── conversation.py      # 对话管理
│   │   │   └── state_manager.py     # 状态管理
│   │   └── trip/              # 行程规划服务
│   │       ├── __init__.py
│   │       ├── planner.py     # 规划算法
│   │       └── optimizer.py   # 优化算法
│   ├── schemas/                # Pydantic模型
│   ├── utils/                  # 工具函数
│   └── main.py                 # 应用入口
├── tests/                      # 测试文件
├── requirements.txt            # 依赖包
└── Dockerfile                  # 容器配置
```

## 4. MCP服务集成设计

### 4.1 MCP客户端基类
```python
# app/services/mcp/base.py
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import httpx
import asyncio
from tenacity import retry, stop_after_attempt, wait_exponential

class MCPClientBase(ABC):
    """MCP客户端基类，定义通用接口"""
    
    def __init__(self, api_key: str, base_url: str):
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')
        self.client = httpx.AsyncClient(timeout=30.0)
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10)
    )
    async def _make_request(
        self, 
        method: str, 
        endpoint: str, 
        params: Optional[Dict] = None,
        data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """发送HTTP请求，带重试机制"""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        try:
            response = await self.client.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                json=data
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            # 记录错误日志
            logger.error(f"MCP请求失败: {e.response.status_code} - {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"MCP请求异常: {str(e)}")
            raise
    
    @abstractmethod
    async def search(self, query: str, **kwargs) -> Dict[str, Any]:
        """搜索接口"""
        pass
    
    @abstractmethod
    async def get_detail(self, id: str) -> Dict[str, Any]:
        """获取详情"""
        pass
    
    async def close(self):
        """关闭HTTP客户端"""
        await self.client.aclose()
```

### 4.2 高德地图MCP客户端
```python
# app/services/mcp/amap_client.py
from typing import Dict, Any, List, Optional
from .base import MCPClientBase

class AmapMCPClient(MCPClientBase):
    """高德地图MCP客户端"""
    
    def __init__(self, api_key: str):
        super().__init__(api_key, "https://restapi.amap.com")
    
    async def search_poi(self, keywords: str, city: str = None) -> List[Dict[str, Any]]:
        """搜索POI（兴趣点）"""
        params = {
            'keywords': keywords,
            'key': self.api_key,
            'extensions': 'all'
        }
        if city:
            params['city'] = city
        
        result = await self._make_request('GET', 'v3/place/text', params=params)
        return result.get('pois', [])
    
    async def get_route_planning(
        self, 
        origin: str, 
        destination: str, 
        strategy: int = 10
    ) -> Dict[str, Any]:
        """路径规划"""
        params = {
            'origin': origin,
            'destination': destination,
            'strategy': strategy,
            'key': self.api_key
        }
        
        result = await self._make_request('GET', 'v3/direction/driving', params=params)
        return result.get('route', {})
    
    async def get_geocode(self, address: str, city: str = None) -> Dict[str, Any]:
        """地理编码"""
        params = {
            'address': address,
            'key': self.api_key
        }
        if city:
            params['city'] = city
        
        result = await self._make_request('GET', 'v3/geocode/geo', params=params)
        return result.get('geocodes', [{}])[0]
    
    async def search_around(
        self, 
        location: str, 
        keywords: str, 
        radius: int = 3000
    ) -> List[Dict[str, Any]]:
        """周边搜索"""
        params = {
            'location': location,
            'keywords': keywords,
            'radius': radius,
            'key': self.api_key,
            'extensions': 'all'
        }
        
        result = await self._make_request('GET', 'v3/place/around', params=params)
        return result.get('pois', [])
```

### 4.3 携程MCP客户端
```python
# app/services/mcp/ctrip_client.py
from typing import Dict, Any, List, Optional
from datetime import datetime
from .base import MCPClientBase

class CtripMCPClient(MCPClientBase):
    """携程MCP客户端"""
    
    def __init__(self, api_key: str):
        super().__init__(api_key, "https://openapi.ctrip.com")
    
    async def search_hotels(
        self, 
        city_id: str, 
        check_in: str, 
        check_out: str,
        price_range: Optional[tuple] = None
    ) -> List[Dict[str, Any]]:
        """搜索酒店"""
        data = {
            'cityId': city_id,
            'checkIn': check_in,
            'checkOut': check_out,
            'pageIndex': 1,
            'pageSize': 20
        }
        
        if price_range:
            data['minPrice'] = price_range[0]
            data['maxPrice'] = price_range[1]
        
        result = await self._make_request('POST', 'hotel/search', data=data)
        return result.get('hotels', [])
    
    async def get_hotel_detail(self, hotel_id: str) -> Dict[str, Any]:
        """获取酒店详情"""
        params = {
            'hotelId': hotel_id,
            'key': self.api_key
        }
        
        result = await self._make_request('GET', 'hotel/detail', params=params)
        return result.get('hotel', {})
    
    async def search_attractions(self, city_id: str) -> List[Dict[str, Any]]:
        """搜索景点"""
        params = {
            'cityId': city_id,
            'key': self.api_key,
            'pageIndex': 1,
            'pageSize': 50
        }
        
        result = await self._make_request('GET', 'attraction/search', params=params)
        return result.get('attractions', [])
    
    async def get_attraction_detail(self, attraction_id: str) -> Dict[str, Any]:
        """获取景点详情"""
        params = {
            'attractionId': attraction_id,
            'key': self.api_key
        }
        
        result = await self._make_request('GET', 'attraction/detail', params=params)
        return result.get('attraction', {})
```

## 5. AI对话系统设计

### 5.1 AI Agent框架设计

#### 5.1.1 Agent抽象层设计
```python
# app/services/ai/agent/base.py
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Callable
from enum import Enum

class AgentType(Enum):
    """Agent类型枚举"""
    OPENAI = "openai"
    LANGGRAPH = "langgraph"  # 未来扩展

class AgentStatus(Enum):
    """Agent状态枚举"""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    ERROR = "error"

class BaseAgent(ABC):
    """Agent抽象基类，定义通用接口"""
    
    def __init__(self, name: str, agent_type: AgentType):
        self.name = name
        self.type = agent_type
        self.status = AgentStatus.IDLE
        self.tools: Dict[str, Callable] = {}
        self.conversation_history: List[Dict[str, Any]] = []
    
    @abstractmethod
    async def initialize(self, config: Dict[str, Any]) -> None:
        """初始化Agent"""
        pass
    
    @abstractmethod
    async def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """运行Agent"""
        pass
    
    @abstractmethod
    async def add_tool(self, tool_name: str, tool_function: Callable) -> None:
        """添加工具"""
        pass
    
    @abstractmethod
    async def get_state(self) -> Dict[str, Any]:
        """获取Agent状态"""
        pass
    
    def add_message(self, role: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """添加对话消息"""
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        self.conversation_history.append(message)
    
    def get_conversation_context(self, last_n: int = 10) -> str:
        """获取对话上下文"""
        recent_messages = self.conversation_history[-last_n:]
        return json.dumps(recent_messages, ensure_ascii=False, indent=2)
```

#### 5.1.2 OpenAI Agent SDK实现
```python
# app/services/ai/agent/openai_agent.py
from typing import Dict, Any, List, Optional, Callable
from openai import OpenAI
from openai.agents import Agent, Tool
import json
from datetime import datetime
from .base import BaseAgent, AgentType, AgentStatus

class OpenAITravelAgent(BaseAgent):
    """基于OpenAI Agent SDK的旅游规划Agent"""
    
    def __init__(self, name: str = "travel_planner", api_key: str = None):
        super().__init__(name, AgentType.OPENAI)
        self.client = OpenAI(api_key=api_key)
        self.agent = None
        self.system_prompt = """你是一个专业的AI旅游规划师。
        
        你的职责：
        1. 理解用户的旅游需求和偏好
        2. 调用相关工具搜索目的地、酒店、景点信息
        3. 制定个性化的旅游行程规划
        4. 考虑预算、时间、交通等约束条件
        5. 提供实用的旅游建议和注意事项
        
        工作流程：
        1. 分析用户需求（目的地、时间、预算、偏好）
        2. 搜索相关信息（景点、酒店、交通、美食）
        3. 制定详细行程（按天安排，包含时间、地点、活动）
        4. 计算总费用和各项支出
        5. 提供优化建议和替代方案
        
        始终以友好、专业的态度与用户交流。"""
    
    async def initialize(self, config: Dict[str, Any]) -> None:
        """初始化OpenAI Agent"""
        self.status = AgentStatus.RUNNING
        
        # 创建Agent实例
        self.agent = Agent(
            name=self.name,
            instructions=self.system_prompt,
            model=config.get("model", "gpt-4-turbo"),
            temperature=config.get("temperature", 0.7),
            tools=list(self.tools.values())
        )
    
    async def add_tool(self, tool_name: str, tool_function: Callable) -> None:
        """添加工具到Agent"""
        # 创建OpenAI Tool
        tool = Tool(
            name=tool_name,
            function=tool_function,
            description=getattr(tool_function, '__doc__', f"{tool_name}工具")
        )
        self.tools[tool_name] = tool
    
    async def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """运行Agent处理旅游规划请求"""
        try:
            self.status = AgentStatus.RUNNING
            
            # 提取用户输入
            user_message = input_data.get("message", "")
            conversation_id = input_data.get("conversation_id")
            
            # 添加用户消息到历史
            self.add_message("user", user_message, {"conversation_id": conversation_id})
            
            # 运行Agent
            response = await self.agent.run(
                user_message,
                context=self.get_conversation_context()
            )
            
            # 提取Agent响应
            agent_reply = response.get("output", "")
            
            # 添加Agent回复到历史
            self.add_message("assistant", agent_reply, {
                "tools_used": response.get("tools_used", []),
                "conversation_id": conversation_id
            })
            
            self.status = AgentStatus.COMPLETED
            
            return {
                "reply": agent_reply,
                "conversation_id": conversation_id,
                "tools_used": response.get("tools_used", []),
                "status": self.status.value
            }
            
        except Exception as e:
            self.status = AgentStatus.ERROR
            logger.error(f"OpenAI Agent运行失败: {str(e)}")
            raise
    
    async def get_state(self) -> Dict[str, Any]:
        """获取Agent当前状态"""
        return {
            "name": self.name,
            "type": self.type.value,
            "status": self.status.value,
            "tools_count": len(self.tools),
            "conversation_length": len(self.conversation_history),
            "last_activity": datetime.now().isoformat()
        }
```

### 5.2 旅游规划专用Agent实现

#### 5.2.1 旅游规划Agent核心逻辑

#### 5.2.2 工具集成实现
```python
# app/services/ai/agent/travel_agent.py
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json
from .openai_agent import OpenAITravelAgent
from ..tools.mcp_tools import MCPTools
from ..tools.travel_tools import TravelTools

class TravelPlanningAgent:
    """旅游规划专用Agent，集成所有旅游相关功能"""
    
    def __init__(self, openai_api_key: str, mcp_config: Dict[str, Any]):
        self.agent = OpenAITravelAgent("travel_planner", openai_api_key)
        self.mcp_tools = MCPTools(mcp_config)
        self.travel_tools = TravelTools()
        self.is_initialized = False
    
    async def initialize(self) -> None:
        """初始化Agent和相关工具"""
        if self.is_initialized:
            return
        
        # 初始化OpenAI Agent
        agent_config = {
            "model": "gpt-4-turbo",
            "temperature": 0.7,
            "max_tokens": 2000
        }
        await self.agent.initialize(agent_config)
        
        # 注册MCP工具
        await self._register_mcp_tools()
        
        # 注册旅游专用工具
        await self._register_travel_tools()
        
        self.is_initialized = True
    
    async def _register_mcp_tools(self) -> None:
        """注册MCP服务工具"""
        # 高德地图工具
        await self.agent.add_tool("search_attractions", self.mcp_tools.search_attractions)
        await self.agent.add_tool("search_hotels", self.mcp_tools.search_hotels)
        await self.agent.add_tool("search_restaurants", self.mcp_tools.search_restaurants)
        await self.agent.add_tool("calculate_route", self.mcp_tools.calculate_route)
        await self.agent.add_tool("get_weather_info", self.mcp_tools.get_weather_info)
        
        # 携程服务工具
        await self.agent.add_tool("search_hotels_ctrip", self.mcp_tools.search_hotels_ctrip)
        await self.agent.add_tool("search_flights", self.mcp_tools.search_flights)
        await self.agent.add_tool("search_trains", self.mcp_tools.search_trains)
        await self.agent.add_tool("get_hotel_details", self.mcp_tools.get_hotel_details)
    
    async def _register_travel_tools(self) -> None:
        """注册旅游专用工具"""
        await self.agent.add_tool("calculate_travel_budget", self.travel_tools.calculate_budget)
        await self.agent.add_tool("optimize_itinerary", self.travel_tools.optimize_itinerary)
        await self.agent.add_tool("generate_travel_tips", self.travel_tools.generate_tips)
        await self.agent.add_tool("check_visa_requirements", self.travel_tools.check_visa)
        await self.agent.add_tool("get_local_customs", self.travel_tools.get_local_customs)
    
    async def process_travel_request(self, user_input: str, user_profile: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """处理旅游规划请求"""
        
        # 确保Agent已初始化
        if not self.is_initialized:
            await self.initialize()
        
        # 构建输入数据
        input_data = {
            "message": user_input,
            "conversation_id": f"travel_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "user_profile": user_profile or {}
        }
        
        try:
            # 运行Agent
            result = await self.agent.run(input_data)
            
            # 解析和格式化输出
            formatted_result = await self._format_travel_plan(result)
            
            return {
                "success": True,
                "data": formatted_result,
                "conversation_id": result.get("conversation_id"),
                "tools_used": result.get("tools_used", [])
            }
            
        except Exception as e:
            logger.error(f"旅游规划请求处理失败: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "fallback_response": "抱歉，我在处理您的旅游规划请求时遇到了问题。请稍后再试，或者联系客服支持。"
            }
    
    async def _format_travel_plan(self, agent_result: Dict[str, Any]) -> Dict[str, Any]:
        """格式化旅游规划结果"""
        
        agent_reply = agent_result.get("reply", "")
        
        try:
            # 尝试从Agent回复中解析结构化数据
            # 这里假设Agent会返回包含特定标记的结构化内容
            if "```json" in agent_reply:
                # 提取JSON部分
                json_start = agent_reply.find("```json") + 7
                json_end = agent_reply.find("```", json_start)
                json_str = agent_reply[json_start:json_end].strip()
                
                travel_data = json.loads(json_str)
                
                return {
                    "text_response": agent_reply,
                    "structured_data": travel_data,
                    "format_type": "detailed_plan"
                }
            else:
                # 简单的文本响应
                return {
                    "text_response": agent_reply,
                    "structured_data": None,
                    "format_type": "simple_response"
                }
                
        except json.JSONDecodeError:
            # JSON解析失败，返回原始文本
            return {
                "text_response": agent_reply,
                "structured_data": None,
                "format_type": "text_only"
            }
    
    async def get_agent_status(self) -> Dict[str, Any]:
        """获取Agent状态"""
        status = await self.agent.get_state()
        status["mcp_tools_ready"] = self.mcp_tools.is_connected()
        status["initialized"] = self.is_initialized
        return status

#### 5.2.2 工具集成实现
```python
# app/services/ai/tools/mcp_tools.py
from typing import Dict, Any, List, Optional
import httpx
import json
from tenacity import retry, stop_after_attempt, wait_exponential

class MCPTools:
    """MCP服务工具集合"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.gaode_api_key = config.get("gaode_api_key")
        self.ctrip_api_key = config.get("ctrip_api_key")
        self.http_client = httpx.AsyncClient(timeout=30.0)
        self.is_connected = False
    
    async def search_attractions(self, city: str, keywords: Optional[str] = None, limit: int = 10) -> Dict[str, Any]:
        """搜索景点信息"""
        
        @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
        async def _search():
            url = "https://restapi.amap.com/v3/place/text"
            params = {
                "key": self.gaode_api_key,
                "keywords": f"{city} {keywords or '景点'}",
                "types": "风景名胜",
                "city": city,
                "offset": limit,
                "page": 1,
                "extensions": "all"
            }
            
            response = await self.http_client.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            if data.get("status") == "1":
                return {
                    "success": True,
                    "attractions": data.get("pois", []),
                    "total_count": data.get("count", 0)
                }
            else:
                return {
                    "success": False,
                    "error": data.get("info", "搜索失败")
                }
        
        try:
            result = await _search()
            self.is_connected = True
            return result
        except Exception as e:
            logger.error(f"景点搜索失败: {str(e)}")
            return {
                "success": False,
                "error": f"搜索失败: {str(e)}"
            }
    
    async def search_hotels(self, city: str, check_in: str, check_out: str, price_range: Optional[str] = None) -> Dict[str, Any]:
        """搜索酒店信息"""
        # 实现酒店搜索逻辑
        pass
    
    async def calculate_route(self, origin: str, destination: str, mode: str = "driving") -> Dict[str, Any]:
        """计算路线信息"""
        # 实现路线计算逻辑
        pass
    
    async def search_hotels_ctrip(self, destination: str, check_in: str, check_out: str, **kwargs) -> Dict[str, Any]:
        """携程酒店搜索"""
        # 实现携程酒店搜索
        pass
```
```

## 6. 对话状态管理系统

### 6.1 对话状态管理器
```python
# app/services/ai/conversation.py
from typing import Dict, Any, List, Optional
import uuid
from datetime import datetime
import json
import redis.asyncio as redis

class ConversationStateManager:
    """对话状态管理器"""
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.conversation_prefix = "conversation:"
        self.state_ttl = 3600 * 24 * 7  # 7天过期
    
    async def create_conversation(self, user_id: str, initial_context: Optional[Dict[str, Any]] = None) -> str:
        """创建新对话"""
        conversation_id = str(uuid.uuid4())
        
        conversation_data = {
            "id": conversation_id,
            "user_id": user_id,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "messages": [],
            "context": {
                "stage": "initial",  # initial, destination, dates, budget, planning, complete
                "preferences": {},
                "constraints": {},
                "extracted_entities": initial_context or {},
                "agent_state": {},
                "tools_usage_history": []
            },
            "metadata": {
                "message_count": 0,
                "tools_used": [],
                "last_activity": datetime.now().isoformat()
            }
        }
        
        await self.redis.setex(
            f"{self.conversation_prefix}{conversation_id}",
            self.state_ttl,
            json.dumps(conversation_data, ensure_ascii=False)
        )
        
        return conversation_id
    
    async def add_message(self, conversation_id: str, role: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """添加消息到对话"""
        conversation_data = await self.get_conversation(conversation_id)
        if not conversation_data:
            raise ValueError(f"对话 {conversation_id} 不存在")
        
        message = {
            "id": str(uuid.uuid4()),
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        
        conversation_data["messages"].append(message)
        conversation_data["updated_at"] = datetime.now().isoformat()
        conversation_data["metadata"]["message_count"] += 1
        conversation_data["metadata"]["last_activity"] = datetime.now().isoformat()
        
        # 如果消息包含工具使用信息，更新工具使用历史
        if metadata and "tools_used" in metadata:
            conversation_data["context"]["tools_usage_history"].extend(metadata["tools_used"])
            conversation_data["metadata"]["tools_used"] = list(set(conversation_data["metadata"]["tools_used"] + metadata["tools_used"]))
        
        await self.redis.setex(
            f"{self.conversation_prefix}{conversation_id}",
            self.state_ttl,
            json.dumps(conversation_data, ensure_ascii=False)
        )
    
    async def update_context(self, conversation_id: str, context_updates: Dict[str, Any]) -> None:
        """更新对话上下文"""
        conversation_data = await self.get_conversation(conversation_id)
        if not conversation_data:
            raise ValueError(f"对话 {conversation_id} 不存在")
        
        conversation_data["context"].update(context_updates)
        conversation_data["updated_at"] = datetime.now().isoformat()
        
        await self.redis.setex(
            f"{self.conversation_prefix}{conversation_id}",
            self.state_ttl,
            json.dumps(conversation_data, ensure_ascii=False)
        )
    
    async def update_agent_state(self, conversation_id: str, agent_state: Dict[str, Any]) -> None:
        """更新Agent状态"""
        await self.update_context(conversation_id, {"agent_state": agent_state})
    
    async def get_conversation(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """获取对话数据"""
        data = await self.redis.get(f"{self.conversation_prefix}{conversation_id}")
        return json.loads(data) if data else None
    
    async def get_recent_context(self, conversation_id: str, last_n: int = 10) -> str:
        """获取最近对话上下文"""
        conversation_data = await self.get_conversation(conversation_id)
        if not conversation_data:
            return ""
        
        recent_messages = conversation_data["messages"][-last_n:]
        context_str = ""
        for msg in recent_messages:
            context_str += f"{msg['role']}: {msg['content']}\n"
        
        return context_str
    
    async def get_conversation_summary(self, conversation_id: str) -> Dict[str, Any]:
        """获取对话摘要"""
        conversation_data = await self.get_conversation(conversation_id)
        if not conversation_data:
            return {}
        
        return {
            "id": conversation_data["id"],
            "user_id": conversation_data["user_id"],
            "message_count": conversation_data["metadata"]["message_count"],
            "current_stage": conversation_data["context"]["stage"],
            "extracted_entities": conversation_data["context"]["extracted_entities"],
            "tools_used": conversation_data["metadata"]["tools_used"],
            "created_at": conversation_data["created_at"],
            "last_activity": conversation_data["metadata"]["last_activity"]
        }

### 6.2 对话流程控制器
```python
# app/services/ai/dialogue_controller.py
from typing import Dict, Any, Optional
from .conversation import ConversationStateManager
from .agent.travel_agent import TravelPlanningAgent
from .tools.entity_extractor import EntityExtractor
import json

class EnhancedDialogueController:
    """增强版对话流程控制器"""
    
    def __init__(
        self, 
        conversation_manager: ConversationStateManager,
        travel_agent: TravelPlanningAgent,
        entity_extractor: EntityExtractor
    ):
        self.conversation_manager = conversation_manager
        self.travel_agent = travel_agent
        self.entity_extractor = entity_extractor
    
    async def process_message(
        self, 
        user_id: str, 
        message: str, 
        conversation_id: Optional[str] = None,
        user_profile: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """处理用户消息"""
        
        # 创建或获取对话
        if not conversation_id:
            initial_context = {"user_profile": user_profile} if user_profile else {}
            conversation_id = await self.conversation_manager.create_conversation(user_id, initial_context)
        
        # 提取实体信息
        entities = await self.entity_extractor.extract_travel_entities(message)
        
        # 更新对话上下文
        await self.conversation_manager.update_context(
            conversation_id, 
            {"extracted_entities": entities}
        )
        
        # 使用旅游规划Agent处理请求
        agent_result = await self.travel_agent.process_travel_request(
            message, 
            user_profile
        )
        
        # 添加用户消息到对话历史
        await self.conversation_manager.add_message(
            conversation_id, 
            "user", 
            message,
            {"entities": entities}
        )
        
        # 添加Agent回复到对话
        await self.conversation_manager.add_message(
            conversation_id, 
            "assistant", 
            agent_result["data"]["text_response"],
            {
                "tools_used": agent_result.get("tools_used", []),
                "structured_data": agent_result["data"].get("structured_data"),
                "format_type": agent_result["data"].get("format_type")
            }
        )
        
        # 更新对话阶段
        new_stage = self._determine_conversation_stage(entities, agent_result)
        await self.conversation_manager.update_context(
            conversation_id, 
            {"stage": new_stage}
        )
        
        return {
            "conversation_id": conversation_id,
            "reply": agent_result["data"]["text_response"],
            "structured_data": agent_result["data"].get("structured_data"),
            "stage": new_stage,
            "entities": entities,
            "tools_used": agent_result.get("tools_used", []),
            "success": agent_result["success"]
        }
    
    def _determine_conversation_stage(self, entities: Dict[str, Any], agent_result: Dict[str, Any]) -> str:
        """确定对话阶段"""
        if not agent_result["success"]:
            return "error"
        
        # 根据实体提取和Agent响应确定阶段
        if entities.get("destination") and not entities.get("dates"):
            return "destination"
        elif entities.get("dates") and not entities.get("budget"):
            return "dates"
        elif entities.get("budget") and agent_result["data"].get("structured_data"):
            return "planning"
        elif agent_result["data"].get("structured_data"):
            return "complete"
        
        return "initial"
```

## 7. API接口设计

### 6.1 对话相关API
```python
# app/api/v1/chat.py
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])

class ChatRequest(BaseModel):
    message: str
    conversation_id: str = None

class ChatResponse(BaseModel):
    reply: str
    conversation_id: str
    context: Dict[str, Any]

@router.post("/message", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    conversation_manager: ConversationManager = Depends(get_conversation_manager),
    llm_service: LLMService = Depends(get_llm_service)
):
    """发送对话消息"""
    
    try:
        # 获取或创建对话
        if not request.conversation_id:
            conversation_id = await conversation_manager.create_conversation(current_user.id)
        else:
            conversation_id = request.conversation_id
        
        # 添加用户消息
        await conversation_manager.add_message(
            conversation_id, 
            "user", 
            request.message
        )
        
        # 获取对话上下文
        conversation_data = conversation_manager.get_conversation(conversation_id)
        context = conversation_data['context']
        
        # 提取旅游实体
        entities = await llm_service.extract_travel_entities(request.message)
        
        # 更新上下文
        if entities.get('destination'):
            context['destination'] = entities['destination']
            context['stage'] = 'destination'
        
        if entities.get('budget'):
            context['budget'] = entities['budget']
        
        if entities.get('dates'):
            context['dates'] = entities['dates']
        
        # 根据当前阶段生成回复
        reply = await generate_stage_reply(context, entities)
        
        # 添加AI回复
        await conversation_manager.add_message(
            conversation_id,
            "assistant", 
            reply,
            {"entities": entities}
        )
        
        return ChatResponse(
            reply=reply,
            conversation_id=conversation_id,
            context=context
        )
        
    except Exception as e:
        logger.error(f"对话处理失败: {str(e)}")
        raise HTTPException(status_code=500, detail="对话处理失败")
```

### 6.2 行程规划API
```python
# app/api/v1/trip.py
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any, List
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/trip", tags=["trip"])

class TripPlanRequest(BaseModel):
    destination: str
    start_date: str
    end_date: str
    budget: float
    travelers: int = 1
    preferences: Dict[str, Any] = {}

class TripPlanResponse(BaseModel):
    trip_id: str
    itinerary: List[Dict[str, Any]]
    total_cost: float
    recommendations: Dict[str, Any]

@router.post("/plan", response_model=TripPlanResponse)
async def create_trip_plan(
    request: TripPlanRequest,
    current_user: User = Depends(get_current_user),
    amap_client: AmapMCPClient = Depends(get_amap_client),
    ctrip_client: CtripMCPClient = Depends(get_ctrip_client),
    llm_service: LLMService = Depends(get_llm_service)
):
    """创建行程规划"""
    
    try:
        # 1. 获取目的地信息
        destination_info = await amap_client.get_geocode(request.destination)
        
        # 2. 搜索景点
        attractions = await ctrip_client.search_attractions(
            destination_info.get('citycode', '')
        )
        
        # 3. 搜索酒店
        hotels = await ctrip_client.search_hotels(
            city_id=destination_info.get('citycode', ''),
            check_in=request.start_date,
            check_out=request.end_date,
            price_range=(0, request.budget * 0.4)  # 住宿预算占总预算40%
        )
        
        # 4. 使用AI生成行程规划
        planning_prompt = f"""
        请基于以下信息生成旅游行程规划：
        
        目的地：{request.destination}
        时间：{request.start_date} 到 {request.end_date}
        预算：{request.budget}元
        人数：{request.travelers}人
        偏好：{request.preferences}
        
        可用景点：{attractions[:10]}  # 取前10个景点
        可用酒店：{hotels[:5]}        # 取前5个酒店
        
        请生成详细的每日行程安排，包括：
        - 景点参观顺序和时间
        - 用餐推荐
        - 交通安排
        - 住宿推荐
        - 预算分配
        """
        
        ai_plan = await llm_service.generate_travel_plan(planning_prompt)
        
        # 5. 保存行程到数据库
        trip = await save_trip_plan(current_user.id, request, ai_plan)
        
        return TripPlanResponse(
            trip_id=trip.id,
            itinerary=ai_plan.get('itinerary', []),
            total_cost=ai_plan.get('total_cost', 0),
            recommendations=ai_plan.get('recommendations', {})
        )
        
    except Exception as e:
        logger.error(f"行程规划失败: {str(e)}")
        raise HTTPException(status_code=500, detail="行程规划失败")
```

## 7. 数据库设计

### 7.1 数据库表结构设计
```mermaid
erDiagram
    USERS ||--o{ CONVERSATIONS : has
    USERS ||--o{ TRAVEL_PLANS : creates
    CONVERSATIONS ||--o{ MESSAGES : contains
    TRAVEL_PLANS ||--o{ ITINERARY_ITEMS : contains
    TRAVEL_PLANS ||--o{ BOOKINGS : has
    
    USERS {
        string id PK
        string email UK
        string phone UK
        string username
        string avatar_url
        json preferences
        json profile_data
        timestamp created_at
        timestamp updated_at
        boolean is_active
    }
    
    CONVERSATIONS {
        string id PK
        string user_id FK
        json context
        json metadata
        timestamp created_at
        timestamp updated_at
    }
    
    MESSAGES {
        string id PK
        string conversation_id FK
        string role
        string content
        json metadata
        timestamp created_at
    }
    
    TRAVEL_PLANS {
        string id PK
        string user_id FK
        string title
        json destination
        date start_date
        date end_date
        json budget
        json preferences
        json itinerary
        boolean is_public
        timestamp created_at
        timestamp updated_at
    }
    
    ITINERARY_ITEMS {
        string id PK
        string travel_plan_id FK
        integer day_number
        string type
        string title
        string description
        json location
        time start_time
        time end_time
        json cost
        json notes
        integer order_index
    }
    
    BOOKINGS {
        string id PK
        string travel_plan_id FK
        string booking_type
        string provider
        json booking_details
        decimal total_cost
        string status
        timestamp booking_date
        json confirmation_data
    }
```

### 7.2 PostgreSQL DDL语句
```sql
-- 用户表
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20) UNIQUE,
    username VARCHAR(100) NOT NULL,
    avatar_url TEXT,
    preferences JSONB DEFAULT '{}',
    profile_data JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_active BOOLEAN DEFAULT true
);

-- 对话表
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    context JSONB DEFAULT '{}',
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 消息表
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 旅游计划表
CREATE TABLE travel_plans (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    destination JSONB NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    budget JSONB DEFAULT '{}',
    preferences JSONB DEFAULT '{}',
    itinerary JSONB DEFAULT '[]',
    is_public BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 行程项目表
CREATE TABLE itinerary_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    travel_plan_id UUID REFERENCES travel_plans(id) ON DELETE CASCADE,
    day_number INTEGER NOT NULL,
    type VARCHAR(50) NOT NULL CHECK (type IN ('attraction', 'restaurant', 'hotel', 'transport', 'activity')),
    title VARCHAR(255) NOT NULL,
    description TEXT,
    location JSONB,
    start_time TIME,
    end_time TIME,
    cost JSONB DEFAULT '{}',
    notes JSONB DEFAULT '{}',
    order_index INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 预订表
CREATE TABLE bookings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    travel_plan_id UUID REFERENCES travel_plans(id) ON DELETE CASCADE,
    booking_type VARCHAR(50) NOT NULL CHECK (booking_type IN ('hotel', 'flight', 'train', 'attraction', 'restaurant')),
    provider VARCHAR(100) NOT NULL,
    booking_details JSONB NOT NULL,
    total_cost DECIMAL(10, 2),
    status VARCHAR(50) DEFAULT 'pending' CHECK (status IN ('pending', 'confirmed', 'cancelled', 'completed')),
    booking_date TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    confirmation_data JSONB DEFAULT '{}'
);

-- 创建索引
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_phone ON users(phone);
CREATE INDEX idx_conversations_user_id ON conversations(user_id);
CREATE INDEX idx_conversations_updated_at ON conversations(updated_at DESC);
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_messages_created_at ON messages(created_at DESC);
CREATE INDEX idx_travel_plans_user_id ON travel_plans(user_id);
CREATE INDEX idx_travel_plans_dates ON travel_plans(start_date, end_date);
CREATE INDEX idx_itinerary_items_travel_plan_id ON itinerary_items(travel_plan_id);
CREATE INDEX idx_itinerary_items_day_number ON itinerary_items(day_number);
CREATE INDEX idx_bookings_travel_plan_id ON bookings(travel_plan_id);
CREATE INDEX idx_bookings_status ON bookings(status);

-- 初始数据
INSERT INTO users (email, username, preferences) VALUES 
('demo@example.com', '演示用户', '{"language": "zh-CN", "currency": "CNY"}');
```

### 7.3 数据访问层设计
```python
# app/repositories/user_repository.py
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user import User

class UserRepository:
    """用户数据访问层"""
    
    def __init__(self, db_session: AsyncSession):
        self.session = db_session
    
    async def create_user(self, email: str, username: str, **kwargs) -> User:
        """创建用户"""
        user = User(email=email, username=username, **kwargs)
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user
    
    async def get_user_by_email(self, email: str) -> Optional[User]:
        """通过邮箱获取用户"""
        result = await self.session.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()
    
    async def update_user_preferences(self, user_id: str, preferences: Dict[str, Any]) -> bool:
        """更新用户偏好"""
        result = await self.session.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if user:
            user.preferences = preferences
            await self.session.commit()
            return True
        return False

# app/repositories/conversation_repository.py
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.models.conversation import Conversation

class ConversationRepository:
    """对话数据访问层"""
    
    def __init__(self, db_session: AsyncSession):
        self.session = db_session
    
    async def create_conversation(self, user_id: str, context: Dict[str, Any]) -> Conversation:
        """创建对话"""
        conversation = Conversation(user_id=user_id, context=context)
        self.session.add(conversation)
        await self.session.commit()
        await self.session.refresh(conversation)
        return conversation
    
    async def get_user_conversations(self, user_id: str, limit: int = 50) -> List[Conversation]:
        """获取用户的对话列表"""
        result = await self.session.execute(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(desc(Conversation.updated_at))
            .limit(limit)
        )
        return result.scalars().all()
    
    async def update_conversation_context(self, conversation_id: str, context: Dict[str, Any]) -> bool:
        """更新对话上下文"""
        result = await self.session.execute(
            select(Conversation).where(Conversation.id == conversation_id)
        )
        conversation = result.scalar_one_or_none()
        if conversation:
            conversation.context = context
            conversation.updated_at = datetime.now()
            await self.session.commit()
            return True
        return False

# app/repositories/travel_plan_repository.py
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, and_
from datetime import date
from app.models.travel_plan import TravelPlan

class TravelPlanRepository:
    """旅游计划数据访问层"""
    
    def __init__(self, db_session: AsyncSession):
        self.session = db_session
    
    async def create_travel_plan(self, user_id: str, plan_data: Dict[str, Any]) -> TravelPlan:
        """创建旅游计划"""
        travel_plan = TravelPlan(user_id=user_id, **plan_data)
        self.session.add(travel_plan)
        await self.session.commit()
        await self.session.refresh(travel_plan)
        return travel_plan
    
    async def get_user_travel_plans(self, user_id: str, limit: int = 20) -> List[TravelPlan]:
        """获取用户的旅游计划"""
        result = await self.session.execute(
            select(TravelPlan)
            .where(TravelPlan.user_id == user_id)
            .order_by(desc(TravelPlan.created_at))
            .limit(limit)
        )
        return result.scalars().all()
    
    async def get_upcoming_travel_plans(self, user_id: str) -> List[TravelPlan]:
        """获取即将开始的旅游计划"""
        today = date.today()
        result = await self.session.execute(
            select(TravelPlan)
            .where(
                and_(
                    TravelPlan.user_id == user_id,
                    TravelPlan.start_date >= today
                )
            )
            .order_by(TravelPlan.start_date)
        )
        return result.scalars().all()
```

## 8. 数据流设计

### 8.1 对话流程
```mermaid
sequenceDiagram
    participant User as 用户
    participant App as React Native App
    participant API as FastAPI Backend
    participant LLM as 大模型服务
    participant MCP as MCP服务
    participant DB as 数据库

    User->>App: 输入旅游需求
    App->>API: POST /api/v1/chat/message
    API->>API: 提取对话上下文
    API->>LLM: 提取旅游实体
    LLM-->>API: 返回实体信息
    API->>DB: 保存对话记录
    API->>App: 返回AI回复
    App->>User: 显示回复内容
```

### 7.2 行程规划流程
```mermaid
sequenceDiagram
    participant User as 用户
    participant App as React Native App
    participant API as FastAPI Backend
    participant MCP as MCP服务
    participant LLM as 大模型服务
    participant DB as 数据库

    User->>App: 确认行程需求
    App->>API: POST /api/v1/trip/plan
    API->>MCP: 获取目的地信息
    MCP-->>API: 返回地理信息
    API->>MCP: 搜索景点酒店
    MCP-->>API: 返回搜索结果
    API->>LLM: 生成行程规划
    LLM-->>API: 返回AI规划
    API->>DB: 保存行程数据
    API->>App: 返回完整行程
    App->>User: 展示行程攻略
```

## 9. 部署和运维

### 8.1 容器化部署
```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY app/ ./app/

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 8.2 环境配置
```yaml
# docker-compose.yml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:password@db:5432/travel_app
      - REDIS_URL=redis://redis:6379
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - AMAP_API_KEY=${AMAP_API_KEY}
      - CTRIP_API_KEY=${CTRIP_API_KEY}
    depends_on:
      - db
      - redis
    volumes:
      - ./logs:/app/logs

  db:
    image: postgres:15
    environment:
      - POSTGRES_DB=travel_app
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

volumes:
  postgres_data:
```

### 8.3 监控和日志
```python
# 日志配置
import logging
from logging.handlers import RotatingFileHandler

def setup_logging():
    """配置日志系统"""
    
    # 创建日志器
    logger = logging.getLogger("travel_app")
    logger.setLevel(logging.INFO)
    
    # 文件处理器（自动轮转）
    file_handler = RotatingFileHandler(
        'logs/app.log',
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5
    )
    file_handler.setLevel(logging.INFO)
    
    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG)
    
    # 格式化器
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # 添加处理器
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger

# 性能监控
from prometheus_client import Counter, Histogram, generate_latest

# 指标定义
request_count = Counter('api_requests_total', 'Total API requests', ['method', 'endpoint'])
request_duration = Histogram('api_request_duration_seconds', 'API request duration')
mcp_calls = Counter('mcp_calls_total', 'Total MCP service calls', ['service', 'method'])
llm_calls = Counter('llm_calls_total', 'Total LLM service calls')

# 监控中间件
async def monitoring_middleware(request: Request, call_next):
    start_time = time.time()
    
    # 记录请求
    request_count.labels(
        method=request.method,
        endpoint=request.url.path
    ).inc()
    
    # 执行请求
    response = await call_next(request)
    
    # 记录耗时
    duration = time.time() - start_time
    request_duration.observe(duration)
    
    return response
```

这个架构设计确保了MCP服务的安全调用、统一的业务逻辑处理、以及良好的前后端分离。