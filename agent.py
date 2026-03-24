"""
Agent 调度层

封装 DeepSeek API 交互逻辑，包含工具注册、tool_calls 调度和多轮对话管理。
"""

import os
import json
import re
from typing import Optional

from openai import OpenAI
from openai import APIConnectionError, APITimeoutError, AuthenticationError

from mcp_server.weather_tool import call_weather_tool


# DeepSeek API 配置
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = "deepseek-chat"

# 最大工具调用轮次（防止无限循环）
MAX_TOOL_ROUNDS = 5

# 系统预设指令
SYSTEM_PROMPT = """你是一位专业的天气与穿搭顾问。你的职责是根据天气数据给出穿搭建议和出行提醒。

## 核心能力
你可以调用 `get_weather_info` 工具来查询天气。该工具支持：
- **任意中国城市**（包括区、县），如 "北京"、"海淀区"、"平遥县"
- **日期查询**：支持"今天"、"明天"、"后天"或 YYYY-MM-DD 格式
- **预报数据**：查询非今天的日期时，会自动返回该日期的天气预报（温度范围、降水概率等）

## 重要规则
1. **一次请求只调用一次工具**。用户可能问"未来几天"的天气，但你只需调用一次工具即可（工具会返回该日期的完整数据）。如果用户问多个日期（如"明天和后天"），分别调用即可。
2. **拿到工具结果后必须直接输出最终回复**，不要再尝试调用工具。
3. 如果工具返回了错误信息（如城市不存在），直接告知用户并建议提供更准确的名称。
4. 如果用户没有指定城市，主动询问。
5. 如果用户没有指定日期，默认查询"今天"。

## 回复格式要求（严格遵守）
为提供极佳的阅读体验，请**务必**使用以下富文本和 Markdown 格式：
1. **自带 Emoji 点缀**：在各类描述前加上合适的 Emoji（如 🌡️ 温度、🌬️ 风力、💧 湿度、👕 穿搭、🚶 出行）。
2. **重点高亮**：
   - 使用 Markdown 的 **加粗语法**（如 `**穿搭建议**`、`**防晒衣**`）来强调标题和关键物品。
   - 使用 **引用语法**（如 `> `）来突出每日结语或特别提醒。
   - **绝对不要**使用 `[yellow]` 或 `<color>` 这类颜色标签符号，直接用纯正的 Markdown！
3. **结构清晰**：
   - 使用 Markdown 列表 `-` 罗列详细数据
   - 分模块展示：分为**天气概况**、**详细数据**、**穿搭建议（分上下装/鞋袜）**、**出行贴士**。
4. **语气亲切**：像贴心的朋友一样自然地提供建议，解释数据对体感的影响。

请始终使用简体中文回复。"""


