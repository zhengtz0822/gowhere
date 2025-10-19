# 旅游规划App - Material Design 3 设计规范

## 1. 设计系统概述

本应用采用Google Material Design 3设计系统，结合旅游行业特色，打造现代化、直观易用的用户界面。

### 1.1 设计原则
- **直观性**：界面元素清晰易懂，减少学习成本
- **一致性**：保持视觉和交互的一致性
- **可访问性**：支持不同能力用户的使用需求
- **品牌性**：体现旅游行业的活力与专业性

## 2. 颜色系统

### 2.1 主色调
```
Primary Color: #1976D2 (天空蓝)
- 用于主要按钮、选中状态、品牌标识
- 代表信任、专业、清新

On Primary: #FFFFFF
- 用于主色调上的文字和图标
```

### 2.2 辅助色
```
Secondary Color: #FF6B35 (活力橙)
- 用于强调元素、重要操作
- 代表活力、热情、探索

On Secondary: #FFFFFF
- 用于辅助色上的文字和图标
```

### 2.3 背景色
```
Background: #F5F5F5 (浅灰白)
- 默认页面背景
- 提供舒适的视觉体验

Surface: #FFFFFF (纯白)
- 卡片、对话框等表面元素
- 保证内容清晰度
```

### 2.4 状态色
```
Success: #4CAF50 (成功绿)
- 操作成功、完成状态

Error: #F44336 (错误红)
- 错误提示、警告信息

Warning: #FF9800 (警告橙)
- 注意事项、提醒信息

Info: #2196F3 (信息蓝)
- 一般信息、帮助提示
```

### 2.5 语义色彩应用
| 场景 | 颜色 | 用途 |
|------|------|------|
| 景点推荐 | Primary | 主要推荐标签 |
| 酒店预订 | Secondary | 预订按钮、价格标签 |
| 路线规划 | Primary + Secondary | 起点终点标识 |
| 成功预订 | Success | 确认信息 |
| 价格优惠 | Warning | 限时优惠提醒 |

## 3. 字体排版

### 3.1 字体层级
```typescript
// 字体样式定义
const typography = {
  displayLarge: {
    fontSize: 57,
    fontWeight: '400',
    letterSpacing: 0,
    lineHeight: 64,
  },
  displayMedium: {
    fontSize: 45,
    fontWeight: '400',
    letterSpacing: 0,
    lineHeight: 52,
  },
  headlineLarge: {
    fontSize: 32,
    fontWeight: '400',
    letterSpacing: 0,
    lineHeight: 40,
  },
  headlineMedium: {
    fontSize: 28,
    fontWeight: '400',
    letterSpacing: 0,
    lineHeight: 36,
  },
  headlineSmall: {
    fontSize: 24,
    fontWeight: '400',
    letterSpacing: 0,
    lineHeight: 32,
  },
  titleLarge: {
    fontSize: 22,
    fontWeight: '400',
    letterSpacing: 0,
    lineHeight: 28,
  },
  titleMedium: {
    fontSize: 16,
    fontWeight: '500',
    letterSpacing: 0.15,
    lineHeight: 24,
  },
  titleSmall: {
    fontSize: 14,
    fontWeight: '500',
    letterSpacing: 0.1,
    lineHeight: 20,
  },
  bodyLarge: {
    fontSize: 16,
    fontWeight: '400',
    letterSpacing: 0.5,
    lineHeight: 24,
  },
  bodyMedium: {
    fontSize: 14,
    fontWeight: '400',
    letterSpacing: 0.25,
    lineHeight: 20,
  },
  bodySmall: {
    fontSize: 12,
    fontWeight: '400',
    letterSpacing: 0.4,
    lineHeight: 16,
  },
  labelLarge: {
    fontSize: 14,
    fontWeight: '500',
    letterSpacing: 0.5,
    lineHeight: 20,
  },
  labelMedium: {
    fontSize: 12,
    fontWeight: '500',
    letterSpacing: 0.5,
    lineHeight: 16,
  },
  labelSmall: {
    fontSize: 11,
    fontWeight: '500',
    letterSpacing: 0.5,
    lineHeight: 16,
  },
};
```

### 3.2 应用场景
- **Display**: 启动页面、空状态页面
- **Headline**: 页面标题、重要区块标题
- **Title**: 卡片标题、对话框标题
- **Body**: 正文内容、描述文字
- **Label**: 按钮文字、标签文字

## 4. 组件使用规范

### 4.1 按钮组件
```typescript
// 主要按钮 - 用于最重要的操作
<Button mode="contained" onPress={handlePrimaryAction}>
  开始规划旅程
</Button>

// 次要按钮 - 用于次要操作
<Button mode="outlined" onPress={handleSecondaryAction}>
  查看详情
</Button>

// 文本按钮 - 用于低风险操作
<Button mode="text" onPress={handleTextAction}>
  跳过
</Button>
```

### 4.2 卡片组件
```typescript
// 景点信息卡片
<Card style={styles.card}>
  <Card.Cover source={{ uri: attractionImage }} />
  <Card.Title
    title="故宫博物院"
    subtitle="世界文化遗产 · 5A景区"
    left={(props) => <Avatar.Icon {...props} icon="castle" />}
  />
  <Card.Content>
    <Text variant="bodyMedium">探索中国古代皇家建筑的瑰宝...</Text>
  </Card.Content>
  <Card.Actions>
    <Button>查看详情</Button>
    <Button>加入行程</Button>
  </Card.Actions>
</Card>
```

