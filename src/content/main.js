import { createApp } from 'vue';
import App from '../App.vue';
// 强行导入 tailwind 的指令来内嵌样式
import styleContent from '../style.css?inline';

// 定义注入入口函数
function initContentScript() {
  const containerId = 'weather-assistant-root';

  if (document.getElementById(containerId)) {
    return;
  }

  // 创建容器
  const container = document.createElement('div');
  container.id = containerId;
  container.style.position = 'fixed';
  container.style.right = '20px';
  container.style.bottom = '20px';
  container.style.zIndex = '2147483647'; // 确保永远在最顶层
  
  // 建立 Shadow DOM 以避免污染网页 CSS
  const shadow = container.attachShadow({ mode: 'open' });

  // 挂载 Tailwind 样式到 Shadow DOM 内部
  const style = document.createElement('style');
  style.textContent = styleContent;
  shadow.appendChild(style);

  // Vue 的挂载点
  const mountPoint = document.createElement('div');
  mountPoint.id = 'app-mount';
  mountPoint.className = 'wa-wrap'; // 给个标志性的 class
  shadow.appendChild(mountPoint);

  document.body.appendChild(container);

  // 启动 Vue 应用
  const app = createApp(App);
  app.mount(mountPoint);
}

// 延迟注入以防止打断页面原有的渲染
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initContentScript);
} else {
  initContentScript();
}
