"""
应用配置管理模块
管理所有环境变量和应用配置
"""

import os
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """应用配置类"""
    
    # OpenAI API配置
    openai_api_key: str = Field(..., description="OpenAI API密钥")
    openai_model: str = Field(default="gpt-4-turbo-preview", description="OpenAI模型")
    # 可选：OpenAI兼容服务的基础URL（推荐新变量名）
    openai_base_url: Optional[str] = Field(default=None, description="OpenAI兼容接口基础URL")
    # 兼容旧命名：OPENAI_API_BASE_URL（如已有该环境变量不会报错）
    openai_api_base_url: Optional[str] = Field(default=None, description="兼容变量：OpenAI接口基础URL(旧命名)")
    
    # 服务器配置
    host: str = Field(default="0.0.0.0", description="服务器主机")
    port: int = Field(default=8000, description="服务器端口")
    debug: bool = Field(default=False, description="调试模式")
    
    # 日志配置
    log_level: str = Field(default="INFO", description="日志级别")
    
    # 数据库配置（可选）
    database_url: Optional[str] = Field(default=None, description="数据库连接URL")
    
    # MCP服务配置（后端内部使用）
    mcp_server_url: Optional[str] = Field(default=None, description="MCP服务URL")
    mcp_api_key: Optional[str] = Field(default=None, description="MCP服务API密钥")
    # 高德MCP SSE配置（如配置了则优先使用该URL）
    mcp_amap_sse_url: Optional[str] = Field(default=None, description="高德MCP SSE地址")
    # 高德MCP streamableHTTP 配置（如配置则优先于 SSE）
    mcp_amap_streamable_url: Optional[str] = Field(default=None, description="高德MCP streamableHTTP 地址")
    
    class Config:
        env_file = ".env"
        case_sensitive = False

# 创建全局配置实例
settings = Settings()

# 导出配置
__all__ = ["settings"]