# 旅游规划App - MCP服务集成详细设计

## 1. 服务架构概述

### 1.1 MCP服务定义
MCP (Multi-Channel Platform) 服务是指通过标准化接口提供多渠道数据服务的平台。本应用主要集成：
- **高德地图MCP**：地理位置、路线规划、POI搜索
- **携程MCP**：酒店预订、景点门票、交通信息

### 1.2 集成架构
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   React Native  │───▶│   API Gateway   │───▶│   MCP Services  │
│    Frontend     │    │   (Node.js)     │    │ (高德/携程MCP)  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Local Cache   │    │   Rate Limiter  │    │   External APIs │
│   (SQLite)      │    │   (Redis)       │    │   (高德/携程)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 2. 高德地图MCP集成

### 2.1 API服务列表

#### 2.1.1 地理编码服务
```typescript
// API接口定义
interface GeocodeService {
  // 地址转坐标
  geocode(address: string): Promise<GeocodeResult>;
  
  // 坐标转地址
  reverseGeocode(lat: number, lng: number): Promise<AddressResult>;
}

// 请求参数
interface GeocodeRequest {
  address: string;      // 结构化地址信息
  city?: string;       // 指定城市
  batch?: boolean;     // 是否批量查询
}

// 响应数据
interface GeocodeResult {
  status: string;
  info: string;
  count: number;
  geocodes: Array<{
    formatted_address: string;
    country: string;
    province: string;
    city: string;
    district: string;
    township: string;
    neighborhood: string;
    building: string;
    adcode: string;
    location: string;  // "经度,纬度"
    level: string;
  }>;
}
```

#### 2.1.2 POI搜索服务
```typescript
interface POISearchService {
  // 关键词搜索
  searchPOI(keywords: string, options?: SearchOptions): Promise<POIResult>;
  
  // 周边搜索
  searchAround(center: LatLng, radius: number, keywords?: string): Promise<POIResult>;
  
  // 多边形搜索
  searchInPolygon(points: LatLng[], keywords?: string): Promise<POIResult>;
}

interface SearchOptions {
  types?: string;      // POI类型编码
  city?: string;       // 搜索城市
  radius?: number;     // 搜索半径(米)
  offset?: number;     // 每页记录数(默认20)
  page?: number;       // 当前页数
  extensions?: 'base' | 'all';  // 返回结果控制
}

interface POIResult {
  status: string;
  info: string;
  count: number;
  pois: Array<{
    id: string;
    name: string;
    type: string;
    typecode: string;
    address: string;
    location: string;
    tel: string;
    distance: number;
    photos: Array<{
      title: string;
      url: string;
    }>;
    biz_ext: {
      rating: string;
      cost: string;
      open_time: string;
    };
  }>;
}
```

#### 2.1.3 路线规划服务
```typescript
interface RoutePlanningService {
  // 步行路径规划
  planWalkingRoute(origin: LatLng, destination: LatLng): Promise<RouteResult>;
  
  // 公交路径规划
  planTransitRoute(origin: LatLng, destination: LatLng): Promise<TransitRouteResult>;
  
  // 驾车路径规划
  planDrivingRoute(origin: LatLng, destination: LatLng): Promise<DrivingRouteResult>;
}

interface RouteResult {
  status: string;
  info: string;
  count: number;
  route: {
    origin: LatLng;
    destination: LatLng;
    paths: Array<{
      distance: number;      // 距离(米)
      duration: number;      // 时间(秒)
      steps: Array<{
        instruction: string; // 导航指令
        orientation: string; // 方向
        road: string;       // 道路名称
        distance: number;   // 距离
        duration: number;   // 时间
        polyline: string;   // 轨迹坐标串
      }>;
    }>;
  };
}
```

### 2.2 错误处理机制

