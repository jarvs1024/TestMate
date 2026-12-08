<template>
  <div class="guide">
    <section class="guide-hero card">
      <div class="gh-eyebrow">指南与反馈<span class="gh-updated">最近更新 2026-12-08</span></div>
      <h1>从任务开始，不用先理解所有概念</h1>
      <p class="gh-lede">
        第一次来，先完成一个小任务；需要解释时再回来查。下面七篇覆盖平台当前最常用的入口。
      </p>
      <div class="gh-scope">
        <span>🔓 指南和页面可匿名查看</span>
        <span class="gh-scope-sep">·</span>
        <span>进入具体能力、提交反馈需要登录</span>
      </div>
      <div class="gh-quick">
        <router-link to="/" class="quick-link">
          <span class="ql-ic">🧭</span>
          <span><b>先看能力墙</b><small>今天能做什么，一张墙先看全</small></span>
        </router-link>
        <router-link to="/extensions" class="quick-link">
          <span class="ql-ic">🧩</span>
          <span><b>找一个扩展</b><small>插件 / 技能 / 连接器怎么挑</small></span>
        </router-link>
        <router-link to="/kb-manage" class="quick-link">
          <span class="ql-ic">📚</span>
          <span><b>喂一份资料</b><small>知识库不是网盘，先理解三段</small></span>
        </router-link>
      </div>
    </section>

    <section class="guide-section">
      <div class="section-head">
        <div>
          <h2>首版指南</h2>
          <p>先解决“找得到、看得懂、能完成”，不追求大而全。</p>
        </div>
        <span class="section-count">7 篇</span>
      </div>
      <div class="guide-grid">
        <div v-for="g in guides" :key="g.title" class="guide-card card">
          <router-link :to="g.to" class="gc-main">
            <span class="gc-ic">{{ g.icon }}</span>
            <b>{{ g.title }}</b>
            <span class="gc-desc">{{ g.desc }}</span>
            <span class="gc-outcome">{{ g.outcome }}</span>
            <span class="gc-time">⏱ 约 {{ g.mins }} 分钟</span>
            <span class="gc-go">{{ g.cta }} →</span>
          </router-link>
          <!-- 每篇指南底部联动: 分享用法 / 不同情况 / 提建议 —— 打开同一个模板弹窗,
               模板自动带上当前指南标题, 复制后贴到团队钉钉群 / 文档 / Issue. -->
          <div class="gc-fb">
            <button
              v-for="k in fbKinds"
              :key="k.key"
              type="button"
              class="gc-fb-btn"
              @click="openFeedback(g, k.key)"
            >{{ k.label }}</button>
          </div>
        </div>
      </div>
    </section>

    <section id="troubleshooting" class="guide-note card">
      <h3>遇到问题先看这三类</h3>
      <div class="note-grid">
        <div>
          <b>能力列表 / 页面打不开</b>
          <span>先确认后端服务是否在运行；首页和扩展库都有「重试」入口。</span>
        </div>
        <div>
          <b>扩展装了但没被调用</b>
          <span>先确认安装、启用和 Agent 里的加载状态，再用一个低风险小任务验证。</span>
        </div>
        <div>
          <b>知识库加了文档但检索不到</b>
          <span>先等解析完成；搜索框只搜文件名，不搜文档内容。</span>
        </div>
      </div>
      <div class="note-act">
        <span>还是没解决？</span>
        <button
          type="button"
          class="note-fb-btn"
          @click="openFeedback({ title: '常见故障与反馈' }, 'stuck')"
        >直接反馈给平台 →</button>
      </div>
    </section>

    <!-- 反馈弹窗: 三类模板共用, 内容可编辑, 一键复制 -->
    <div v-if="fb.open" class="fb-mask" @click.self="closeFeedback">
      <div class="fb-panel" role="dialog" aria-modal="true" :aria-label="fbTitle">
        <div class="fb-head">
          <div>
            <b>{{ fbTitle }}</b>
            <small>《{{ fb.guideTitle }}》 · 改好复制，贴到钉钉群、文档或 Issue</small>
          </div>
          <button type="button" class="fb-close" aria-label="关闭" @click="closeFeedback">✕</button>
        </div>
        <textarea v-model="fb.text" class="fb-text" rows="9"></textarea>
        <div class="fb-actions">
          <span class="fb-tip">有截图或链接的话，建议一并附上</span>
          <div class="fb-btns">
            <button type="button" class="fb-copy" @click="copyFeedback">复制内容</button>
            <button type="button" class="fb-submit" :disabled="submitting" @click="submitFeedback">
              {{ submitting ? '提交中…' : loggedIn ? '提交到 TestMate' : '登录后提交' }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onUnmounted, reactive, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { copyToClipboard } from '@/utils/clipboard';
import { submitGuideFeedback } from '@/api/feedback';
import { useUserStore } from '@/stores/user';
const guides = [
  {
    icon: '🧭',
    title: '5 分钟上手能力墙',
    desc: '先认资产 / 工具 / 看板三种卡片，再完成一次可验证的小任务。',
    outcome: '能找到一个今天就能用起来的能力，并跑通一次',
    mins: 5,
    cta: '从工作台开始',
    to: '/',
  },
  {
    icon: '🧩',
    title: '扩展库：怎么挑、怎么装、怎么上架',
    desc: '看适用场景和安装方式，再决定下载、导入 Agent 还是提交审核。',
    outcome: '能判断该不该装，并完成一次安装验证',
    mins: 8,
    cta: '打开扩展库',
    to: '/extensions',
  },
  {
    icon: '📚',
    title: '知识库：数据集 / 文档 / 分段 / 检索',
    desc: '区分数据集、文档和分段，按三步把资料变成可检索的知识。',
    outcome: '能把 1–3 份资料变成可检索的知识',
    mins: 10,
    cta: '打开知识库',
    to: '/kb-manage',
  },
  {
    icon: '🧰',
    title: '软件库：怎么找、怎么发新版本',
    desc: '这里放给人用的内部软件，不是装进 Agent 的扩展。',
    outcome: '能下载到对的软件，或发出一个新版本',
    mins: 5,
    cta: '打开软件库',
    to: '/software',
  },
  {
    icon: '🧬',
    title: '代码检视看板怎么看',
    desc: '从 MR 生命周期、建议采纳率到规则命中，先看整体再看单条。',
    outcome: '能看懂评审健康度，并定位到一条具体 MR',
    mins: 3,
    cta: '打开看板',
    to: '/code-review',
  },
  {
    icon: '🔐',
    title: 'MCP 授权与访问令牌',
    desc: '授权不是安装；先确认 scope，再用只读请求验证，不需要时及时撤销。',
    outcome: '能确认授权范围，并在不需要时撤销',
    mins: 3,
    cta: '管理授权',
    to: '/profile',
  },
  {
    icon: '🛠',
    title: '常见故障与反馈',
    desc: '后端 502、RAGFlow 未配置、扩展没调用、知识库没用上，先从这里排查。',
    outcome: '能自查掉大部分常见问题，没解决可直接反馈',
    mins: 2,
    cta: '查看排查建议',
    to: { path: '/guide', hash: '#troubleshooting' },
  },
];

const fbKinds = [
  { key: 'share', label: '分享我的用法' },
  { key: 'stuck', label: '我遇到了不同情况' },
  { key: 'suggest', label: '提个建议' },
] as const;
type FbKind = (typeof fbKinds)[number]['key'];

const fbTemplates: Record<FbKind, (title: string) => string> = {
  share: (t) => `关于《${t}》，我是这么用的：\n\n- 使用场景：\n- 我的做法：\n- 效果 / 注意点：`,
  stuck: (t) => `关于《${t}》，我遇到了不一样的情况：\n\n- 我做了什么：\n- 预期结果：\n- 实际结果：\n- 截图 / 链接：`,
  suggest: (t) => `关于《${t}》，我有个建议：\n\n- 目前的感受：\n- 希望改成：\n- 为什么：`,
};

const fb = reactive({
  open: false,
  kind: 'share' as FbKind,
  guideTitle: '',
  text: '',
});
const fbTitle = computed(() => fbKinds.find((k) => k.key === fb.kind)!.label);

const route = useRoute();
const router = useRouter();
const userStore = useUserStore();
const loggedIn = computed(() => !!userStore.token);
const submitting = ref(false);

function openFeedback(g: { title: string }, kind: FbKind) {
  fb.kind = kind;
  fb.guideTitle = g.title;
  fb.text = fbTemplates[kind](g.title);
  fb.open = true;
}

function closeFeedback() {
  fb.open = false;
}

async function copyFeedback() {
  const ok = await copyToClipboard(fb.text);
  if (ok) ElMessage.success('已复制，去贴到团队钉钉群、文档或 Issue 里吧');
  else ElMessage.error('复制失败，请手动选中文本复制');
}

async function submitFeedback() {
  if (!loggedIn.value) {
    router.push({ path: '/login', query: { redirect: route.fullPath } });
    return;
  }
  const content = fb.text.trim();
  if (!content) {
    ElMessage.warning('内容还是空的，先写两句吧');
    return;
  }
  submitting.value = true;
  try {
    await submitGuideFeedback({
      kind: fb.kind,
      guide_title: fb.guideTitle,
      guide_path: route.path,
      content,
    });
    ElMessage.success('已提交，管理员在设置页能看到');
    closeFeedback();
  } catch {
    // ⚠️ 失败时**不关弹窗** —— 用户改好的内容还在, 可以重试或点「复制内容」留档
    ElMessage.error('提交失败，可先点「复制内容」留档');
  } finally {
    submitting.value = false;
  }
}

function onEsc(e: KeyboardEvent) {
  if (e.key === 'Escape') closeFeedback();
}
watch(
  () => fb.open,
  (open) => {
    if (open) window.addEventListener('keydown', onEsc);
    else window.removeEventListener('keydown', onEsc);
  },
);
onUnmounted(() => window.removeEventListener('keydown', onEsc));
</script>

<style scoped>
.guide { display: flex; flex-direction: column; gap: 18px; padding: 4px 0 20px; }
.card { background: var(--surface-soft); border: 1px solid var(--border); border-radius: var(--radius-card); }

.guide-hero { padding: clamp(22px, 4vw, 34px); }
.gh-eyebrow {
  font-family: var(--font-mono); font-size: 11px; font-weight: 700;
  letter-spacing: .07em; color: var(--primary); margin-bottom: 8px;
}
.gh-updated {
  margin-left: 8px;
  font-weight: 500; letter-spacing: 0;
  color: var(--ink-500);
}
h1 { margin: 0; color: var(--ink-900); font-size: clamp(24px, 3vw, 32px); line-height: 1.2; }
.gh-lede { margin: 8px 0 0; max-width: 680px; color: var(--ink-500); font-size: 13.5px; line-height: 1.7; }
/* 匿名边界预期 —— 点进去才发现要登录最伤体验, 在入口先讲清楚 */
.gh-scope {
  display: inline-flex; flex-wrap: wrap; align-items: center; gap: 4px 8px;
  margin-top: 10px; padding: 5px 10px;
  border: 1px solid var(--border); border-radius: 8px;
  background: var(--surface);
  color: var(--ink-500); font-size: 11.5px;
}
.gh-scope-sep { opacity: .45; }
.gh-quick { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; margin-top: 20px; }
.quick-link {
  display: flex; gap: 10px; align-items: flex-start;
  padding: 12px 13px; border: 1px solid var(--border); border-radius: 10px;
  background: var(--surface); color: var(--ink-900); text-decoration: none;
  transition: border-color .15s ease, transform .15s ease;
}
.quick-link:hover { border-color: var(--primary); transform: translateY(-1px); }
.ql-ic { font-size: 18px; line-height: 1.2; }
.quick-link b { display: block; font-size: 13px; }
.quick-link small { display: block; margin-top: 2px; color: var(--ink-500); font-size: 11.5px; }

.guide-section { display: flex; flex-direction: column; gap: 12px; }
.section-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 12px; }
.section-head h2 { margin: 0; color: var(--ink-900); font-size: 19px; }
.section-head p { margin: 4px 0 0; color: var(--ink-500); font-size: 12.5px; }
.section-count { color: var(--ink-500); font-family: var(--font-mono); font-size: 12px; }

