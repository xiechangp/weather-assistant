# 🌤️ 智能天气与穿搭助手 (CLI 核心版)

基于命令行的智能 Agent，使用 DeepSeek 大模型 + MCP 工具调用，实现实时或未来天气查询与个性化细腻穿搭建议。

## ✨ 核心特性

- **🌍 全天候全覆盖**：接入 OpenWeatherMap Geocoding API，自动精准识别全国 2800+ 市、区、县、镇级地名。
- **🧠 强大多轮推理**：支持复杂的多地、多日期并发查询。如"明天深圳会下雨吗，后天大后天怎样？" Agent 可自行规划多次工具调用并汇总结果。
- **🎨 极致终端美学**：借助 `Rich` 库打造圆角边框与精美内边距，内容深度融合纯正 Markdown 渲染与 Emoji 点缀，重点一目了然。

## 🛠️ 技术栈

- **Python 3.10+**
- **DeepSeek API** - 意图识别与自然语言生成（支持 Function Calling）
- **FastMCP** - Model Context Protocol 标准化工具定义
- **OpenWeatherMap API** - 天气与地理坐标数据源
- **Rich** - 终端富文本美化输出

## 🚀 快速开始

### 1. 创建并激活虚拟环境

```bash
# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境 (Windows PowerShell)
.venv\Scripts\Activate.ps1

# 激活虚拟环境 (Linux/macOS)
source .venv/bin/activate
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置 API Key

复制环境变量模板并填入你的 API Key：

```bash
cp .env.example .env
```

编辑 `.env` 文件：
- `DEEPSEEK_API_KEY` - 从 [DeepSeek 平台](https://platform.deepseek.com/) 获取
- `OPENWEATHER_API_KEY` - 从 [OpenWeatherMap](https://openweathermap.org/api) 免费注册获取

### 4. 运行程序

```bash
python main.py
```

## 💡 使用示例

支持极为复杂的穿搭场景询问：

```text
You > 我后天要回老家桂林，我在深圳穿短袖，回老家要加衣服吗
  🤔 思考中...
  🌍 正在查询 深圳 后天的天气...
  🌍 正在查询 桂林 后天的天气...
  ✍️ 正在生成回复...

✨ Assistant
🌍 深圳与桂林后天天气对比

深圳后天天气概况：
 • 🌡️ 温度：约24°C ~ 29°C
 • 🌬️ 风力：微风
 • 💧 湿度：舒适
 • ☀️ 天气状况：晴朗

桂林后天天气概况：
 • 🌡️ 温度：约15°C ~ 22°C（明显低于深圳）
 • 🌬️ 风力：微风
 • 💧 湿度：较高，体感偏凉
 • 🌧️ 天气状况：阴有小雨

👕 穿搭建议对比与行程指南

 深圳出发时：
 • 在深圳穿短袖完全没问题，天气依然很温暖。

 抵达桂林后（必须加衣服！）：
 • 外套：桂林温度下降明显，且有小雨，务必带上一件防风防水的**薄风衣**或**夹克**。
 • 内搭：可以把短袖换成**长袖T恤**或**薄毛衣**。
 • 下装：长裤（如休闲裤或牛仔裤）。
 • 鞋袜：建议穿**防水**的休闲鞋或短靴，避免鞋子被雨水打湿。

🚶 出行贴士

 > 1. 🌂 必备雨具：桂林后天有雨，出门一定要随身携带雨伞。
 > 2. 🤒 预防感冒：两地温差接近10度，在高铁或飞机上、以及刚出站时一定要及时添衣！

祝你平安顺利回到桂林老家！😊
```

## 📁 项目结构

```text
weather-assistant/
├── main.py              # 入口文件，界面的 Rich 渲染与对话循环
├── agent.py             # 核心 Agent：系统提示词、工具调度循环机制
├── mcp_server/
│   ├── __init__.py
│   └── weather_tool.py  # MCP 工具：封装 Geocoding 及天气 API
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## ⌨️ 快捷命令

- 输入 `exit` 或 `quit` 优雅退出
- 输入 `reset` 重置当前上下文对话记忆
- 按 `Ctrl+C` 强制退出
