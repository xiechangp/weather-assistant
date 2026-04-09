<template>
  <div 
    class="w-14 h-14 bg-gradient-to-br from-blue-400 to-cyan-500 rounded-full shadow-lg shadow-cyan-500/50 flex items-center justify-center cursor-move hover:scale-105 transition-transform duration-200"
    @click="$emit('click')"
    @mousedown="$emit('mousedown', $event)"
  >
    <span class="text-2xl drop-shadow pointer-events-none">🌤️</span>
  </div>
</template>

<script setup>
defineEmits(['click', 'mousedown'])
</script>
