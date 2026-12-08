<template>
  <div class="gf-panel">
    <div class="gf-tools">
      <select v-model="kind" class="gf-select tm-input" @change="load">
        <option value="">全部类型</option>
        <option value="share">分享用法</option>
        <option value="stuck">不同情况</option>
        <option value="suggest">提建议</option>
      </select>
      <label class="gf-pending">
        <input v-model="onlyPending" type="checkbox" @change="load" />
        只看待处理
      </label>
      <span class="gf-summary">共 {{ total }} 条 · 待处理 {{ pending }}</span>
      <button type="button" class="gf-refresh" :disabled="loading" @click="load">
        {{ loading ? '加载中…' : '刷新' }}
      </button>
    </div>

    <div v-if="error" class="gf-error">
      <span>{{ error }}</span>
      <button type="button" class="gf-retry" @click="load">重试</button>
    </div>
    <div v-else-if="loading && !items.length" class="gf-state">加载中…</div>
    <div v-else-if="!items.length" class="gf-state">
      还没有反馈 —— 指南页底部的「分享我的用法 / 我遇到了不同情况 / 提个建议」提交后会出现在这里。
    </div>
    <ul v-else class="gf-list">
      <li v-for="it in items" :key="it.id" class="gf-item">
        <div class="gf-item-head">
          <span class="gf-kind" :class="`k-${it.kind}`">{{ kindLabel(it.kind) }}</span>
          <b class="gf-guide">{{ it.guide_title }}</b>
          <span class="gf-status" :class="{ done: it.status === 'done' }">
            {{ it.status === 'done' ? '已处理' : '待处理' }}
          </span>
          <button
            v-if="it.status !== 'done'"
            type="button"
            class="gf-done"
            :disabled="marking === it.id"
            @click="markDone(it)"
          >{{ marking === it.id ? '处理中…' : '标记已处理' }}</button>
        </div>
        <pre class="gf-content">{{ it.content }}</pre>
        <div class="gf-meta">{{ it.username || '未知用户' }} · {{ it.role || '-' }} · {{ fmtTime(it.created_at) }}</div>
      </li>
    </ul>
  </div>
</template>

<script setup lang="ts">
/**
 * 设置页 · 指南反馈面板 (2026-12-08).
 *
 * 数据来自 `POST/GET /api/v1/feedback` —— 指南页底部三个入口提交的内容.
 * 这里只做「看 + 标记已处理」: 反馈是轻量闭环, 不做回复线程.
 */
import { onMounted, ref } from 'vue';
import { ElMessage } from 'element-plus';
import {
  listGuideFeedback,
  updateGuideFeedbackStatus,
  type GuideFeedback,
  type GuideFeedbackKind,
} from '@/api/feedback';
import { errorDetail, errorStatus, httpErrorText } from '@/utils/httpError';
import { parseApiTime } from '@/utils/format';

const emit = defineEmits<{ loaded: [{ total: number; pending: number }] }>();

const items = ref<GuideFeedback[]>([]);
const total = ref(0);
const pending = ref(0);
const kind = ref('');
const onlyPending = ref(true);
const loading = ref(false);
const error = ref('');
const marking = ref<number | null>(null);

const KIND_LABEL: Record<GuideFeedbackKind, string> = {
  share: '分享用法',
  stuck: '不同情况',
  suggest: '提建议',
};
function kindLabel(k: string) {
  return KIND_LABEL[k as GuideFeedbackKind] || k;
}

function fmtTime(v: string | null): string {
  const d = parseApiTime(v);
  return d ? d.toLocaleString('zh-CN', { hour12: false }) : '—';
}

async function load() {
  loading.value = true;
  error.value = '';
  try {
    const page = await listGuideFeedback({
      kind: kind.value || undefined,
      status: onlyPending.value ? 'new' : undefined,
      limit: 100,
    });
    items.value = page.items;
    total.value = page.total;
    pending.value = page.pending;
    emit('loaded', { total: page.total, pending: page.pending });
  } catch (e: any) {
    // ⚠️ 失败 ≠ 空列表 —— 空态会说"还没有反馈", 会误导管理员
    error.value = httpErrorText(errorStatus(e), errorDetail(e), '反馈列表加载失败');
  } finally {
    loading.value = false;
  }
}