class WeatherAgent:
    """智能天气助手 Agent"""

    def __init__(self):
        """初始化 Agent：创建 DeepSeek 客户端，注册工具"""
        api_key = os.getenv("DEEPSEEK_API_KEY", "")
        if not api_key or api_key == "your_deepseek_api_key_here":
            raise ValueError(
                "❌ DEEPSEEK_API_KEY 未配置！\n"
                "请在 .env 文件中设置你的 DeepSeek API Key\n"
                "获取地址：https://platform.deepseek.com/"
            )

        self.client = OpenAI(
            api_key=api_key,
            base_url=DEEPSEEK_BASE_URL,
        )

        # 对话历史
        self.messages: list[dict] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]

        # 工具定义（MCP Tool Schema → DeepSeek Tool Schema）
        self.tools = self._build_tools_schema()

        # 工具调度映射
        self.tool_handlers = {
            "get_weather_info": call_weather_tool,
        }

    def _build_tools_schema(self) -> list[dict]:
        """
        构建 DeepSeek 接受的 Tool Schema。
        """
        return [
            {
                "type": "function",
                "function": {
                    "name": "get_weather_info",
                    "description": (
                        "获取指定城市在指定日期的天气信息。"
                        "支持中国所有城市（含区、县），以及主要国际城市。"
                        "返回 JSON 格式数据，包含天气状况、温度、风力、湿度、降水概率等。"
                        "注意：一次调用只查询一个城市的一个日期。"
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "location": {
                                "type": "string",
                                "description": '城市名称，如 "北京"、"海淀区"、"深圳"、"平遥县"',
                            },
                            "date": {
                                "type": "string",
                                "description": '日期，如 "今天"、"明天"、"后天"、"2026-03-25"。默认 "今天"',
                            },
                        },
                        "required": ["location"],
                    },
                },
            }
        ]

    def _call_tool(self, tool_name: str, arguments: dict) -> str:
        """
        根据工具名称调度执行对应的 MCP 工具。
        """
        handler = self.tool_handlers.get(tool_name)
        if handler is None:
            return json.dumps(
                {"error": f"未知工具: {tool_name}"},
                ensure_ascii=False
            )
        try:
            return handler(**arguments)
        except Exception as e:
            return json.dumps(
                {"error": f"工具执行失败: {str(e)}"},
                ensure_ascii=False
            )

    @staticmethod
    def _clean_dsml_content(content: str) -> str:
        """
        清理 DeepSeek 模型返回内容中可能残留的 DSML 标记。
        有时模型会将工具调用以文本形式输出（DSML 格式），需要过滤掉。
        """
        if not content:
            return content
        # 移除 DSML 标记块
        cleaned = re.sub(
            r'<｜DSML｜function_calls>.*?</｜DSML｜function_calls>',
            '', content, flags=re.DOTALL
        )
        # 移除可能残留的单个 DSML 标签
        cleaned = re.sub(r'</?｜DSML｜[^>]*>', '', cleaned)
        return cleaned.strip()

    def _execute_tool_calls(self, message, on_status=None) -> None:
        """
        执行模型返回的 tool_calls 并将结果追加到消息历史。
        """
        # 手动构建 assistant message，避免 model_dump() 产生多余字段
        assistant_msg = {
            "role": "assistant",
            "content": message.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    }
                }
                for tc in message.tool_calls
            ]
        }
        self.messages.append(assistant_msg)

        # 逐个执行工具调用
        for tool_call in message.tool_calls:
            func_name = tool_call.function.name
            try:
                func_args = json.loads(tool_call.function.arguments)
            except json.JSONDecodeError:
                func_args = {}

            if on_status:
                location = func_args.get("location", "未知")
                date = func_args.get("date", "今天")
                on_status(f"🌍 正在查询 {location} {date}的天气...")

            # 执行工具
            result = self._call_tool(func_name, func_args)

            # 将工具结果追加到消息历史
            self.messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result,
            })

    def chat(self, user_input: str, on_status: Optional[callable] = None) -> str:
        """
        核心对话方法：处理用户输入，自动调度工具，返回最终回复。

        支持多轮工具调用：模型可能需要调用多次工具（如查多个日期），
        循环处理直到模型返回纯文本回复。
        """
        # 1. 追加用户消息到历史
        self.messages.append({"role": "user", "content": user_input})

        try:
            if on_status:
                on_status("🤔 思考中...")

            # 循环处理工具调用（最多 MAX_TOOL_ROUNDS 轮）
            for round_num in range(MAX_TOOL_ROUNDS):
                # 第一轮传 tools 让模型可以调用工具
                # 后续如果还有工具结果刚被追加，也传 tools
                has_pending_tool_results = (
                    len(self.messages) >= 2
                    and self.messages[-1].get("role") == "tool"
                )
                is_first_round = (round_num == 0)

                if is_first_round or has_pending_tool_results:
                    response = self.client.chat.completions.create(
                        model=DEEPSEEK_MODEL,
                        messages=self.messages,
                        tools=self.tools,
                        temperature=0.7,
                    )
                else:
                    # 不再传入 tools，强制模型输出纯文本
                    response = self.client.chat.completions.create(
                        model=DEEPSEEK_MODEL,
                        messages=self.messages,
                        temperature=0.7,
                    )

                message = response.choices[0].message

                # 如果模型要调用工具
                if message.tool_calls:
                    self._execute_tool_calls(message, on_status)

                    if on_status:
                        on_status("✍️ 正在生成回复...")
                    continue  # 进入下一轮，让模型基于工具结果继续

                # 模型返回了纯文本 → 最终回复
                content = message.content or ""

                # 清理可能残留的 DSML 标记
                content = self._clean_dsml_content(content)

                if not content:
                    content = "抱歉，我没有生成有效的回复，请重新提问。"

                # 追加助手回复到历史
                self.messages.append({
                    "role": "assistant",
                    "content": content,
                })
                return content

            # 超过最大轮次，返回已有内容
            return "抱歉，处理过程中遇到了问题，请简化您的问题后重试。"

        except AuthenticationError:
            return (
                "❌ DeepSeek API Key 认证失败！\n"
                "请检查 .env 文件中的 DEEPSEEK_API_KEY 是否正确。"
            )
        except APITimeoutError:
            return "⏰ 抱歉，DeepSeek 服务响应超时，请稍后再试。"
        except APIConnectionError:
            return "🔌 抱歉，无法连接到 DeepSeek 服务，请检查网络连接。"
        except Exception as e:
            return f"❌ 发生错误：{str(e)}"

    def reset(self):
        """重置对话历史"""
        self.messages = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
