"""
用户偏好管理接口
处理用户偏好设置相关的API请求
"""

from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any, Optional
from app.models.schemas import (
    UserPreferences, PreferencesResponse, BaseResponse, ApiResponse
)

# 模拟数据存储（实际应用中应该使用数据库）
preferences_db: Dict[str, UserPreferences] = {}

router = APIRouter()

@router.get("/{user_id}", response_model=PreferencesResponse)
async def get_user_preferences(user_id: str):
    """获取用户偏好"""
    """
    获取指定用户的偏好设置
    
    Args:
        user_id: 用户ID
        
    Returns:
        包含用户偏好的响应
    """
    try:
        # 从模拟数据库中获取用户偏好
        if user_id in preferences_db:
            preferences = preferences_db[user_id]
        else:
            # 如果用户没有偏好设置，创建默认的
            preferences = UserPreferences(user_id=user_id)
            preferences_db[user_id] = preferences
        
        return PreferencesResponse(
            success=True,
            message="获取用户偏好成功",
            data=preferences
        )
        
    except Exception as e:
        print(f"获取用户偏好时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取用户偏好时出错: {str(e)}"
        )

@router.post("/{user_id}", response_model=PreferencesResponse)
async def create_user_preferences(user_id: str, preferences: UserPreferences):
    """创建用户偏好"""
    """
    为指定用户创建新的偏好设置
    
    Args:
        user_id: 用户ID
        preferences: 用户偏好数据
        
    Returns:
        包含创建后偏好的响应
    """
    try:
        # 确保用户ID一致
        preferences.user_id = user_id
        
        # 保存到模拟数据库
        preferences_db[user_id] = preferences
        
        return PreferencesResponse(
            success=True,
            message="创建用户偏好成功",
            data=preferences
        )
        
    except Exception as e:
        print(f"创建用户偏好时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"创建用户偏好时出错: {str(e)}"
        )

@router.put("/{user_id}", response_model=PreferencesResponse)
async def update_user_preferences(user_id: str, preferences: UserPreferences):
    """更新用户偏好"""
    """
    更新指定用户的偏好设置
    
    Args:
        user_id: 用户ID
        preferences: 更新后的偏好数据
        
    Returns:
        包含更新后偏好的响应
    """
    try:
        # 检查用户是否存在偏好设置
        if user_id not in preferences_db:
            raise HTTPException(
                status_code=404,
                detail="未找到该用户的偏好设置"
            )
        
        # 确保用户ID一致
        preferences.user_id = user_id
        
        # 更新到模拟数据库
        preferences_db[user_id] = preferences
        
        return PreferencesResponse(
            success=True,
            message="更新用户偏好成功",
            data=preferences
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"更新用户偏好时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"更新用户偏好时出错: {str(e)}"
        )

@router.delete("/{user_id}")
async def delete_user_preferences(user_id: str):
    """删除用户偏好"""
    """
    删除指定用户的偏好设置
    
    Args:
        user_id: 用户ID
        
    Returns:
        操作结果的响应
    """
    try:
        # 检查用户是否存在偏好设置
        if user_id not in preferences_db:
            raise HTTPException(
                status_code=404,
                detail="未找到该用户的偏好设置"
            )
        
        # 从模拟数据库中删除
        del preferences_db[user_id]
        
        return BaseResponse(
            success=True,
            message="删除用户偏好成功"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"删除用户偏好时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"删除用户偏好时出错: {str(e)}"
        )

@router.get("/{user_id}/analysis")
async def analyze_user_preferences(user_id: str):
    """分析用户偏好"""
    """
    分析用户的偏好设置，提供洞察和建议
    
    Args:
        user_id: 用户ID
        
    Returns:
        包含分析结果的响应
    """
    try:
        # 获取用户偏好
        if user_id not in preferences_db:
            raise HTTPException(
                status_code=404,
                detail="未找到该用户的偏好设置"
            )
        
        preferences = preferences_db[user_id]
        
        # 分析偏好
        analysis = {
            "user_id": user_id,
            "preference_summary": {
                "destinations_count": len(preferences.preferred_destinations),
                "travel_styles_count": len(preferences.travel_styles),
                "interests_count": len(preferences.interests),
                "has_budget_preference": preferences.budget_range is not None,
                "has_accommodation_preference": preferences.accommodation_preference is not None,
                "has_transportation_preference": preferences.transportation_preference is not None
            },
            "recommendations": _generate_preference_recommendations(preferences),
            "travel_style_analysis": _analyze_travel_styles(preferences.travel_styles),
            "interest_categories": _categorize_interests(preferences.interests)
        }
        
        return {
            "success": True,
            "message": "分析用户偏好成功",
            "data": analysis
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"分析用户偏好时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"分析用户偏好时出错: {str(e)}"
        )

