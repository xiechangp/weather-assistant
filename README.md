# 🌤️ 智能天气与穿搭助手 (Chrome 悬浮插件版)

将此前基于 Python CLI 的架构完美蜕变为一款**沉浸式跨网页的全域智能管家**。利用 Manifest V3 的架构规范，在任意网页注入由 Vue 3 驱动的无边框悬浮球。

## ✨ 核心特性

- **🌍 网页级沉浸体感**：告别终端和控制台。在你看任意网页（百度、掘金、GitHub 等）时，插件会自动在屏幕右下角注入气泡，丝毫不干扰你的原有浏览路径。
- **⚙️ Shadow DOM 护体**：采用纯粹的 Web Components Shadow Root 技术包裹 Vue3 与 Tailwind CSS 样式，**100% 绝对隔离**，绝不会因宿主网页的字号乱缩放而"巨大化"，你的小组件永远精致。
- **🎛️ 顺滑手感与通用拖拽**：无论是闲置的悬浮球、还是打开后的主面板，亦或是偏好设置框，均可**任意拖拽**。松开鼠标后具有智能**贴边吸附**反馈。
- **📏 三档尺寸无缝切换**：对话舱预设 S / M / L 灵活尺寸布局，点选即可平滑展开，再也没有原生 CSS 调节带来的失控感。
- **🧠 纯血统全端推理**：不再依赖后端的 Python 环境！所有的 Geocoding 请求、OpenWeatherMap 组装、基于 DeepSeek 的流式对话（SSE Chunk / Function Calling）均由插件底层的 **Service Worker (Background js)** 接管。

## 🛠️ 技术栈演进

- 面板响应核心：**Vue 3**
- 极速原子级样式：**Tailwind CSS**（搭配 postcss-rem-to-pixel 防止 rem 倍率污染）
- 模块流式解析：**Marked.js**
- 打包构建引擎：**Vite** (底层魔改 Rollup 分口输出 `content.js` 与 `background.js`)

## 🚀 本地开发与体验指南

由于本作架构调整为浏览器扩展插件模式，无需任何后端环境（只要拥有现代浏览器）：

### 1. 依赖安装并打包

确保你已安装了 Node.js 环境（推荐 Node v18+）。

```bash
# 激活到此项目目录后，安装必要的前端依赖
npm install

# 使用 Vite 极速构建出生产环境所需的 dist 包
npm run build
```

### 2. Chrome 安装插件

1. 打开浏览器并进入：`chrome://extensions/`
2. 开启页面右上角的 **[开发者模式]**
3. 点击左上角的 **[加载已解压的扩展程序]**
4. 选择我们刚刚生成的那个名为 `dist/` 的文件夹！

### 3. 测试与起飞

1. 随便新建或刷新一个除了新标签页以外的正常外部网页（比如 `https://www.baidu.com` ）。
2. 在该网页内右下角出现悬浮球后，首次点击要求你录入大模型的 Key，所有配置将安全地保存在 `chrome.storage.local` 下。
3. 输入："我后天要回老家桂林，我在深圳穿短袖，回老家要加衣服吗"，等待奇迹生还！

## 📁 目录蓝图 (MV3 注入规范)

```text
weather-assistant/
├── src/
│   ├── App.vue             # 总装调度、拖拽监听器与吸附算法核心
│   ├── style.css           # 包含 Tailwind 初始化及原生样式表
│   ├── components/         # 可通用的微组件模块
│   │   ├── FloatingBall.vue
│   │   ├── ChatPanel.vue
│   │   └── Settings.vue
│   ├── background/         # 【Service Worker】运行于浏览器后台暗格
│   │   ├── index.js        # 长连接通道
│   │   ├── agent_logic.js  # DeepSeek AI 核心提示词与编排逻辑
│   │   └── weather_tool.js # OpenWeather 数据清洗调度器
│   └── content/            # 【Content Script】注入网页
│       └── main.js         # 将 Web 实例拉进刚创建的 Shadow DOM 内
├── public/
│   └── manifest.json       # 标准 Chrome V3 清单配置入口
├── postcss.config.js       # (超精髓：用于自动转换 rem 为 px 的配置)
├── vite.config.js          
└── package.json            
```

## ⌨️ 异常诊断提示

如有功能未响应，请记得由于这属于网页内嵌技术，每次改动 `background` 或 `content script` 构建完毕后，必须：
1. 回到 `chrome://extensions/` 刷新该插件缓存
2. 强制刷新 (`F5` / `Ctrl+R`) 该载体宿主网页！
