<template>
  <div 
    class="bg-white rounded-xl shadow-2xl border border-gray-100 flex flex-col overflow-hidden text-gray-800 transition-all duration-300 transform-gpu"
    :class="sizeClasses"
  >
    <!-- Header (Draggable) -->
    <div 
      class="px-4 py-3 border-b border-gray-100 flex justify-between items-center bg-gradient-to-r from-cyan-50 to-blue-50 cursor-move"
      @mousedown="$emit('mousedown', $event)"
      title="按住此处拖动窗口"
    >
      <div class="flex items-center gap-2 pointer-events-none">
        <span class="text-xl">🌤️</span>
        <h2 class="text-[15px] font-bold text-slate-700">智能天气与穿搭助手</h2>
      </div>
      <div class="flex gap-3 text-gray-400 items-center">
        <!-- Size controls -->
        <div class="flex gap-1 mr-1 bg-white/60 rounded p-0.5 border border-gray-200" @mousedown.stop>
          <button @click.stop="setSize('S')" :class="['px-1.5 py-0.5 text-[10px] font-bold rounded cursor-pointer transition-colors', panelSize === 'S' ? 'bg-cyan-500 text-white shadow-sm' : 'hover:bg-gray-100 text-gray-500']">S</button>
          <button @click.stop="setSize('M')" :class="['px-1.5 py-0.5 text-[10px] font-bold rounded cursor-pointer transition-colors', panelSize === 'M' ? 'bg-cyan-500 text-white shadow-sm' : 'hover:bg-gray-100 text-gray-500']">M</button>
          <button @click.stop="setSize('L')" :class="['px-1.5 py-0.5 text-[10px] font-bold rounded cursor-pointer transition-colors', panelSize === 'L' ? 'bg-cyan-500 text-white shadow-sm' : 'hover:bg-gray-100 text-gray-500']">L</button>
        </div>
        
        <button @mousedown.stop @click.stop="$emit('open-settings')" class="hover:text-cyan-600 transition-colors" title="偏好设置">⚙️</button>
        <button @mousedown.stop @click.stop="resetChat" class="hover:text-cyan-600 transition-colors" title="清除对话">🔄</button>
        <button @mousedown.stop @click.stop="$emit('close')" class="hover:text-red-500 transition-colors" title="收起">✕</button>
      </div>
    </div>

    <!-- Chat Area -->
    <div class="flex-1 overflow-y-auto p-4 space-y-4 bg-slate-50 relative no-scrollbar" ref="chatContainer">
      <div v-if="messages.length === 0" class="text-center text-gray-400 mt-10 text-sm">
        <p class="mb-2 text-3xl opacity-50">☁️</p>
        <p>你可以问我任意城市的天气或穿搭建议</p>
        <p class="text-xs mt-1">例如："后天回桂林，要带羽绒服吗？"</p>
      </div>

      <div 
        v-for="(msg, index) in messages" 
        :key="index"
        :class="['flex w-full', msg.role === 'user' ? 'justify-end' : 'justify-start']"
      >
        <div 
          :class="[
            'max-w-[85%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed shadow-sm', 
            msg.role === 'user' 
              ? 'bg-gradient-to-br from-cyan-500 to-blue-500 text-white rounded-br-sm' 
              : 'bg-white border border-gray-100 text-slate-700 rounded-bl-sm'
          ]"
        >
          <div v-if="msg.role === 'user'">{{ msg.content }}</div>
          <div v-else class="markdown-body" v-html="renderMarkdown(msg.content)"></div>
        </div>
      </div>

      <!-- Agent Status & Streaming -->
      <div v-if="isTyping || currentStatus" class="flex justify-start w-full">
        <div class="max-w-[85%] rounded-2xl rounded-bl-sm px-4 py-3 bg-white border border-gray-100 shadow-sm">
          <div v-if="currentStatus" class="text-xs text-cyan-600 mb-1 animate-pulse font-medium">
            {{ currentStatus }}
          </div>
          <div v-if="streamingContent" class="text-sm text-slate-700 markdown-body" v-html="renderMarkdown(streamingContent)">
          </div>
          <div v-else-if="!currentStatus" class="flex items-center gap-1 h-5">
            <span class="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce"></span>
            <span class="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style="animation-delay: 0.15s"></span>
            <span class="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce" style="animation-delay: 0.3s"></span>
          </div>
        </div>
      </div>
    </div>

    <!-- Input Area -->
    <div class="p-3 bg-white border-t border-gray-100">
      <div class="relative flex items-end">
        <textarea
          v-model="inputMsg"
          @keydown.enter.prevent="sendMessage"
          placeholder="问问天气或穿搭..."
          class="w-full bg-slate-50 text-slate-700 text-sm rounded-xl pl-4 pr-12 py-3 focus:outline-none focus:ring-1 focus:ring-cyan-400 border border-gray-100 resize-none no-scrollbar"
          rows="1"
          style="min-height: 44px; max-height: 120px;"
          @input="adjustTextareaHeight"
          ref="textareaRef"
        ></textarea>
        <button 
          @click="sendMessage"
          :disabled="isTyping || !inputMsg.trim()"
          class="absolute right-2 bottom-2 w-7 h-7 flex items-center justify-center rounded-lg bg-cyan-500 text-white hover:bg-cyan-600 disabled:opacity-50 disabled:bg-gray-300 transition-colors"
        >
          ↑
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue';
import { marked } from 'marked';

