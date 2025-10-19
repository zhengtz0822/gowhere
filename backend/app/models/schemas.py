"""
Pydantic数据模型定义
定义所有API请求和响应的数据结构
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

# 基础响应模型
class BaseResponse(BaseModel):
    """基础响应模型"""
    success: bool = Field(default=True, description="请求是否成功")
    message: Optional[str] = Field(default=None, description="响应消息")
    timestamp: datetime = Field(default_factory=datetime.now, description="响应时间戳")

# 用户相关模型
class User(BaseModel):
    """用户模型"""
    id: str = Field(..., description="用户ID")
    name: str = Field(..., description="用户姓名")
    email: Optional[str] = Field(default=None, description="用户邮箱")
    preferences: Optional[Dict[str, Any]] = Field(default=None, description="用户偏好设置")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")

# 聊天消息模型
class ChatMessage(BaseModel):
    """聊天消息模型"""
    id: str = Field(..., description="消息ID")
    user_id: str = Field(..., description="用户ID")
    content: str = Field(..., description="消息内容")
    role: str = Field(..., description="消息角色 (user/assistant/system)")
    timestamp: datetime = Field(default_factory=datetime.now, description="消息时间戳")

# AI聊天请求和响应模型
class ChatRequest(BaseModel):
    """AI聊天请求模型"""
    message: str = Field(..., description="用户消息")
    user_id: str = Field(..., description="用户ID")
    context: Optional[Dict[str, Any]] = Field(default=None, description="对话上下文")
    preferences: Optional[Dict[str, Any]] = Field(default=None, description="用户偏好")

class ChatResponse(BaseModel):
    """AI聊天响应模型"""
    response: str = Field(..., description="AI响应内容")
    suggestions: Optional[List[str]] = Field(default=None, description="建议选项")
    context: Optional[Dict[str, Any]] = Field(default=None, description="更新后的上下文")

# 行程相关模型
class ItineraryItem(BaseModel):
    """行程项目模型"""
    id: str = Field(..., description="项目ID")
    title: str = Field(..., description="项目标题")
    description: Optional[str] = Field(default=None, description="项目描述")
    location: Optional[str] = Field(default=None, description="地点")
    start_time: Optional[datetime] = Field(default=None, description="开始时间")
    end_time: Optional[datetime] = Field(default=None, description="结束时间")
    duration: Optional[int] = Field(default=None, description="持续时间（分钟）")
    category: str = Field(..., description="项目类别")
    cost: Optional[float] = Field(default=None, description="费用")
    notes: Optional[str] = Field(default=None, description="备注")

class Trip(BaseModel):
    """行程模型"""
    id: str = Field(..., description="行程ID")
    user_id: str = Field(..., description="用户ID")
    title: str = Field(..., description="行程标题")
    description: Optional[str] = Field(default=None, description="行程描述")
    destination: str = Field(..., description="目的地")
    start_date: datetime = Field(..., description="开始日期")
    end_date: datetime = Field(..., description="结束日期")
    budget: Optional[float] = Field(default=None, description="预算")
    travelers: Optional[int] = Field(default=None, description="旅行人数")
    status: str = Field(default="planning", description="行程状态")
    itinerary: List[ItineraryItem] = Field(default_factory=list, description="行程项目列表")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")

# 攻略相关模型
class GuideSection(BaseModel):
    """攻略章节模型"""
    id: str = Field(..., description="章节ID")
    title: str = Field(..., description="章节标题")
    content: str = Field(..., description="章节内容")
    category: str = Field(..., description="章节类别")
    order: int = Field(..., description="排序")

class Guide(BaseModel):
    """攻略模型"""
    id: str = Field(..., description="攻略ID")
    title: str = Field(..., description="攻略标题")
    destination: str = Field(..., description="目的地")
    description: Optional[str] = Field(default=None, description="攻略描述")
    tags: List[str] = Field(default_factory=list, description="标签")
    sections: List[GuideSection] = Field(default_factory=list, description="章节列表")
    rating: Optional[float] = Field(default=None, description="评分")
    view_count: int = Field(default=0, description="浏览次数")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")

# 用户偏好模型
class UserPreferences(BaseModel):
    """用户偏好模型"""
    user_id: str = Field(..., description="用户ID")
    preferred_destinations: List[str] = Field(default_factory=list, description="偏好目的地")
    travel_styles: List[str] = Field(default_factory=list, description="旅行风格")
    budget_range: Optional[Dict[str, float]] = Field(default=None, description="预算范围")
    interests: List[str] = Field(default_factory=list, description="兴趣爱好")
    dietary_restrictions: List[str] = Field(default_factory=list, description="饮食限制")
    accommodation_preference: Optional[str] = Field(default=None, description="住宿偏好")
    transportation_preference: Optional[str] = Field(default=None, description="交通偏好")

# 行程建议模型
class TripSuggestion(BaseModel):
    """行程建议模型"""
    destination: str = Field(..., description="建议目的地")
    title: str = Field(..., description="建议标题")
    description: str = Field(..., description="建议描述")
    duration: str = Field(..., description="建议时长")
    budget_estimate: Optional[float] = Field(default=None, description="预算估算")
    best_time_to_visit: Optional[str] = Field(default=None, description="最佳旅行时间")
    highlights: List[str] = Field(default_factory=list, description="亮点特色")

# API响应模型
class ApiResponse(BaseModel):
    """API响应模型"""
    success: bool = Field(..., description="请求是否成功")
    data: Optional[Any] = Field(default=None, description="响应数据")
    message: Optional[str] = Field(default=None, description="响应消息")
    error: Optional[str] = Field(default=None, description="错误信息")

# 聊天相关响应模型
class ChatResponseModel(BaseResponse):
    """聊天响应模型"""
    data: ChatResponse = Field(..., description="聊天响应数据")

class ChatHistoryResponse(BaseResponse):
    """聊天历史响应模型"""
    data: List[ChatMessage] = Field(default_factory=list, description="聊天历史列表")

# 行程相关响应模型
class TripListResponse(BaseResponse):
    """行程列表响应模型"""
    data: List[Trip] = Field(default_factory=list, description="行程列表")

class TripDetailResponse(BaseResponse):
    """行程详情响应模型"""
    data: Trip = Field(..., description="行程详情")

# 攻略相关响应模型
class GuideListResponse(BaseResponse):
    """攻略列表响应模型"""
    data: List[Guide] = Field(default_factory=list, description="攻略列表")

class GuideDetailResponse(BaseResponse):
    """攻略详情响应模型"""
    data: Guide = Field(..., description="攻略详情")

# 用户偏好响应模型
class PreferencesResponse(BaseResponse):
    """用户偏好响应模型"""
    data: UserPreferences = Field(..., description="用户偏好数据")

# 建议相关响应模型
class SuggestionsResponse(BaseResponse):
    """建议响应模型"""
    data: List[TripSuggestion] = Field(default_factory=list, description="建议列表")