async function markDone(it: GuideFeedback) {
  marking.value = it.id;
  try {
    await updateGuideFeedbackStatus(it.id, 'done');
    it.status = 'done';
    pending.value = Math.max(0, pending.value - 1);
    emit('loaded', { total: total.value, pending: pending.value });
    ElMessage.success('已标记处理');
  } catch {
    ElMessage.error('操作失败，请重试');
  } finally {
    marking.value = null;
  }
}

onMounted(load);
</script>

<style scoped>
.gf-panel { display: flex; flex-direction: column; gap: 12px; }
.gf-tools { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
.gf-select { width: 132px; }
.gf-pending { display: inline-flex; align-items: center; gap: 6px; color: var(--ink-700); font-size: 12.5px; cursor: pointer; }
.gf-summary { color: var(--ink-500); font-size: 12px; font-family: var(--font-mono); }
.gf-refresh {
  margin-left: auto;
  padding: 6px 12px;
  border: 1px solid var(--border); border-radius: 8px;
  background: var(--surface); color: var(--ink-700);
  font-size: 12px; font-family: inherit; cursor: pointer;
}
.gf-refresh:hover:not(:disabled) { border-color: var(--primary); color: var(--primary); }
.gf-refresh:disabled { opacity: .55; cursor: not-allowed; }

.gf-state { padding: 20px 0; color: var(--ink-500); font-size: 12.5px; }
.gf-error {
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  padding: 10px 12px;
  border: 1px solid color-mix(in srgb, var(--danger, #dc2626) 30%, transparent);
  border-radius: 10px;
  background: color-mix(in srgb, var(--danger, #dc2626) 6%, transparent);
  color: var(--danger, #dc2626); font-size: 12.5px;
}
.gf-retry {
  padding: 4px 10px; border: 1px solid currentColor; border-radius: 7px;
  background: none; color: inherit; font-size: 12px; cursor: pointer;
}

.gf-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 10px; }
.gf-item {
  padding: 12px 14px;
  border: 1px solid var(--border); border-radius: 10px;
  background: var(--surface);
}
.gf-item-head { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.gf-kind {
  padding: 2px 8px; border-radius: var(--radius-pill);
  font-size: 11px; font-weight: 600;
  background: color-mix(in srgb, var(--primary) 10%, transparent);
  color: var(--primary);
}
.gf-kind.k-stuck { background: color-mix(in srgb, var(--warn, #d97706) 12%, transparent); color: var(--warn, #d97706); }
.gf-kind.k-suggest { background: color-mix(in srgb, var(--ok, #16a34a) 12%, transparent); color: var(--ok, #16a34a); }
.gf-guide { color: var(--ink-900); font-size: 12.5px; }
.gf-status {
  padding: 2px 8px; border-radius: var(--radius-pill);
  font-size: 10.5px; font-weight: 600;
  background: color-mix(in srgb, var(--warn, #d97706) 12%, transparent);
  color: var(--warn, #d97706);
}
.gf-status.done { background: color-mix(in srgb, var(--ink-500) 12%, transparent); color: var(--ink-500); }
.gf-done {
  margin-left: auto;
  padding: 4px 10px;
  border: 1px solid var(--border); border-radius: 7px;
  background: none; color: var(--ink-700);
  font-size: 11.5px; font-family: inherit; cursor: pointer;
}
.gf-done:hover:not(:disabled) { border-color: var(--primary); color: var(--primary); }
.gf-done:disabled { opacity: .55; cursor: not-allowed; }
.gf-content {
  margin: 8px 0 6px;
  padding: 8px 10px;
  border-radius: 8px;
  background: var(--surface-soft);
  color: var(--ink-900);
  font-family: inherit; font-size: 12.5px; line-height: 1.65;
  white-space: pre-wrap; word-break: break-word;
}
.gf-meta { color: var(--ink-500); font-size: 11px; }
</style>