#### 2.2.1 错误码映射
```typescript
const GaodeErrorCodes = {
  '10000': { message: '请求正常', retry: false },
  '10001': { message: 'key不存在', retry: false },
  '10002': { message: 'key已过期', retry: false },
  '10003': { message: '访问IP不在白名单', retry: false },
  '10004': { message: 'QPS超出限制', retry: true, delay: 1000 },
  '10005': { message: '单日访问超出限制', retry: false },
  '10006': { message: '单分钟访问超出限制', retry: true, delay: 60000 },
  '10007': { message: '签名验证未通过', retry: false },
  '10008': { message: '系统异常', retry: true, delay: 5000 },
  '10009': { message: '系统繁忙', retry: true, delay: 3000 },
  '20000': { message: '请求参数非法', retry: false },
  '20001': { message: '缺少必填参数', retry: false },
  '20002': { message: '请求协议非法', retry: false },
  '20003': { message: '其他服务错误', retry: true, delay: 3000 },
};
```

#### 2.2.2 重试策略
```typescript
class RetryManager {
  private attempts: number = 0;
  private maxAttempts: number = 3;
  private baseDelay: number = 1000;
  
  async executeWithRetry<T>(
    operation: () => Promise<T>,
    errorCodes: Record<string, { retry: boolean; delay?: number }>
  ): Promise<T> {
    try {
      return await operation();
    } catch (error) {
      const errorCode = error.code;
      const errorInfo = errorCodes[errorCode];
      
      if (!errorInfo?.retry || this.attempts >= this.maxAttempts) {
        throw error;
      }
      
      this.attempts++;
      const delay = errorInfo.delay || this.baseDelay * Math.pow(2, this.attempts);
      
      await new Promise(resolve => setTimeout(resolve, delay));
      return this.executeWithRetry(operation, errorCodes);
    }
  }
}
```

## 3. 携程MCP集成

### 3.1 API服务列表

#### 3.1.1 酒店搜索服务
```typescript
interface HotelSearchService {
  // 关键词搜索酒店
  searchHotels(criteria: HotelSearchCriteria): Promise<HotelSearchResult>;
  
  // 获取酒店详情
  getHotelDetail(hotelId: string): Promise<HotelDetail>;
  
  // 获取酒店价格
  getHotelPrices(hotelId: string, checkIn: Date, checkOut: Date): Promise<HotelPriceResult>;
}

interface HotelSearchCriteria {
  cityId: string;          // 城市ID
  checkIn: Date;          // 入住日期
  checkOut: Date;         // 离店日期
  keyword?: string;       // 关键词
  starRate?: number[];    // 星级筛选
  priceRange?: [number, number]; // 价格区间
  facilities?: string[];  // 设施筛选
  sortBy?: 'price' | 'rating' | 'distance'; // 排序方式
  page?: number;          // 页码
  pageSize?: number;      // 每页数量
}

interface HotelSearchResult {
  hotels: Array<{
    hotelId: string;
    name: string;
    nameEn: string;
    address: string;
    starRate: number;
    rating: number;
    reviewCount: number;
    location: LatLng;
    facilities: string[];
    images: string[];
    minPrice: number;
    currency: string;
  }>;
  totalCount: number;
  page: number;
  pageSize: number;
}
```

#### 3.1.2 景点门票服务
```typescript
interface AttractionService {
  // 搜索景点
  searchAttractions(criteria: AttractionSearchCriteria): Promise<AttractionSearchResult>;
  
  // 获取景点详情
  getAttractionDetail(attractionId: string): Promise<AttractionDetail>;
  
  // 获取门票信息
  getTickets(attractionId: string): Promise<TicketInfo[]>;
}

interface AttractionSearchCriteria {
  cityId: string;
  keyword?: string;
  category?: string[];
  rating?: number;
  priceRange?: [number, number];
  openTime?: string;
  duration?: string;
  page?: number;
  pageSize?: number;
}
```

### 3.2 数据安全与合规

#### 3.2.1 数据加密
```typescript
// 敏感数据加密
class DataEncryption {
  private key: string;
  
  constructor(key: string) {
    this.key = key;
  }
  
  // AES加密
  encrypt(data: string): string {
    const cipher = crypto.createCipher('aes-256-cbc', this.key);
    let encrypted = cipher.update(data, 'utf8', 'hex');
    encrypted += cipher.final('hex');
    return encrypted;
  }
  
  // AES解密
  decrypt(encrypted: string): string {
    const decipher = crypto.createDecipher('aes-256-cbc', this.key);
    let decrypted = decipher.update(encrypted, 'hex', 'utf8');
    decrypted += decipher.final('utf8');
    return decrypted;
  }
}
```

