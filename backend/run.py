#!/usr/bin/env python3
"""
后端服务启动脚本
用于启动FastAPI后端服务
"""

import os
import sys
import subprocess
from pathlib import Path

def main():
    """主函数"""
    print("🚀 启动旅游规划App后端服务...")
    
    # 获取当前脚本目录
    current_dir = Path(__file__).parent
    
    # 检查Python环境
    try:
        import fastapi
        import uvicorn
        import openai
        print("✅ 依赖包检查通过")
    except ImportError as e:
        print(f"❌ 缺少依赖包: {e}")
        print("正在安装依赖包...")
        
        # 安装依赖
        requirements_file = current_dir / "requirements.txt"
        if requirements_file.exists():
            try:
                subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(requirements_file)])
                print("✅ 依赖包安装完成")
            except subprocess.CalledProcessError:
                print("❌ 依赖包安装失败，请手动安装")
                return 1
        else:
            print("❌ 未找到requirements.txt文件")
            return 1
    
    # 检查环境变量
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  警告: 未设置OPENAI_API_KEY环境变量")
        print("请设置环境变量或创建.env文件")
        print("示例: export OPENAI_API_KEY='your-api-key'")
    
    # 启动FastAPI应用
    try:
        from app.main import app
        
        # 获取配置
        host = os.getenv("HOST", "0.0.0.0")
        port = int(os.getenv("PORT", 8000))
        debug = os.getenv("DEBUG", "true").lower() == "true"
        
        print(f"🌐 服务将在 http://{host}:{port} 启动")
        print(f"📖 API文档: http://{host}:{port}/docs")
        print(f"🔍 健康检查: http://{host}:{port}/health")
        
        # 启动服务
        import uvicorn
        uvicorn.run(
            "app.main:app",
            host=host,
            port=port,
            reload=debug,
            log_level="info"
        )
        
    except ImportError as e:
        print(f"❌ 导入应用失败: {e}")
        return 1
    except Exception as e:
        print(f"❌ 启动服务失败: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())