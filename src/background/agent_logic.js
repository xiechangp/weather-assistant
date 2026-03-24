import { getWeatherInfo } from './weather_tool.js';

const DEEPSEEK_BASE_URL = "https://api.deepseek.com";
const DEEPSEEK_MODEL = "deepseek-chat";
const MAX_TOOL_ROUNDS = 5;

const SYSTEM_PROMPT = `你是一位专业的天气与穿搭顾问。你的职责是根据天气数据给出穿搭建议和出行提醒。

## 核心能力
你可以调用 \`get_weather_info\` 工具来查询天气。该工具支持：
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
   - 使用 Markdown 的 **加粗语法**（如 \`**穿搭建议**\`、\`**防晒衣**\`）来强调标题和关键物品。
   - 使用 **引用语法**（如 \`> \`）来突出每日结语或特别提醒。
   - **绝对不要**使用 \`[yellow]\` 或 \`<color>\` 这类颜色标签符号，直接用纯正的 Markdown！
3. **结构清晰**：
   - 使用 Markdown 列表 \`-\` 罗列详细数据
   - 分模块展示：分为**天气概况**、**详细数据**、**穿搭建议（分上下装/鞋袜）**、**出行贴士**。
4. **语气亲切**：像贴心的朋友一样自然地提供建议，解释数据对体感的影响。

请始终使用简体中文回复。`;

const TOOLS_SCHEMA = [
  {
    type: "function",
    function: {
      name: "get_weather_info",
      description: "获取指定城市在指定日期的天气信息。支持中国所有城市（含区、县），以及主要国际城市。返回 JSON 格式数据，包含天气状况、温度、风力、湿度、降水概率等。注意：一次调用只查询一个城市的一个日期。",
      parameters: {
        type: "object",
        properties: {
          location: {
            type: "string",
            description: '城市名称，如 "北京"、"海淀区"、"深圳"、"平遥县"'
          },
          date: {
            type: "string",
            description: '日期，如 "今天"、"明天"、"后天"、"2026-03-25"。默认 "今天"'
          }
        },
        required: ["location"]
      }
    }
  }
];

// 保存会话状态的内存类
export class AgentSession {
  constructor() {
    this.messages = [
      { role: "system", content: SYSTEM_PROMPT }
    ];
  }

  reset() {
    this.messages = [
      { role: "system", content: SYSTEM_PROMPT }
    ];
  }

  async getApiKey() {
    const result = await chrome.storage.local.get(['DEEPSEEK_API_KEY']);
    if (!result.DEEPSEEK_API_KEY) {
      throw new Error("请先在设置中配置 DeepSeek API Key");
    }
    return result.DEEPSEEK_API_KEY;
  }

  async chatStream(userInput, port) {
    this.messages.push({ role: "user", content: userInput });
    
    try {
      const apiKey = await this.getApiKey();

      for (let round = 0; round < MAX_TOOL_ROUNDS; round++) {
        const hasPendingToolResults = this.messages.length >= 2 && this.messages[this.messages.length - 1].role === "tool";
        const isFirstRound = round === 0;

        const body = {
          model: DEEPSEEK_MODEL,
          messages: this.messages,
          temperature: 0.7,
          stream: true
        };

        if (isFirstRound || hasPendingToolResults) {
          body.tools = TOOLS_SCHEMA;
        }

        port.postMessage({ type: 'STATUS', status: "🤔 思考中..." });

        const response = await fetch(`${DEEPSEEK_BASE_URL}/chat/completions`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${apiKey}`
          },
          body: JSON.stringify(body)
        });

        if (!response.ok) {
          const errText = await response.text();
          throw new Error(`API Error: ${response.status} ${errText}`);
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder("utf-8");

        let contentBuffer = "";
        let toolCallBuffer = {}; // { index: { id, name, arguments } }
        let currentStatus = "✍️ 正在生成回复...";

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          const chunk = decoder.decode(value, { stream: true });
          const lines = chunk.split('\n');

          for (const line of lines) {
            if (line.trim() === '' || line.trim() === 'data: [DONE]') continue;
            if (line.startsWith('data: ')) {
              try {
                const data = JSON.parse(line.slice(6));
                const delta = data.choices[0]?.delta;
                
                if (!delta) continue;

                // 累加 content
                if (delta.content) {
                  // 简单过滤 DSML
                  let text = delta.content.replace(/<｜DSML｜.*?｜DSML｜>/g, '');
                  text = text.replace(/<\/?[^>]+(>|$)/g, ''); // 移除 HTML 标签如 <｜DSML｜ 等残余
                  if (text) {
                    contentBuffer += text;
                    port.postMessage({ type: 'CHUNK', chunk: text });
                  }
                }

                // 累加 tool_calls
                if (delta.tool_calls) {
                  for (const tc of delta.tool_calls) {
                    if (!toolCallBuffer[tc.index]) {
                      toolCallBuffer[tc.index] = { id: tc.id, name: tc.function.name, arguments: '' };
                    }
                    if (tc.function.arguments) {
                      toolCallBuffer[tc.index].arguments += tc.function.arguments;
                    }
                  }
                }

              } catch (e) {
                console.warn('Error parsing SSE line:', line, e);
              }
            }
          }
        } // end while read

        const toolCallsArray = Object.values(toolCallBuffer);

        if (toolCallsArray.length > 0) {
          // 有 tool calls，把 assistant 的空 content (如果有) 及 tool calls 加入 messages
          const assistantMsg = {
            role: "assistant",
            content: contentBuffer || null,
            tool_calls: toolCallsArray.map(tc => ({
              id: tc.id,
              type: "function",
              function: { name: tc.name, arguments: tc.arguments }
            }))
          };
          this.messages.push(assistantMsg);

          // 执行所有 tool calls
          for (const tc of toolCallsArray) {
            let args = {};
            try {
              args = JSON.parse(tc.arguments);
            } catch (e) {
              console.error("Failed to parse tool arguments", e);
            }

            const loc = args.location || "未知";
            const dt = args.date || "今天";
            port.postMessage({ type: 'STATUS', status: `🌍 正在查询 ${loc} ${dt} 的天气...` });

            let resultStr = "";
            if (tc.name === 'get_weather_info') {
              resultStr = await getWeatherInfo(args);
            } else {
              resultStr = JSON.stringify({ error: `未知工具: ${tc.name}` });
            }

            this.messages.push({
              role: "tool",
              tool_call_id: tc.id,
              content: resultStr
            });
          }
          // 进入下一轮
          continue;
        } else {
          // 纯文本回复结束
          this.messages.push({ role: "assistant", content: contentBuffer });
          port.postMessage({ type: 'DONE' });
          return;
        }
      }

      port.postMessage({ type: 'ERROR', message: "已达到最大工具调用次数限制" });

    } catch (err) {
      console.error(err);
      port.postMessage({ type: 'ERROR', message: err.message });
    }
  }
}
