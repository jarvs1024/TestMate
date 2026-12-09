<template>
  <div class="guide">
    <section class="guide-hero card">
      <div class="gh-eyebrow">指南与反馈<span class="gh-updated">最近更新 2026-12-09</span></div>
      <h1>先懂概念，再挑一个任务</h1>
      <p class="gh-lede">
        下面先用 10 分钟分清 RAG / 技能 / 插件 / MCP，再从 {{ guides.length }} 个任务里挑一个完成；需要细节时再回来查。
      </p>
      <div class="gh-scope">
        <span>🔓 指南和页面可匿名查看</span>
        <span class="gh-scope-sep">·</span>
        <span>进入具体能力、提交反馈需要登录</span>
      </div>
    </section>

    <!-- 概念区: 先用大白话建立角色认知, 再按场景选型; 技术细节默认收起. -->
    <section id="concepts" class="guide-concepts card">
      <div class="section-head">
        <div>
          <h2>先弄懂 4 个 AI 概念（10 分钟）</h2>
          <p>先记住一句话：知识库让它“知道”，技能让它“会做”，插件让它“能分发”，MCP 让它“连得上”。</p>
          <p class="cc-scope">以下是通用概念；具体入口、配置位置和作用域以你使用的 Agent 产品为准。</p>
        </div>
      </div>
      <div class="concept-grid">
        <article v-for="c in concepts" :key="c.tag" class="concept" :class="`concept-${c.tone}`">
          <div class="concept-head">
            <span class="cc-ic">{{ c.icon }}</span>
            <div class="cc-title">
              <span class="cc-tag">{{ c.tag }}</span>
              <b>{{ c.title }}</b>
            </div>
            <span class="cc-role">{{ c.role }}</span>
          </div>
          <div class="cc-analogy">
            <span>一句话大白话</span>
            <strong>{{ c.analogy }}</strong>
          </div>
          <p class="cc-def">{{ c.def }}</p>
          <div class="cc-when"><span class="cc-lb">什么时候用</span>{{ c.when }}</div>
          <div class="cc-flow" aria-label="它怎么帮忙">
            <span v-for="(f, i) in c.flow" :key="f" class="cc-step"><i>{{ i + 1 }}</i>{{ f }}</span>
          </div>
          <button
            type="button"
            class="cc-more"
            :aria-expanded="openConcepts.has(c.tag)"
            :aria-controls="`concept-detail-${c.tag.toLowerCase()}`"
            @click="toggleConcept(c.tag)"
          >
            {{ openConcepts.has(c.tag) ? '收起技术细节' : '了解技术细节' }}
            <span :class="{ turned: openConcepts.has(c.tag) }">⌄</span>
          </button>
          <div v-show="openConcepts.has(c.tag)" :id="`concept-detail-${c.tag.toLowerCase()}`" class="cc-detail">
            <div v-for="d in c.details" :key="d.label" class="cc-detail-row">
              <b>{{ d.label }}</b>
              <span>{{ d.value }}</span>
            </div>
            <div class="cc-example">
              <div class="cc-example-title">Qoder 示例</div>
              <div v-for="e in c.examples" :key="e.label" class="cc-example-row">
                <b>{{ e.label }}</b>
                <span>{{ e.value }}</span>
              </div>
            </div>
          </div>
          <router-link :to="c.to" class="cc-go">{{ c.cta }} →</router-link>
        </article>
      </div>
      <div class="pick">
        <div class="pick-head">
          <div>
            <div class="pick-h">我该用哪个？先看“缺什么”</div>
            <p>它们不是四选一；真实任务通常按需叠加，一个技能能解决就不必全上。</p>
          </div>
          <span class="pick-badge">场景 → 方案</span>
        </div>
        <div class="pick-rule">
          <span><b>插件</b>管有没有</span>
          <i>·</i>
          <span><b>技能</b>管怎么做</span>
          <i>·</i>
          <span><b>RAG</b>管凭什么</span>
          <i>·</i>
          <span><b>MCP</b>管做得到</span>
        </div>
        <ul class="pick-list">
          <li v-for="p in pickRows" :key="p.goal" :class="`pick-${p.tone}`">
            <span class="pk-goal">{{ p.goal }}</span>
            <span class="pk-arrow" aria-hidden="true">→</span>
            <span class="pk-use">{{ p.use }}</span>
            <span class="pick-note">{{ p.note }}</span>
          </li>
        </ul>
      </div>
      <div class="compose">
        <div class="compose-head">
          <div>
            <div class="compose-h">它们怎么配合？</div>
            <p class="compose-task">例：把「4K 随机写 IO 超时」这个失败，按团队模板提到云效。</p>
          </div>
          <span class="compose-badge">运行时分层</span>
        </div>
        <div class="cp-shell">
          <div class="cp-shell-head">
            <span class="cp-shell-tag">插件 · 分发层</span>
            <span>可选：把技能、MCP 声明和默认配置装给全组，不参与每一步推理。</span>
          </div>
          <div class="compose-flow">
            <div class="cp-node cp-io">
              <span>用户请求</span>
              <b>把这个失败提到云效</b>
            </div>
            <span class="cp-arrow" aria-hidden="true">→</span>
            <div v-for="stage in composeStages" :key="stage.tag" class="cp-node cp-stage" :class="`cp-${stage.tone}`">
              <span class="cp-tag">{{ stage.tag }}</span>
              <b>{{ stage.action }}</b>
              <small>{{ stage.result }}</small>
            </div>
            <span class="cp-arrow" aria-hidden="true">→</span>
            <div class="cp-node cp-io cp-result">
              <span>最终输出</span>
              <b>单号 + 链接 + 导出文件</b>
            </div>
          </div>
          <div class="cp-shell-foot">
            <span>Hook / Agent（可选）</span>
            自动留痕、拦截、独立角色；随插件启停，单独排查。
          </div>
        </div>
        <div class="cp-grid">
          <div class="cp-checks">
            <div class="cp-sub-h">按四步检查</div>
            <div v-for="c in cpChecks" :key="c.stage" class="cp-check">
              <b>{{ c.stage }}</b>
              <span>{{ c.do }}</span>
              <small>{{ c.point }}</small>
            </div>
          </div>
          <div class="cp-debugs">
            <div class="cp-sub-h">出问题先查哪层</div>
            <div v-for="d in cpDebugs" :key="d.layer" class="cp-debug">
              <b>{{ d.layer }}</b>
              <span>{{ d.check }}</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="guide-section">
      <div class="section-head">
        <div>
          <h2>首版指南</h2>
          <p>先解决“找得到、看得懂、能完成”，不追求大而全。</p>
        </div>
        <span class="section-count">{{ guides.length }} 篇</span>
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
          <details class="gc-steps">
            <summary class="gc-steps-sum">3 步最短路径</summary>
            <ol class="gc-steps-list">
              <li v-for="(step, i) in g.steps" :key="step" class="gc-step">
                <i>{{ i + 1 }}</i>
                <span>{{ step }}</span>
              </li>
            </ol>
            <div class="gc-done">
              <b>完成标志</b>
              <span>{{ g.done }}</span>
            </div>
          </details>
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

    <div class="quick-feedback card">
      <div class="qf-copy">
        <b>遇到问题？</b>
        <span>不用先分类，直接把现象、截图和链接发过来。</span>
      </div>
      <button
        type="button"
        class="quick-fb-btn"
        @click="openFeedback({ title: '问题反馈' }, 'stuck')"
      >直接反馈给平台 →</button>
    </div>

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

