<template>
  <div class="w-80 h-auto bg-white rounded-xl shadow-2xl border border-gray-100 flex flex-col overflow-hidden text-gray-800">
    <div 
      class="px-5 py-4 border-b border-gray-100 flex justify-between items-center bg-gray-50/50 cursor-move"
      @mousedown="$emit('mousedown', $event)"
      title="按住此处拖动窗口"
    >
      <h2 class="text-lg font-semibold text-gray-700 pointer-events-none">⚙️ 偏好设置</h2>
      <button @mousedown.stop @click.stop="$emit('close')" class="text-gray-400 hover:text-gray-600 transition-colors">✕</button>
    </div>
    
    <div class="p-5 flex flex-col gap-4">
      <div class="space-y-1.5">
        <label class="text-sm font-medium text-gray-600">DeepSeek API Key</label>
        <input 
          v-model="deepseekKey" 
          type="password" 
          placeholder="sk-..."
          class="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-cyan-500 focus:border-transparent transition-all"
        />
        <p class="text-xs text-gray-400 mt-1">从 platform.deepseek.com 获取</p>
      </div>

      <div class="space-y-1.5">
        <label class="text-sm font-medium text-gray-600">OpenWeather API Key</label>
        <input 
          v-model="openweatherKey" 
          type="password"
          placeholder="输入 32 位 Key"
          class="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-cyan-500 focus:border-transparent transition-all"
        />
        <p class="text-xs text-gray-400 mt-1">从 openweathermap.org 免费获取</p>
      </div>
      
      <button 
        @click="saveKeys" 
        class="mt-2 w-full py-2.5 bg-gradient-to-r from-cyan-500 to-blue-500 hover:from-cyan-600 hover:to-blue-600 text-white rounded-lg font-medium shadow-md shadow-cyan-500/20 transition-all active:scale-[0.98]"
      >
        保存并开始使用
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';

const emit = defineEmits(['close', 'save', 'mousedown']);
const deepseekKey = ref('');
const openweatherKey = ref('');

onMounted(() => {
  chrome.storage.local.get(['DEEPSEEK_API_KEY', 'OPENWEATHER_API_KEY'], (result) => {
    if (result.DEEPSEEK_API_KEY) deepseekKey.value = result.DEEPSEEK_API_KEY;
    if (result.OPENWEATHER_API_KEY) openweatherKey.value = result.OPENWEATHER_API_KEY;
  });
});

const saveKeys = () => {
  if (!deepseekKey.value || !openweatherKey.value) {
    alert('请填写完整的 API Key！');
    return;
  }
  chrome.storage.local.set({
    DEEPSEEK_API_KEY: deepseekKey.value.trim(),
    OPENWEATHER_API_KEY: openweatherKey.value.trim()
  }, () => {
    emit('save');
  });
};
</script>