#### 3.2.2 访问控制
```typescript
// API访问权限控制
class AccessController {
  private permissions: Map<string, string[]> = new Map();
  
  // 检查用户权限
  checkPermission(userId: string, resource: string): boolean {
    const userPermissions = this.permissions.get(userId);
    return userPermissions ? userPermissions.includes(resource) : false;
  }
  
  // 记录访问日志
  logAccess(userId: string, resource: string, action: string) {
    const log = {
      userId,
      resource,
      action,
      timestamp: new Date(),
      ip: this.getClientIP(),
    };
    
    // 存储访问日志
    this.saveAccessLog(log);
  }
}
```

## 4. 数据缓存策略

### 4.1 三级缓存架构
```typescript
// 缓存层级定义
enum CacheLevel {
  MEMORY = 'memory',      // 内存缓存
  LOCAL = 'local',        // 本地存储
  REMOTE = 'remote',     // 远程缓存
}

// 缓存管理器
class CacheManager {
  private memoryCache: Map<string, any> = new Map();
  private localCache: SQLiteStorage;
  private remoteCache: RedisClient;
  
  // 获取缓存数据
  async get<T>(key: string): Promise<T | null> {
    // 1. 检查内存缓存
    if (this.memoryCache.has(key)) {
      return this.memoryCache.get(key);
    }
    
    // 2. 检查本地缓存
    const localData = await this.localCache.get(key);
    if (localData) {
      this.memoryCache.set(key, localData);
      return localData;
    }
    
    // 3. 检查远程缓存
    const remoteData = await this.remoteCache.get(key);
    if (remoteData) {
      this.memoryCache.set(key, remoteData);
      await this.localCache.set(key, remoteData);
      return remoteData;
    }
    
    return null;
  }
  
  // 设置缓存数据
  async set<T>(key: string, value: T, options?: CacheOptions): Promise<void> {
    const { ttl = 3600, level = CacheLevel.LOCAL } = options || {};
    
    // 设置内存缓存
    this.memoryCache.set(key, value);
    
    // 设置本地缓存
    if (level === CacheLevel.LOCAL || level === CacheLevel.REMOTE) {
      await this.localCache.set(key, value, ttl);
    }
    
    // 设置远程缓存
    if (level === CacheLevel.REMOTE) {
      await this.remoteCache.set(key, value, ttl);
    }
  }
}
```

### 4.2 缓存失效策略
```typescript
// 缓存失效策略
class CacheInvalidation {
  // 时间失效
  static ttlInvalidation(key: string, ttl: number): void {
    setTimeout(() => {
      cacheManager.delete(key);
    }, ttl * 1000);
  }
  
  // 事件失效
  static eventInvalidation(event: string, keys: string[]): void {
    eventBus.on(event, () => {
      keys.forEach(key => cacheManager.delete(key));
    });
  }
  
  // 依赖失效
  static dependencyInvalidation(dependencies: Map<string, string[]>): void {
    dependencies.forEach((dependents, dependency) => {
      eventBus.on(`update:${dependency}`, () => {
        dependents.forEach(key => cacheManager.delete(key));
      });
    });
  }
}
```

## 5. 降级策略

### 5.1 服务降级
```typescript
// 降级管理器
class DegradationManager {
  private serviceStatus: Map<string, boolean> = new Map();
  private fallbackStrategies: Map<string, Function> = new Map();
  
  // 检查服务状态
  async checkServiceHealth(serviceName: string): Promise<boolean> {
    try {
      const response = await fetch(`/health/${serviceName}`);
      const isHealthy = response.status === 200;
      this.serviceStatus.set(serviceName, isHealthy);
      return isHealthy;
    } catch (error) {
      this.serviceStatus.set(serviceName, false);
      return false;
    }
  }
  
  // 执行降级策略
  async executeWithFallback<T>(
    serviceName: string,
    primaryOperation: () => Promise<T>,
    fallbackOperation?: () => Promise<T>
  ): Promise<T> {
    const isHealthy = await this.checkServiceHealth(serviceName);
    
    if (isHealthy) {
      try