const openConcepts = ref(new Set<string>());
function toggleConcept(tag: string) {
  const next = new Set(openConcepts.value);
  if (next.has(tag)) next.delete(tag);
  else next.add(tag);
  openConcepts.value = next;
}

const concepts = [
  {
    icon: '📚',
    tag: 'RAG',
    tone: 'rag',
    title: '知识库（RAG）',
    role: '知道',
    analogy: '开卷考试',
    def: 'AI 先从资料里找到相关内容，再结合资料回答，而不是只靠模型记忆。',
    when: '答案在规范、报告、历史故障里，需要引用资料时。',
    flow: ['整理资料', '建立索引', '找到相关', '结合回答'],
    details: [
      { label: '本质', value: '一组可检索的参考资料，用外部信息补足模型不知道的内容。' },
      { label: '形态', value: '文件集合；文档解析为片段并建立索引。' },
      { label: '加载', value: '任务触发检索，把相关片段注入上下文，再生成回答。' },
      { label: '作用域', value: '由宿主决定个人、团队或项目范围，并继承资料的访问权限。' },
      { label: '边界', value: '只提供上下文，不直接执行；切分、命名和组织决定检索质量。' },
    ],
    examples: [
      { label: '入口', value: 'More → Knowledge base' },
      { label: '作用域', value: 'User / Workspace' },
      { label: '分工', value: 'Memory 存持久偏好；Repo Wiki 由代码仓生成；知识库存团队维护的参考。' },
    ],
    cta: '打开知识库',
    to: '/kb-manage',
  },
  {
    icon: '🧩',
    tag: 'Skill',
    tone: 'skill',
    title: '技能',
    role: '会做',
    analogy: '员工手册',
    def: '把一类任务的做法、清单和模板交给 AI，让它按团队认可的方式完成。',
    when: '任务流程固定、输出要统一，如评审、日志判读、报告。',
    flow: ['识别任务', '加载方法', '按步骤做', '产出结果'],
    details: [
      { label: '本质', value: '一类任务的可复用方法，固化流程、规范和模板。' },
      { label: '形态', value: 'SKILL.md，可带脚本、模板和参考资料。' },
      { label: '加载', value: '元数据常驻；触发后读正文；资源按需加载，脚本可直接执行。' },
      { label: '作用域', value: '可分为用户级、项目级、企业下发或插件内置，取决于宿主。' },
      { label: '创建', value: '用 Agent 的技能创建能力，说清用途、触发话术、示例、资源和作用域，再生成、校验、安装验证。' },
      { label: '边界', value: '安装不等于权限；描述影响自动触发；同名按来源优先级取舍；正文保持精简。' },
    ],
    examples: [
      { label: '创建', value: '/skill-creator：说清用途、触发话术、示例、需要的资源、放项目级还是用户级。' },
      { label: '用户级', value: '~/.qoder/skills' },
      { label: '项目级', value: '<repo>/.qoder/skills' },
      { label: '其他来源', value: '企业下发；插件内置随插件。' },
    ],
    cta: '去扩展库找技能',
    to: '/extensions',
  },
  {
    icon: '🧰',
    tag: 'Plugin',
    tone: 'plugin',
    title: '插件',
    role: '能分发',
    analogy: '工具箱 + 组合包',
    def: '把技能、命令、连接器等能力打成一个可安装包，统一交付和版本管理。',
    when: '多个能力要一起交付、分享给他人或统一分发时。',
    flow: ['打包组件', '发布版本', '安装启用', '分别生效'],
    details: [
      { label: '本质', value: '一组能力的组件包，是交付单位，用于安装、交付和版本管理。' },
      { label: '形态', value: '插件清单，可包含技能、命令、Agent、Hook、MCP 或 UI 页面。' },
      { label: '加载', value: '安装并启用后，包内组件分别生效；Hook 可能自动执行并带来副作用。' },
      { label: '作用域', value: '可分为用户级或企业级，取决于宿主与分发方式。' },
      { label: '创建', value: '用 Agent 的插件创建能力，明确角色、任务、组件和分发方式，再生成、校验、发布、安装。' },
      { label: '边界', value: '创建 ≠ 发布；安装、加载、认证、可用是四个阶段；SDK 权限必须本人确认。' },
    ],
    examples: [
      { label: '创建', value: '/plugin-creator:skills' },
      { label: '产物', value: '.qoder-plugin/plugin.json + skills/<name>/SKILL.md' },
      { label: '作用域', value: '安装后为用户级；企业插件需匹配组织。' },
    ],
    cta: '去扩展库找插件',
    to: '/extensions',
  },
  {
    icon: '🔌',
    tag: 'MCP',
    tone: 'mcp',
    title: 'MCP（连接器）',
    role: '连得上',
    analogy: '连接线 + 门禁卡',
    def: '把 AI 接到外部系统，暴露可调用工具，并明确能以什么身份访问哪些数据。',
    when: '要实时查询或读写外部系统，而不是只查已有资料时。',
    flow: ['连接系统', '完成授权', '调用工具', '读写数据'],
    details: [
      { label: '本质', value: '连接外部服务的工具接口，让 AI 能调用真实系统能力。' },
      { label: '形态', value: '本地 command 或远程 URL 配置，可带 args、env、headers。' },
      { label: '加载', value: '配置连接 → 完成认证 → 工具可发现 → 任务中调用。' },
      { label: '授权', value: '常见 OAuth/API Key；read/write 范围要分别确认。' },
      { label: '作用域', value: '由宿主决定；连接配置、认证和账号绑定可能分开存储。' },
      { label: '边界', value: '安装 ≠ 加载 ≠ 认证 ≠ 可用；不用时应撤销授权，并先做只读验证。' },
    ],
    examples: [
      { label: '入口', value: 'Extensions → Connectors；自建走 Add Connector → Add custom MCP。' },
      { label: '配置', value: '~/.qoder/settings.json 的 mcpServers' },
      { label: '国内版', value: '~/.qoder-cn/settings.json' },
      { label: '作用域', value: '用户级，不随项目走。' },
    ],
    cta: '管理授权',
    to: '/profile',
  },
];

