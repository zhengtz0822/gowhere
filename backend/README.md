# 旅游规划App后端服务

基于FastAPI和OpenAI Agent的旅游规划后端服务。

## 功能特性

- 🤖 **AI对话**: 基于OpenAI的智能对话系统
- 🗺️ **行程规划**: 个性化行程生成和管理
- 📖 **攻略查询**: 目的地攻略和推荐
- 👤 **用户偏好**: 用户偏好设置和管理
- 🔌 **MCP集成**: 支持MCP服务集成（可选）

## 技术栈

- **框架**: FastAPI
- **AI**: OpenAI GPT-4
- **语言**: Python 3.8+
- **依赖管理**: pip

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制环境变量示例文件并配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件，设置必要的配置：

```env
# 必填
OPENAI_API_KEY=your_openai_api_key_here

# 可选
HOST=0.0.0.0
PORT=8000
DEBUG=true
```

### 3. 启动服务

```bash
python run.py
```

或使用uvicorn直接启动：

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## API文档

启动服务后，访问以下地址查看API文档：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API端点

### 对话接口

- `POST /api/chat/send` - 发送聊天消息
- `GET /api/chat/history/{user_id}` - 获取聊天历史
- `POST /api/chat/clear/{user_id}` - 清除聊天历史

### 行程接口

- `POST /api/trips/create` - 创建新行程
- `GET /api/trips/list/{user_id}` - 获取用户行程列表
- `GET /api/trips/{trip_id}` - 获取行程详情
- `PUT /api/trips/{trip_id}` - 更新行程
- `DELETE /api/trips/{trip_id}` - 删除行程

### 攻略接口

- `GET /api/guides/list` - 获取攻略列表
- `GET /api/guides/{guide_id}` - 获取攻略详情
- `POST /api/guides/generate` - 生成攻略
- `GET /api/guides/destinations` - 获取热门目的地

### 用户偏好接口

- `GET /api/preferences/{user_id}` - 获取用户偏好
- `POST /api/preferences/{user_id}` - 创建用户偏好
- `PUT /api/preferences/{user_id}` - 更新用户偏好
- `DELETE /api/preferences/{user_id}` - 删除用户偏好

## 开发指南

### 项目结构

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI应用入口
│   ├── config.py            # 配置管理
│   ├── api/                 # API路由
│   │   ├── __init__.py
│   │   ├── chat.py          # 对话接口
│   │   ├── trips.py         # 行程接口
│   │   ├── guides.py        # 攻略接口
│   │   └── preferences.py   # 用户偏好接口
│   ├── agents/              # AI Agent实现
│   │   ├── __init__.py
│   │   ├── travel_agent.py  # 旅游规划Agent
│   │   └── mcp_client.py    # MCP服务客户端
│   ├── models/              # 数据模型
│   │   ├── __init__.py
│   │   └── schemas.py       # Pydantic模型
│   └── services/            # 业务服务
│       ├── __init__.py
│       └── trip_service.py  # 行程业务逻辑
├── requirements.txt         # Python依赖
├── run.py                  # 启动脚本
└── .env.example            # 环境变量示例
```

### 添加新功能

1. 在 `app/api/` 目录下创建新的路由文件
2. 在 `app/models/schemas.py` 中定义数据模型
3. 在 `app/agents/` 中添加AI逻辑（如需要）
4. 在 `app/main.py` 中注册新路由

### 测试

使用curl或Postman测试API端点：

```bash
# 测试健康检查
curl http://localhost:8000/health

# 测试AI对话
curl -X POST http://localhost:8000/api/chat/send \
  -H "Content-Type: application/json" \
  -d '{
    "message": "推荐一些适合家庭旅行的目的地",
    "user_id": "user123",
    "context": {}
  }'
```

## 部署

### 生产环境配置

1. 设置 `DEBUG=false`
2. 配置适当的 `HOST` 和 `PORT`
3. 确保 `OPENAI_API_KEY` 已正确设置
4. 考虑使用环境变量管理工具

### Docker部署（可选）

创建 `Dockerfile`：

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "run.py"]
```

构建和运行：

```bash
docker build -t travel-app-backend .
docker run -p 8000:8000 --env-file .env travel-app-backend
```

## 故障排除

### 常见问题

1. **OpenAI API错误**: 检查API密钥是否正确设置
2. **端口被占用**: 修改 `PORT` 环境变量
3. **依赖安装失败**: 确保Python版本符合要求

### 日志

查看应用日志以诊断问题：

```bash
# 在开发模式下，日志会直接输出到控制台
# 生产环境中，建议配置日志文件
```

## 贡献

欢迎提交Issue和Pull Request来改进这个项目。

## 许可证

MIT License