@router.post("/{user_id}/reset")
async def reset_user_preferences(user_id: str):
    """重置用户偏好"""
    """
    重置指定用户的偏好设置为默认值
    
    Args:
        user_id: 用户ID
        
    Returns:
        包含重置后偏好的响应
    """
    try:
        # 创建默认偏好设置
        default_preferences = UserPreferences(user_id=user_id)
        
        # 保存到模拟数据库
        preferences_db[user_id] = default_preferences
        
        return PreferencesResponse(
            success=True,
            message="重置用户偏好成功",
            data=default_preferences
        )
        
    except Exception as e:
        print(f"重置用户偏好时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"重置用户偏好时出错: {str(e)}"
        )

def _generate_preference_recommendations(preferences: UserPreferences) -> List[str]:
    """生成偏好建议"""
    """基于用户偏好生成个性化的建议"""
    recommendations = []
    
    # 基于旅行风格生成建议
    if "adventure" in preferences.travel_styles:
        recommendations.append("考虑尝试一些冒险活动，如徒步、攀岩等")
    
    if "cultural" in preferences.travel_styles:
        recommendations.append("推荐参观博物馆、历史遗迹等文化景点")
    
    if "relaxation" in preferences.travel_styles:
        recommendations.append("可以选择温泉度假村或海滨度假")
    
    # 基于兴趣生成建议
    if "food" in preferences.interests:
        recommendations.append("可以参加当地的美食之旅或烹饪课程")
    
    if "nature" in preferences.interests:
        recommendations.append("推荐选择自然风光优美的目的地")
    
    if "photography" in preferences.interests:
        recommendations.append("可以参加摄影团或寻找最佳拍摄地点")
    
    # 通用建议
    if not recommendations:
        recommendations.append("建议完善您的偏好设置，以获得更好的推荐")
    
    recommendations.append("定期更新您的偏好设置，以反映最新的旅行需求")
    
    return recommendations[:5]  # 限制建议数量

def _analyze_travel_styles(styles: List[str]) -> Dict[str, Any]:
    """分析旅行风格"""
    """分析用户的旅行风格偏好"""
    style_analysis = {
        "primary_style": styles[0] if styles else "未指定",
        "style_count": len(styles),
        "style_categories": [],
        "suggestions": []
    }
    
    # 分类旅行风格
    adventure_styles = ["adventure", "outdoor", "extreme"]
    cultural_styles = ["cultural", "historical", "artistic"]
    relaxation_styles = ["relaxation", "beach", "spa"]
    
    for style in styles:
        if style in adventure_styles:
            style_analysis["style_categories"].append("冒险型")
        elif style in cultural_styles:
            style_analysis["style_categories"].append("文化型")
        elif style in relaxation_styles:
            style_analysis["style_categories"].append("休闲型")
        else:
            style_analysis["style_categories"].append("其他")
    
    # 基于主要风格生成建议
    if style_analysis["primary_style"] in adventure_styles:
        style_analysis["suggestions"].append("推荐选择有挑战性的目的地")
    elif style_analysis["primary_style"] in cultural_styles:
        style_analysis["suggestions"].append("推荐选择文化底蕴深厚的目的地")
    elif style_analysis["primary_style"] in relaxation_styles:
        style_analysis["suggestions"].append("推荐选择舒适放松的目的地")
    
    return style_analysis

def _categorize_interests(interests: List[str]) -> Dict[str, List[str]]:
    """分类兴趣爱好"""
    """将用户的兴趣爱好进行分类"""
    categories = {
        "nature": ["nature", "outdoor", "hiking", "camping", "wildlife"],
        "culture": ["culture", "history", "art", "museums", "architecture"],
        "food": ["food", "cooking", "wine", "local cuisine", "restaurants"],
        "adventure": ["adventure", "extreme sports", "exploration", "challenges"],
        "relaxation": ["relaxation", "spa", "beach", "wellness", "meditation"],
        "shopping": ["shopping", "markets", "local products", "souvenirs"],
        "photography": ["photography", "photo opportunities", "scenic views", "instagram"]
    }
    
    categorized = {
        "nature": [],
        "culture": [],
        "food": [],
        "adventure": [],
        "relaxation": [],
        "shopping": [],
        "photography": [],
        "other": []
    }
    
    for interest in interests:
        interest_lower = interest.lower()
        categorized_flag = False
        
        for category, category_interests in categories.items():
            if any(cat_interest in interest_lower for cat_interest in category_interests):
                categorized[category].append(interest)
                categorized_flag = True
                break
        
        if not categorized_flag:
            categorized["other"].append(interest)
    
    # 移除空类别
    categorized = {k: v for k, v in categorized.items() if v}
    
    return categorized