const pickRows = [
  { goal: '缺内部资料 / 团队规范', use: '知识库（RAG）', note: '例：问“我们的提单规范是什么”', tone: 'rag' },
  { goal: '缺固定流程 / 统一做法', use: '技能', note: '例：按团队模板提单、排查、出报告', tone: 'skill' },
  { goal: '缺真实系统动作', use: 'MCP 连接器 + 授权', note: '例：临时查缺陷、建单、发消息', tone: 'mcp' },
  { goal: '要让全组用上同一套', use: '插件', note: '把技能、MCP 声明和默认配置打成一包', tone: 'plugin' },
  { goal: '资料、流程、动作都要', use: '组合使用', note: '按规范操作外部系统，如提单、发布检查', tone: 'combo' },
];

const composeStages = [
  { tag: '技能', tone: 'skill', action: '定流程', result: '命中提单技能，按 10 段模板' },
  { tag: 'RAG', tone: 'rag', action: '补依据', result: '检索规范与环境清单' },
  { tag: 'MCP', tone: 'mcp', action: '做动作', result: '查项目、建缺陷、传附件' },
  { tag: '回读', tone: 'verify', action: '验结果', result: '核对单号与失败项' },
];

const cpChecks = [
  { stage: '准备', do: '装插件、认证 MCP、建库、装技能', point: '启用 ≠ 认证 ≠ 可用' },
  { stage: '触发', do: '意图命中技能，或用 / 显式选择', point: '没触发先看 description' },
  { stage: '执行', do: '技能给步骤 → RAG 检索 → MCP 调用', point: '写操作前先只读验证' },
  { stage: '收尾', do: '回读结果，报告失败项', point: '调用成功 ≠ 结果正确' },
];

