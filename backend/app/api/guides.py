"""
攻略管理接口
处理旅行攻略相关的API请求
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
from app.agents.travel_agent import travel_agent
from app.agents.mcp_client import mcp_client
from app.models.schemas import (
    Guide, GuideListResponse, GuideDetailResponse,
    BaseResponse, ApiResponse
)

# 模拟数据存储（实际应用中应该使用数据库）
guides_db: List[Guide] = []

router = APIRouter()

@router.get("/list", response_model=GuideListResponse)
async def get_guides(
    destination: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 20,
    skip: int = 0
):
    """获取攻略列表"""
    """
    获取旅行攻略列表，支持按目的地和分类筛选
    
    Args:
        destination: 目的地筛选
        category: 分类筛选
        limit: 返回的最大记录数
        skip: 跳过的记录数（分页）
        
    Returns:
        包含攻略列表的响应
    """
    try:
        # 如果数据库为空，生成一些示例数据
        if not guides_db:
            await _generate_sample_guides()
        
        # 筛选攻略
        filtered_guides = guides_db
        
        if destination:
            filtered_guides = [g for g in filtered_guides if destination.lower() in g.destination.lower()]
        
        if category:
            filtered_guides = [g for g in filtered_guides if any(section.category == category for section in g.sections)]
        
        # 分页处理
        total = len(filtered_guides)
        guides = filtered_guides[skip:skip + limit]
        
        return GuideListResponse(
            success=True,
            message=f"获取攻略列表成功，共{total}条记录",
            data=guides
        )
        
    except Exception as e:
        print(f"获取攻略列表时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取攻略列表时出错: {str(e)}"
        )

@router.get("/{guide_id}", response_model=GuideDetailResponse)
async def get_guide_detail(guide_id: str):
    """获取攻略详情"""
    """
    获取指定ID的攻略详细信息
    
    Args:
        guide_id: 攻略ID
        
    Returns:
        包含攻略详情的响应
    """
    try:
        # 从模拟数据库中查找攻略
        guide = next((guide for guide in guides_db if guide.id == guide_id), None)
        
        if not guide:
            raise HTTPException(
                status_code=404,
                detail="未找到指定的攻略"
            )
        
        return GuideDetailResponse(
            success=True,
            message="获取攻略详情成功",
            data=guide
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"获取攻略详情时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取攻略详情时出错: {str(e)}"
        )

@router.post("/generate", response_model=GuideDetailResponse)
async def generate_guide(destination: str, style: str = "comprehensive"):
    """生成攻略"""
    """
    基于目的地生成旅行攻略
    
    Args:
        destination: 目的地
        style: 攻略风格（comprehensive/detailed/concise）
        
    Returns:
        包含生成攻略的响应
    """
    try:
        # 如果启用了MCP服务，优先使用MCP服务
        if settings.get_mcp_enabled():
            mcp_response = await mcp_client.get_travel_guide(destination, style)
            if mcp_response.get("success"):
                guide_data = mcp_response.get("data", {})
                guide = Guide(**guide_data)
                guides_db.append(guide)
                return GuideDetailResponse(
                    success=True,
                    message="攻略生成成功",
                    data=guide
                )
        
        # 使用AI Agent生成攻略
        guide = await _generate_guide_with_ai(destination, style)
        
        # 保存到模拟数据库
        guides_db.append(guide)
        
        return GuideDetailResponse(
            success=True,
            message="攻略生成成功",
            data=guide
        )
        
    except Exception as e:
        print(f"生成攻略时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"生成攻略时出错: {str(e)}"
        )

@router.get("/destinations")
async def get_popular_destinations():
    """获取热门目的地"""
    """
    获取热门的旅行目的地列表
    
    Returns:
        包含热门目的地的响应
    """
    try:
        destinations = [
            {"name": "北京", "description": "中国首都，历史文化名城", "tags": ["历史", "文化", "古都"]},
            {"name": "上海", "description": "国际化大都市，现代与传统的融合", "tags": ["现代", "都市", "购物"]},
            {"name": "杭州", "description": "江南水乡，风景如画", "tags": ["江南", "水乡", "自然"]},
            {"name": "成都", "description": "天府之国，美食之都", "tags": ["美食", "熊猫", "休闲"]},
            {"name": "西安", "description": "千年古都，历史厚重", "tags": ["历史", "古都", "文化"]},
            {"name": "厦门", "description": "海上花园，文艺小清新", "tags": ["海滨", "文艺", "小岛"]},
            {"name": "青岛", "description": "红瓦绿树，碧海蓝天", "tags": ["海滨", "啤酒", "德国风情"]},
            {"name": "大理", "description": "风花雪月，浪漫古城", "tags": ["古城", "浪漫", "民族风"]},
            {"name": "丽江", "description": "古城风韵，纳西文化", "tags": ["古城", "民族", "文化"]},
            {"name": "三亚", "description": "热带海滨，度假天堂", "tags": ["海滨", "度假", "热带"]}
        ]
        
        return {
            "success": True,
            "message": "获取热门目的地成功",
            "data": destinations
        }
        
    except Exception as e:
        print(f"获取热门目的地时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取热门目的地时出错: {str(e)}"
        )

@router.get("/categories")
async def get_guide_categories():
    """获取攻略分类"""
    """
    获取旅行攻略的分类列表
    
    Returns:
        包含攻略分类的响应
    """
    try:
        categories = [
            {"id": "overview", "name": "概览", "description": "目的地整体介绍"},
            {"id": "attractions", "name": "景点", "description": "主要景点和必游之地"},
            {"id": "food", "name": "美食", "description": "当地特色美食推荐"},
            {"id": "accommodation", "name": "住宿", "description": "住宿选择和推荐"},
            {"id": "transportation", "name": "交通", "description": "交通方式和路线"},
            {"id": "shopping", "name": "购物", "description": "购物场所和特产"},
            {"id": "culture", "name": "文化", "description": "当地文化和习俗"},
            {"id": "tips", "name": "贴士", "description": "实用旅行贴士和注意事项"}
        ]
        
        return {
            "success": True,
            "message": "获取攻略分类成功",
            "data": categories
        }
        
    except Exception as e:
        print(f"获取攻略分类时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取攻略分类时出错: {str(e)}"
        )

async def _generate_sample_guides():
    """生成示例攻略数据"""
    """生成一些示例攻略数据用于测试"""
    sample_guides = [
        Guide(
            id="guide_001",
            title="北京完全攻略",
            destination="北京",
            description="探索中国首都的历史文化魅力",
            tags=["历史", "文化", "古都"],
            sections=[
                {"id": "sec_001", "title": "城市概览", "content": "北京是中国的首都，拥有悠久的历史和丰富的文化遗产...", "category": "overview", "order": 1},
                {"id": "sec_002", "title": "必游景点", "content": "故宫、天安门、长城、颐和园等都是必游之地...", "category": "attractions", "order": 2},
                {"id": "sec_003", "title": "美食推荐", "content": "北京烤鸭、炸酱面、豆汁儿等特色美食...", "category": "food", "order": 3}
            ],
            rating=4.8,
            view_count=1250
        ),
        Guide(
            id="guide_002",
            title="上海都市指南",
            destination="上海",
            description="体验国际化大都市的现代魅力",
            tags=["现代", "都市", "购物"],
            sections=[
                {"id": "sec_004", "title": "城市特色", "content": "上海是国际化大都市，融合了东西方文化...", "category": "overview", "order": 1},
                {"id": "sec_005", "title": "热门商圈", "content": "南京路、淮海路、徐家汇等购物天堂...", "category": "shopping", "order": 2},
                {"id": "sec_006", "title": "美食天堂", "content": "小笼包、生煎包、本帮菜等上海美食...", "category": "food", "order": 3}
            ],
            rating=4.6,
            view_count=980
        )
    ]
    
    guides_db.extend(sample_guides)

async def _generate_guide_with_ai(destination: str, style: str) -> Guide:
    """使用AI生成攻略"""
    """使用AI Agent生成旅行攻略"""
    try:
        # 这里简化处理，实际应该调用AI服务
        # 现在返回一个基础的攻略结构
        sections = [
            {"id": f"sec_{i}", "title": f"章节{i+1}", "content": f"这是{destination}的第{i+1}个章节内容...", "category": "overview", "order": i+1}
            for i in range(5)
        ]
        
        return Guide(
            id=f"guide_{destination.lower()}_{style}",
            title=f"{destination}旅行攻略",
            destination=destination,
            description=f"{destination}的详细旅行攻略，包含景点、美食、住宿等信息",
            tags=["攻略", "旅行", destination],
            sections=sections,
            rating=4.5,
            view_count=0
        )
        
    except Exception as e:
        print(f"使用AI生成攻略时出错: {e}")
        # 返回默认攻略
        return Guide(
            id=f"guide_default_{destination}",
            title=f"{destination}基础攻略",
            destination=destination,
            description=f"{destination}的基础旅行信息",
            tags=["攻略", destination],
            sections=[],
            rating=4.0,
            view_count=0
        )

# 导入配置
from app.config import settings