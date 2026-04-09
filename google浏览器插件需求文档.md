

---

# 产品需求文档 (PRD)：AI 天气与穿搭助手 (全局悬浮球版 / Content Script 架构)

## 1. 项目概述
* **产品形态**：一款基于 Chrome 扩展程序 (Manifest V3) 的网页级悬浮助手。应用激活后，会在用户当前浏览的任何网页角落注入一个可拖拽的“天气悬浮球”，点击展开智能对话面板。
* **核心价值**：零服务器成本，沉浸式体验。用户配置 API Key 后，随时随地在当前网页内获取大模型结合实时气象的智能建议。
* **技术栈**：
    * **前端 UI**：Vue 3 + Tailwind CSS (通过 Content Script 注入页面)
    * **样式隔离**：Web Components / Shadow DOM (核心：防止宿主网页的 CSS 污染我们的悬浮球)
    * **插件核心**：Chrome Extension V3 (Content Script + Service Worker)
    * **大模型驱动**：DeepSeek API (Function Calling 机制)
    * **外部数据源**：OpenWeather API

## 2. 核心架构设计 (MV3 Content Script 规范)
本系统由两个物理隔离、通过 `chrome.runtime.sendMessage` 通信的模块组成：

1. **Content Script (Vue 悬浮球注入层)**：
    * 运行在用户当前浏览的网页上下文中。
    * 负责在页面中动态创建一个容器，并开启 Shadow DOM，将 Vue 实例挂载其中。
    * 渲染悬浮球、聊天面板、处理拖拽逻辑。
    * 不直接发起外部 API 请求，所有业务逻辑指令发送给后台调度。
2. **Background Service Worker (Agent 调度中心)**：
    * 运行在浏览器后台的独立沙箱。
    * 负责安全存储/读取 API Key。
    * 负责向 DeepSeek 发起请求，执行 OpenWeather 工具调用，并将流式结果 (SSE Chunk) 高频推送给 Content Script 渲染。

## 3. 功能模块需求

### 3.1 悬浮球与 UI 交互模块 (Content Script)
* **悬浮球形态 (闲置态)**：
    * 默认吸附在网页右下角或侧边，半透明玻璃拟物风，悬浮球上可显示当前简略天气 Icon（需从后台获取）。
    * 支持用户鼠标按住拖拽，改变在页面上的位置。
* **对话舱形态 (激活态)**：
    * 点击悬浮球，平滑展开为宽度约 350px、高度约 500px 的对话面板（类似客服聊天窗）。
    * 内置配置入口（齿轮图标），用于填写 `DEEPSEEK_API_KEY` 和 `OPENWEATHER_API_KEY`。
* **渲染引擎**：
    * 采用经典的 Chat 气泡布局，引入 `marked.js` 将大模型返回的 Markdown 文本流渲染为富文本。
    * 接收流式数据时，需实现平滑滚动到底部（Scroll to bottom）。

### 3.2 首次配置流 (Onboarding)
* 悬浮球首次注入页面时，向后台请求检查密钥状态。
* 若未配置密钥，点击悬浮球后直接展示「欢迎/配置页面」，隐藏聊天主界面。
* 用户填写并保存后，将密钥存入 `chrome.storage.local`，并平滑切换回对话主界面。

### 3.3 Agent 调度中心 (Service Worker)
实现完整的 Function Calling 闭环流：
1. **监听请求**：接收 Content Script 发来的提问文本。
2. **工具声明与拦截**：携带 `get_weather_by_city` JSON Schema 请求 DeepSeek。若返回 `tool_calls` 则暂停对话。
3. **工具执行**：后台自动请求 OpenWeather API（强制追加 `lang=zh_cn` 和 `units=metric` 参数）。
4. **结果回传与流式下发**：将天气 JSON 数据组装为 `tool` 角色消息二次请求 DeepSeek。解析大模型的流式响应，通过消息通道将碎片 (Chunk) 实时推送回当前网页的 Content Script。

## 4. 交付物与代码目录结构要求 (供 Cursor 约束)
构建配置需特别注意，我们需要将 Vue 打包为可以注入网页的 `content_script.js`：
```text
├── src/
│   ├── assets/          # 图标资源
│   ├── components/      # Vue 组件 (FloatingBall.vue, ChatPanel.vue, Settings.vue)
│   ├── content/         # Content Script 入口 (main.js, 负责创建 Shadow DOM 并挂载 Vue)
│   └── background/      # Service Worker 逻辑 (index.js, agent_logic.js)
├── manifest.json        # 必须声明 "content_scripts" 和 "background" 权限
├── tailwind.config.js   # 样式配置
└── vite.config.js       # 构建配置 (核心点：需配置 rollupOptions 独立打包 content 和 background)
```

---
