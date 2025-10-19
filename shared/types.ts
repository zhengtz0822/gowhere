/**
 * 旅游规划App共享类型定义
 * 前后端通用的类型接口
 */

// 用户类型
export interface User {
  id: string;
  name: string;
  email: string;
  avatar?: string;
  createdAt: Date;
}

// 对话消息类型
export interface ChatMessage {
  id: string;
  content: string;
  role: 'user' | 'assistant' | 'system';
  timestamp: Date;
  tripId?: string; // 关联的行程ID
}

// 行程类型
export interface Trip {
  id: string;
  title: string;
  description: string;
  destination: string;
  startDate: Date;
  endDate: Date;
  budget: number;
  status: 'planning' | 'confirmed' | 'completed' | 'cancelled';
  travelers: number;
  createdAt: Date;
  updatedAt: Date;
  userId: string;
  itinerary: ItineraryItem[];
}

// 行程项目类型
export interface ItineraryItem {
  id: string;
  day: number;
  date: Date;
  title: string;
  description: string;
  location: string;
  startTime?: string;
  endTime?: string;
  type: 'transport' | 'accommodation' | 'activity' | 'meal' | 'sightseeing';
  cost: number;
  notes?: string;
}

// 攻略类型
export interface Guide {
  id: string;
  title: string;
  destination: string;
  description: string;
  tags: string[];
  rating: number;
  duration: string; // 建议游玩时长
  bestTime: string; // 最佳游玩时间
  budget: number; // 预算范围
  content: GuideSection[];
  createdAt: Date;
  updatedAt: Date;
}

// 攻略章节类型
export interface GuideSection {
  id: string;
  title: string;
  content: string;
  images?: string[];
  order: number;
}

// AI对话请求类型
export interface ChatRequest {
  message: string;
  context?: {
    tripId?: string;
    destination?: string;
    preferences?: UserPreferences;
  };
}

// AI对话响应类型
export interface ChatResponse {
  message: string;
  suggestions?: TripSuggestion[];
  action?: 'create_trip' | 'update_trip' | 'search_guide' | 'recommend';
  data?: any;
}

// 用户偏好类型
export interface UserPreferences {
  budgetRange: {
    min: number;
    max: number;
  };
  travelStyle: 'adventure' | 'relaxation' | 'culture' | 'food' | 'shopping' | 'nature';
  accommodation: 'budget' | 'mid' | 'luxury';
  transportation: 'public' | 'rental' | 'taxi' | 'walking';
  interests: string[];
}

// 行程建议类型
export interface TripSuggestion {
  id: string;
  title: string;
  description: string;
  destination: string;
  duration: string;
  estimatedCost: number;
  highlights: string[];
  rating: number;
}

// API响应类型
export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
}

// MCP服务类型已移至后端Agent层，不在shared/types.ts中定义