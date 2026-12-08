<template>
  <router-link
    v-if="visible"
    to="/guide"
    class="guide-fab"
    aria-label="指南与反馈"
    title="指南与反馈"
  >
    <span class="guide-fab-q" aria-hidden="true">?</span>
  </router-link>
</template>

<script setup lang="ts">
/**
 * 指南与反馈悬浮入口 —— 固定右下角, 圆形问号.
 *
 * ⚠️ 入口位置几经调整: 顶栏右上角是全局操作区 (主题/账号), 指南放那儿语义不搭;
 *    侧栏底部又容易被能力导航挤到视口外. 悬浮按钮不占布局, 任何页面都能一眼找到.
 * ⚠️ 指南页自身不显示 (点了也还是这一页), 用户菜单里另有兜底入口.
 */
import { computed } from 'vue';
import { useRoute } from 'vue-router';

const route = useRoute();
const visible = computed(() => route.name !== 'guide');
</script>

<style scoped>
.guide-fab {
  position: fixed;
  right: 24px;
  bottom: 24px;
  z-index: 60;
  width: 48px;
  height: 48px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  /* 品牌渐变底 —— 浅色页面上白底灰问号对比太弱, 一眼看不见;
     用跟页头图标/能力卡同一套渐变, 显眼但不跳出视觉体系. */
  background: linear-gradient(135deg, var(--primary), var(--primary-2));
  border: 1px solid color-mix(in srgb, var(--primary) 70%, transparent);
  box-shadow:
    0 8px 20px color-mix(in srgb, var(--primary) 32%, transparent),
    0 2px 6px rgba(15, 23, 42, .14),
    inset 0 1px 0 rgba(255, 255, 255, .22);
  color: #fff;
  text-decoration: none;
  transition: transform .16s ease, box-shadow .16s ease, filter .16s ease;
}
.guide-fab:hover {
  filter: brightness(1.05);
  transform: translateY(-2px) scale(1.03);
  box-shadow:
    0 12px 26px color-mix(in srgb, var(--primary) 40%, transparent),
    0 3px 8px rgba(15, 23, 42, .18),
    inset 0 1px 0 rgba(255, 255, 255, .25);
}
.guide-fab:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 3px;
}
/* 悬停/聚焦时左侧浮出文字提示 —— 圆形图标单看不知道点开是什么,
   常驻文字又占地方, 用 tooltip 补足可发现性. */
.guide-fab::after {
  content: '指南与反馈';
  position: absolute;
  right: calc(100% + 10px);
  top: 50%;
  transform: translateY(-50%) translateX(4px);
  padding: 6px 10px;
  border-radius: 8px;
  background: var(--surface-panel, var(--surface));
  border: 1px solid var(--border);
  box-shadow: var(--shadow-md);
  color: var(--ink-900);
  font-size: 12px;
  font-weight: 500;
  white-space: nowrap;
  opacity: 0;
  pointer-events: none;
  transition: opacity .15s ease, transform .15s ease;
}
.guide-fab:hover::after,
.guide-fab:focus-visible::after {
  opacity: 1;
  transform: translateY(-50%);
}
.guide-fab-q {
  font-size: 21px;
  font-weight: 700;
  line-height: 1;
  /* 问号视觉重心偏上, 往下压 1px 更居中 */
  margin-top: 1px;
  text-shadow: 0 1px 2px rgba(15, 23, 42, .18);
}

@media (max-width: 760px) {
  .guide-fab { right: 16px; bottom: 16px; width: 44px; height: 44px; }
}
</style>