const cpDebugs = [
  { layer: '没按流程做', check: '技能：是否触发、description 是否覆盖该说法' },
  { layer: '内容不对', check: 'RAG：资料是否缺失、过期、命名混乱' },
  { layer: '步骤对但没落地', check: 'MCP：认证、工具加载、权限是否足够' },
  { layer: '同事那边完全没有', check: '插件：是否安装启用、组件是否随包带上' },
  { layer: '自动动作异常', check: 'Hook / Agent：随插件启停，单独排查' },
];

const guides = [
  {
    icon: '🧭',
    title: '5 分钟上手能力墙',
    desc: '先认资产 / 工具 / 看板三种卡片，再完成一次可验证的小任务。',
    outcome: '能找到一个今天就能用起来的能力，并跑通一次',
    mins: 5,
    steps: ['在工作台认三类卡：资产 / 工具 / 看板', '按今天要解决的问题挑一张卡', '完成一次最小任务：搜索、打开或运行'],
    done: '找到一个今天能用的能力，并完成一次可验证操作',
    cta: '从工作台开始',
    to: '/',
  },
  {
    icon: '🧩',
    title: '扩展库：怎么挑、怎么装、怎么上架',
    desc: '看适用场景和安装方式，再决定下载、导入 Agent 还是提交审核。',
    outcome: '能判断该不该装，并完成一次安装验证',
    mins: 8,
    steps: ['先按技能 / 插件 / 连接器筛选', '看详情里的能力说明和安装方式', '安装后按验证清单跑一个低风险任务'],
    done: '扩展显示已安装，且小任务能被正确调用',
    cta: '打开扩展库',
    to: '/extensions',
  },
  {
    icon: '📚',
    title: '知识库：数据集 / 文档 / 分段 / 检索',
    desc: '区分数据集、文档和分段，按三步把资料变成可检索的知识。',
    outcome: '能把 1–3 份资料变成可检索的知识',
    mins: 10,
    steps: ['新建数据集，上传 1–3 份资料', '等解析完成，按主题检查分段', '用一句具体问题检索，核对出处'],
    done: '能用具体问题检索到对应片段和出处',
    cta: '打开知识库',
    to: '/kb-manage',
  },
  {
    icon: '🗂️',
    title: '知识库用户空间：多空间怎么切',
    desc: '一个空间一套凭据和文档；找不到资料时先确认当前选的是哪个空间。',
    outcome: '能选对空间，知道空间之间的数据是隔离的',
    mins: 3,
    steps: ['打开知识库，确认左上角当前空间', '找不到资料时切到目标空间再搜', '记住凭据、文档和记录都按空间隔离'],
    done: '能选对空间，并在该空间内检索到目标资料',
    cta: '切换知识库空间',
    to: '/kb-manage',
  },
  {
    icon: '🧰',
    title: '软件库：怎么找、怎么发新版本',
    desc: '这里放给人用的内部软件，不是装进 Agent 的扩展。',
    outcome: '能下载到对的软件，或发出一个新版本',
    mins: 5,
    steps: ['按名称或平台筛选目标软件', '进详情确认版本、说明和下载链接', '发布新版本时上传文件并核对校验信息'],
    done: '下载到正确版本，或新版本已出现在列表中',
    cta: '打开软件库',
    to: '/software',
  },
  {
    icon: '🧬',
    title: '代码检视看板怎么看',
    desc: '从 MR 生命周期、建议采纳率到规则命中，先看整体再看单条。',
    outcome: '能看懂评审健康度，并定位到一条具体 MR',
    mins: 3,
    steps: ['先看整体：MR 数量、建议采纳率、规则命中', '按仓库或时间缩到异常区间', '点进一条 MR，核对具体建议和代码位置'],
    done: '能从整体指标定位到一条可处理的 MR',
    cta: '打开看板',
    to: '/code-review',
  },
  {
    icon: '🔐',
    title: 'MCP 授权与访问令牌',
    desc: '授权不是安装；先确认 scope，再用只读请求验证，不需要时及时撤销。',
    outcome: '能确认授权范围，并在不需要时撤销',
    mins: 3,
    steps: ['在个人中心查看已授权连接器和 scope', '用一次只读请求验证是否真的可用', '不再使用时撤销授权或访问令牌'],
    done: '能说清授权范围，并完成一次只读验证',
    cta: '管理授权',
    to: '/profile',
  },
  {
    icon: '🔗',
    title: '个人中心：PingCode / PLM 集成账号',
    desc: '把 PingCode / PLM 账号绑到平台，提单、查用例不用反复登录。',
    outcome: '能完成绑定，并知道凭据由平台加密保存',
    mins: 3,
    steps: ['在个人中心找到对应的集成账号', '按提示完成账号绑定', '回到提单或查用例流程验证一次'],
    done: '绑定成功，且提交或查询不再重复登录',
    cta: '管理集成账号',
    to: '/profile',
  },
  {
    icon: '🔔',
    title: '站内消息：评论与回复提醒',
    desc: '评论、回复会进「消息」，点一条直接跳到对应位置；未读有角标。',
    outcome: '能找到未读提醒，并知道哪些事件会进消息',
    mins: 2,
    steps: ['看顶栏消息角标，进入消息列表', '点一条未读，确认能跳到对应上下文', '区分站内消息和钉钉群通知'],
    done: '能找到未读，并跳转到正确的评论或回复',
    cta: '查看消息',
    to: '/notifications',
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

/* ===== 概念区: 大白话角色认知 + 场景决策 + 组合流程 ===== */
.guide-concepts { padding: 18px 20px; }
.concept-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); align-items: start; gap: 10px; margin-top: 14px; }
.concept {
  --tone: var(--primary);
  --tone-soft: color-mix(in srgb, var(--tone) 8%, var(--surface));
  display: flex; flex-direction: column; gap: 8px;
  min-width: 0; padding: 13px;
  border: 1px solid var(--border); border-top: 3px solid var(--tone); border-radius: 10px;
  background: linear-gradient(180deg, var(--tone-soft), var(--surface) 42%);
}
.concept-rag { --tone: #2563eb; }
.concept-skill { --tone: #16a34a; }
.concept-plugin { --tone: #ea580c; }
.concept-mcp { --tone: #7c3aed; }
.concept-head { display: flex; align-items: center; gap: 7px; color: var(--ink-900); }
.cc-ic { font-size: 19px; line-height: 1; }
.cc-title { display: flex; flex-direction: column; gap: 1px; min-width: 0; }
.cc-title b { font-size: 13px; line-height: 1.35; }
.cc-tag {
  font-family: var(--font-mono); font-size: 9.5px; font-weight: 700;
  letter-spacing: .06em; color: var(--tone);
}
.cc-role {
  margin-left: auto; padding: 2px 6px; border-radius: 999px;
  background: var(--tone-soft); color: var(--tone);
  font-size: 10px; font-weight: 700; white-space: nowrap;
}
.cc-analogy {
  display: flex; flex-direction: column; gap: 2px;
  padding: 8px 9px; border-radius: 8px;
  background: var(--tone-soft); color: var(--tone);
}
.cc-analogy span { font-size: 10px; font-weight: 600; opacity: .85; }
.cc-analogy strong { font-size: 14px; line-height: 1.4; }
.cc-def { margin: 0; color: var(--ink-700); font-size: 12px; line-height: 1.65; }
.cc-when { color: var(--ink-500); font-size: 11.5px; line-height: 1.65; }
.cc-lb {
  display: inline-block; margin-right: 6px; padding: 1px 6px;
  border-radius: 5px;
  background: color-mix(in srgb, var(--tone) 10%, transparent);
  color: var(--tone); font-size: 10.5px; font-weight: 700;
}
.cc-flow { display: flex; flex-wrap: wrap; align-items: center; gap: 4px; }
.cc-step {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 2px 6px;
  border: 1px solid color-mix(in srgb, var(--tone) 18%, var(--border)); border-radius: 6px;
  background: var(--surface); color: var(--ink-700); font-size: 10.5px;
  white-space: nowrap;
}
.cc-step i {
  font-style: normal; font-size: 9.5px; font-weight: 700;
  color: var(--tone);
}
.cc-more {
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  padding: 5px 1px; border: 0; border-bottom: 1px solid var(--border);
  background: transparent; color: var(--tone); font-size: 11.5px; font-weight: 600;
  font-family: inherit; cursor: pointer;
}
.cc-more:hover { color: var(--ink-900); }
.cc-more span { display: inline-block; transition: transform .15s ease; }
.cc-more span.turned { transform: rotate(180deg); }
.cc-detail { padding: 8px 10px; border-radius: 8px; background: var(--surface-soft); }
.cc-detail-row { padding: 5px 0; border-top: 1px solid var(--border); font-size: 11px; line-height: 1.6; }
.cc-detail-row:first-child { border-top: 0; padding-top: 0; }
.cc-detail-row:last-child { padding-bottom: 0; }
.cc-detail-row b { display: block; margin-bottom: 2px; color: var(--tone); font-size: 10.5px; }
.cc-detail-row span { color: var(--ink-500); }
.cc-example {
  margin-top: 8px; padding: 8px;
  border: 1px solid color-mix(in srgb, var(--tone) 20%, var(--border)); border-radius: 7px;
  background: var(--tone-soft);
}
.cc-example-title { margin-bottom: 5px; color: var(--tone); font-size: 10.5px; font-weight: 700; }
.cc-example-row { padding: 4px 0; border-top: 1px solid color-mix(in srgb, var(--tone) 10%, var(--border)); font-size: 10.5px; line-height: 1.6; }
.cc-example-row:first-of-type { border-top: 0; padding-top: 0; }
.cc-example-row b { display: block; margin-bottom: 1px; color: var(--tone); font-size: 10px; }
.cc-example-row span { color: var(--ink-700); overflow-wrap: anywhere; }
.cc-go { margin-top: auto; color: var(--tone); font-size: 11.5px; font-weight: 700; text-decoration: none; }
.cc-go:hover { text-decoration: underline; }

.pick { margin-top: 16px; padding-top: 14px; border-top: 1px solid var(--border); }
.pick-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.pick-h { color: var(--ink-900); font-size: 13.5px; font-weight: 700; }
.pick-head p { margin: 3px 0 0; color: var(--ink-500); font-size: 11.5px; }
.pick-badge {
  flex-shrink: 0; padding: 3px 8px; border: 1px solid var(--border); border-radius: 999px;
  background: var(--surface); color: var(--ink-500); font-size: 10.5px;
}
.pick-rule {
  display: flex; flex-wrap: wrap; align-items: center; gap: 4px 7px;
  margin-top: 9px; padding: 7px 10px;
  border: 1px dashed color-mix(in srgb, var(--primary) 28%, var(--border)); border-radius: 8px;
  background: color-mix(in srgb, var(--primary) 3%, var(--surface));
  color: var(--ink-500); font-size: 11px;
}
.pick-rule b { margin-right: 2px; color: var(--primary); font-size: 11.5px; }
.pick-rule i { color: var(--border); font-style: normal; }
.pick-list { list-style: none; margin: 9px 0 0; padding: 0; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 7px; }
.pick-list li {
  --pick-color: var(--primary);
  display: grid; grid-template-columns: minmax(0, 1fr) 24px auto; align-items: center; gap: 2px 6px;
  padding: 8px 11px; border: 1px solid var(--border); border-left: 3px solid var(--pick-color); border-radius: 8px;
  background: var(--surface); color: var(--ink-500); font-size: 12px;
}
.pick-list li:last-child { grid-column: 1 / -1; }
.pick-rag { --pick-color: #2563eb; }
.pick-skill { --pick-color: #16a34a; }
.pick-plugin { --pick-color: #ea580c; }
.pick-mcp { --pick-color: #7c3aed; }
.pick-combo { --pick-color: var(--primary); }
.pk-goal { color: var(--ink-700); }
.pk-arrow { color: var(--pick-color); font-size: 16px; text-align: center; }
.pk-use { color: var(--pick-color); font-weight: 700; }
.pick-note { grid-column: 1 / -1; color: var(--ink-500); font-size: 10.5px; line-height: 1.5; }

/* 组合场景: 从提问到输出, 四个能力各自完成一层 */
.compose {
  margin-top: 16px; padding: 13px 14px;
  border: 1px dashed color-mix(in srgb, var(--primary) 32%, var(--border)); border-radius: 10px;
  background: color-mix(in srgb, var(--primary) 4%, transparent);
}
.compose-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; }
.compose-h { color: var(--ink-900); font-size: 13.5px; font-weight: 700; }
.compose-badge {
  flex-shrink: 0; padding: 3px 8px; border: 1px solid color-mix(in srgb, var(--primary) 28%, var(--border)); border-radius: 999px;
  background: var(--surface); color: var(--primary); font-size: 10.5px;
}
.compose-task { margin: 4px 0 10px; color: var(--ink-500); font-size: 11.5px; line-height: 1.6; }
.cp-shell {
  padding: 8px; border: 1px solid color-mix(in srgb, #ea580c 30%, var(--border)); border-radius: 9px;
  background: var(--surface);
}
.cp-shell-head {
  display: flex; flex-wrap: wrap; align-items: center; gap: 4px 7px;
  padding: 6px 8px; border-radius: 7px;
  background: color-mix(in srgb, #ea580c 6%, var(--surface));
  color: var(--ink-500); font-size: 10.5px; line-height: 1.5;
}
.cp-shell-tag { padding: 1px 6px; border-radius: 5px; background: #ffedd5; color: #c2410c; font-weight: 700; }
.compose-flow { display: flex; align-items: stretch; gap: 6px; overflow-x: auto; margin-top: 8px; padding-bottom: 4px; }
.cp-node {
  flex: 1 0 122px; min-width: 0; display: flex; flex-direction: column; gap: 3px;
  padding: 8px; border: 1px solid var(--border); border-radius: 8px;
  background: var(--surface); color: var(--ink-500); font-size: 10.5px; line-height: 1.45;
}
.cp-node > span:first-child { font-size: 9.5px; font-weight: 600; color: var(--ink-500); }
.cp-node b { color: var(--ink-900); font-size: 11.5px; }
.cp-node small { color: var(--ink-500); font-size: 10px; }
.cp-io { flex: 0 0 132px; background: var(--surface-soft); }
.cp-result { border-color: color-mix(in srgb, var(--ok, #16a34a) 35%, var(--border)); background: color-mix(in srgb, var(--ok, #16a34a) 6%, var(--surface)); }
.cp-stage { border-top: 3px solid var(--tone); }
.cp-mcp { --tone: #7c3aed; }
.cp-rag { --tone: #2563eb; }
.cp-skill { --tone: #16a34a; }
.cp-verify { --tone: #0891b2; }
.cp-plugin { --tone: #ea580c; }
.cp-tag {
  align-self: flex-start; padding: 1px 5px; border-radius: 5px;
  font-size: 9.5px; font-weight: 700;
  background: color-mix(in srgb, var(--tone) 12%, transparent);
  color: var(--tone);
}
.cp-arrow { align-self: center; flex: 0 0 auto; color: var(--ink-500); font-size: 13px; opacity: .65; }
.cp-shell-foot {
  margin-top: 8px; padding-top: 7px; border-top: 1px dashed var(--border);
  color: var(--ink-500); font-size: 10.5px; line-height: 1.55;
}
.cp-shell-foot span { margin-right: 5px; color: #c2410c; font-weight: 700; }
.cp-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 9px; margin-top: 11px; }
.cp-checks, .cp-debugs { padding: 9px 10px; border: 1px solid var(--border); border-radius: 8px; background: var(--surface); }
.cp-sub-h { margin-bottom: 5px; color: var(--ink-900); font-size: 11.5px; font-weight: 700; }
.cp-check {
  display: grid; grid-template-columns: 40px minmax(0, 1fr); gap: 1px 6px;
  padding: 5px 0; border-top: 1px solid var(--border); font-size: 10.5px; line-height: 1.5;
}
.cp-check:first-of-type, .cp-debug:first-of-type { border-top: 0; }
.cp-check b { color: var(--primary); font-size: 10.5px; }
.cp-check span { color: var(--ink-700); }
.cp-check small { grid-column: 2; color: #b45309; font-size: 10px; }
.cp-debug {
  display: grid; grid-template-columns: 92px minmax(0, 1fr); gap: 6px;
  padding: 5px 0; border-top: 1px solid var(--border); font-size: 10.5px; line-height: 1.5;
}
.cp-debug b { color: var(--ink-700); }
.cp-debug span { color: var(--ink-500); }

.guide-section { display: flex; flex-direction: column; gap: 12px; }
.section-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 12px; }
.section-head h2 { margin: 0; color: var(--ink-900); font-size: 19px; }
.section-head p { margin: 4px 0 0; color: var(--ink-500); font-size: 12.5px; }
.section-head .cc-scope { margin-top: 6px; font-size: 11.5px; }
.section-count { color: var(--ink-500); font-family: var(--font-mono); font-size: 12px; }

.guide-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); align-items: start; gap: 11px; }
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

/* 卡片内展开式最短路径: 默认收起, 不打断扫卡 */
.gc-steps { margin: 0 15px; border-top: 1px dashed var(--border); }
.gc-steps-sum {
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  padding: 8px 0; color: var(--ink-500); font-size: 11.5px; font-weight: 600;
  list-style: none; cursor: pointer;
}
.gc-steps-sum::-webkit-details-marker { display: none; }
.gc-steps-sum::after {
  content: '⌄'; color: var(--primary); font-size: 12px;
  transition: transform .15s ease;
}
.gc-steps-sum:hover { color: var(--ink-900); }
.gc-steps[open] .gc-steps-sum::after { transform: rotate(180deg); }
.gc-steps-list { list-style: none; margin: 0; padding: 0 0 7px; display: flex; flex-direction: column; gap: 6px; }
.gc-step { display: flex; gap: 6px; color: var(--ink-500); font-size: 11px; line-height: 1.55; }
.gc-step i {
  flex: 0 0 16px; width: 16px; height: 16px;
  display: grid; place-items: center; border-radius: 50%;
  background: color-mix(in srgb, var(--primary) 10%, var(--surface));
  color: var(--primary); font-style: normal; font-size: 9.5px; font-weight: 700;
}
.gc-done {
  display: flex; flex-direction: column; gap: 2px;
  margin-bottom: 10px; padding: 7px 8px; border-radius: 6px;
  background: #f0fdf4; color: #166534; font-size: 10.5px; line-height: 1.5;
}
.gc-done b { color: #15803d; font-size: 10.5px; }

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

.quick-feedback {
  display: flex; align-items: center; justify-content: space-between; gap: 16px;
  padding: 14px 18px;
}
.qf-copy { display: flex; flex-direction: column; gap: 3px; }
.qf-copy b { color: var(--ink-900); font-size: 13px; }
.qf-copy span { color: var(--ink-500); font-size: 11.5px; }
.quick-fb-btn {
  flex-shrink: 0; padding: 7px 12px;
  border: 1px solid color-mix(in srgb, var(--primary) 28%, var(--border)); border-radius: 7px;
  background: color-mix(in srgb, var(--primary) 6%, var(--surface));
  color: var(--primary); font-size: 12px; font-weight: 700;
  font-family: inherit; cursor: pointer;
  transition: background .15s ease, border-color .15s ease;
}
.quick-fb-btn:hover {
  border-color: var(--primary);
  background: color-mix(in srgb, var(--primary) 10%, var(--surface));
}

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

@media (min-width: 621px) {
  .concept-head { min-height: 51px; }
  .cc-when { min-height: 57px; }
}
@media (min-width: 981px) and (max-width: 1100px) {
  .compose-flow { gap: 4px; }
  .compose-flow .cp-node { flex-basis: 96px; }
  .compose-flow .cp-io { flex: 0 0 108px; }
}
@media (max-width: 980px) {
  .guide-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .concept-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .compose-flow { flex-direction: column; overflow-x: visible; }
  .compose-flow .cp-node, .compose-flow .cp-io { flex: 1 1 auto; width: 100%; }
  .compose-flow .cp-arrow { transform: rotate(90deg); }
}
@media (max-width: 620px) {
  .guide-grid { grid-template-columns: 1fr; }
  .concept-grid { grid-template-columns: 1fr; }
  .pick-head { align-items: flex-start; }
  .pick-badge { display: none; }
  .pick-list { grid-template-columns: 1fr; }
  .pick-list li:last-child { grid-column: auto; }
  .compose-flow { padding-bottom: 8px; }
  .cp-grid { grid-template-columns: 1fr; }
  .quick-feedback { flex-direction: column; align-items: flex-start; }
  .quick-fb-btn { width: 100%; }
  .fb-mask { padding: 12px; }
  .fb-panel { padding: 16px; }
  .fb-actions { flex-direction: column; align-items: stretch; gap: 8px; }
  .fb-btns { width: 100%; }
  .fb-copy, .fb-submit { flex: 1; }
}
</style>