.guide-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 11px; }
.guide-card {
  display: flex; flex-direction: column; min-height: 158px;
  transition: border-color .15s ease, transform .15s ease;
}
.guide-card:hover { border-color: var(--primary); transform: translateY(-2px); }
.gc-main {
  flex: 1;
  display: flex; flex-direction: column; gap: 6px;
  padding: 15px 15px 12px;
  color: var(--ink-900); text-decoration: none;
}
.gc-ic { font-size: 22px; line-height: 1.2; }
.guide-card b { font-size: 14px; line-height: 1.4; }
.gc-desc { color: var(--ink-500); font-size: 12px; line-height: 1.55; }
/* 完成后能得到什么 —— 从"介绍功能"往"能完成一件事"靠 */
.gc-outcome {
  color: var(--ink-700); font-size: 11.5px; line-height: 1.5;
}
.gc-outcome::before { content: '→ '; color: var(--primary); font-weight: 600; }
.gc-time {
  color: var(--ink-500); font-size: 11px;
  font-family: var(--font-mono);
}
.gc-go { margin-top: auto; color: var(--primary); font-size: 12px; font-weight: 600; }

/* 卡片底部反馈入口: 视觉权重低于「进入页面」, 只做辅助出口 */
.gc-fb {
  display: flex; flex-wrap: wrap; gap: 4px 14px;
  padding: 8px 15px 12px;
  border-top: 1px solid var(--border);
}
.gc-fb-btn {
  padding: 0; border: 0; background: none; cursor: pointer;
  color: var(--ink-500); font-size: 11.5px; font-family: inherit;
  white-space: nowrap;
  transition: color .15s ease;
}
.gc-fb-btn:hover { color: var(--primary); }

