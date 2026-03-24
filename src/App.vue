<template>
  <div 
    ref="rootEl" 
    class="fixed z-[2147483647] flex"
    :class="[
       isBottomSide ? 'flex-col justify-end' : 'flex-col justify-start',
       isRightSide ? 'items-end' : 'items-start'
    ]"
    :style="containerStyle"
  >
    <!-- 设置面板 -->
    <Settings v-if="showSettings" @close="showSettings = false" @save="onSettingsSaved" @mousedown="onDragStart" />
    
    <!-- 聊天主面板 -->
    <ChatPanel v-else-if="isExpanded" @close="isExpanded = false" @open-settings="showSettings = true" @mousedown="onDragStart" />
    
    <!-- 悬浮球 -->
    <FloatingBall v-else @click="onBallClick" @mousedown="onDragStart" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue';
import FloatingBall from './components/FloatingBall.vue';
import ChatPanel from './components/ChatPanel.vue';
import Settings from './components/Settings.vue';

const isExpanded = ref(false);
const showSettings = ref(false);
const rootEl = ref(null);

// 拖拽与吸附状态
const isDragging = ref(false);
const isRightSide = ref(true);
const isBottomSide = ref(true);

const position = ref({ x: 20, y: 20 });
const dragPos = ref({ left: 0, top: 0 });
let dragStart = { x: 0, y: 0 };
let initialBox = { left: 0, top: 0, width: 0, height: 0 };

const containerStyle = computed(() => {
  if (isDragging.value) {
    return {
      left: dragPos.value.left + 'px',
      top: dragPos.value.top + 'px',
      transition: 'none'
    };
  }
  return {
    [isRightSide.value ? 'right' : 'left']: position.value.x + 'px',
    [isBottomSide.value ? 'bottom' : 'top']: position.value.y + 'px',
    transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)'
  };
});

// 通用拖拽事件起手式（去除阻断逻辑，允许全组件拖拽）
const onDragStart = (e) => {
  e.preventDefault(); 
  dragStart = { x: e.clientX, y: e.clientY };
  
  const rect = rootEl.value.getBoundingClientRect();
  initialBox = { left: rect.left, top: rect.top, width: rect.width, height: rect.height };
  dragPos.value = { left: rect.left, top: rect.top };
  
  window.addEventListener('mousemove', onMouseMove);
  window.addEventListener('mouseup', onMouseUp);
};

const onMouseMove = (e) => {
  const dx = e.clientX - dragStart.x;
  const dy = e.clientY - dragStart.y;
  
  // 阈值判断：移动超过 3px 才算拖拽
  if (!isDragging.value && (Math.abs(dx) > 3 || Math.abs(dy) > 3)) {
    isDragging.value = true;
  }
  
  if (isDragging.value) {
    dragPos.value.left = initialBox.left + dx;
    dragPos.value.top = initialBox.top + dy;
  }
};

const onMouseUp = (e) => {
  window.removeEventListener('mousemove', onMouseMove);
  window.removeEventListener('mouseup', onMouseUp);
  
  if (isDragging.value) {
    const finalLeft = dragPos.value.left;
    const finalTop = dragPos.value.top;
    
    // 判断吸附位置
    const midX = window.innerWidth / 2;
    const midY = window.innerHeight / 2;
    
    isRightSide.value = (finalLeft + initialBox.width / 2) > midX;
    isBottomSide.value = (finalTop + initialBox.height / 2) > midY;
    
    position.value.x = 20; // 始终吸附到边缘 20px 处
    
    // 计算 Y 轴距离
    if (isBottomSide.value) {
      let bottomDist = window.innerHeight - (finalTop + initialBox.height);
      position.value.y = Math.max(20, Math.min(bottomDist, window.innerHeight - 80));
    } else {
      position.value.y = Math.max(20, Math.min(finalTop, window.innerHeight - 80));
    }
    
    // 延迟取消拖拽状态，防止触发 click
    setTimeout(() => { isDragging.value = false; }, 50);
  }
};

const checkApiKey = async () => {
  return new Promise((resolve) => {
    chrome.storage.local.get(['DEEPSEEK_API_KEY', 'OPENWEATHER_API_KEY'], (result) => {
      resolve(!!(result.DEEPSEEK_API_KEY && result.OPENWEATHER_API_KEY));
    });
  });
};

const onBallClick = async () => {
  if (isDragging.value) return; // 如果刚才发生了拖拽，忽略本次点击
  const hasKeys = await checkApiKey();
  if (!hasKeys) {
    showSettings.value = true;
  } else {
    isExpanded.value = true;
  }
};

const onSettingsSaved = () => {
  showSettings.value = false;
  isExpanded.value = true;
};

// --- 全局交互优化：点击空白/按下 ESC 退出面板 ---
const handleGlobalMousedown = (e) => {
  if (!isExpanded.value && !showSettings.value) return;
  const path = e.composedPath();
  if (rootEl.value && !path.includes(rootEl.value)) {
    isExpanded.value = false;
    showSettings.value = false;
  }
};

const handleGlobalKeydown = (e) => {
  if (e.key === 'Escape') {
    isExpanded.value = false;
    showSettings.value = false;
  }
};

onMounted(() => {
  window.addEventListener('mousedown', handleGlobalMousedown);
  window.addEventListener('keydown', handleGlobalKeydown);
});

onUnmounted(() => {
  window.removeEventListener('mousedown', handleGlobalMousedown);
  window.removeEventListener('keydown', handleGlobalKeydown);
});
</script>
