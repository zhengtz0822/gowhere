"""
聊天API路由
负责与TravelAgent交互，并记录MCP调用流程日志
"""

from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
from app.agents.travel_agent import travel_agent
from app.models.schemas import (
    ChatRequest, ChatResponse, ChatMessage,
    ChatResponseModel, ChatHistoryResponse, BaseResponse
)
import logging

router = APIRouter()
logger = logging.getLogger("chat_api")

@router.post("/send", response_model=ChatResponseModel)
async def send_message(request: ChatRequest):
    """发送聊天消息"""
    logger.info("收到聊天请求")
    logger.info(f"用户消息：{request.message}")
    try:
        # 调用AI Agent处理消息
        response = await travel_agent.process_chat_message(request)
        logger.info("Agent处理完成")
        return ChatResponseModel(
            success=True,
            message="消息处理成功",
            data=response
        )
    except Exception as e:
        logger.error(f"处理聊天消息时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"处理消息时出错: {str(e)}"
        )

@router.get("/history/{user_id}", response_model=ChatHistoryResponse)
async def get_chat_history(user_id: str, limit: int = 50):
    """获取聊天历史"""
    """
    获取指定用户的聊天历史记录
    
    Args:
        user_id: 用户ID
        limit: 返回的最大消息数量
        
    Returns:
        包含聊天历史的响应
    """
    try:
        # 从Agent获取对话历史
        if user_id in travel_agent.conversation_history:
            messages = travel_agent.conversation_history[user_id][-limit:]
            
            # 转换为ChatMessage格式
            chat_messages = []
            for i, msg in enumerate(messages):
                chat_msg = ChatMessage(
                    id=f"msg_{i}",
                    user_id=user_id,
                    content=msg["content"],
                    role=msg["role"],
                    timestamp="2024-01-01T00:00:00Z"  # 简化处理
                )
                chat_messages.append(chat_msg)
            
            return ChatHistoryResponse(
                success=True,
                message="获取聊天历史成功",
                data=chat_messages
            )
        else:
            return ChatHistoryResponse(
                success=True,
                message="该用户暂无聊天历史",
                data=[]
            )
            
    except Exception as e:
        print(f"获取聊天历史时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取聊天历史时出错: {str(e)}"
        )

@router.post("/clear/{user_id}", response_model=BaseResponse)
async def clear_chat_history(user_id: str):
    """清除聊天历史"""
    """
    清除指定用户的聊天历史记录
    
    Args:
        user_id: 用户ID
        
    Returns:
        操作结果的响应
    """
    try:
        if user_id in travel_agent.conversation_history:
            travel_agent.conversation_history[user_id] = []
        
        return BaseResponse(
            success=True,
            message="聊天历史清除成功"
        )
        
    except Exception as e:
        print(f"清除聊天历史时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"清除聊天历史时出错: {str(e)}"
        )

@router.get("/suggestions/{user_id}")
async def get_chat_suggestions(user_id: str):
    """获取聊天建议"""
    """
    基于用户历史对话提供聊天建议
    
    Args:
        user_id: 用户ID
        
    Returns:
        包含建议选项的响应
    """
    try:
        # 基于常见场景提供建议
        suggestions = [
            "推荐一些适合家庭旅行的目的地",
            "帮我规划一个预算3000元的周末旅行",
            "有什么适合情侣的浪漫旅行地点？",
            "我想去海边度假，有什么推荐吗？",
            "帮我制定一个7天的日本旅行计划"
        ]
        
        return {
            "success": True,
            "message": "获取聊天建议成功",
            "data": suggestions
        }
        
    except Exception as e:
        print(f"获取聊天建议时出错: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取聊天建议时出错: {str(e)}"
        )

# 导入基础响应模型
from app.models.schemas import BaseResponse