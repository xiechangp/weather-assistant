# 🌤️ 智能天气与穿搭助手 (CLI 核心版)

基于命令行的智能 Agent，使用 DeepSeek 大模型 + MCP 工具调用，实现实时天气查询与个性化穿搭建议。

## 技术栈

- **Python 3.10+**
- **DeepSeek API** - 意图识别与自然语言生成（支持 Function Calling）
- **FastMCP** - Model Context Protocol 标准化工具定义
- **OpenWeatherMap API** - 天气数据源
- **Rich** - 终端美化输出

## 快速开始

### 1. 创建并激活虚拟环境

```bash
# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境 (Windows PowerShell)
.venv\Scripts\Activate.ps1

# 激活虚拟环境 (Windows CMD)
.venv\Scripts\activate.bat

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

## 使用示例

```
🌤️  智能天气与穿搭助手已启动！
💡 输入你的问题，例如："北京今天天气怎么样？"
📝 输入 exit 或 quit 退出程序

You > 北京今天天气怎么样？
🤔 思考中...

🤖 Assistant:
**北京今日天气**
- 天气：晴
- 温度：18°C（最高 22°C / 最低 12°C）
- 风力：东北风 3级

**穿搭建议**
- 建议穿薄外套搭配长袖T恤
- 温差较大，早晚可加一件针织衫
```

## 项目结构

```
weather-assistant/
├── main.py              # 入口文件，CLI 循环
├── agent.py             # DeepSeek API 交互与工具调度
├── mcp_server/
│   ├── __init__.py
│   └── weather_tool.py  # 天气 MCP 工具实现
├── requirements.txt     # Python 依赖
├── .env.example         # 环境变量模板
└── README.md
```

## 退出程序

- 输入 `exit` 或 `quit`
- 按 `Ctrl+C`
