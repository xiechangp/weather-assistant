import { AgentSession } from './agent_logic';

// 全局保持且单例的 AgentSession
const session = new AgentSession();

chrome.runtime.onConnect.addListener((port) => {
  if (port.name === "weather-chat-port") {
    port.onMessage.addListener(async (msg) => {
      // 处理来自 Content Script 的不同指令
      if (msg.action === "CHAT") {
        try {
          // 调用 agent logic 的流式处理
          await session.chatStream(msg.content, port);
        } catch (error) {
          port.postMessage({ type: 'ERROR', message: error.message || '未知错误' });
        }
      } else if (msg.action === "RESET") {
        session.reset();
        port.postMessage({ type: 'RESET_DONE' });
      }
    });

    port.onDisconnect.addListener(() => {
      if (chrome.runtime.lastError) {
        // 读取一遍 lastError 就可以告诉 Chrome 此异常已捕获，从而消除面板的 "Unchecked runtime.lastError" 警告
        const _err = chrome.runtime.lastError;
      }
      console.log("Chat port disconnected");
    });
  }
});
