## 1. 架构设计

```mermaid
graph TD
    A[React Native App] --> B[状态管理]
    A --> C[UI组件层]
    B --> D[API服务层]
    D --> E[大模型API]
    D --> F[高德地图MCP]
    D --> G[携程MCP]
    D --> H[本地存储]
    
    subgraph "前端层"
        A
        B
        C
    end
    
    subgraph "服务层"
        D
        E
        F
        G
    end
    
    subgraph "数据层"
        H
    end
```

## 2. 技术描述

**核心技术栈：**
- 前端框架：React Native 0.72 + TypeScript 5.0
- 状态管理：Zustand 4.4（轻量级，适合移动端）
- 导航：React Navigation 6.0
- 网络请求：Axios 1.5
- 本地存储：AsyncStorage + SQLite
- AI服务：OpenAI API / 文心一言 API
- 地图服务：高德地图SDK
- UI组件：React Native Elements + 自定义组件

**开发工具：**
- 初始化工具：React Native CLI
- 调试工具：Flipper
- 打包工具：Xcode（iOS）+ Android Studio（Android）

## 3. 路由定义

| 路由名称 | 页面组件 | 功能描述 |
|----------|----------|----------|
| /chat | ChatScreen | AI对话主界面 |
| /guide-detail/:id | GuideDetailScreen | 攻略详情展示 |
| /my-trips | MyTripsScreen | 我的行程列表 |
| /favorites | FavoritesScreen | 收藏管理 |
| /profile | ProfileScreen | 个人中心 |
| /settings | SettingsScreen | 应用设置 |

## 4. API定义

### 4.1 AI对话API
```
POST /api/ai/chat
```

请求参数：
| 参数名 | 类型 | 必填 | 描述 |
|--------|------|------|------|
| message | string | 是 | 用户输入的对话内容 |
| context | object | 否 | 对话上下文信息 |
| userId | string | 是 | 用户ID |

响应参数：
| 参数名 | 类型 | 描述 |
|--------|------|------|
| reply | string | AI回复内容 |
| extractedInfo | object | 提取的旅游需求信息 |
| sessionId | string | 会话ID |

### 4.2 地图服务API
```
POST /api/map/search
```

请求参数：
| 参数名 | 类型 | 必填 | 描述 |
|--------|------|------|------|
| keyword | string | 是 | 搜索关键词 |
| location | object | 是 | 地理位置坐标 |
| radius | number | 否 | 搜索半径（米） |

### 4.3 旅游服务API
```
POST /api/travel/recommend
```

请求参数：
| 参数名 | 类型 | 必填 | 描述 |
|--------|------|------|------|
| destination | string | 是 | 目的地 |
| dates | object | 是 | 出行日期 |
| budget | number | 是 | 预算范围 |
| preferences | array | 否 | 偏好标签 |

## 5. 数据模型

### 5.1 实体关系图
```mermaid
erDiagram
    USER ||--o{ TRIP : creates
    USER ||--o{ CONVERSATION : has
    TRIP ||--o{ ATTRACTION : contains
    TRIP ||--o{ HOTEL : contains
    TRIP ||--o{ RESTAURANT : contains
    
    USER {
        string id PK
        string phone
        string nickname
        boolean isVip
        date createdAt
    }
    
    TRIP {
        string id PK
        string userId FK
        string title
        object destination
        date startDate
        date endDate
        number budget
        object itinerary
        boolean isFavorite
    }
    
    CONVERSATION {
        string id PK
        string userId FK
        array messages
        object context
        date createdAt
    }
    
    ATTRACTION {
        string id PK
        string tripId FK
        string name
        string description
        object location
        number rating
        string imageUrl
    }
```

### 5.2 数据表定义

**用户表 (users)**
```sql
CREATE TABLE users (
    id TEXT PRIMARY KEY,
    phone TEXT UNIQUE,
    nickname TEXT,
    avatar_url TEXT,
    is_vip BOOLEAN DEFAULT false,
    vip_expire_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**行程表 (trips)**
```sql
CREATE TABLE trips (
    id TEXT PRIMARY KEY,
    user_id TEXT REFERENCES users(id),
    title TEXT NOT NULL,
    destination TEXT NOT NULL,
    start_date DATE,
    end_date DATE,
    budget NUMBER,
    itinerary TEXT, -- JSON字符串存储详细行程
    is_favorite BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**对话记录表 (conversations)**
```sql
CREATE TABLE conversations (
    id TEXT PRIMARY KEY,
    user_id TEXT REFERENCES users(id),
    messages TEXT, -- JSON字符串存储对话记录
    context TEXT, -- JSON字符串存储上下文
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## 6. 关键技术难点分析

### 6.1 AI对话理解
- **难点**：准确理解用户的旅游需求，提取关键信息
- **解决方案**：使用大模型的Function Calling能力，定义结构化输出格式

### 6.2 MCP服务集成
- **难点**：高德地图和携程MCP的API集成，数据格式统一
- **解决方案**：封装统一的服务层，处理不同API的数据转换

### 6.3 离线功能
- **难点**：网络不稳定时的用户体验
- **解决方案**：本地缓存机制，支持离线查看已生成的攻略

### 6.4 性能优化
- **难点**：大量图片和数据的加载性能
- **解决方案**：图片懒加载、数据分页、内存优化

## 7. 开发阶段规划

### 第一阶段（MVP）
- 基础对话功能
- 简单的攻略生成
- 本地数据存储

### 第二阶段（功能完善）
- 高德地图MCP集成
- 携程MCP集成
- 图文混排展示

### 第三阶段（用户体验）
- 语音输入
- 离线功能
- 社交分享