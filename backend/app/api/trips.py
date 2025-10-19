"""
行程管理接口
处理行程相关的API请求
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
from datetime import datetime
from app.agents.travel_agent import travel_agent
from app.models.schemas import (
    Trip, TripListResponse, TripDetailResponse,
    UserPreferences, TripSuggestion, SuggestionsResponse, BaseResponse
)

# 模拟数据存储（实际应用中应该使用数据库）
trips_db: List[Trip] = []

router = APIRouter()

@router.post("/create", response_model=TripDetailResponse)
async def create_trip(
    user_id: str,
    destination: str,
    duration: int,
    preferences: Optional[UserPreferences] = None,
    budget: Optional[float] = None
):
    """创建新行程"""
    """
    基于用户偏好创建新的行程规划
    
    Args:
        user_id: 用户ID
        destination: 目的地
        duration: 行程天数
        preferences: 用户偏好设置
        budget: 预算
        
    Returns:
        包含新创建行程的响应
    """
    try:
        # 如果没有提供偏好设置，创建默认的
        if not preferences:
            preferences = UserPreferences(user_id=user_id)
        
        # 使用AI Agent生成行程
        trip = await travel_agent.generate_trip_plan(preferences, destination, duration, budget)
        
        # 保存到模拟数据库
        trips_db.append(trip)
        
        return TripDetailResponse(
            success=True,
            message="行程创建成功",
            data=trip
        )
        
    except Exception as e:
        print(f"创建行程时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"创建行程时出错: {str(e)}"
        )

@router.get("/list/{user_id}", response_model=TripListResponse)
async def get_user_trips(user_id: str, skip: int = 0, limit: int = 10):
    """获取用户行程列表"""
    """
    获取指定用户的所有行程
    
    Args:
        user_id: 用户ID
        skip: 跳过的记录数（分页）
        limit: 返回的最大记录数
        
    Returns:
        包含行程列表的响应
    """
    try:
        # 从模拟数据库中筛选用户的行程
        user_trips = [trip for trip in trips_db if trip.user_id == user_id]
        
        # 分页处理
        total = len(user_trips)
        trips = user_trips[skip:skip + limit]
        
        return TripListResponse(
            success=True,
            message=f"获取行程列表成功，共{total}条记录",
            data=trips
        )
        
    except Exception as e:
        print(f"获取行程列表时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取行程列表时出错: {str(e)}"
        )

@router.get("/{trip_id}", response_model=TripDetailResponse)
async def get_trip_detail(trip_id: str):
    """获取行程详情"""
    """
    获取指定ID的行程详细信息
    
    Args:
        trip_id: 行程ID
        
    Returns:
        包含行程详情的响应
    """
    try:
        # 从模拟数据库中查找行程
        trip = next((trip for trip in trips_db if trip.id == trip_id), None)
        
        if not trip:
            raise HTTPException(
                status_code=404,
                detail="未找到指定的行程"
            )
        
        return TripDetailResponse(
            success=True,
            message="获取行程详情成功",
            data=trip
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"获取行程详情时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取行程详情时出错: {str(e)}"
        )

@router.put("/{trip_id}", response_model=TripDetailResponse)
async def update_trip(trip_id: str, updated_trip: Trip):
    """更新行程"""
    """
    更新指定ID的行程信息
    
    Args:
        trip_id: 行程ID
        updated_trip: 更新后的行程数据
        
    Returns:
        包含更新后行程的响应
    """
    try:
        # 从模拟数据库中查找并更新行程
        for i, trip in enumerate(trips_db):
            if trip.id == trip_id:
                # 更新行程数据
                updated_trip.id = trip_id  # 保持ID不变
                updated_trip.updated_at = datetime.now()
                trips_db[i] = updated_trip
                
                return TripDetailResponse(
                    success=True,
                    message="行程更新成功",
                    data=updated_trip
                )
        
        raise HTTPException(
            status_code=404,
            detail="未找到指定的行程"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"更新行程时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"更新行程时出错: {str(e)}"
        )

@router.delete("/{trip_id}")
async def delete_trip(trip_id: str):
    """删除行程"""
    """
    删除指定ID的行程
    
    Args:
        trip_id: 行程ID
        
    Returns:
        操作结果的响应
    """
    try:
        # 从模拟数据库中删除行程
        global trips_db
        trips_db = [trip for trip in trips_db if trip.id != trip_id]
        
        return {
            "success": True,
            "message": "行程删除成功"
        }
        
    except Exception as e:
        print(f"删除行程时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"删除行程时出错: {str(e)}"
        )

@router.post("/suggestions", response_model=SuggestionsResponse)
async def get_trip_suggestions(preferences: UserPreferences):
    """获取行程建议"""
    """
    基于用户偏好获取个性化的行程建议
    
    Args:
        preferences: 用户偏好设置
        
    Returns:
        包含行程建议的响应
    """
    try:
        # 使用AI Agent生成建议
        suggestions = await travel_agent.get_travel_suggestions(preferences)
        
        return SuggestionsResponse(
            success=True,
            message="获取行程建议成功",
            data=suggestions
        )
        
    except Exception as e:
        print(f"获取行程建议时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取行程建议时出错: {str(e)}"
        )

@router.get("/templates")
async def get_trip_templates():
    """获取行程模板"""
    """
    获取预定义的行程模板
    
    Returns:
        包含行程模板的响应
    """
    try:
        templates = [
            {
                "id": "template_1",
                "title": "周末城市游",
                "description": "适合周末的短途城市旅行",
                "duration": 2,
                "budget_range": {"min": 500, "max": 1500},
                "tags": ["城市", "周末", "短途"]
            },
            {
                "id": "template_2",
                "title": "长假深度游",
                "description": "7天以上的深度旅行体验",
                "duration": 7,
                "budget_range": {"min": 3000, "max": 8000},
                "tags": ["深度游", "长假", "体验"]
            },
            {
                "id": "template_3",
                "title": "亲子家庭游",
                "description": "适合家庭出行的亲子旅行",
                "duration": 3,
                "budget_range": {"min": 2000, "max": 5000},
                "tags": ["亲子", "家庭", "休闲"]
            }
        ]
        
        return {
            "success": True,
            "message": "获取行程模板成功",
            "data": templates
        }
        
    except Exception as e:
        print(f"获取行程模板时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取行程模板时出错: {str(e)}"
        )

# 导入基础响应模型
from app.models.schemas import BaseResponse