### 4.3 文本输入组件
```typescript
// 对话输入框
<TextInput
  mode="outlined"
  label="告诉我你的旅游需求"
  placeholder="例如：我想去一个有山有水的地方，预算5000元"
  multiline
  numberOfLines={3}
  value={inputValue}
  onChangeText={setInputValue}
  left={<TextInput.Icon icon="map-marker" />}
  right={<TextInput.Icon icon="send" onPress={handleSend} />}
/>
```

### 4.4 导航组件
```typescript
// 底部导航栏
<BottomNavigation
  navigationState={{ index, routes }}
  onIndexChange={setIndex}
  renderScene={renderScene}
  barStyle={{ backgroundColor: theme.colors.surface }}
/>

// 顶部标签栏
<TabView
  navigationState={{ index, routes }}
  renderScene={renderScene}
  onIndexChange={setIndex}
  renderTabBar={(props) => (
    <TabBar
      {...props}
      indicatorStyle={{ backgroundColor: theme.colors.primary }}
      style={{ backgroundColor: theme.colors.surface }}
    />
  )}
/>
```

## 5. 间距和布局标准

### 5.1 间距系统
```typescript
// 标准间距值
const spacing = {
  xs: 4,    // 最小间距
  sm: 8,    // 小组件间距
  md: 16,   // 标准间距
  lg: 24,   // 大组件间距
  xl: 32,   // 最大间距
  xxl: 48,  // 特殊场景
};
```

### 5.2 布局网格
```typescript
// 响应式断点
const breakpoints = {
  mobile: 360,   // 手机
  tablet: 768,   // 平板
  desktop: 1024,  // 桌面
};

// 内容边距
const margins = {
  horizontal: spacing.md,  // 水平边距
  vertical: spacing.sm,    // 垂直边距
};
```

### 5.3 组件间距规范
- **卡片内部**: padding: 16px
- **按钮之间**: margin: 8px
- **文本行距**: lineHeight: 1.5
- **图标与文字**: spacing: 8px
- **段落间距**: marginBottom: 16px

## 6. 动画和交互

### 6.1 过渡动画
```typescript
// 页面切换动画
const fadeIn = {
  from: { opacity: 0 },
  to: { opacity: 1 },
  duration: 300,
};

// 卡片展开动画
const expand = {
  from: { scale: 0.95, opacity: 0 },
  to: { scale: 1, opacity: 1 },
  duration: 200,
};
```

### 6.2 交互反馈
- **按钮点击**: 涟漪效果（Ripple）
- **卡片悬停**: 阴影变化
- **加载状态**: 骨架屏
- **错误提示**: 震动反馈

## 7. 图标和图片规范

### 7.1 图标使用
```typescript
// Material Community Icons
import { MaterialCommunityIcons } from '@expo/vector-icons';

// 旅游相关图标
<MaterialCommunityIcons name="map-marker" size={24} color={theme.colors.primary} />
<MaterialCommunityIcons name="hotel" size={24} color={theme.colors.secondary} />
<MaterialCommunityIcons name="food" size={24} color={theme.colors.tertiary} />
```

### 7.2 图片规范
- **景点图片**: 16:9 比例，高质量
- **用户头像**: 1:1 比例，圆形
- **图标尺寸**: 24x24dp（标准），48x48dp（触摸目标）

## 8. 可访问性

### 8.1 色彩对比
- 文本与背景对比度 ≥ 4.5:1
- 大字体对比度 ≥ 3:1
- 交互元素对比度 ≥ 3:1

### 8.2 触摸目标
- 最小触摸目标：48x48dp
- 触摸目标间距：8dp
- 重要操作放大到56dp

### 8.3 文字缩放
- 支持系统字体缩放
- 最大支持200%缩放
- 保持布局完整性

## 9. 主题配置

### 9.1 浅色主题
```typescript
const lightTheme = {
  colors: {
    primary: '#1976D2',
    secondary: '#FF6B35',
    background: '#F5F5F5',
    surface: '#FFFFFF',
    error: '#F44336',
    text: '#212121',
    onSurface: '#424242',
    // ... 其他颜色
  },
  roundness: 12, // 圆角统一为12px
};
```

### 9.2 深色主题
```typescript
const darkTheme = {
  colors: {
    primary: '#90CAF9',
    secondary: '#FFAB91',
    background: '#121212',
    surface: '#1E1E1E',
    error: '#CF6679',
    text: '#FFFFFF',
    onSurface: '#B3B3B3',
    // ... 其他颜色
  },
  roundness: 12,
};
```

## 10. 最佳实践

### 10.1 组件组合
- 保持组件层级简单
- 避免过度嵌套
- 合理使用样式继承

### 10.2 性能优化
- 使用React.memo优化重渲染
- 合理使用FlatList渲染长列表
- 图片懒加载和缓存

### 10.3 代码组织
- 样式集中管理
- 组件按需加载
- 主题统一配置

这个设计规范将作为整个项目UI开发的指导文档，确保界面的一致性和专业性。