const emit = defineEmits(['close', 'open-settings', 'mousedown']);

// Size management
const panelSize = ref('S');
const sizeClasses = computed(() => {
  switch (panelSize.value) {
    case 'L': return 'w-[480px] h-[75vh] max-h-[800px] text-[15px]';
    case 'M': return 'w-[400px] h-[600px] text-[14px]';
    case 'S':
    default: return 'w-[320px] h-[480px] text-[13px]';
  }
});

const setSize = (s) => {
  panelSize.value = s;
  scrollToBottom();
};

const messages = ref([]);
const inputMsg = ref('');
const isTyping = ref(false);
const currentStatus = ref('');
const streamingContent = ref('');
const chatContainer = ref(null);
const textareaRef = ref(null);

let port = null;

const renderMarkdown = (text) => {
  if (!text) return '';
  try {
    return marked.parse(String(text), { breaks: true, gfm: true });
  } catch (e) {
    console.error("Markdown parse error:", e);
    return String(text);
  }
};

const scrollToBottom = () => {
  nextTick(() => {
    if (chatContainer.value) {
      chatContainer.value.scrollTop = chatContainer.value.scrollHeight;
    }
  });
};

const adjustTextareaHeight = () => {
  const el = textareaRef.value;
  if (el) {
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 120) + 'px';
  }
};

const connectPort = () => {
  port = chrome.runtime.connect({ name: "weather-chat-port" });
  
  port.onMessage.addListener((msg) => {
    if (msg.type === 'STATUS') {
      currentStatus.value = msg.status;
      scrollToBottom();
    } else if (msg.type === 'CHUNK') {
      streamingContent.value += msg.chunk;
      scrollToBottom();
    } else if (msg.type === 'DONE') {
      messages.value.push({ role: 'assistant', content: streamingContent.value });
      streamingContent.value = '';
      currentStatus.value = '';
      isTyping.value = false;
      scrollToBottom();
    } else if (msg.type === 'ERROR') {
      messages.value.push({ role: 'assistant', content: `❌ 发生错误：${msg.message}` });
      streamingContent.value = '';
      currentStatus.value = '';
      isTyping.value = false;
      scrollToBottom();
      
      if (msg.message.includes('API Key')) {
        emit('open-settings');
      }
    } else if (msg.type === 'RESET_DONE') {
      messages.value = [];
      isTyping.value = false;
      currentStatus.value = '';
      streamingContent.value = '';
    }
  });

  port.onDisconnect.addListener(() => {
    if (chrome.runtime.lastError) {
      const _err = chrome.runtime.lastError;
    }
    // Service Worker 在 V3 机制下正常休眠时会断开，此时不需要报 warning 吓唬用户
    console.log("Port disconnected (Worker sleep), will reconnect dynamically.");
    port = null;
  });
};

const sendMessage = () => {
  if (!inputMsg.value.trim() || isTyping.value) return;

  if (!port) {
    connectPort();
  }

  const text = inputMsg.value.trim();
  messages.value.push({ role: 'user', content: text });
  inputMsg.value = '';
  adjustTextareaHeight();
  
  isTyping.value = true;
  currentStatus.value = '';
  streamingContent.value = '';
  scrollToBottom();

  port.postMessage({ action: 'CHAT', content: text });
};

const resetChat = () => {
  if (!port) connectPort();
  port.postMessage({ action: 'RESET' });
};

onMounted(() => {
  connectPort();
});

onUnmounted(() => {
  if (port) {
    port.disconnect();
  }
});
</script>

<style>
/* 注入简单的 Markdown 样式用于覆盖 Tailwind Reset */
.markdown-body p { margin-bottom: 0.5em; }
.markdown-body ul { list-style-type: disc; padding-left: 1.5em; margin-bottom: 0.5em; }
.markdown-body strong { font-weight: 600; color: #0891b2; /* cyan-600 */ }
.markdown-body blockquote { border-left: 4px solid #cbd5e1; padding-left: 1rem; color: #64748b; font-style: italic; margin-top: 0.5em; }
</style>