.guide-note { padding: 18px 20px; }
.guide-note h3 { margin: 0; color: var(--ink-900); font-size: 15px; }
.note-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; margin-top: 12px; }
.note-grid b { display: block; color: var(--ink-700); font-size: 12.5px; }
.note-grid span { display: block; margin-top: 4px; color: var(--ink-500); font-size: 12px; line-height: 1.6; }
/* 排障闭环: 没解决 → 直接反馈 (复用同一弹窗, 预填"不同情况") */
.note-act {
  display: flex; flex-wrap: wrap; align-items: center; gap: 8px;
  margin-top: 14px; padding-top: 12px;
  border-top: 1px solid var(--border);
  color: var(--ink-500); font-size: 12px;
}
.note-fb-btn {
  padding: 0; border: 0; background: none; cursor: pointer;
  color: var(--primary); font-size: 12px; font-weight: 600;
  font-family: inherit;
}
.note-fb-btn:hover { text-decoration: underline; }

/* ===== 反馈弹窗 ===== */
.fb-mask {
  position: fixed; inset: 0; z-index: 2000;
  display: flex; align-items: center; justify-content: center;
  padding: 24px;
  background: rgba(15, 23, 42, .38);
  backdrop-filter: blur(2px);
  -webkit-backdrop-filter: blur(2px);
}
.fb-panel {
  width: min(560px, 100%);
  padding: 18px 20px;
  background: var(--surface-panel, var(--surface));
  border: 1px solid var(--border);
  border-radius: 14px;
  box-shadow: var(--shadow-lg);
  animation: fbIn .16s ease;
}
@keyframes fbIn {
  from { opacity: 0; transform: translateY(6px) scale(.985); }
  to { opacity: 1; transform: none; }
}
.fb-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; }
.fb-head b { display: block; color: var(--ink-900); font-size: 15px; }
.fb-head small { display: block; margin-top: 3px; color: var(--ink-500); font-size: 11.5px; line-height: 1.5; }
.fb-close {
  flex-shrink: 0; width: 26px; height: 26px;
  display: flex; align-items: center; justify-content: center;
  border: 0; border-radius: 7px; background: none; cursor: pointer;
  color: var(--ink-500); font-size: 13px;
}
.fb-close:hover { background: var(--surface-soft); color: var(--ink-900); }
.fb-text {
  width: 100%; margin-top: 12px;
  padding: 10px 12px;
  border: 1px solid var(--border); border-radius: 10px;
  background: var(--surface); color: var(--ink-900);
  font-family: inherit; font-size: 13px; line-height: 1.7;
  resize: vertical; min-height: 190px;
  box-sizing: border-box;
}
.fb-text:focus { outline: none; border-color: var(--primary); }
.fb-actions { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-top: 12px; }
.fb-tip { color: var(--ink-500); font-size: 11.5px; }
.fb-btns { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
.fb-copy {
  padding: 7px 14px; border: 1px solid var(--border); border-radius: 8px; cursor: pointer;
  background: var(--surface); color: var(--ink-700);
  font-size: 12.5px; font-family: inherit;
  transition: border-color .15s ease, color .15s ease;
}
.fb-copy:hover { border-color: var(--primary); color: var(--primary); }
.fb-submit {
  padding: 7px 16px; border: 0; border-radius: 8px; cursor: pointer;
  background: var(--primary); color: #fff;
  font-size: 12.5px; font-weight: 600; font-family: inherit;
  transition: opacity .15s ease;
}
.fb-submit:hover { opacity: .9; }
.fb-submit:disabled { opacity: .55; cursor: not-allowed; }

@media (max-width: 980px) {
  .gh-quick, .guide-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .note-grid { grid-template-columns: 1fr; }
}
@media (max-width: 620px) {
  .gh-quick, .guide-grid { grid-template-columns: 1fr; }
  .fb-mask { padding: 12px; }
  .fb-panel { padding: 16px; }
  .fb-actions { flex-direction: column; align-items: stretch; gap: 8px; }
  .fb-btns { width: 100%; }
  .fb-copy, .fb-submit { flex: 1; }
}
</style>