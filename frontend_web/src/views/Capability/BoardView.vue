<template>
  <div class="cr">
    <!-- 顶栏: 能力详情统一外壳 (返回工作台 + icon + 名称/角色/状态 + 时间窗/刷新) -->
    <CapabilityShell
      name="代码检视"
      icon="🧬"
      kind="board"
      status="stable"
      version="v0.2.0"
      category="auto-code">
      <template #actions>
      <div class="hd-r">
        <select v-model="windowSel" class="win-sel" @change="reload">
          <option value="all">全部时间</option>
          <option value="7d">近 7 天</option>
          <option value="30d">近 30 天</option>
          <option value="custom">自定义…</option>
        </select>
        <input v-if="windowSel === 'custom'" v-model.number="customDays" type="number" min="1" max="365" class="win-custom" @change="reload" title="自定义天数 (1-365)" />
        <span class="last-updated" :title="`刷新时间: ${lastUpdatedLabel}`">{{ lastUpdatedRel }} · 更新</span>
        <label class="auto-ref" :title="autoRefresh ? '点击暂停自动刷新' : '点击开启自动刷新 (每 30s)'">
          <input type="checkbox" v-model="autoRefresh" />
          <span class="auto-label">自动</span>
          <span v-if="autoRefresh" class="auto-cd">{{ autoCountdown }}s</span>
        </label>
        <button class="reload" @click="reload" :disabled="loading">
          <span :class="{ spinning: loading }">↻</span> 刷新
        </button>
      </div>
      </template>
    </CapabilityShell>

    <!-- 评审失败 banner: 顶部醒目提示, 点击展开 inline failed MR list (不必滚到 MR 表) -->
    <div v-if="unackedFailedCount > 0" class="banner banner-err" :class="{ open: bannerOpen }" role="region" :aria-expanded="bannerOpen">
      <button class="banner-hd" type="button" @click="bannerOpen = !bannerOpen" :aria-controls="'failed-mr-list'">
        <span class="b-icon">{{ bannerOpen ? '▾' : '▸' }}</span>
        <span class="b-text">
          <b>{{ unackedFailedCount }}</b> 个 Merge Request 最近一次 ReviewAgent 评审失败
        </span>
        <span class="b-hint">{{ bannerOpen ? '收起' : '展开' }} {{ bannerOpen ? '' : '↓' }}</span>
      </button>
      <div v-show="bannerOpen" id="failed-mr-list" class="failed-mr-list">
        <!-- ⚠️ 表格套一层 .tbl-wrap (2026-10-30) ——
             以前表格直接躺在卡片里, 窄屏时列宽下限 (max-width/min-width) 撑出的
             min-content 宽度会**穿透卡片边框**, 还会把 .tm-main 顶出横向滚动条 -->
        <div class="tbl-wrap">
        <table class="tbl">
          <thead>
            <tr><th>MR</th><th>作者</th><th>分支</th><th class="r">失败命令</th><th class="r">错误</th><th class="r">操作</th></tr>
          </thead>
          <tbody>
            <tr v-for="m in unackedFailedMrs" :key="`${m.project_id}/${m.mr_id}`">
              <td>
                <a :href="m.url" target="_blank" rel="noopener" class="mr-link mono">!{{ m.mr_id }}</a>
              </td>
              <td>{{ m.author || '—' }}</td>
              <td class="mono branches">{{ m.source_branch || '—' }} → {{ m.target_branch || '—' }}</td>
              <td class="r"><span class="cmd-tag-s">{{ failRunOf(m)?.command || '—' }}</span></td>
              <td class="err-cell">
                <ErrorView v-if="failRunOf(m)?.error" :raw="failRunOf(m)?.error || ''" :inline-thresh="120" />
                <!-- error 为空时: 后端没传错误详情, 引导用户去时间线看 run 全量日志 -->
                <button v-else class="link-btn link-btn-s" type="button" title="查看该 MR 时间线, 查最近一次失败原因" @click="openTimeline(m)">查看时间线 →</button>
              </td>
              <td class="r"><button class="ack-btn" type="button" title="标记已读" @click="ackFailedMr(m.project_id, m.mr_id)">✕</button></td>
            </tr>
            <tr v-if="unackedFailedMrs.length === 0"><td colspan="6" class="empty">无</td></tr>
          </tbody>
        </table>
        </div>
        <div class="banner-foot">
          <button class="link-btn" type="button" @click="ackAllFailed">全部已读</button>
          <button class="link-btn" type="button" @click="scrollToMrTable">查看完整 MR 列表 ↓</button>
        </div>
      </div>
    </div>

    <!-- 未配置 / 连不上 提示 -->
    <div v-if="health && !health.configured" class="card warn-card">
      <div class="warn-ic">🧪</div>
      <div class="warn-body">
        <div class="warn-t">ReviewAgent 未配置</div>
        <div class="warn-d">admin 可在 <strong>设置 → 🧪 代码检视 V2 (ReviewAgent)</strong> 填 base_url + token.<br />
          例: <code>http://host.docker.internal:5050</code> · 默认无需 token.</div>
      </div>
    </div>
    <div v-else-if="loadError" class="card warn-card">
      <div class="warn-ic">⚠️</div>
      <div class="warn-body">
        <div class="warn-t">ReviewAgent 不可达</div>
        <div class="warn-d">{{ loadError }}<br />检查 base_url / 网络 / 容器状态.</div>
      </div>
    </div>

    <!-- 概览卡片: 4 大块 -->
    <div v-if="overview" class="stats">
      <div class="stat">
        <div class="num">{{ overview.mrs?.total ?? 0 }}</div>
        <div class="lbl">MR</div>
        <div class="sub" :title="mrSubHint">合并 {{ overview.mrs?.merged ?? 0 }} · 开放 {{ overview.mrs?.open ?? 0 }} · 关闭 {{ overview.mrs?.closed ?? 0 }}</div>
      </div>
      <div class="stat">
        <div class="num">{{ overview.suggestions?.total ?? 0 }}</div>
        <div class="lbl">建议</div>
        <div class="sub" :title="sugSubHint">
          采纳 {{ overview.suggestions?.applied ?? 0 }} · 忽略 {{ overview.suggestions?.dismissed ?? 0 }}<span
            v-if="(overview.suggestions?.resolved ?? 0) > 0"
            class="sub-tip"
            :title="resolvedHint">· 已关闭 {{ overview.suggestions?.resolved ?? 0 }}</span>
        </div>
      </div>
      <div class="stat highlight">
        <div class="num">{{ fmtPct(overview.suggestions?.adoption_rate) }}</div>
        <div class="lbl">建议采纳率</div>
        <div class="sub" :title="adoptionSubHint">
          采纳 {{ fmtPct(overview.suggestions?.adoption_rate) }} ·
          忽略 <span :class="dismissSubCls">{{ fmtPct(overview.suggestions?.dismissal_rate) }}</span>
        </div>
      </div>
      <div class="stat">
        <div class="num">{{ fmtPct(overview.runs?.success_rate) }}</div>
        <div class="lbl">运行成功率</div>
        <div class="sub" :title="runsSubHint">
          {{ effectiveRunCount }} 次 · 失败 {{ overview.runs?.failed ?? 0 }}
        </div>
      </div>
      <!-- 周报卡: 取代原 Token 用量. 点击展开抽屉看完整 telemetry / merged_mrs / repo_scan + LLM 综述
           ⚠️ 2026-10-30: 以前是 div @click —— tabIndex = -1, role = null,
           键盘用户**永远打不开周报** (Tab 键到不了). 现在补 role/tabindex
           + 回车/空格触发, 跟原生 button 行为一致. -->
      <div class="stat stat-link" role="button" tabindex="0"
           :class="{ 'stat-loading': wrLoading }"
           @click="openWeeklyReport"
           @keydown.enter.prevent="openWeeklyReport"
           @keydown.space.prevent="openWeeklyReport"
           :title="wrHint">
        <div class="num wr-num">
          <span v-if="wrLatest" class="wr-emoji">{{ wrLatest.report_emoji || '📊' }}</span>
          <span v-if="wrLatest" class="wr-label">{{ wrLatest.week_label }}</span>
          <span v-else class="wr-label">—</span>
          <span class="wr-arrow">›</span>
        </div>
        <div class="lbl">本周报</div>
        <div class="sub" :title="wrSubHint">
          <span v-if="wrLoading">加载中...</span>
          <span v-else-if="wrLatest?.sections?.telemetry?.data">
            {{ wrLatest.sections.telemetry.data.total }} 次 · 成功率 {{ wrLatestSuccessRate }}%<span
              v-if="wrLatest.sections.merged_mrs?.data?.merge_count != null"
              class="sub-tip"> · 合并 {{ wrLatest.sections.merged_mrs.data.merge_count }} MR</span>
          </span>
          <span v-else>暂无周报</span>
        </div>
      </div>
    </div>

    <!-- 严重等级分布: 全宽卡 -->
    <div class="card sev-card">
      <div class="card-hd sev-card-hd">
        <h2>🔥 严重等级分布</h2>
        <span class="sev-head-count">{{ severityBuckets.filter(b => (b.total || 0) > 0).length }} 桶 (有数据)</span>
        <span class="sev-head-legend" v-if="totalSuggestions > 0">
          <span class="sev-legend-item"><span class="legend-swatch seg-applied"></span>已采纳</span>
          <span class="sev-legend-item"><span class="legend-swatch seg-dismissed"></span>已忽略</span>
          <span class="sev-legend-item"><span class="legend-swatch seg-open"></span>待处理</span>
          <span class="sev-legend-item"><span class="legend-swatch seg-superseded"></span>已替代</span>
        </span>
        <span class="sev-head-summary" :title="`${totalSuggestions} 条建议总采纳率`">{{ fmtPct(severityAdoption) }} 整体采纳</span>
      </div>
      <div v-if="severityBuckets.length === 0" class="empty">暂无严重等级数据</div>
      <div v-else class="sev-body">
        <!-- legend: 颜色语义图例 (applied=绿 / dismissed=灰 / open=黄 / superseded=品牌色弱化)
             每个 severity 一行, 行内堆叠 state segment. 整张卡片直观表达:
             哪个 severity 采纳率低 + 哪个 severity 有 open 待处理 -->
        <div class="sev-rows-list" v-if="totalSuggestions > 0">
          <div v-for="b in SEV_ORDER" :key="b" class="sev-row-line"
               :class="sevCls(b)"
               v-show="(sevBucket(b)?.total || 0) > 0">
            <div class="sev-row-hd">
              <span class="sev-row-name"><span class="sev-legend-dot" :class="sevCls(b)"></span>{{ sevLabel(b) }}</span>
              <span class="sev-row-meta">
                <span class="sev-row-total">{{ sevBucket(b)?.total }} 条</span>
                <span class="sev-row-rate" :title="`采纳率`">{{ fmtPct(sevBucket(b)?.adoption_rate) }}</span>
              </span>
            </div>
            <div class="sev-row-bar">
              <div class="seg seg-applied"   :style="{ flex: sevBucket(b)?.applied || 0 }"   :title="`已采纳 ${sevBucket(b)?.applied || 0}`">{{ (sevBucket(b)?.applied || 0) > 0 ? sevBucket(b)?.applied : '' }}</div>
              <div class="seg seg-dismissed" :style="{ flex: sevBucket(b)?.dismissed || 0 }" :title="`已忽略 ${sevBucket(b)?.dismissed || 0}`">{{ (sevBucket(b)?.dismissed || 0) > 0 ? sevBucket(b)?.dismissed : '' }}</div>
              <div class="seg seg-open"      :style="{ flex: sevBucket(b)?.open || 0 }"      :title="`待处理 ${sevBucket(b)?.open || 0}`">{{ (sevBucket(b)?.open || 0) > 0 ? sevBucket(b)?.open : '' }}</div>
              <div class="seg seg-superseded" :style="{ flex: sevBucket(b)?.superseded || 0 }" :title="`已替代 ${sevBucket(b)?.superseded || 0}`">{{ (sevBucket(b)?.superseded || 0) > 0 ? sevBucket(b)?.superseded : '' }}</div>
            </div>
          </div>
        </div>
        <div v-else class="empty">暂无建议数据</div>
        <!-- 详情表 (4 列紧凑: 总 / 采纳 / 忽略 / 待处理; 替代超10条也看不常见, 折叠到 tooltip) -->
        <!-- (详情表删除 — 上方行级 bar 已表达全部字段: 总数 / 采纳数 / 忽略数 / 待处理数 / 整体采纳率 / segment 内数字) -->
      </div>
    </div>

    <!-- 三卡组合: 规则(被忽略 + 命中) 左列纵向聚合, 作者 右列跨 2 行独占 -->
    <div v-if="overview" class="cluster-grid">
      <!-- 被忽略的规则 (按 reason 汇总, 来自 ReviewAgent /dismissals/by-rule) -->
      <div class="card card-dismiss">
      <div class="card-hd">
        <h2>✗ 近期被忽略的规则</h2>
        <span class="cnt">{{ dismissalsByRule.length }} 条 · {{ totalDismissals }} 次忽略</span>
      </div>
      <div v-if="dismissalsByRule.length === 0" class="empty">近 {{ sinceLabel }} 无人忽略建议</div>
      <!-- ⚠️ v-else 挪到包裹层上 —— 表格得在 .tbl-wrap 里才有横向滚动 -->
      <div v-else class="tbl-wrap">
      <table class="tbl reason-tbl">
        <thead>
          <tr>
            <th><button class="sort-btn" @click="setDismissSort('key')">规则 <span class="sort-marker">{{ dismissSortKey === 'key' ? (dismissSortAsc ? '▲' : '▼') : '⇅' }}</span></button></th>
            <th class="r"><button class="sort-btn" @click="setDismissSort('count')">次数 <span class="sort-marker">{{ dismissSortKey === 'count' ? (dismissSortAsc ? '▲' : '▼') : '⇅' }}</span></button></th>
            <th>原因分布</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in dismissalsSorted.slice(0, 10)" :key="r.rule_key">
            <td class="mono cell-k" :title="r.rule_key">{{ r.rule_key }}</td>
            <td class="r mono cell-n" :class="{ 'cell-n-hot': r.dismissal_count >= 5 }">{{ r.dismissal_count }}</td>
            <td class="cell-r">
              <!-- 合并后的 reasons (按 label 去重) → 紧凑 pill, 完整原文走 title hover.
                   > 5 个时前 4 展示, 余下进 +N 折叠 (避免单行过高) -->
              <div class="reason-wrap">
                <template v-for="(rv, i) in (reasonsByRule[r.rule_key] || [])" :key="rv.label + i">
                  <span v-if="(reasonsByRule[r.rule_key] || []).length <= 5 || i < 4"
                        class="reason-pill" :title="rv.full"
                        :class="reasonPillCls(rv.label)">
                    <span class="reason-label">{{ rv.label }}</span><b>&times;{{ rv.count }}</b>
                  </span>
                </template>
                <details v-if="(reasonsByRule[r.rule_key] || []).length > 5" class="reason-more-wrap">
                  <summary class="reason-more">+{{ (reasonsByRule[r.rule_key] || []).length - 4 }}</summary>
                  <div class="reason-extra">
                    <span v-for="(rv, i) in (reasonsByRule[r.rule_key] || []).slice(4)" :key="'x' + rv.label + i"
                          class="reason-pill" :title="rv.full"
                          :class="reasonPillCls(rv.label)">
                      <span class="reason-label">{{ rv.label }}</span><b>&times;{{ rv.count }}</b>
                    </span>
                  </div>
                </details>
                <span v-if="!(reasonsByRule[r.rule_key] || []).length" class="reason-empty">—</span>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
      </div>
    </div>

      <!-- 规则柱图 (横向 bar, 纯 CSS) -->
      <div class="card card-rules">
        <div class="card-hd">
          <h2>📐 规则命中</h2>
          <span class="cnt" :title="`原始规则键 ${rules.length} 个, 聚类后 ${rulesSorted.length} 条`">
            {{ rulesSorted.length }} 条
          </span>
          <!-- 2026-11-25: 之前只渲染 Top 10, 但标题写「N 条」→ 其余全看不到.
               现在: 默认 Top 10 + 「显示全部」+ 搜索框. -->
          <input v-if="rulesAllOpen || ruleSearch" class="rule-search"
                 :value="ruleSearch" placeholder="搜规则名…"
                 @input="ruleSearch = ($event.target as HTMLInputElement).value" />
          <button v-if="rulesSorted.length > rulesTopLimit" class="rule-toggle"
                  type="button" @click="rulesAllOpen = !rulesAllOpen">
            {{ rulesAllOpen ? '收起' : `显示全部 ${rulesSorted.length} 条` }}
          </button>
        </div>
        <div v-if="rules.length === 0" class="empty">暂无规则命中记录</div>
        <div v-else-if="rulesFiltered.length === 0" class="empty">
          没有匹配「{{ ruleSearch }}」的规则
        </div>
        <div v-else class="rules">
          <div v-for="r in rulesVisible" :key="r.rule_key" class="rule-row">
            <div class="rule-k" :title="r.rule_key">
              {{ r.rule_key }}
              <!-- 聚类说明: 这一行合并了多少个原始规则键 -->
              <span v-if="(r as any).sources > 1" class="rule-merged"
                    :title="`这一类合并了 ${(r as any).sources} 个规则键`">
                +{{ (r as any).sources - 1 }}
              </span>
            </div>
            <div class="rule-bar">
              <div class="bar-fill" :style="{ width: rulePct(r) + '%' }"></div>
            </div>
            <div class="rule-n mono" :title="`规则被引用 ${ruleCited(r)} 次`">{{ ruleCited(r) }}<span class="unit"> 次</span></div>
            <div class="rule-ap mono" :class="ruleAdoptedClass(r)" :title="ruleAdoptedTitle(r)">
              <span class="ap">{{ ruleAdoptedLabel(r) }}</span>
              <span v-if="r.dismissal_rate != null" class="dp" :title="`忽略率 ${fmtPct(r.dismissal_rate)}`">· {{ fmtPct(r.dismissal_rate) }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 作者表 (右侧跨 2 行) -->
      <div class="card card-author">
        <div class="card-hd">
          <h2>👤 作者分布</h2>
          <span class="cnt">{{ authors.length }} 人</span>
        </div>
        <div v-if="authors.length === 0" class="empty">暂无作者数据</div>
        <!-- ⚠️ v-else 挪到包裹层上 —— 表格得在 .tbl-wrap 里才有横向滚动 -->
        <div v-else class="tbl-wrap">
        <table class="tbl">
          <thead>
            <tr><th>作者</th><th class="r">MR</th><th class="r">建议</th><th class="r">采纳率</th><th>命令分布</th></tr>
          </thead>
          <tbody>
            <tr v-for="a in authors" :key="a.author">
              <td>{{ a.author }}</td>
              <td class="r mono">{{ a.mr_count ?? 0 }}</td>
              <td class="r mono">{{ a.suggestion_total ?? 0 }}</td>
              <td class="r mono">{{ fmtPct(a.adoption_rate) }}</td>
              <td class="cmds">
                <span v-for="(v, k) in (a.runs_by_command || {})" :key="k" class="cmd-tag">
                  {{ k }} <span class="mono">{{ v.total }}</span>
                </span>
              </td>
            </tr>
          </tbody>
        </table>
        </div>
      </div>
    </div>

    <!-- MR 列表 -->
    <div class="card">
      <div class="card-hd">
        <h2>📋 Merge Request</h2>
        <div class="mr-tools">
          <input v-model="mrSearch" class="mr-search" placeholder="🔍 搜索 MR / 作者 / 分支 / 标题" />
          <select v-model="mrStateFilter" class="mr-state-sel" title="按状态过滤">
            <option value="">全部状态</option>
            <option value="opened">开启</option>
            <option value="merged">已合并</option>
            <option value="closed">已关闭</option>
          </select>
          <span class="cnt">{{ mrCntLabel }}</span>
        </div>
      </div>
      <div v-if="loading && mrs.length === 0" class="loading">加载中...</div>
      <div v-else-if="mrs.length === 0" class="empty">暂无 MR 记录</div>
      <div v-else-if="filteredMrs.length === 0" class="empty">无匹配 (当前页 {{ mrs.length }} 条被过滤)</div>
      <!-- ⚠️ v-else 挪到包裹层上 —— 表格得在 .tbl-wrap 里才有横向滚动 -->
      <div v-else class="tbl-wrap">
      <table class="tbl mr-tbl">
        <thead>
          <tr>
            <th>MR</th><th>作者</th><th>源 → 目标</th><th>建议</th><th>状态</th><th>开启</th><th>最后活动</th><th class="r">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="m in filteredMrs" :key="`${m.project_id}/${m.mr_id}`"
              :class="{ merged: m.state === 'merged' || m.state === 'closed', 'run-failed': !!failRunOf(m) }">
            <td>
              <div class="mr-t">
                <a :href="m.url" target="_blank" rel="noopener" class="mr-link">!{{ m.mr_id }}</a>
                <div class="mr-title" :title="m.title">{{ m.title || '—' }}</div>
              </div>
            </td>
            <td>{{ m.author || '—' }}</td>
            <td class="mono branches">{{ m.source_branch || '—' }} → {{ m.target_branch || '—' }}</td>
            <td class="mr-sug-cell">
              <div v-if="m.suggestion_counts" class="mr-sug">
                <div class="ms-total">
                  <span class="ms-n">{{ m.suggestion_counts.total ?? 0 }}</span>
                  <span class="ms-k">建议</span>
                </div>
                <div class="ms-line">
                  <span class="ms-ok" :title="'已采纳 ' + ((m.suggestion_counts && m.suggestion_counts.applied) || 0)">✓ {{ m.suggestion_counts.applied ?? 0 }}</span>
                  <span class="ms-dismissed" :title="'已忽略 ' + ((m.suggestion_counts && m.suggestion_counts.dismissed) || 0)">✗ {{ m.suggestion_counts.dismissed ?? 0 }}</span>
                  <span class="ms-open" :title="'待处理 ' + ((m.suggestion_counts && m.suggestion_counts.open) || 0)">⏵ {{ m.suggestion_counts.open ?? 0 }}</span>
                </div>
              </div>
              <span v-else class="ms-empty">—</span>
            </td>
            <td>
              <span class="badge" :class="stateCls(m.state)">{{ stateLabel(m.state) }}</span>
            </td>
            <td class="mono">{{ fmtIso(m.opened_at) }}</td>
            <td class="mono">
              <span :title="m.last_review_at ? `最后评审: ${fmtIso(m.last_review_at)}\n(精确最后活动 = MAX review/adopt/dismiss)` : '未检视'">
                {{ fmtIso(m.last_activity_at || m.last_seen_at) }}
              </span>
            </td>
            <td class="r">
              <button class="link-btn"
                      :class="{ 'link-btn-err': !!failRunOf(m) }"
                      :title="mrLastRunTitle(m)"
                      @click="openTimeline(m)"
                      :disabled="tlLoading === `${m.project_id}/${m.mr_id}`">
                <span v-if="failRunOf(m)" class="btn-warn">⚠</span>查看时间线
              </button>
            </td>
          </tr>
        </tbody>
      </table>
      </div>
      <!-- MR 列表分页: 每页大小可调 (10/20/50/100), 显示范围 + 上/下/末页.
           后端 limit 上限 200, 故 pageSize 最大给 100 (超出会被后端 422). -->
      <div v-if="mrTotal > 0" class="mr-pager">
        <div class="pg-l">
          <span class="pg-info">{{ mrRangeLabel }}</span>
          <label class="pg-size">
            每页
            <select v-model.number="mrPageSize" class="pg-sel" @change="onMrPageSizeChange">
              <option :value="10">10</option>
              <option :value="20">20</option>
              <option :value="50">50</option>
              <option :value="100">100</option>
            </select>
            条
          </label>
        </div>
        <div class="pg-r">
          <button class="pg-btn" :disabled="mrPage <= 1 || loading" @click="gotoMrPage(1)" title="首页">«</button>
          <button class="pg-btn" :disabled="mrPage <= 1 || loading" @click="gotoMrPage(mrPage - 1)" title="上一页">‹</button>
          <span class="pg-cur">第 {{ mrPage }} / {{ mrTotalPages }} 页</span>
          <button class="pg-btn" :disabled="mrPage >= mrTotalPages || loading" @click="gotoMrPage(mrPage + 1)" title="下一页">›</button>
          <button class="pg-btn" :disabled="mrPage >= mrTotalPages || loading" @click="gotoMrPage(mrTotalPages)" title="末页">»</button>
        </div>
      </div>
    </div>

    <!-- 时间线抽屉 -->
    <!-- ⚠️ size 用 min(860px, 94vw) —— 写死像素时, 375px 视口下抽屉
         left = -265px, 连标题都在屏幕外, 整个抽屉没法用 -->
    <el-drawer v-model="tlOpen" :title="tlTitle" size="min(860px, 94vw)" direction="rtl">
      <template v-if="timeline">
        <!-- MR 健康摘要: 应用率 + 4 stat mini -->
        <div class="dt-health">
          <div v-if="timelineRunsTokensTotal > 0" class="dt-h-tokens" :title="`本次 MR 累计 token = 各 run 字段求和`">
            💎 本次 MR 累计 <b>{{ fmtTokens(timelineRunsTokensTotal) }}</b> token
            <span v-if="timelineRunsTokensTotalByCmd.length" class="sub-tip">
              (<span v-for="(t, idx) in timelineRunsTokensTotalByCmd" :key="t.cmd">{{ t.cmd }} {{ fmtTokens(t.tokens) }}<span v-if="idx < timelineRunsTokensTotalByCmd.length - 1"> · </span></span>)
            </span>
          </div>
          <div v-if="timeline.suggestions?.length" class="dt-h-bar" :title="tlHealthTitle">
            <div class="dt-h-seg dt-h-applied" :style="{ flex: tlApplied }" :title="tlSegTitle('已采纳', tlApplied)"></div>
            <div class="dt-h-seg dt-h-dismissed" :style="{ flex: tlDismissed }" :title="tlSegTitle('已忽略', tlDismissed)"></div>
            <div v-if="tlResolved" class="dt-h-seg dt-h-resolved" :style="{ flex: tlResolved }" :title="tlSegTitle('已关闭', tlResolved)"></div>
            <div class="dt-h-seg dt-h-open" :style="{ flex: tlOpenCount }" :title="tlSegTitle('待处理', tlOpenCount)"></div>
            <div class="dt-h-seg dt-h-superseded" :style="{ flex: tlSuperseded }" :title="tlSegTitle('已替代', tlSuperseded)"></div>
            <!-- 剩余空间用 placeholder 段填满, 视觉上不让"白色"surface 透出, 改成细斜纹 + 透明色 -->
            <div v-if="tlBarRemainder > 0" class="dt-h-seg dt-h-placeholder" :style="{ flex: tlBarRemainder }" :title="`其它/未分类 ${tlBarRemainder}`"></div>
          </div>
          <div class="dt-h-mini">
            <span class="dt-h-stat"><b>{{ tlTotal }}</b><span>建议</span></span>
            <span class="dt-h-stat ok"><b>{{ tlApplied }}</b><span>采纳</span></span>
            <span class="dt-h-stat mute"><b>{{ tlDismissed }}</b><span>忽略</span></span>
            <span v-if="tlResolved" class="dt-h-stat mute"><b>{{ tlResolved }}</b><span>已关闭</span></span>
            <span class="dt-h-stat" :class="{ 'dt-h-warn': tlOpenCount > 0 }"><b>{{ tlOpenCount }}</b><span>待处理</span></span>
            <span v-if="timeline.runs?.length" class="dt-h-stat last-run" :class="{ bad: tlLastRun?.status === 'failed' }">
              <span class="run-dot"></span>{{ tlLastRun?.command }} · {{ tlLastRun?.status }}
            </span>
          </div>
        </div>

        <!-- MR 元信息 -->
        <div class="dt">
          <div class="dt-row"><span class="dt-k">ID</span><span class="dt-v mono">!{{ timeline.mr?.mr_id }} · {{ timeline.mr?.project_id }}</span></div>
          <div class="dt-row"><span class="dt-k">作者</span><span class="dt-v">{{ timeline.mr?.author || '—' }}</span></div>
          <div class="dt-row"><span class="dt-k">分支</span><span class="dt-v mono">{{ timeline.mr?.source_branch }} → {{ timeline.mr?.target_branch }}</span></div>
          <div class="dt-row"><span class="dt-k">状态</span><span class="dt-v"><span class="badge" :class="stateCls(timeline.mr?.state)">{{ stateLabel(timeline.mr?.state) }}</span></span></div>
          <div class="dt-row" v-if="timeline.current_llm_provider || timeline.last_llm_provider">
            <span class="dt-k">LLM</span>
            <span class="dt-v">
              <span class="llm-pill" :title="llmProviderTitle">{{ llmProviderIcon(timeline.current_llm_provider) }} {{ timeline.current_llm_provider || '—' }}</span>
              <span v-if="llmProviderSwitched" class="llm-last" :title="`最近一次 run 用的 provider: ${timeline.last_llm_provider}`">↳ was: {{ timeline.last_llm_provider }}</span>
            </span>
          </div>
          <div class="dt-row"><span class="dt-k">开启</span><span class="dt-v mono">{{ fmtIso(timeline.mr?.opened_at) }}</span></div>
          <div v-if="timeline.mr?.merged_at" class="dt-row"><span class="dt-k">合并</span><span class="dt-v mono">{{ fmtIso(timeline.mr?.merged_at) }}</span></div>
        </div>

        <!-- 运行历史 -->
        <div class="dt-sep">运行历史 ({{ timeline.runs?.length || 0 }})</div>
        <div v-if="!timeline.runs?.length" class="empty sm">无</div>
        <div v-else class="runs">
          <div v-for="r in timeline.runs" :key="r.run_id" class="run-row">
            <span class="cmd-tag">{{ r.command }}</span>
            <span class="badge" :class="runCls(r.status)">{{ r.status }}</span>
            <span class="mono small">{{ fmtIso(r.started_at) }}</span>
            <span class="mono small">{{ fmtMs(r.duration_ms) }}</span>
            <span v-if="r.model" class="mono small model" :title="`模型: ${r.model}`">{{ r.model }}</span>
            <span v-if="r.llm_provider" class="llm-chip mono small" :title="`LLM provider: ${r.llm_provider}`">{{ llmProviderIcon(r.llm_provider) }} {{ r.llm_provider }}</span>
            <span v-if="r.total_tokens != null && r.total_tokens > 0" class="mono small tokens" :title="`本次消耗 token: ${r.total_tokens}`">{{ r.total_tokens }} tok</span>
            <ErrorView v-if="r.error" :raw="r.error" class="run-err" />
            <button
              v-if="r.status === 'failed' && userStore.isLoggedIn"
              class="retry-btn"
              type="button"
              :disabled="retryingRunId === String(r.run_id)"
              title="按 MR 当前 HEAD 重新执行这条命令"
              @click="retryFailedRun(r)">重试</button>
          </div>
        </div>

        <!-- 建议列表 -->
        <div class="dt-sep">评审建议 ({{ timeline.suggestions?.length || 0 }})</div>
        <div v-if="!timeline.suggestions?.length" class="empty sm">无</div>
        <div v-else class="sugs">
          <div v-for="(s, idx) in timeline.suggestions" :key="s.id ?? idx" class="sug-row" :class="sugRowCls(s)">
            <div class="sug-l">
              <span class="badge sm" :class="sugCls(s)">{{ sugLabel(s) }}</span>
              <!-- 采纳来源角标: 独立一行, 在 [已采纳] 和 severity 之间垂直堆叠
                   auto dimmed 不抢戏, manual 蓝色高亮 -->
              <span v-if="s.state === 'applied' && sAdoptStatus(s)"
                    class="adopt-sub"
                    :class="`adopt-sub-${adoptKind(s) || 'auto'}`"
                    :title="`采纳来源: ${s.adoption_source_label || sAdoptStatus(s)}`">
                {{ sAdoptStatus(s) }}
              </span>
              <span v-if="s.state === 'applied' && headShaBehind(s)" class="adopt-stale" :title="`head_sha_posted ${truncSha(s.head_sha_posted)} → current ${truncSha(s.head_sha_current)}; 落后 ${s.behind_commits} 个 commit`">· 落后 {{ s.behind_commits }} commits</span>
              <span v-if="s.severity" class="badge sm sev-pill" :class="sevCls(s.severity)"
                    :title="sevTitleHint(s)">
                {{ sevIcon(s.severity) }} {{ sevLabel(s.severity) }}
              </span>
            </div>
            <div class="sug-body">
              <div class="sug-loc mono">{{ s.file || '?' }}:{{ s.line ?? '?' }}</div>
              <div class="sug-sum">{{ s.one_sentence_summary || s.label || '—' }}</div>
              <div v-if="s.rule_keys?.length" class="sug-rules">
                <code v-for="k in s.rule_keys" :key="k">{{ k }}</code>
              </div>
              <div v-if="s.state === 'dismissed' && s.dismissed_reason" class="sug-reason">
                <span class="sug-reason-k">忽略原因</span>
                <span v-if="isCommitSha(s.dismissed_reason)" class="sug-reason-auto" :title="`原始 reason: ${s.dismissed_reason}`">🤖 自动忽略 (因 commit 合并)</span>
                <span v-else>{{ s.dismissed_reason }}</span>
              </div>
              <!-- 手动采纳原因 (note 来自 action_events; auto 采纳的 commit 信息走 tooltip 不重复显示) -->
              <div v-if="s.state === 'applied' && adoptKind(s) === 'manual' && adoptNote(s)" class="sug-reason">
                <span class="sug-reason-k">采纳原因</span>
                <span>{{ adoptNote(s) }}</span>
              </div>
            </div>
          </div>
        </div>
      </template>
      <template v-else>
        <div class="loading">加载中...</div>
      </template>
    </el-drawer>

    <!-- 周报抽屉: 取代原 Token 卡. 展示 telemetry / merged_mrs / repo_scan 3 section + LLM 综述 -->
    <!-- ⚠️ size 用 min(900px, 94vw) —— 同上, 写死宽度在窄屏下抽屉整个跑到屏幕外 -->
    <el-drawer v-model="wrOpen" size="min(900px, 94vw)" direction="rtl">
      <template #header>
        <div class="wr-drawer-hd">
          <span class="wr-drawer-emoji">{{ weeklyReport?.report_emoji || '📊' }}</span>
          <span class="wr-drawer-title">{{ weeklyReport?.report_title || '周报' }} · {{ weeklyReport?.week_label || '' }}</span>
        </div>
      </template>
      <template v-if="weeklyReport">
        <div class="wr-meta mono">
          <span>时间窗: {{ weeklyReport.week_start }} ~ {{ weeklyReport.week_end }}</span>
          <span>生成: {{ weeklyReport.generated_at }}</span>
          <!-- 周选择器 (2026-11-25): 支持查看历史周报 -->
          <label class="wr-week">
            <span class="wr-week-lbl">周报</span>
            <select class="wr-week-sel" :value="wrSelectedName" :disabled="wrLoadingWeek"
                    @change="selectWeeklyReport(($event.target as HTMLSelectElement).value)">
              <option v-for="w in wrList" :key="w.name" :value="w.name">
                {{ wrWeekLabel(w) }}
              </option>
            </select>
            <span v-if="wrLoadingWeek" class="wr-week-load">加载中…</span>
          </label>
        </div>

        <!-- Section 1: telemetry -->
        <div v-if="weeklyReport.sections?.telemetry?.data" class="wr-section">
          <h3>运行统计</h3>
          <div class="wr-stats">
            <div class="wr-stat"><div class="wr-stat-num">{{ weeklyReport.sections.telemetry.data.total }}</div><div class="wr-stat-k">总运行</div></div>
            <div class="wr-stat ok"><div class="wr-stat-num">{{ weeklyReport.sections.telemetry.data.success }}</div><div class="wr-stat-k">成功</div></div>
            <div class="wr-stat err"><div class="wr-stat-num">{{ weeklyReport.sections.telemetry.data.failed }}</div><div class="wr-stat-k">失败</div></div>
            <div class="wr-stat mute"><div class="wr-stat-num">{{ weeklyReport.sections.telemetry.data.skipped }}</div><div class="wr-stat-k">跳过</div></div>
            <!-- 成功率: 跳过算成功 (2026-11-25) —— 口径与 TestMate 主页一致.
                 历史周报 JSON 里没有 success_rate_strict, 用本地兜底公式重算,
                 保证旧周报也按新口径显示. -->
            <div class="wr-stat hl"><div class="wr-stat-num">{{ wrSuccessRate }}%</div><div class="wr-stat-k">成功率</div></div>
          </div>
          <div v-if="weeklyReport.sections.telemetry.data.by_command" class="wr-cmds">
            <div v-for="(c, cmd) in weeklyReport.sections.telemetry.data.by_command" :key="cmd" class="wr-cmd-row">
              <span class="wr-cmd-name">{{ cmd }}</span>
              <span class="wr-cmd-bar"><span class="wr-cmd-fill" :style="{ width: c.count / weeklyReport.sections.telemetry.data.total * 100 + '%' }"></span></span>
              <span class="wr-cmd-num mono">{{ c.count }}<span v-if="c.failed" class="err"> · 失败 {{ c.failed }}</span></span>
            </div>
          </div>
          <div v-if="weeklyReport.sections.telemetry.data.top_mrs?.length" class="wr-top-mrs">
            <div class="wr-sub-h">MR 排行（按运行数）</div>
            <div v-for="m in weeklyReport.sections.telemetry.data.top_mrs.slice(0, 5)" :key="`${m.project_id}-${m.mr_iid}`" class="wr-top-mr">
              <span class="mono">!{{ m.mr_iid }}</span>
              <span class="wr-top-mr-title">{{ m.title }}</span>
              <span class="mono">×{{ m.runs }}</span>
            </div>
          </div>
        </div>

        <!-- Section 2: merged_mrs -->
        <div v-if="weeklyReport.sections?.merged_mrs?.data" class="wr-section">
          <h3>合并 MRs</h3>
          <div class="wr-row-stats">
            <span><b>{{ weeklyReport.sections.merged_mrs.data.merge_count || 0 }}</b> 个 MR 合并</span>
            <span v-if="weeklyReport.sections.merged_mrs.data.additions != null">+{{ weeklyReport.sections.merged_mrs.data.additions }} 行</span>
            <span v-if="weeklyReport.sections.merged_mrs.data.deletions != null">-{{ weeklyReport.sections.merged_mrs.data.deletions }} 行</span>
            <span v-if="weeklyReport.sections.merged_mrs.data.author_count">{{ weeklyReport.sections.merged_mrs.data.author_count }} 位作者</span>
          </div>
          <div v-if="weeklyReport.sections.merged_mrs.data.mr_list?.length || weeklyReport.sections.merged_mrs.data.items?.length" class="wr-mr-list">
            <div v-for="m in (weeklyReport.sections.merged_mrs.data.mr_list || weeklyReport.sections.merged_mrs.data.items || []).slice(0, 10)" :key="`${m.project_id || m.project_id}-${m.mr_iid || m.mr_id}`" class="wr-mr-row">
              <span class="mono">!{{ m.mr_iid || m.mr_id }}</span>
              <span class="wr-mr-title">{{ m.title }}</span>
              <span v-if="m.author" class="wr-mr-author">@{{ m.author }}</span>
            </div>
          </div>
        </div>

        <!-- Section 3: repo_scan + LLM 综述 -->
        <div v-if="weeklyReport.sections?.repo_scan?.data" class="wr-section">
          <h3>仓库扫描</h3>
          <div class="wr-row-stats">
            <span v-if="weeklyReport.sections.repo_scan.data.total_mrs != null"><b>{{ weeklyReport.sections.repo_scan.data.total_mrs }}</b> 个 MR</span>
            <span v-if="weeklyReport.sections.repo_scan.data.total_files != null"><b>{{ weeklyReport.sections.repo_scan.data.total_files }}</b> 个文件</span>
            <span v-if="weeklyReport.sections.repo_scan.data.total_additions != null">+{{ weeklyReport.sections.repo_scan.data.total_additions }} 行</span>
            <span v-if="weeklyReport.sections.repo_scan.data.total_deletions != null">-{{ weeklyReport.sections.repo_scan.data.total_deletions }} 行</span>
          </div>
          <div v-if="weeklyReport.sections.repo_scan.data.llm_review_markdown" class="wr-llm">
            <div class="wr-sub-h">AI 综述</div>
            <pre class="wr-llm-text">{{ weeklyReport.sections.repo_scan.data.llm_review_markdown }}</pre>
          </div>
        </div>
      </template>
      <template v-else>
        <div class="loading">加载中...</div>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import {
  getHealth, getOverview, getRules, getAuthors, listMrs, getTimeline, getSeverity, getDismissalsByRule,
  getWeeklyReports, getWeeklyReport, retryRun,
  type OverviewResp, type RuleStat, type AuthorStat, type MrRow, type MrRun, type MrListResp, type TimelineResp, type HealthResp,
  type SeverityBucket, type DismissalsByRuleItem, type SuggestionRow, type ActionRow, type RunRow,
  type WeeklyReport, type WeeklyReportListItem,
} from '@/api/reviewagent';
import ErrorView from '@/components/ErrorView.vue';
import CapabilityShell from '@/components/CapabilityShell.vue';
import { fmtIso, fmtPct, fmtMs } from '@/utils/format';
import { clusterRules, sortRulesByCited } from '@/utils/ruleCluster';
import { errorDetail, errorStatus, httpErrorText } from '@/utils/httpError';
import { useUserStore } from '@/stores/user';

const userStore = useUserStore();
const loading = ref(false);
const loadError = ref('');
const health = ref<HealthResp | null>(null);
const overview = ref<OverviewResp | null>(null);
const rules = ref<RuleStat[]>([]);
const authors = ref<AuthorStat[]>([]);
const mrs = ref<MrRow[]>([]);
const failedMrCount = ref(0);
// MR 列表分页: 后端 limit 上限 200, 默认 pageSize=20 (与图里 "20 条" 一致).
const mrTotal = ref(0);          // 后端返回的 total (含跨页估算)
const mrPage = ref(1);
const mrPageSize = ref(20);
const mrTotalPages = computed(() => Math.max(1, Math.ceil(mrTotal.value / mrPageSize.value)));
// 搜索过滤 — 客户端按当前页 mrs 过滤 (mr_id / title / author / source / target branch)
const mrSearch = ref('');
const mrStateFilter = ref<string>('');
const filteredMrs = computed(() => {
  const q = mrSearch.value.trim().toLowerCase();
  const st = mrStateFilter.value;
  if (!q && !st) return mrs.value;
  return mrs.value.filter(m => {
    if (st && m.state !== st) return false;
    if (!q) return true;
    return (
      String(m.mr_id).includes(q) ||
      (m.title || '').toLowerCase().includes(q) ||
      (m.author || '').toLowerCase().includes(q) ||
      (m.source_branch || '').toLowerCase().includes(q) ||
      (m.target_branch || '').toLowerCase().includes(q)
    );
  });
});
const mrCntLabel = computed(() => {
  if (loading.value && mrs.value.length === 0) return '加载中…';
  const total = mrTotal.value;
  if (total === 0) return '0 条';
  const filtered = filteredMrs.value.length;
  if (filtered === mrs.value.length) return `共 ${total} 条`;
  return `本页 ${filtered} / ${mrs.value.length} 条 · 总 ${total} 条`;
});
// "第 1 - 20 条" / "第 21 - 23 条" / 空时 "—"
const mrRangeLabel = computed(() => {
  if (mrTotal.value === 0) return '—';
  const start = (mrPage.value - 1) * mrPageSize.value + 1;
  const end = Math.min(mrPage.value * mrPageSize.value, mrTotal.value);
  return `第 ${start} - ${end} 条`;
});
function gotoMrPage(p: number) {
  const target = Math.min(Math.max(1, p), mrTotalPages.value);
  if (target === mrPage.value) return;
  mrPage.value = target;
  reloadKeepPage();
}
function onMrPageSizeChange() {
  // 切每页大小: page 回归 1 (后续 pageSize 影响每页内容, 直接归位最直观)
  mrPage.value = 1;
  reloadKeepPage();
}
const bannerOpen = ref(false);

// 失败 MR 列表 — 跨页 (后端 /mrs 一次性扫 limit=200 抽出来), banner 数字与列表同源.
// 不再用 computed 从当前页 filter, 那种做法会让 banner 数字 ≠ 列表 (count 跨页但 list 只看当前页),
// 用户看到"2 个失败, 但 banner 列表是空".
const failedMrs = ref<MrRow[]>([]);
// 周报卡: 主页 overview 旁边那张周报卡 + 抽屉
// 主页拉"最新一份"全文 (~180KB), 卡片用 summary, 抽屉直接渲染同一份; 不维护 list 缓存.
const wrLatest = ref<WeeklyReport | null>(null);
const weeklyReport = ref<WeeklyReport | null>(null);
const wrOpen = ref(false);
const wrLoading = ref(false);
// 周报列表 (可选周) —— 2026-11-25: 图1 只显示最新一份, 用户想看历史周报选不了.
// 这里拉全量列表 (limit=52 ≈ 一年), 抽屉里给个下拉框切换.
// ⚠️ 只在**抽屉打开时**拉全文; 主页卡片仍只用最新一份 (避免每 30s 拉多份大 JSON).
const wrList = ref<WeeklyReportListItem[]>([]);
const wrSelectedName = ref<string>('');
const wrLoadingWeek = ref(false);
// 请求序号: 30s 自动刷新 + 抽屉按需刷新可能并发, 慢的旧响应会覆盖新数据.
// 只有最后一次请求的结果允许写回 wrLatest.
let wrSeq = 0;
async function refreshWrLatest(): Promise<WeeklyReport | null> {
  const seq = ++wrSeq;
  // 仅首次加载显示"加载中"; 后续后台刷新不闪, 避免每 30s 闪一下
  wrLoading.value = wrLatest.value === null;
  try {
    // ⚠️ silent: 这个函数**每个自动刷新周期都跑** (30s 一次), 它自己的 catch
    //    也是静默的 —— 但 axios 层还会照弹全局红条, ReviewAgent 一挂就是每 30s 飘一次.
    const list = await getWeeklyReports(1, { silent: true });
    if (seq !== wrSeq) return wrLatest.value;   // 已有更新的请求在飞, 丢弃本次
    const first = list[0];
    if (!first) { wrLatest.value = null; return null; }
    // 拉全文 (主页用摘要, 抽屉复用同一份, 不二次请求)
    const rep = await getWeeklyReport(first.name, { silent: true });
    if (seq !== wrSeq) return wrLatest.value;
    wrLatest.value = rep;
    // 抽屉里选中的周: 用户**手动选过**就别被自动刷新覆盖 (那会把人正在看的周换掉)
    if (!wrSelectedName.value) wrSelectedName.value = first.name;
    return rep;
  } catch {
    /* 静默: 周报只是辅助卡, 失败不影响主视图; 保留上一份好数据, 等下次刷新 */
    return wrLatest.value;
  } finally {
    if (seq === wrSeq) wrLoading.value = false;
  }
}

// 拉周报列表 (抽屉打开时调一次) —— 用于「选择每周的数据」
async function ensureWrList(): Promise<void> {
  if (wrList.value.length) return;
  try {
    const list = await getWeeklyReports(52, { silent: true });
    wrList.value = list || [];
    // 没选过 → 默认选最新一份.
    // ⚠️ 不能用 weeklyReport.name / wrLatest.name —— 那两个是**周报内容**
    //    (后端 /weekly-reports/{name} 拆了 .json 透出, 内容里没有 name 字段),
    //    文件名只在**列表项** (WeeklyReportListItem.name) 里.
    if (!wrSelectedName.value && wrList.value.length) {
      wrSelectedName.value = wrList.value[0].name;
    }
  } catch {
    /* 静默: 选周是增强功能, 拉不到列表就退回"只能看最新一份" */
  }
}

// 切换到指定周
async function selectWeeklyReport(name: string): Promise<void> {
  if (!name || name === wrSelectedName.value) return;
  wrSelectedName.value = name;
  wrLoadingWeek.value = true;
  try {
    const rep = await getWeeklyReport(name, { silent: true });
    // 请求期间用户可能又切了别的周 → 只接受最后一次的结果
    if (wrSelectedName.value === name) weeklyReport.value = rep;
  } catch {
    ElMessage.warning(`加载周报 ${name} 失败`);
  } finally {
    wrLoadingWeek.value = false;
  }
}

// 文件名 weekly-2026-W47.json → "2026-W47" (与卡片上的 week_label 同形)
function wrWeekLabel(w: WeeklyReportListItem): string {
  const m = /weekly-(\d{4}-W\d{1,2})/.exec(w.name || '');
  return m ? m[1] : (w.name || '');
}

// 成功率 (跳过算成功) —— 2026-11-25
// Why 本地算而不是直接用 JSON 里的 success_rate:
//   · 新周报: ReviewAgent 侧已改成 (success + skipped) / total
//   · 历史周报: JSON 里是旧值 (success / total), 直接显示会和主页对不上
//   → 统一用本地公式重算, 新旧周报口径一致.
// 分母含 running (还在跑) —— 不算成功也不算失败, 留在分母里才不会被高估.
function wrCalcSuccessRate(t: any): number {
  const total = Number(t?.total) || 0;
  if (!total) return 0;
  const success = Number(t?.success) || 0;
  const skipped = Number(t?.skipped) || 0;
  return Math.round(((success + skipped) / total) * 1000) / 10;
}
const wrSuccessRate = computed(() =>
  wrCalcSuccessRate(weeklyReport.value?.sections?.telemetry?.data));
// 图1 卡片用的是最新一份 (wrLatest), 与抽屉里的选中周可能不是同一份 → 单独算
const wrLatestSuccessRate = computed(() =>
  wrCalcSuccessRate(wrLatest.value?.sections?.telemetry?.data));

async function openWeeklyReport() {
  if (!wrLatest.value) {
    ElMessage.warning('暂无周报');
    return;
  }
  // 主页已缓存最新一份, 抽屉先秒开复用. weeklyReport 是别名, drawer 模板已读它.
  weeklyReport.value = wrLatest.value;
  wrOpen.value = true;
  // 后台补拉一次: 上游失败期间卡片可能停在旧周报, 打开抽屉时强制对齐最新
  await refreshWrLatest();
  if (wrOpen.value && wrLatest.value) weeklyReport.value = wrLatest.value;
  // 拉周列表 (供选择器用)
  await ensureWrList();
}
const wrHint = computed(() => wrLatest.value
  ? `点击查看 ${wrLatest.value.week_label} 完整周报 (telemetry / merged_mrs / repo_scan + AI 综述)`
  : '暂无周报');
const wrSubHint = computed(() => {
  const t = wrLatest.value?.sections?.telemetry?.data;
  if (!t) return '数据源: /api/v1/review-agent/weekly-reports';
  const byCmd = t.by_command || {};
  const parts = Object.entries(byCmd).map(([cmd, c]: any) => `${cmd} ${c.count} 次`);
  return `本周总运行 ${t.total} (${parts.join(', ')}).\n成功率 = (成功 + 跳过) / 总运行 × 100% (跳过算成功).`;
});

// 已读 (ack) 失败 MR — localStorage 持久化, 只隐藏已读的; 新失败不在 set 里会重新出现.
const ACK_KEY = 'crv2:acked-failed-mrs';
const ackedFailedMrs = ref<Set<string>>(new Set(
  (() => { try { return JSON.parse(localStorage.getItem(ACK_KEY) || '[]') as string[]; } catch { return []; } })()
));
const failedMrKey = (pid: number | string, mid: number | string) => `${pid}/${mid}`;
const unackedFailedMrs = computed(() =>
  failedMrs.value.filter(m => !ackedFailedMrs.value.has(failedMrKey(m.project_id, m.mr_id)))
);
const unackedFailedCount = computed(() => unackedFailedMrs.value.length);
function persistAcked() {
  localStorage.setItem(ACK_KEY, JSON.stringify([...ackedFailedMrs.value]));
}
function ackFailedMr(pid: number | string, mid: number | string) {
  const next = new Set(ackedFailedMrs.value);
  next.add(failedMrKey(pid, mid));
  ackedFailedMrs.value = next;
  persistAcked();
}
function ackAllFailed() {
  const next = new Set(ackedFailedMrs.value);
  for (const m of failedMrs.value) next.add(failedMrKey(m.project_id, m.mr_id));
  ackedFailedMrs.value = next;
  persistAcked();
}

const severities = ref<SeverityBucket[]>([]);
const dismissalsByRule = ref<DismissalsByRuleItem[]>([]);

// dismiss 卡: 列点击排序
const dismissSortKey = ref<'key' | 'count'>('count');
const dismissSortAsc = ref(false);
function setDismissSort(k: 'key' | 'count') {
  if (dismissSortKey.value === k) dismissSortAsc.value = !dismissSortAsc.value;
  else { dismissSortKey.value = k; dismissSortAsc.value = k === 'key'; }
}
const dismissalsSorted = computed(() => {
  const arr = [...dismissalsByRule.value];
  const dir = dismissSortAsc.value ? 1 : -1;
  if (dismissSortKey.value === 'key') {
    arr.sort((a, b) => dir * (a.rule_key || '').localeCompare(b.rule_key || ''));
  } else {
    arr.sort((a, b) => dir * ((b.dismissal_count || 0) - (a.dismissal_count || 0)));
  }
  return arr;
});
// 总忽略次数 (按 reason 汇总)
const totalDismissals = computed(() => dismissalsByRule.value.reduce((s, r) => s + (r.dismissal_count || 0), 0));

// reason 短摘要: ReviewAgent 给的 reason 可能是几百字的 "Suggestion: ... + dismiss 模板",
// 也可能是用户手写的 "测试"/"忽略print"。统一抽第一行非空 + 截前 24 字符,
// 让 pill 紧凑且能扫读. 完整原文仍走 title / popover 看.
const REASON_LABEL_MAX = 24;
function summarizeReason(text: string): string {
  if (!text) return '(无 reason)';
  // 去掉 markdown 标记 (** ` ```) 和 ReviewAgent 注入的 "**Suggestion:**" 前缀
  let s = text.replace(/\*\*Suggestion:\*\*\s*/i, '').replace(/`/g, '').trim();
  // 取第一段 (按换行 / ```code block``` 切)
  s = s.split(/\n|```/)[0].trim();
  // 折叠多余空白
  s = s.replace(/\s+/g, ' ');
  if (!s) return '(空 reason)';
  if (s.length <= REASON_LABEL_MAX) return s;
  return s.slice(0, REASON_LABEL_MAX) + '…';
}

// 按 label 合并: 同一 rule 内多条 reason 摘要相同 → count 合并,
// 避免 pr-agent 每次 suggestion 原文不同但用户给的忽略原因本质相同时被拆成 N 个 pill.
const reasonsByRule = computed(() => {
  const out: Record<string, Array<{ label: string; count: number; full: string }>> = {};
  for (const r of dismissalsByRule.value) {
    const merged = new Map<string, { label: string; count: number; full: string }>();
    for (const rv of (r.reasons || [])) {
      const lbl = summarizeReason(rv.reason || '');
      const ex = merged.get(lbl);
      if (ex) ex.count += (rv.count || 0);
      else merged.set(lbl, { label: lbl, count: rv.count || 0, full: rv.reason || '' });
    }
    const arr = [...merged.values()].sort((a, b) => b.count - a.count);
    out[r.rule_key] = arr;
  }
  return out;
});

// 按 label 关键字给 pill 一个语义色 (扫读更友好, 也能看出哪类是探索/误报/暂时跳过)
function reasonPillCls(label: string): string {
  const l = label.toLowerCase();
  if (/测试|test/.test(l))              return 'rp-test';      // 探索性 — 蓝
  if (/忽略|ignore|skip/.test(l))        return 'rp-ignore';    // 主动跳过 — 灰
  if (/误报|false|wrong|no reason/.test(l)) return 'rp-warn';   // 可能是规则问题 — 黄
  if (/暂时|临时|todo|temporar/.test(l)) return 'rp-later';    // 待回看 — 紫
  return 'rp-default';
}
const sinceLabel = computed(() => windowSel.value === 'all' ? '全部时间' : windowSel.value === '7d' ? '7 天' : '30 天');

const windowSel = ref<'all' | '7d' | '30d' | 'custom'>('all');

function sinceFor(sel: string, customDaysVal?: number): string | undefined {
  if (sel === 'all') return undefined;
  let days = 7;
  if (sel === '7d') days = 7;
  else if (sel === '30d') days = 30;
  else if (sel === 'custom') days = Math.max(1, Math.min(365, customDaysVal || 30));
  const d = new Date(Date.now() - days * 86400_000);
  return d.toISOString();
}
const customDays = ref(14);

// 上次刷新时间 (相对显示)
const lastUpdated = ref<Date | null>(null);
const nowTick = ref(0);
const lastUpdatedRel = computed(() => {
  // 读 nowTick.value 让 interval tick 触发本 computed 重算 + template 重渲染
  void nowTick.value;
  if (!lastUpdated.value) return '尚未加载';
  const sec = Math.round((Date.now() - lastUpdated.value.getTime()) / 1000);
  if (sec < 60) return `${sec} 秒前`;
  if (sec < 3600) return `${Math.floor(sec / 60)} 分钟前`;
  if (sec < 86400) return `${Math.floor(sec / 3600)} 小时前`;
  return `${Math.floor(sec / 86400)} 天前`;
});
const lastUpdatedLabel = computed(() => lastUpdated.value ? lastUpdated.value.toLocaleString('zh-CN') : '—');
// 每 30s 刷新相对时间显示 — 显式 bump nowTick 触发 lastUpdatedRel 重算 + template 重渲染
let _relTimer: number | null = null;
onMounted(() => { _relTimer = window.setInterval(() => { nowTick.value++; }, 1000); });
onUnmounted(() => { if (_relTimer) window.clearInterval(_relTimer); });

// ==================== 自动刷新 ====================
// 主页 autoRefresh: 每 30s 调一次 reloadKeepPage (保留当前页).
// 时间线 tlAuto: 抽屉打开时按状态分频轮询 (进行中 5s / 已结束 15s).
const AUTO_INTERVAL_SEC = 30;
const autoRefresh = ref(true);
const autoCountdown = ref(AUTO_INTERVAL_SEC);
let _autoTimer: number | null = null;
// 抽屉关闭 / 用户手动调 reload / 手动刷新按钮都重置倒计时, 避免"刚刷完又立刻再刷".
function bumpAutoCountdown() { autoCountdown.value = AUTO_INTERVAL_SEC; }
function startAutoTimer() {
  if (_autoTimer != null) return;
  _autoTimer = window.setInterval(() => {
    if (!autoRefresh.value || loading.value) return;
    autoCountdown.value--;
    if (autoCountdown.value <= 0) {
      bumpAutoCountdown();
      reloadKeepPage({ silent: true });   // 主页: 不弹错误 toast (网络抖动静默), 失败时 store 到 loadError 即可
    }
  }, 1000);
}
function stopAutoTimer() {
  if (_autoTimer != null) { window.clearInterval(_autoTimer); _autoTimer = null; }
}
onMounted(startAutoTimer);
onUnmounted(stopAutoTimer);
// 手动刷新按钮 / 时间窗切换 触发 reload 后, 把倒计时拨回原值避免重复刷
watch(() => lastUpdated.value, () => bumpAutoCountdown());

async function reload() {
  // 顶栏刷新 / 时间窗 / onMounted → 回到第 1 页, 再走主加载逻辑.
  mrPage.value = 1;
  await reloadKeepPage();
}
// 翻页 / 切 pageSize 时用: 不重置 mrPage, 走同样的并行加载.
// 请求序号: 30s 自动刷新还在飞行中时用户点了「第 2 页」, 慢的旧响应会覆盖新页
// (列表显示第 1 页的数据, 页码却写着 2). 只有最后一次请求的结果允许写回.
let reloadSeq = 0;
async function reloadKeepPage(opts: { silent?: boolean } = {}) {
  const seq = ++reloadSeq;
  loading.value = true;
  loadError.value = '';
  try {
    const since = sinceFor(windowSel.value, customDays.value);
    const h = await getHealth({ silent: opts.silent });
    if (seq !== reloadSeq) return;   // 已有更新的请求在飞, 丢弃本次
    health.value = h;
    if (!health.value.configured) {
      overview.value = null; rules.value = []; authors.value = []; mrs.value = []; severities.value = [];
      dismissalsByRule.value = [];
      failedMrCount.value = 0;
      failedMrs.value = [];
      return;
    }
    // severity 失败不应阻断其他 4 个, 单独 catch
    let sev: SeverityBucket[] = [];
    try { sev = await getSeverity(since, { silent: opts.silent }); } catch (e: any) { /* 忽略: 单独显示在严重等级卡 */ }
    const mrOffset = (mrPage.value - 1) * mrPageSize.value;
    const [ov, rl, au, mr, dbr] = await Promise.all([
      getOverview(since, { silent: opts.silent }),
      getRules(since, { silent: opts.silent }),
      getAuthors(since, { silent: opts.silent }),
      listMrs({ limit: mrPageSize.value, offset: mrOffset, since }, { silent: opts.silent }),
      // 单独失败不阻塞其他卡
      getDismissalsByRule(since, { silent: opts.silent }).catch(() => [] as DismissalsByRuleItem[]),
    ]);
    if (seq !== reloadSeq) return;   // 已有更新的请求在飞, 丢弃本次
    overview.value = ov;
    rules.value = rl;
    authors.value = au;
    // mr 是 { items, failed_mr_count, total } — 后端已给每条 MR 拍平 last_run
    const mrResp = mr as unknown as MrListResp;
    mrs.value = mrResp.items || [];
    failedMrCount.value = mrResp.failed_mr_count || 0;
    failedMrs.value = mrResp.failed_items || [];
    // prune: 只保留当前仍失败的 MR (已恢复的 MR 移出 set, 下次再失败会重新提示)
    const currentKeys = new Set(failedMrs.value.map(m => failedMrKey(m.project_id, m.mr_id)));
    const pruned = new Set([...ackedFailedMrs.value].filter(k => currentKeys.has(k)));
    if (pruned.size !== ackedFailedMrs.value.size) {
      ackedFailedMrs.value = pruned;
      persistAcked();
    }
    mrTotal.value = mrResp.total || 0;
    severities.value = sev;
    dismissalsByRule.value = dbr || [];
  } catch (e: any) {
    if (seq !== reloadSeq) return;   // 过期请求的失败不该改页面
    loadError.value = (httpErrorText(errorStatus(e), errorDetail(e), '未知错误'));
    if (!opts.silent) {
      ElMessage.error('代码检视 V2 加载失败: ' + loadError.value);
    }
  } finally {
    // 周报独立刷新: 必须放 finally. 原来挂在 try 末尾, 上面任一接口抛错就整块跳过,
    // 而它自己又静默 catch —— 结果是别的接口一报错, 周报卡就永远停在旧周报且毫无提示.
    // 非阻塞 (上游超时 10s), 不拖住主视图 loading 收尾.
    // ⚠️ 只有最后一次请求才去刷周报 —— 过期请求再去刷一遍纯属浪费.
    if (seq === reloadSeq) {
      void refreshWrLatest();
      loading.value = false;
      lastUpdated.value = new Date();
    }
  }
}

// 抽个 ruleCited() 兼容新旧 pr-agent schema:
//  - 新: total / applied / dismissed / open
//  - 旧: cited_count / applied_count / dismissed_count / open_count
function ruleCited(r: RuleStat): number {
  return r.total ?? r.cited_count ?? 0;
}
// 规则: 按引用次数降序.
// ⚠️ 2026-11-25: 原来硬编码 slice(0, 10), 但卡片标题写「N 条」→ 用户以为有全部,
//   实际 399 个规则键只显示 10 个. 现在: 默认 Top 10 + 可展开全部 + 可搜索.
//
// 聚类 (2026-11-25 用户反馈): 不用把每一类下所有的都显示出来 ——
//   `R-OTHER:magic_number` / `R-OTHER-IMPACT:caller_param` 这类细粒度子键
//   有 363 个, 把榜单撑爆了. 统一归到 `R-OTHER` 一行.
//   效果: 399 个键 → 37 行.
//
// ⚠️ 聚合逻辑在 utils/ruleCluster.ts (独立可测) —— 第一版写在组件里,
//   漏了第一个来源的计数, 导致所有单来源规则显示「0 次」.
const rulesTopLimit = 10;
const rulesAllOpen = ref(false);
const ruleSearch = ref('');

// 聚类后的规则 (utils/ruleCluster.ts: R-OTHER* → R-OTHER, 计数全部累加)
const rulesSorted = computed(() => sortRulesByCited(clusterRules(rules.value as any)));
// 搜索过滤 (大小写不敏感, 前缀/包含都匹配)
const rulesFiltered = computed(() => {
  const q = ruleSearch.value.trim().toLowerCase();
  if (!q) return rulesSorted.value;
  return rulesSorted.value.filter((r) => (r.rule_key || '').toLowerCase().includes(q));
});
// 实际渲染的: 收起时只给 Top 10, 展开或搜索时给全部匹配项
const rulesVisible = computed(() => {
  if (rulesAllOpen.value || ruleSearch.value.trim()) return rulesFiltered.value;
  return rulesFiltered.value.slice(0, rulesTopLimit);
});
const maxCited = computed(() => Math.max(1, ...rulesSorted.value.map(ruleCited)));
function rulePct(r: RuleStat): number {
  return Math.round((ruleCited(r) / maxCited.value) * 100);
}
// 采纳率: 无引用时无意义, 不显示 100% 误导
function ruleAdoptedLabel(r: RuleStat): string {
  const n = ruleCited(r);
  if (n === 0) return '—';     // 引用 0 次 → 没法算采纳率
  return fmtPct(r.adoption_rate);
}
function ruleAdoptedClass(r: RuleStat): string {
  const n = ruleCited(r);
  if (n === 0) return 'muted';
  const ad = r.adoption_rate ?? 0;
  if (ad >= 0.7) return 'high';
  if (ad < 0.3) return 'low';
  return 'mid';
}
function ruleAdoptedTitle(r: RuleStat): string {
  const n = ruleCited(r);
  if (n === 0) return '未被引用, 无采纳率';
  return `引用 ${n} 次, 采纳率 ${fmtPct(r.adoption_rate)}`;
}

// 严重等级 nested bar 用: 总建议数 (applied+dismissed+open+superseded), 整条 flex 比例
const totalSuggestions = computed(() => severityBuckets.value.reduce((s, b) =>
  s + (b.applied || 0) + (b.dismissed || 0) + (b.open || 0) + (b.superseded || 0), 0));
// 严重等级 "整体采纳" 走 ReviewAgent 真实口径: 直接用 overview.suggestions.adoption_rate
// (= applied / total, 含 open), 跟顶部"建议采纳率"卡片完全同源, 避免前端重算导致分母不一致.
// 此前按 (applied+dismissed+open+superseded) 兜底算导致 15.2% (54/355), 跟卡片 14.7% (54/367) 差 0.5% — 是误算, 已废弃.
const severityAdoption = computed(() => {
  const from_backend = (overview.value?.suggestions?.adoption_rate ?? null);
  if (from_backend !== null && from_backend !== undefined) return from_backend;
  // 兜底: 仅在 overview 还没到时短暂用 severity 列表估一个 (severity 端老接口 applied 一直为 0, 这里不会触发)
  const t = severityBuckets.value.reduce((s, b) => s + (b.applied || 0) + (b.dismissed || 0) + (b.open || 0) + (b.superseded || 0), 0);
  const a = severityBuckets.value.reduce((s, b) => s + (b.applied || 0), 0);
  return t > 0 ? a / t : 0;
});

// ===== 严重等级 =====
// 优先从 overview.severity_breakdown 读 (overview inline), 失败 / 缺失再 fallback 到独立 severities 请求
const severityBuckets = computed<SeverityBucket[]>(() => {
  const inline = overview.value?.severity_breakdown;
  if (inline && inline.length) return inline;
  return severities.value;
});
// bar 渐变 stop 位置: p1/p2/p3 是 4 段分割线 (单位 %), 0/100 是两端

// severity 来源 (rule_file / pattern / importance / default) → 中文
// 40-hex git commit SHA 检测 (pr-agent auto-apply-suggestion 触发 dismiss 时 note 写成 SHA)
function isCommitSha(s: string): boolean {
  return /^commit [0-9a-f]{7,40}$/i.test(s) || /^[0-9a-f]{40}$/i.test(s);
}

function sevSrcLabel(src?: string): string {
  return src === 'rule_file' ? '规则文件'
    : src === 'pattern' ? '配置 pattern'
    : src === 'importance' ? '重要性阈值'
    : '';
}
function sevBucket(name: string): SeverityBucket | undefined {
  return severityBuckets.value.find(b => b.severity === name);
}
const SEV_ORDER = ['critical', 'high', 'medium', 'low'] as const;
const SEV_META: Record<string, { icon: string; label: string; cls: string }> = {
  critical: { icon: '\u25cf', label: '严重', cls: 'sev-c1' },
  high:     { icon: '\u25cf', label: '高',   cls: 'sev-c2' },
  medium:   { icon: '\u25cf', label: '中',   cls: 'sev-c3' },
  low:      { icon: '\u25cf', label: '低',   cls: 'sev-c4' },
};
function sevLabel(s: string): string { return SEV_META[s]?.label || s; }
function sevIcon(s: string): string { return SEV_META[s]?.icon || '⚪'; }
function sevCls(s: string): string { return SEV_META[s]?.cls || 'sev-c4'; }

function sugRowCls(s: SuggestionRow): string {
  // 手动/自动 已采纳 行样式一致 (正常 opacity), 仅靠 [手工] 小标 + 采纳原因区分
  return 's-' + (s.state || 'open');
}
function sevTitleHint(s: any): string {
  const base = '严重等级 ' + sevLabel(s.severity);
  return s.severity_source ? base + ' · 来源: ' + sevSrcLabel(s.severity_source) : base;
}
function tlSegTitle(label: string, n: any): string { return label + ' ' + Number(n || 0); }


// 状态色
function stateLabel(s?: string): string {
  return s === 'opened' ? '开放'
    : s === 'merged' ? '已合并'
    : s === 'closed' ? '已关闭'
    : s === 'updated' ? '更新' : (s || '—');
}
function stateCls(s?: string): string {
  return s === 'merged' ? 'b-ok'
    : s === 'opened' ? 'b-info-strong'   // 蓝色明显态
    : s === 'closed' ? 'b-err-soft'      // 淡红 (10% 透明度)
    : s === 'updated' ? 'b-progress'     // 进行中: 蓝绿
    : 'b-mute';
}
function runCls(s: string): string {
  return s === 'success' ? 'b-ok' : s === 'failed' ? 'b-err' : s === 'empty' ? 'b-mute' : 'b-info';
}

// 运行历史「重试」: 只对 failed 的 run 出现; 请求进行中按 run_id 置灰防连点.
const retryingRunId = ref<string | null>(null);
async function retryFailedRun(r: RunRow) {
  const mr = timeline.value?.mr;
  if (!mr) return;
  try {
    await ElMessageBox.confirm(
      `将按该 MR 当前 HEAD 重新执行「${r.command}」评审，失败记录会保留。是否继续？`,
      '重试评审',
      { type: 'warning', confirmButtonText: '重试', cancelButtonText: '取消' },
    );
  } catch {
    return;
  }
  const rid = String(r.run_id);
  retryingRunId.value = rid;
  try {
    const resp = await retryRun(mr.project_id, mr.mr_id, {
      command: r.command,
      run_id: Number(r.run_id),
    });
    ElMessage.success(`已重新入队 ${resp.command}${resp.job_ids?.[0] ? `（任务 ${resp.job_ids[0]}）` : ''}`);
    await refreshTimeline();
    // worker 通常几秒内才建 run 行; 补一次, 免得要等 15s 慢轮询
    window.setTimeout(refreshTimeline, 3000);
  } catch {
    // 失败提示由 request 拦截器统一弹出
  } finally {
    retryingRunId.value = null;
  }
}
/** banner 行的失败 run: 后端按「每个命令各自最近一次」判定 (describe/improve 并行,
 *  后者成功不该盖掉前者的失败); 老数据没有该字段时退回 last_run */
function failRunOf(m: MrRow): MrRun | null {
  return m.last_failed_run || (m.last_run?.status === 'failed' ? m.last_run : null);
}
// MR 最近一次评审失败的简短原因 (查看时间线按钮 title 用)
function mrLastRunTitle(m: MrRow): string {
  const lr = failRunOf(m);
  if (!lr) return '查看时间线';
  const err = (lr.error || '').split('\n')[0].slice(0, 120) || '评审失败';
  return `${lr.command || ''} 最近一次评审失败: ${err}`;
}
function sugLabel(s: SuggestionRow): string {
  // 手动/自动 都用 "已采纳" (跟 auto 视觉对齐), "手工" 单独小标跟在徽章下面.
  // 优先用 ReviewAgent 给的 state_label (中文, 后端 _STATE_LABELS 维护),
  // 兜底前端 enum 兜底兼容老数据/未来新状态.
  if (s.state_label) {
    // 把"已关闭（未分类）"简化为"已关闭"显示 (更紧凑)
    return s.state_label.replace('已关闭（未分类）', '已关闭');
  }
  return s.state === 'applied' ? '已采纳' : s.state === 'dismissed' ? '已忽略' : s.state === 'resolved' ? '已关闭' : s.state === 'superseded' ? '已替代' : '开放';
}
function sugCls(s: SuggestionRow): string {
  // 手动/自动 已采纳 都用 b-ok 绿徽章
  // resolved 状态用 b-mute (灰, 已结束但不算 processed 分类)
  if (s.state === 'resolved') return 'b-mute';
  return s.state === 'applied' ? 'b-ok' : s.state === 'dismissed' ? 'b-mute' : s.state === 'superseded' ? 'b-warn' : 'b-info';
}
/** timeline.actions 按 suggestion_id 索引 (last-write-wins, 同一建议多次采纳取最近一次) */
const actionsBySugId = computed(() => {
  const m = new Map<string, ActionRow>();
  for (const a of (timeline.value?.actions || [])) {
    if (!a.suggestion_id) continue;
    m.set(String(a.suggestion_id), a);
  }
  return m;
});
/** 区分自动 vs 手动采纳; 优先用后端 suggestion.adoption_source (ui_apply=自动, manual_change/adopt_command=手动),
 *  gitlab_resolve (GitLab UI 直接解决主题) 也归"自动".
 *  fallback 到 timeline.actions 查 (兼容老数据/旧 ReviewAgent 没写 adoption_source 的情况). */
// 采纳 sub label: reviewagent validation_status (ui-apply / ok / target-unchanged / content-unavailable / gitlab-resolve)
function sAdoptStatus(s: SuggestionRow): string {
  if (s.adoption_source === 'ui_apply') return 'GitLab 按钮';
  if (s.adoption_source === 'manual_change') return '手动修改';
  if (s.adoption_source === 'adopt_command') return '/adopt';
  if (s.adoption_source === 'gitlab_resolve') return 'GitLab 解决';
  if (s.adoption_source_label) return s.adoption_source_label;
  return '';
}
// 标记 suggestion 落后 commit 数 (head_sha 校验): 用于 /adopt target-unchanged 时显示
function headShaBehind(s: SuggestionRow): boolean {
  return !!(s.head_sha_posted && s.head_sha_current && s.head_sha_posted !== s.head_sha_current);
}
function truncSha(s: string | null | undefined): string {
  if (!s) return '';
  return s.length > 8 ? s.slice(0, 8) : s;
}
// 建议采纳率卡的"忽略率"染色: 高 (>=15%) 警示
const dismissSubCls = computed(() => {
  const r = overview.value?.suggestions?.dismissal_rate ?? 0;
  if (r >= 0.15) return 'warn';
  if (r >= 0.08) return '';
  return 'muted';
});
// 严重建议忽略率 (从 severity_breakdown[critical] 取, 缺失时 fallback high)
// 跳过运行数: 后端 overview.runs 当前没给, 临时写 0 (后续 /summary 接入可读 by_status.skipped)
// Token 用量 — 数字格式化: <1k 显示原值, <1M 显示 K, >=1M 显示 M
function fmtTokens(n: number | null | undefined): string {
  if (n == null || n === 0) return '0';
  if (n < 1000) return String(n);
  if (n < 1_000_000) return (n / 1000).toFixed(n < 10_000 ? 1 : 0) + 'k';
  return (n / 1_000_000).toFixed(2) + 'M';
}

// MR 级 token: 时间线当前 MR 的所有 run 求和 (单 run 字段几乎为 0, 兜底就显示 0 不展示)
const timelineRunsTokensTotal = computed(() => {
  const runs = (timeline.value?.runs || []) as any[];
  return runs.reduce((s, r) => s + (Number(r?.total_tokens) || 0), 0);
});
const timelineRunsTokensTotalByCmd = computed(() => {
  const runs = (timeline.value?.runs || []) as any[];
  const m: Record<string, number> = {};
  for (const r of runs) {
    const t = Number(r?.total_tokens) || 0;
    const c = r?.command || 'unknown';
    if (t > 0) m[c] = (m[c] || 0) + t;
  }
  return Object.entries(m).map(([cmd, tokens]) => ({ cmd, tokens })).sort((a, b) => b.tokens - a.tokens);
});
const runsSkipped = computed(() => (overview.value?.runs as any)?.skipped ?? 0);
// LLM provider 展示: opencode / qodercli 各自给一个 emoji, 未知走 default
function llmProviderIcon(p?: string | null): string {
  if (!p) return '🧠';
  const k = p.toLowerCase();
  if (k === 'qodercli') return '🔮';
  if (k === 'opencode') return '💠';
  return '🧠';
}
const llmProviderSwitched = computed(() =>
  !!(timeline.value?.current_llm_provider && timeline.value?.last_llm_provider
     && timeline.value.current_llm_provider !== timeline.value.last_llm_provider));
const llmProviderTitle = computed(() => {
  const c = timeline.value?.current_llm_provider;
  const l = timeline.value?.last_llm_provider;
  if (!c) return 'LLM provider 未配置';
  if (l && l !== c) return `当前: ${c} (下次评审会用) · 最近一次 run: ${l}`;
  return `当前: ${c} (下次评审会用)`;
});
// 实际运行次数 = total - skipped (skipped 是 describe 检测无变更的内部行为, 不计入)
const effectiveRunCount = computed(() => Math.max((overview.value?.runs?.total ?? 0) - runsSkipped.value, 0));

function adoptKind(s: SuggestionRow): 'auto' | 'manual' | null {
  const src = s.adoption_source;
  if (src === 'ui_apply' || src === 'gitlab_resolve') return 'auto';
  if (src === 'manual_change' || src === 'adopt_command') return 'manual';
  if (src && src !== 'unknown') return null;
  if (!s.suggestion_id) return null;
  const a = actionsBySugId.value.get(s.suggestion_id);
  if (!a) return null;
  // a.action 已经被后端 _build_actions_from_events 归一化:
  //   'applied' (含 gitlab-resolve / ui-apply) → 自动, 'adopted_implicitly' (/adopt) → 手动.
  if (a.action === 'adopted_implicitly') return 'manual';
  return null;
}
/** 采纳事件的 note: auto = "commit {sha}", manual = 人类理由 */
function adoptNote(s: SuggestionRow): string {
  if (!s.suggestion_id) return '';
  return actionsBySugId.value.get(s.suggestion_id)?.note || '';
}

// 时间线抽屉
const tlOpen = ref(false);
const tlLoading = ref('');
const tlTitle = ref('MR 时间线');
const timeline = ref<TimelineResp | null>(null);

// 抽屉 MR 健康摘要 mini stat
const tlApplied = computed(() => (timeline.value?.suggestions || []).filter(s => s.state === 'applied').length);
const tlDismissed = computed(() => (timeline.value?.suggestions || []).filter(s => s.state === 'dismissed').length);
const tlResolved = computed(() => (timeline.value?.suggestions || []).filter(s => s.state === 'resolved').length);
const tlOpenCount = computed(() => (timeline.value?.suggestions || []).filter(s => s.state === 'open').length);
const tlSuperseded = computed(() => (timeline.value?.suggestions || []).filter(s => s.state === 'superseded').length);
const tlTotal = computed(() => (timeline.value?.suggestions || []).length);
// 顶部 bar 剩余空间: 用来填满 bar 100%, 避免 surface 透出成"白色"空段.
// 当 suggestions 总和 < 实际长度时, 用差额做"未分类"占位; 0 就不渲染.
const tlBarRemainder = computed(() => {
  const used = tlApplied.value + tlDismissed.value + tlResolved.value + tlOpenCount.value + tlSuperseded.value;
  return Math.max(tlTotal.value - used, 0);
});
const tlAdoptionRate = computed(() => tlTotal.value > 0 ? Math.round(tlApplied.value / tlTotal.value * 100) + '%' : '—');
const tlLastRun = computed(() => (timeline.value?.runs || [])[0]);
const tlHealthTitle = computed(() => '采纳率 ' + tlAdoptionRate.value + ' / ' + tlApplied.value + '/' + tlTotal.value);
// 时间线请求序号 —— 快速切换 MR 时, 旧请求的响应**晚到**会覆盖新 MR 的时间线
// (没序号保护时: 开 MR-A → 立刻开 MR-B → A 的响应后到 → 抽屉里显示的是 A 的数据).
// 所有写 timeline.value 的地方 (openTimeline / refreshTimeline) 写完前都比对序号.
let _tlReqSeq = 0;

async function openTimeline(m: MrRow) {
  const key = `${m.project_id}/${m.mr_id}`;
  const seq = ++_tlReqSeq;
  _tlCurrent = null;   // 旧 MR 的在途轮询结果作废
  tlLoading.value = key;
  tlTitle.value = `!${m.mr_id} · ${m.title || ''}`;
  timeline.value = null;
  tlOpen.value = true;
  try {
    const t = await getTimeline(m.project_id, m.mr_id, { silent: true });
    if (seq !== _tlReqSeq) return;   // 期间用户又开了别的 MR —— 这次响应作废
    if (!t?.mr) {
      // 空壳 (mr=null) 不是这个 MR 的真实数据 —— 当失败处理, 别让抽屉停在空白
      ElMessage.error('时间线加载失败: 后端暂时无响应，请稍后重试');
      tlOpen.value = false;
      return;
    }
    timeline.value = t;
  } catch (e: any) {
    if (seq !== _tlReqSeq) return;
    ElMessage.error('时间线加载失败: ' + (httpErrorText(errorStatus(e), errorDetail(e))));
    tlOpen.value = false;
  } finally {
    if (seq === _tlReqSeq) tlLoading.value = '';
  }
}
// 时间线抽屉自动刷新: 进行中 (started) 每 5s, 已结束每 15s, 抽屉关闭即停.
const TL_FAST_MS = 5000;
const TL_SLOW_MS = 15000;
let _tlTimer: number | null = null;
let _tlCurrent: { pid: number; mid: number } | null = null;
async function refreshTimeline() {
  if (!tlOpen.value || !_tlCurrent) return;
  const seq = _tlReqSeq;
  try {
    const t = await getTimeline(_tlCurrent.pid, _tlCurrent.mid, { silent: true });
    if (seq !== _tlReqSeq) return;   // 期间切了 MR / 关了抽屉 —— 旧数据别写进去
    // ⚠️ 只接受完整数据: 没有 mr 的响应 (上游失败时的空壳) 直接丢弃 ——
    //    覆盖上去会把已经显示的时间线擦成空白 ("信息只能维持一会" 的那条路径).
    if (t?.mr) timeline.value = t;
  } catch { /* 静默: 网络抖动不打扰用户, 下次 tick 再试 */ }
  scheduleNextTlTick();   // 不论成败都排下一次, 避免一次失败就停轮询
}
function scheduleNextTlTick() {
  stopTlTimer();
  if (!tlOpen.value || !_tlCurrent) return;
  const running = tlLastRun.value?.status === 'started';
  const ms = running ? TL_FAST_MS : TL_SLOW_MS;
  _tlTimer = window.setTimeout(refreshTimeline, ms);
}
function stopTlTimer() {
  if (_tlTimer != null) { window.clearTimeout(_tlTimer); _tlTimer = null; }
}
function startTlTimer() {
  // 重置 _tlCurrent 到当前 drawer 的 MR, 然后立刻刷一次再排下次
  const m = timeline.value?.mr;
  if (m) _tlCurrent = { pid: m.project_id, mid: m.mr_id };
  scheduleNextTlTick();
}
// 抽屉开关 + 当前 MR 变化都重排 timer
watch(tlOpen, (open) => {
  if (open) startTlTimer();
  else { _tlReqSeq++; stopTlTimer(); _tlCurrent = null; }  // 关抽屉: 在途响应一并作废
});
// 抽屉标题对应的 MR 变化时 (用户在不同 MR 间切), 同步 _tlCurrent 并重排
watch(() => timeline.value?.mr?.mr_id, () => {
  if (tlOpen.value) startTlTimer();
});
onUnmounted(stopTlTimer);

// 点 banner → 滚到 MR 列表 (失败行已用 .run-failed 红框高亮)
function scrollToMrTable() {
  const el = document.querySelector('.mr-tbl');
  if (el) (el as HTMLElement).scrollIntoView({ behavior: 'smooth', block: 'start' });
}

onMounted(reload);

// “已关闭”悬浮文案: 解释 resolved 含义 + 跟 processed 关联.
const resolvedHint = computed(() => '已关闭 = GitLab 解决主题但未走 apply / dismiss 的建议数。不计入已应用，但参与采纳率分母 (processed).');
// 各概览卡副标的概念性提示: 鼠标悬停展示字段含义/分母/告警阈值, 不夹带具体计数避免误导.
const mrSubHint = computed(() => {
  const m = overview.value?.mrs;
  if (!m) return 'MR 总数: ReviewAgent 抓取到的所有 Merge Request 数';
  return `MR 总数 ${m.total ?? 0} = 已合并 ${m.merged ?? 0} + 开放 ${m.open ?? 0} + 已关闭 ${m.closed ?? 0}。\n“关闭” 指 MR 被关闭但未合并, 区别于下面的"已关闭"建议.`;
});
const sugSubHint = computed(() => {
  const s = overview.value?.suggestions;
  if (!s) return '建议总数: 所有 ReviewAgent 评审产出的建议, 含 open / applied / dismissed / resolved';
  return `建议总数 ${s.total ?? 0} = 已应用 ${s.applied ?? 0} + 已忽略 ${s.dismissed ?? 0} + 已关闭 ${s.resolved ?? 0} + 待处理 ${s.open ?? 0}。\n“已关闭” 不算 apply, 不计为采纳, 但参与采纳率分母.`;
});
const adoptionSubHint = computed(() => {
  const s = overview.value?.suggestions;
  if (!s) return '建议采纳率 = 已应用 / 处理中 (applied+dismissed+resolved)';
  return `建议采纳率 = 已应用 ${s.applied ?? 0} / 处理中 ${s.processed ?? (s.applied ?? 0) + (s.dismissed ?? 0) + (s.resolved ?? 0)}\n分母为 processed, 含已关闭的 resolved, 跟"建议采纳率"主指标保持一致.`;
});
const runsSubHint = computed(() => {
  const r = overview.value?.runs;
  if (!r) return '运行成功率 = 成功运行 / 实际运行次数 (排除 skipped)';
  const total = r.total ?? 0;
  const skipped = r.skipped ?? 0;
  const failed = r.failed ?? 0;
  const effective = Math.max(total - skipped, 0);
  return `运行成功率 = (实际运行 ${effective} - 失败 ${failed}) / 实际运行 ${effective}。\n实际运行 = 总运行 ${total} - 跳过 ${skipped} (skipped 是 describe 检测无变更的内部行为, 不计入).\n失败次数 > 0 时, 上方"近期失败" banner 会显示对应 MR.`;
});

</script>

<style scoped>
.cr { display: flex; flex-direction: column; gap: 16px; }
.win-sel, .reload {
  background: var(--surface); border: 1px solid var(--border);
  color: var(--ink-700); padding: 6px 12px; border-radius: 8px;
  font-size: 12.5px; font-family: inherit; cursor: pointer;
}
.win-sel:hover, .reload:hover { background: var(--surface-sunken); color: var(--ink-900); }
.reload:disabled { opacity: 0.5; cursor: not-allowed; }
.win-custom { background: var(--surface); border: 1px solid var(--border); color: var(--ink-900); padding: 6px 8px; border-radius: 8px; font-size: 12.5px; font-family: var(--font-mono); width: 70px; }
.last-updated { font-size: 11.5px; color: var(--ink-500); padding: 6px 0; white-space: nowrap; }
/* 自动刷新开关: checkbox + "自动" 文字 + 倒计时. 关掉时灰, 开启时 primary 色 */
.auto-ref {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 5px 10px; border: 1px solid var(--border); border-radius: 8px;
  background: var(--surface); cursor: pointer; user-select: none;
  font-size: 12px; color: var(--ink-700);
}
.auto-ref input { cursor: pointer; margin: 0; }
.auto-ref:has(input:checked) {
  border-color: var(--primary); color: var(--primary); background: color-mix(in srgb, var(--primary) 8%, var(--surface));
}
.auto-cd {
  font-family: var(--font-mono); font-size: 11px; padding: 1px 5px;
  background: var(--surface-sunken); border-radius: 4px;
  color: var(--ink-500); min-width: 28px; text-align: center;
}
.spinning { display: inline-block; animation: spin 0.8s linear infinite; }
@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
.sort-btn { background: transparent; border: none; padding: 0; font: inherit; color: inherit; cursor: pointer; display: inline-flex; align-items: center; gap: 4px; }
.sort-btn:hover { color: var(--ink-900); }
.sort-marker { font-size: 10px; opacity: 0.6; }



.hd-r { display: flex; gap: 8px; align-items: center; }




/* 状态警告卡 (跟 Settings 命名对齐: warn-card, 跟 .stat .sub .warn 内联色标区分) */
.warn-card {
  display: flex; gap: 14px; align-items: flex-start;
  border: 1px dashed var(--warn);
  background: color-mix(in srgb, var(--warn) 6%, var(--surface-soft));
}
.warn-ic { font-size: 24px; flex-shrink: 0; }
.warn-t { font-size: 14px; font-weight: 700; color: var(--ink-900); margin-bottom: 2px; }
.warn-d { font-size: 12.5px; color: var(--ink-700); line-height: 1.6; }
.warn-d code { font-family: var(--font-mono); background: var(--surface-sunken); padding: 1px 6px; border-radius: 4px; }

/* 评审失败顶部 banner: 醒目但不刺眼, 跟 .warn-card 同级, 实心 (可点跳转) */
.banner {
  padding: 0;
  border-radius: var(--radius-card);
  font-size: 13px;
  border: 1px solid;
  user-select: none;
  transition: filter 0.15s ease;
  overflow: hidden;
}
.banner-hd {
  display: flex; align-items: center; gap: 12px;
  width: 100%;
  background: transparent;
  border: none;
  padding: 12px 18px;
  font: inherit; color: inherit;
  cursor: pointer;
  text-align: left;
}
.banner-hd:hover { filter: brightness(0.97); }
.banner .b-icon { font-size: 16px; flex-shrink: 0; }
.banner .b-text { flex: 1; }
.banner .b-text b { font-size: 15px; font-weight: 800; }
.banner .b-hint { font-size: 11.5px; opacity: 0.7; }
.banner-err {
  background: color-mix(in srgb, var(--err) 10%, var(--surface-soft));
  border-color: color-mix(in srgb, var(--err) 45%, var(--border));
  color: color-mix(in srgb, var(--err) 75%, var(--ink-900));
}
.banner-err .b-icon { color: var(--err); }
.failed-mr-list {
  padding: 8px 18px 12px;
  border-top: 1px solid color-mix(in srgb, var(--err) 25%, var(--border));
}
.failed-mr-list .tbl { margin-top: 8px; }
.failed-mr-list th { font-size: 11px; }
.failed-mr-list td { padding: 6px 8px; font-size: 12px; }
.failed-mr-list .err-cell { color: var(--err); max-width: 480px; max-height: 120px; overflow-y: auto; word-break: break-word; }
.failed-mr-list .err-cell::-webkit-scrollbar { width: 4px; }
.failed-mr-list .err-cell::-webkit-scrollbar-thumb { background: var(--border); border-radius: 2px; }
.failed-mr-list .link-btn-s { font-size: 11.5px; padding: 2px 8px; }
.failed-mr-list .err-text {
  display: inline-block;
  font-family: var(--font-mono); font-size: 11.5px; line-height: 1.5;
  color: color-mix(in srgb, var(--err) 85%, var(--ink-900));
  word-break: break-word; white-space: pre-wrap;
}
/* 上次命令: 失败语境用 err 淡色, 浅深主题都清晰 */
.failed-mr-list .cmd-tag-s {
  display: inline-block;
  background: color-mix(in srgb, var(--err) 14%, transparent);
  color: color-mix(in srgb, var(--err) 80%, var(--ink-900));
  border: 1px solid color-mix(in srgb, var(--err) 30%, transparent);
  padding: 1px 8px; border-radius: 4px; font-size: 10.5px; font-family: var(--font-mono);
}
.banner-foot { padding-top: 8px; display: flex; justify-content: flex-end; gap: 8px; }
/* ⚠️ 2026-10-30: 以前是 var(--text-dim) —— tokens.css 里**没有**这个变量,
   var() 引用未定义变量 → 该声明在计算值阶段失效 → color 回退成 inherit,
   暗色下继承到全亮的 --ink-900, 次要动作被渲染成最高优先级文字.
   改用确实存在的 --ink-500. hover 的 #e74c3c 也换成 var(--err)
   (暗色下 --err 是 #F87171, 跟硬编码色对不上). */
.ack-btn { border: 1px solid var(--border); background: transparent; color: var(--ink-500); border-radius: 4px; cursor: pointer; padding: 2px 7px; font-size: 12px; line-height: 1.2; }
.ack-btn:hover { color: var(--err); border-color: var(--err); }

/* 概览卡片 */
.stats { display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; }
@media (max-width: 1200px) { .stats { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 700px)  { .stats { grid-template-columns: repeat(2, 1fr); } }
.stat {
  background: var(--surface-soft); backdrop-filter: blur(8px);
  border: 1px solid var(--border); border-radius: var(--radius-card);
  padding: 14px 18px; box-shadow: var(--shadow-sm);
  display: flex; flex-direction: column; gap: 4px;
}
.stat .num { font-size: 22px; font-weight: 800; color: var(--ink-900); font-family: var(--font-mono); letter-spacing: -0.3px; }
.stat .lbl { font-size: 11.5px; color: var(--ink-500); font-weight: 600; }
.stat .sub { font-size: 11px; color: var(--ink-500); font-family: var(--font-mono); }
.stat.highlight { background: var(--primary-grad-soft); }
.stat.highlight .num {
  background: var(--primary-grad-text);
  -webkit-background-clip: text; background-clip: text;
  -webkit-text-fill-color: transparent; color: transparent;
}

/* 周报卡: 整张可点击, 右上角 › 暗示, hover/focus 状态明显 */
.stat-link { cursor: pointer; transition: transform 0.15s, border-color 0.15s, box-shadow 0.15s; }
.stat-link:hover { border-color: var(--primary); box-shadow: 0 0 0 1px var(--primary), var(--shadow-sm); transform: translateY(-1px); }
/* ⚠️ 2026-10-30: 以前注释写着 "hover/focus 状态明显", 实际**一条 focus 规则都没有**
   —— 因为它压根不可聚焦. 现在它能 Tab 到了, focus 态得画出来. */
.stat-link:focus-visible {
  outline: none;
  border-color: var(--primary);
  box-shadow: 0 0 0 2px var(--primary), var(--shadow-sm);
}
.stat-link:active { transform: translateY(0); }
.stat-link.stat-loading { opacity: 0.7; }
.wr-num { display: flex; align-items: center; gap: 6px; font-size: 18px !important; }
.wr-emoji { font-size: 18px; }
.wr-label { font-weight: 700; }
.wr-arrow { margin-left: auto; opacity: 0.45; font-size: 18px; font-weight: 400; transition: transform 0.15s, opacity 0.15s; }
.stat-link:hover .wr-arrow { opacity: 1; transform: translateX(2px); }

/* 周报抽屉 */
.wr-drawer-hd { display: flex; align-items: center; gap: 8px; }
.wr-drawer-emoji { font-size: 20px; }
.wr-drawer-title { font-weight: 600; font-size: 14px; }
.wr-meta { display: flex; gap: 16px; font-size: 11px; color: var(--ink-500); padding-bottom: 12px; border-bottom: 1px solid var(--border); margin-bottom: 14px; flex-wrap: wrap; align-items: center; }
/* 周选择器 (2026-11-25) */
.wr-week { display: inline-flex; align-items: center; gap: 6px; margin-left: auto; }
.wr-week-lbl { color: var(--ink-500); font-size: 11px; }
.wr-week-sel {
  font: inherit; font-size: 11.5px; padding: 3px 8px; border-radius: 6px;
  border: 1px solid var(--border); background: var(--surface-soft); color: var(--ink-800);
  cursor: pointer; max-width: 180px;
}
.wr-week-sel:disabled { opacity: 0.6; cursor: progress; }
.wr-week-load { font-size: 11px; color: var(--ink-500); }
.wr-section { margin-bottom: 18px; }
.wr-section h3 { font-size: 13px; font-weight: 700; color: var(--ink-700); margin: 0 0 10px; padding-bottom: 6px; border-bottom: 1px dashed var(--border); }
.wr-stats { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; margin-bottom: 12px; }
.wr-stat { padding: 8px 10px; background: var(--surface-soft); border: 1px solid var(--border); border-radius: 8px; text-align: center; }
.wr-stat.ok { background: color-mix(in srgb, var(--ok) 10%, transparent); }
.wr-stat.err { background: color-mix(in srgb, var(--err) 10%, transparent); }
.wr-stat.mute { background: color-mix(in srgb, var(--ink-500) 10%, transparent); }
.wr-stat.hl { background: var(--primary-grad-soft); }
.wr-stat-num { font-size: 18px; font-weight: 800; font-family: var(--font-mono); color: var(--ink-900); }
.wr-stat-k { font-size: 10.5px; color: var(--ink-500); margin-top: 2px; }
.wr-cmds { display: flex; flex-direction: column; gap: 4px; margin-bottom: 10px; }
.wr-cmd-row { display: grid; grid-template-columns: 80px 1fr 80px; gap: 10px; align-items: center; font-size: 11.5px; }
.wr-cmd-name { font-weight: 600; color: var(--ink-700); }
.wr-cmd-bar { height: 6px; background: var(--surface-sunken); border-radius: 3px; overflow: hidden; }
.wr-cmd-fill { display: block; height: 100%; background: var(--primary-grad); border-radius: 3px; }
.wr-cmd-num { text-align: right; color: var(--ink-700); }
.wr-cmd-num .err { color: var(--err); }
.wr-top-mrs, .wr-mr-list { margin-top: 8px; }
.wr-sub-h { font-size: 11.5px; font-weight: 600; color: var(--ink-500); margin-bottom: 6px; }
.wr-top-mr, .wr-mr-row { display: flex; align-items: center; gap: 8px; padding: 4px 0; font-size: 12px; border-bottom: 1px dashed var(--border); }
.wr-top-mr:last-child, .wr-mr-row:last-child { border-bottom: none; }
.wr-top-mr-title, .wr-mr-title { color: var(--ink-900); flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.wr-mr-author { font-size: 11px; color: var(--ink-500); }
.wr-row-stats { display: flex; gap: 16px; flex-wrap: wrap; font-size: 12px; color: var(--ink-700); margin-bottom: 10px; }
.wr-row-stats b { color: var(--ink-900); font-weight: 700; }
.wr-llm { margin-top: 10px; }
.wr-llm-text { font-size: 12px; line-height: 1.65; color: var(--ink-700); white-space: pre-wrap; word-wrap: break-word; background: var(--surface-soft); padding: 12px 14px; border-radius: 8px; border: 1px solid var(--border); max-height: 50vh; overflow-y: auto; font-family: inherit; margin: 0; }
.wr-llm-text::-webkit-scrollbar { width: 6px; }
.wr-llm-text::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }

/* 三卡组合: 左列 2 行(规则) + 右列跨 2 行(作者); 1.6:1 列比让规则类有足够横向空间堆 pill */
.cluster-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr);
  grid-template-areas:
    "dismiss author"
    "rules   author";
  gap: 16px;
  align-items: stretch;
}
.cluster-grid .card-dismiss { grid-area: dismiss; min-width: 0; }
.cluster-grid .card-rules   { grid-area: rules;   min-width: 0; }
.cluster-grid .card-author  { grid-area: author;  min-width: 0; }
/* 视觉轻提示: 规则类左缘蓝, 作者右缘紫 — 靠细微色条带出维度聚类, 不抢卡片整体观感 */
.cluster-grid .card-dismiss,
.cluster-grid .card-rules   { border-left: 2px solid rgba(56, 139, 253, 0.35); }
.cluster-grid .card-author  { border-left: 2px solid rgba(139, 92, 246, 0.30); }
@media (max-width: 1100px) {
  .cluster-grid {
    grid-template-columns: 1fr;
    grid-template-areas:
      "dismiss"
      "rules"
      "author";
  }
}

/* 通用 card */
.card {
  background: var(--surface-soft); backdrop-filter: blur(8px);
  border: 1px solid var(--border); border-radius: var(--radius-card);
  padding: 16px 18px; box-shadow: var(--shadow-sm);
  display: flex; flex-direction: column; gap: 10px;
}
.card-hd { display: flex; justify-content: space-between; align-items: center; margin: 0; }
.card-hd h2 { font-size: 14.5px; font-weight: 700; margin: 0; color: var(--ink-900); }
.card-hd .cnt { font-size: 11.5px; color: var(--ink-500); font-family: var(--font-mono); }
.card-hd .mr-tools { display: flex; align-items: center; gap: 8px; flex: 1; justify-content: flex-end; }
.mr-search {
  background: var(--surface); border: 1px solid var(--border); color: var(--ink-900);
  padding: 5px 10px; border-radius: 6px; font-size: 12px; min-width: 220px;
  outline: none; transition: border-color .15s, box-shadow .15s;
}
.mr-search:focus { border-color: var(--primary); box-shadow: 0 0 0 2px color-mix(in srgb, var(--primary) 15%, transparent); }
.mr-search::placeholder { color: var(--ink-500); }
.mr-state-sel {
  background: var(--surface); border: 1px solid var(--border); color: var(--ink-900);
  padding: 5px 8px; border-radius: 6px; font-size: 12px; cursor: pointer; outline: none;
}
.mr-state-sel:focus { border-color: var(--primary); }

.empty { padding: 40px 12px; text-align: center; color: var(--ink-500); font-size: 12.5px; }
.empty.sm { padding: 14px; }
.loading { padding: 30px; text-align: center; color: var(--ink-500); font-size: 12.5px; }

/* 严重等级告警 stat 卡 (.alert 通用, .hot 仅当 dismissed > 0 边缘提一档)
   色板: critical 用主题 --err 弱化, hot 时换成 --err 强色; 整体不刺眼 */
.alert { border-color: var(--border); }
.alert .num { color: var(--ink-900); }
.alert .num.zero { opacity: 0.45; }   /* dismissed=0 时数字淡化, 不当告警 */
.alert.hot { border-color: color-mix(in srgb, var(--err) 35%, var(--border)); background: color-mix(in srgb, var(--err) 4%, var(--surface-soft)); }
.alert.hot .num { color: var(--err); }

/* 严重等级分布卡 */
.sev-card { margin-bottom: 16px; }
.sev-body { padding: 4px 14px 14px; display: flex; flex-direction: column; gap: 12px; }
/* sev-card 标题行: 标题 / 桶数 / 内联 legend / 整体采纳率, 都同一 row,
   让 legend 跟着 header 走, 不再占独立行 */
.sev-card-hd { flex-wrap: wrap; row-gap: 6px; column-gap: 12px; }
.sev-head-count { color: var(--ink-500); font-family: var(--font-mono); font-size: 11.5px; }
.sev-head-legend { display: inline-flex; align-items: center; gap: 10px; margin-left: 8px; padding-left: 12px; border-left: 1px solid var(--border); font-size: 11px; color: var(--ink-500); flex-wrap: wrap; }
.sev-legend-item { display: inline-flex; align-items: center; gap: 4px; }
.legend-swatch { display: inline-block; width: 8px; height: 8px; border-radius: 2px; }
/* swatch 色调跟 bar segment 严格一致, 但更薄 */
.legend-swatch.seg-applied   { background: color-mix(in srgb, var(--ok)      35%, transparent); }
.legend-swatch.seg-dismissed { background: color-mix(in srgb, var(--ink-500) 30%, transparent); }
.legend-swatch.seg-open      { background: color-mix(in srgb, var(--warn)    35%, transparent); }
.legend-swatch.seg-superseded{ background: color-mix(in srgb, var(--primary) 25%, transparent); }
.sev-head-summary { margin-left: auto; color: var(--ink-700); font-weight: 600; font-size: 12.5px; }

/* 严重等级行级列表: 每个 severity 一行, 行内堆叠 state segment (整行宽度 = 100%) */
.sev-rows-list { display: flex; flex-direction: column; gap: 10px; margin-bottom: 14px; }
.sev-row-line { display: flex; flex-direction: column; gap: 5px; }
.sev-row-hd { display: flex; align-items: center; justify-content: space-between; font-size: 12.5px; }
.sev-row-name { display: inline-flex; align-items: center; gap: 6px; color: var(--ink-900); font-weight: 600; }
.sev-row-meta { display: inline-flex; align-items: baseline; gap: 10px; }
.sev-row-total { font-size: 11.5px; color: var(--ink-500); font-family: var(--font-mono); }
.sev-row-rate { font-size: 12.5px; color: var(--ok); font-family: var(--font-mono); font-weight: 700; }

/* bar 行: 全宽, 堆 state segment */
.sev-row-bar {
  display: flex;
  width: 100%;
  height: 22px;
  border-radius: 4px;
  overflow: hidden;
  background: var(--surface-sunken);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--ink-900) 6%, transparent);
}
.seg {
  height: 100%;
  min-width: 0;
  display: flex; align-items: center; justify-content: center;
  font-size: 10.5px; font-weight: 700;
  color: rgba(255,255,255,0.92);
  font-family: var(--font-mono);
  border-right: 1px solid rgba(255,255,255,0.45);
  transition: opacity 0.15s ease;
}
.seg:last-child { border-right: none; }
.seg:hover { opacity: 0.78; }
.seg-applied   { background: color-mix(in srgb, var(--ok)      35%, transparent); }
.seg-dismissed { background: color-mix(in srgb, var(--ink-500) 30%, transparent); }
.seg-open      { background: color-mix(in srgb, var(--warn)    40%, transparent); }
.seg-superseded{ background: color-mix(in srgb, var(--primary) 22%, transparent); }

/* 行级 dot (legend 重用) */
.sev-legend-dot { width: 8px; height: 8px; border-radius: 2px; flex-shrink: 0; display: inline-block; }
.sev-legend-dot.sev-c1 { background: var(--err); }
.sev-legend-dot.sev-c2 { background: var(--warn); }
.sev-legend-dot.sev-c3 { background: var(--primary); }
.sev-legend-dot.sev-c4 { background: var(--ink-500); }
.sev-badge {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 600;
  background: var(--surface-sunken);
  color: var(--ink-700);
}
.sev-badge::before {
  content: '';
  display: inline-block;
  width: 7px; height: 7px;
  border-radius: 50%;
  background: currentColor;
}
/* 主题化 — 用 color-mix 跟 .b-ok/.b-info/.b-warn/.b-err 同款 */
.sev-badge.sev-c1 { background: color-mix(in srgb, var(--err)     13%, transparent); color: var(--err); }
.sev-badge.sev-c2 { background: color-mix(in srgb, var(--warn)    18%, transparent); color: color-mix(in srgb, var(--warn) 80%, var(--ink-900)); }
.sev-badge.sev-c3 { background: color-mix(in srgb, var(--primary) 13%, transparent); color: var(--primary); }
.sev-badge.sev-c4 { background: color-mix(in srgb, var(--ink-500) 13%, transparent); color: var(--ink-700); }

/* 时间线抽屉 severity pill (复用 sev-badge 配色, 透明度稍强以便在浅色卡上突出) */
.sev-pill.sev-c1 { background: color-mix(in srgb, var(--err)     16%, transparent); color: var(--err); }
.sev-pill.sev-c2 { background: color-mix(in srgb, var(--warn)    22%, transparent); color: color-mix(in srgb, var(--warn) 80%, var(--ink-900)); }
.sev-pill.sev-c3 { background: color-mix(in srgb, var(--primary) 16%, transparent); color: var(--primary); }
.sev-pill.sev-c4 { background: color-mix(in srgb, var(--ink-500) 16%, transparent); color: var(--ink-700); }

/* 规则柱图 */
.rules { display: flex; flex-direction: column; gap: 6px; }
/* ⚠️ 2026-11-25: 名字列原来只有 220px + ellipsis → 长规则名被截成
   「CODE-RULE-COMMON-DOCSTRING-REQUIRE…」. 改成: 名字列自适应 + 换行,
   整行 grid 也不再固定 4 列 (窄屏时 4 列会挤爆). */
.rule-row { display: grid; grid-template-columns: minmax(240px, max-content) 1fr 56px 64px; gap: 10px; align-items: center; font-size: 12px; }
.rule-k {
  font-family: var(--font-mono); font-size: 11.5px; color: var(--ink-700);
  overflow-wrap: anywhere; word-break: break-word; line-height: 1.35;
}
/* 聚类标记: 这一类合并了多少个原始规则键 (如 R-OTHER +362) */
.rule-merged {
  display: inline-block; margin-left: 5px; padding: 0 5px; border-radius: 8px;
  font-family: var(--font-body); font-size: 10px; font-weight: 600;
  background: color-mix(in srgb, var(--ink-500) 14%, transparent);
  color: var(--ink-600); vertical-align: 1px; white-space: nowrap;
}
.rule-search {
  font: inherit; font-size: 11.5px; padding: 3px 8px; border-radius: 6px;
  border: 1px solid var(--border); background: var(--surface-soft); color: var(--ink-800);
  width: 160px; max-width: 30%;
}
.rule-search:focus { outline: 2px solid color-mix(in srgb, var(--primary) 40%, transparent); outline-offset: 1px; }
.rule-toggle {
  font: inherit; font-size: 11px; padding: 3px 9px; border-radius: 6px; cursor: pointer;
  border: 1px solid var(--border); background: var(--surface-soft); color: var(--ink-700);
  white-space: nowrap;
}
.rule-toggle:hover { border-color: var(--primary); color: var(--primary); }
@media (max-width: 900px) {
  .rule-row { grid-template-columns: 1fr; }
  .rule-bar { display: none; }
}
.rule-bar { height: 6px; background: var(--surface-sunken); border-radius: 4px; overflow: hidden; }
.bar-fill { height: 100%; background: var(--primary-grad); border-radius: 4px; transition: width 0.3s ease; }
.rule-n { color: var(--ink-700); text-align: right; font-size: 11.5px; }
.rule-n .unit { color: var(--ink-500); font-size: 10px; margin-left: 1px; }
.rule-ap { color: var(--ink-700); text-align: right; font-size: 11.5px; display: inline-flex; gap: 4px; justify-content: flex-end; align-items: baseline; }
.rule-ap .ap { font-weight: 600; }
.rule-ap .dp { color: var(--ink-500); font-weight: 400; font-size: 10.5px; }
.rule-ap.muted { color: var(--ink-500); font-weight: 400; }
.rule-ap.high  { color: var(--ok); font-weight: 600; }
.rule-ap.mid   { color: var(--ink-900); font-weight: 600; }
.rule-ap.low   { color: var(--warn); font-weight: 600; }
.run-row .tokens { color: var(--ink-500); font-size: 10.5px; }

/* LLM provider 展示: 抽屉元信息 + run-row chip 共用 */
.llm-pill {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 1px 8px; border-radius: 10px;
  background: color-mix(in srgb, var(--primary) 12%, transparent);
  color: var(--primary); font-size: 11px; font-weight: 600;
  font-family: var(--font-mono);
}
.llm-last { margin-left: 8px; font-size: 10.5px; color: var(--ink-500); font-family: var(--font-mono); }
.llm-chip {
  padding: 1px 6px; border-radius: 6px;
  background: color-mix(in srgb, var(--ink-500) 8%, transparent);
  color: var(--ink-700); font-size: 10.5px;
}
.sug-row .adopt-vstat { color: var(--ink-500); font-weight: 400; font-size: 10.5px; margin-left: 2px; }
.sug-row .adopt-stale { color: var(--warn); font-weight: 600; font-size: 10.5px; margin-left: 4px; }
.mr-tbl .desc-tag { margin-left: 4px; font-size: 10.5px; opacity: 0.7; cursor: help; }
.stat .sub .sub-tip { color: var(--ink-500); margin-left: 4px; font-weight: 400; }
.stat .sub .warn { color: var(--warn); font-weight: 600; }

/* 表格 */
/* ⚠️ 2026-10-30: 表格外面套一层 .tbl-wrap ——
   以前表格直接躺在卡片里, 列宽下限 (.mr-t max-width:380px / .mr-sug-cell min-width:120px)
   撑出的 min-content 宽度 (实测 ~608px) 会**穿透卡片圆角边框**,
   窄屏还会把 .tm-main 顶出一条横向滚动条 (375px 视口下溢出 552px).
   现在超宽部分在 .tbl-wrap 里自己横滑, 不再撑破卡片. */
.tbl-wrap {
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}
/* ⚠️ min-width 不能省 —— 只加 overflow 不加 min-width 的话,
   窄屏下表格还是会被压成一团 (列内容互相挤在一起). */
.tbl { width: 100%; min-width: 720px; border-collapse: collapse; font-size: 12.5px; }
/* ⚠️ 紧凑表 (作者分布 / 被忽略的规则) 只有 3~5 列, 沿用 720px 会让它们在窄卡片里
   平白多出一条横向滚动条 (桌面端反而是倒退) —— 给它们自己的下限 */
.reason-tbl, .card-author .tbl { min-width: 520px; }
.tbl th, .tbl td { padding: 8px 10px; text-align: left; border-bottom: 1px solid var(--border); }
.tbl th { font-size: 11.5px; font-weight: 600; color: var(--ink-500); text-transform: uppercase; letter-spacing: 0.04em; }
.tbl td.r, .tbl th.r { text-align: right; }
.tbl tbody tr:hover { background: var(--surface-sunken); }
.tbl tbody tr:last-child td { border-bottom: none; }
.cmds { display: flex; gap: 4px; flex-wrap: wrap; }
.cmd-tag {
  display: inline-flex; align-items: center; gap: 4px;
  background: var(--primary-grad-soft); border: 1px solid transparent;
  font-size: 10.5px; font-weight: 600; padding: 1px 7px; border-radius: var(--radius-pill);
  color: var(--ink-900);
}

/* MR 列表 */
.mr-tbl td { vertical-align: top; }
.mr-t { display: flex; flex-direction: column; gap: 2px; max-width: 380px; }
.mr-link { font-family: var(--font-mono); font-weight: 700; color: var(--primary); text-decoration: none; font-size: 12px; }
.mr-link:hover { text-decoration: underline; }
.mr-title { font-size: 12.5px; color: var(--ink-700); overflow: hidden; text-overflow: ellipsis; display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; }
.branches { font-size: 11.5px; color: var(--ink-700); }
.mr-tbl tr.merged { opacity: 0.7; }   /* merged + closed 共用置灰 */

/* MR 列表分页 footer: 左侧范围 + 每页大小, 右侧翻页 */
.mr-pager {
  display: flex; justify-content: space-between; align-items: center;
  padding: 10px 4px 2px; border-top: 1px dashed var(--border); margin-top: 4px;
  font-size: 11.5px; color: var(--ink-500); font-family: var(--font-mono);
}
.mr-pager .pg-l { display: flex; align-items: center; gap: 14px; }
.mr-pager .pg-info { color: var(--ink-700); }
.mr-pager .pg-size { display: inline-flex; align-items: center; gap: 6px; }
.mr-pager .pg-sel {
  font-family: var(--font-mono); font-size: 11.5px; padding: 2px 6px;
  border: 1px solid var(--border); border-radius: 5px; background: var(--surface);
  color: var(--ink-900); cursor: pointer;
}
.mr-pager .pg-r { display: flex; align-items: center; gap: 6px; }
.mr-pager .pg-cur {
  padding: 0 8px; color: var(--ink-700); font-weight: 600;
}
.mr-pager .pg-btn {
  min-width: 26px; height: 24px; padding: 0 6px;
  background: var(--surface); border: 1px solid var(--border); border-radius: 5px;
  font-family: var(--font-mono); font-size: 13px; line-height: 1; color: var(--ink-700);
  cursor: pointer;
}
.mr-pager .pg-btn:hover:not(:disabled) {
  border-color: var(--primary); color: var(--primary); background: var(--primary-50, var(--surface));
}
.mr-pager .pg-btn:disabled { opacity: 0.4; cursor: not-allowed; }

/* 建议列: 紧凑两行 (主: 建议总数 / 副: ✓采纳 ✗忽略 ⏵待处理) */
.mr-sug-cell { vertical-align: middle; min-width: 120px; }
.mr-sug { display: flex; flex-direction: column; gap: 2px; line-height: 1.25; }
.ms-total { display: flex; align-items: baseline; gap: 4px; }
.ms-n { font-family: var(--font-mono); font-size: 13px; font-weight: 700; color: var(--ink-900); }
.ms-k { font-size: 10.5px; color: var(--ink-500); }
.ms-line { display: flex; gap: 8px; font-size: 10.5px; font-family: var(--font-mono); }
.ms-ok       { color: var(--ok); }   /* 采纳 — 绿 */
.ms-dismissed{ color: var(--ink-500); }  /* 忽略 — 中性灰 */
.ms-open     { color: var(--primary); }  /* 待处理 — 蓝 */
.ms-empty    { color: var(--ink-500); font-size: 12px; }

.link-btn {
  background: transparent; border: 1px solid var(--border); color: var(--primary);
  padding: 3px 10px; border-radius: 6px; font-size: 11.5px; font-family: inherit; cursor: pointer;
}
.link-btn:hover { background: var(--primary-grad-soft); border-color: transparent; }
.link-btn:disabled { opacity: 0.5; cursor: not-allowed; }
/* 评审失败: 按钮变红 + 醒目 ⚠ 标, 点进去看时间线详情 */
.link-btn.link-btn-err {
  color: var(--err);
  border-color: color-mix(in srgb, var(--err) 50%, transparent);
  background: color-mix(in srgb, var(--err) 8%, transparent);
  font-weight: 600;
}
.link-btn.link-btn-err:hover {
  background: color-mix(in srgb, var(--err) 16%, transparent);
  border-color: color-mix(in srgb, var(--err) 70%, transparent);
}
.link-btn .btn-warn { margin-right: 3px; font-size: 12px; }

/* MR 行评审失败: 左侧红边 + 极淡红底, 不夺主但一眼能看见 */
.mr-tbl tbody tr.run-failed {
  box-shadow: inset 3px 0 0 0 var(--err);
  background: color-mix(in srgb, var(--err) 4%, transparent);
}
.mr-tbl tbody tr.run-failed:hover {
  background: color-mix(in srgb, var(--err) 9%, var(--surface-sunken));
}
.mr-tbl tbody tr.run-failed .mr-link { color: var(--err); }

/* badge */
.badge {
  display: inline-flex; align-items: center;
  font-size: 10.5px; font-weight: 600; padding: 1px 8px;
  border-radius: var(--radius-pill);
  background: var(--surface-sunken); color: var(--ink-700);
  font-family: var(--font-mono);
  /* 状态 / 严重等级 / 类型: 中文徽章不要按字换行, 避免被窄列挤成 "开\n放". */
  white-space: nowrap;
}
.badge.sm { padding: 0 6px; font-size: 10px; }
.b-ok { background: color-mix(in srgb, var(--ok) 18%, transparent); color: var(--ok); }
.b-info { background: color-mix(in srgb, var(--primary) 15%, transparent); color: var(--primary); }
/* ⚠️ 2026-10-30: 以前是 color-mix(in srgb, var(--primary) 22%, white) ——
   white 是**硬编码不透明色**, 暗色主题下算出来是近白底 (#D4E3FD) + 蓝字,
   对比度只有 2.86:1 (AA 要 4.5:1), 是暗色页面上最亮的一块白板.
   改成跟 .b-info / .b-warn 一样的 transparent 混合. */
.b-info-strong { background: color-mix(in srgb, var(--primary) 22%, transparent); color: var(--primary); border: 1px solid color-mix(in srgb, var(--primary) 35%, transparent); }
.b-warn { background: color-mix(in srgb, var(--warn) 18%, transparent); color: var(--warn); }
.b-err { background: color-mix(in srgb, var(--err) 18%, transparent); color: var(--err); }
.b-progress { background: color-mix(in srgb, #F59E0B 22%, transparent); color: #B45309; border: 1px solid color-mix(in srgb, #F59E0B 35%, transparent); }

/* 深色主题覆盖: 亮橙文字 + 深橙底
   ⚠️ 用 `html.dark` (class) 而不是 `[data-theme="dark"]` (属性) ——
      主题 store 在 auto 模式下写的是 data-theme="auto", 而 auto **是默认模式**,
      老选择器命中不了 → 暗色下这条橙底规则不生效, "进行中"徽章退回浅色底 + 深橙字. */
html.dark .b-progress { background: color-mix(in srgb, #FBBF24 22%, transparent); color: #FBBF24; border-color: color-mix(in srgb, #FBBF24 40%, transparent); }
/* 淡红: closed MR 用, 比 .b-err 弱, 不刺眼 */
.b-err-soft { background: color-mix(in srgb, var(--err) 10%, transparent); color: color-mix(in srgb, var(--err) 80%, var(--ink-700)); }
.b-mute { background: var(--surface-sunken); color: var(--ink-500); }

/* drawer 样式复用 KnowledgeManage 的 .dt-* / .dt-pre 等 */
.dt { display: flex; flex-direction: column; gap: 8px; }
.dt-row { display: grid; grid-template-columns: 80px 1fr; gap: 10px; font-size: 12.5px; }
.dt-k { color: var(--ink-500); font-size: 11.5px; }
.dt-v { color: var(--ink-900); }
.dt-v.mono { font-family: var(--font-mono); font-size: 11.5px; }
.dt-sep { font-size: 12.5px; font-weight: 700; color: var(--ink-700); margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--border); }

/* 抽屉 MR 健康摘要 */
.dt-health { background: var(--surface-sunken); border: 1px solid var(--border); border-radius: 8px; padding: 10px 14px; margin-bottom: 14px; display: flex; flex-direction: column; gap: 8px; }
.dt-h-bar { display: flex; height: 10px; border-radius: 4px; overflow: hidden; background: var(--surface-sunken); box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--ink-900) 8%, transparent); }
/* 未铺满的剩余段: 极淡斜纹, 提示"无数据"但不抢 5 类 segment 的颜色 */
.dt-h-placeholder { background: repeating-linear-gradient(45deg, color-mix(in srgb, var(--ink-500) 14%, transparent) 0 4px, transparent 4px 8px); }
.dt-h-seg { min-width: 0; }
.dt-h-applied    { background: color-mix(in srgb, var(--ok)      55%, transparent); }
.dt-h-dismissed  { background: color-mix(in srgb, var(--ink-500) 50%, transparent); }
/* 已关闭 (resolved, GitLab 直接解决主题但未 apply/dismiss): 偏冷色调, 跟 dismissed (灰) 区分
   ⚠️ 2026-10-30: 以前用 var(--info) —— 但 tokens.css 里**没有 --info** 这个 token
      (只有 --ok/--warn/--err), color-mix() 引用未定义变量 → 整条声明失效 →
      背景回到 transparent, "已关闭 (resolved)" 那一段在界面上**根本不存在**,
      用户不知道有多少条已关闭建议. 改用确实存在的 --ink-500. */
.dt-h-resolved   { background: color-mix(in srgb, var(--ink-500) 50%, transparent); }
.dt-h-open       { background: color-mix(in srgb, var(--warn)    60%, transparent); }
.dt-h-superseded { background: color-mix(in srgb, var(--primary) 30%, transparent); }
.dt-h-mini { display: flex; gap: 14px; flex-wrap: wrap; font-size: 11.5px; }
.dt-h-tokens { font-size: 12px; color: var(--ink-700); display: flex; gap: 6px; flex-wrap: wrap; align-items: center; padding: 0 2px; }
.dt-h-tokens b { color: var(--primary); font-family: var(--font-mono); font-weight: 700; }
.dt-h-tokens .sub-tip { color: var(--ink-500); font-weight: 400; }
.dt-h-stat { display: inline-flex; align-items: baseline; gap: 4px; color: var(--ink-700); }
.dt-h-stat b { font-family: var(--font-mono); font-size: 13px; font-weight: 700; color: var(--ink-900); }
.dt-h-stat.ok   b { color: var(--ok); }
.dt-h-stat.mute b { color: var(--ink-500); }
.dt-h-stat.dt-h-warn b { color: var(--warn); }
.dt-h-stat.last-run { font-size: 11px; }
.dt-h-stat.last-run .run-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--ok); display: inline-block; margin-right: 4px; }
.dt-h-stat.last-run.bad .run-dot { background: var(--err); }

.runs { display: flex; flex-direction: column; gap: 4px; }
.run-row { display: flex; gap: 8px; align-items: center; font-size: 11.5px; padding: 5px 0; border-bottom: 1px dashed var(--border); flex-wrap: wrap; }
.run-row:last-child { border-bottom: none; }
.run-row .small { color: var(--ink-500); }
.run-row .model { color: var(--ink-700); }
.run-row .err { color: var(--err); }
.run-row .retry-btn { margin-left: auto; font-size: 11px; line-height: 1.6; padding: 1px 10px; border-radius: 6px; border: 1px solid color-mix(in srgb, var(--err) 40%, transparent); background: color-mix(in srgb, var(--err) 8%, transparent); color: var(--err); cursor: pointer; }
.run-row .retry-btn:hover:not(:disabled) { background: color-mix(in srgb, var(--err) 16%, transparent); }
.run-row .retry-btn:disabled { opacity: .5; cursor: default; }

.sugs { display: flex; flex-direction: column; gap: 6px; }
.sug-row { display: grid; grid-template-columns: auto 1fr; gap: 10px; padding: 8px 10px; background: var(--surface-sunken); border-radius: 8px; align-items: start; }
.sug-row.s-applied { opacity: 0.65; }
.sug-row.s-dismissed { opacity: 0.45; }
.sug-l { display: flex; flex-direction: column; gap: 4px; align-items: flex-start; min-width: 68px; flex-shrink: 0; }
/* 手动采纳小标: 紧跟 [已采纳] 徽章下面, 居中. 文字用 primary 提色, 跟 [已采纳] 区分但低调 */
.adopt-sub { font-size: 10.5px; opacity: .9; font-weight: 600; letter-spacing: 0.04em; padding: 1px 7px; border-radius: 10px; border: 1px solid transparent; line-height: 1.4; white-space: nowrap; }
.adopt-sub-auto   { color: color-mix(in srgb, var(--ink-700) 80%, var(--ink-500)); border-color: color-mix(in srgb, var(--ink-700) 25%, transparent); background: color-mix(in srgb, var(--ink-700) 6%, transparent); }
/* ⚠️ 2026-10-30: 以前是硬编码 #0369a1 —— 暗色主题下对比度只有 2.74:1 (不达标).
   改走 --primary token, 浅深主题都跟着走. */
.adopt-sub-manual { color: var(--primary); border-color: color-mix(in srgb, #0ea5e9 45%, transparent); background: color-mix(in srgb, #0ea5e9 12%, transparent); }
.sug-l .imp { color: var(--warn); font-size: 10px; letter-spacing: -1px; }
.sug-body { display: flex; flex-direction: column; gap: 3px; min-width: 0; }
.sug-loc { font-size: 11px; color: var(--ink-700); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sug-sum { font-size: 12.5px; color: var(--ink-900); }
.sug-rules { display: flex; gap: 4px; flex-wrap: wrap; }
.sug-rules code { font-family: var(--font-mono); font-size: 10px; background: var(--surface); border: 1px solid var(--border); padding: 0 5px; border-radius: 4px; color: var(--ink-700); }
.sug-reason { font-size: 11px; color: var(--ink-700); line-height: 1.5; word-break: break-word; margin-top: 2px; }
.sug-reason-k { color: var(--ink-500); margin-right: 6px; }
.sug-reason-auto { color: var(--primary); font-weight: 600; }   /* pr-agent auto-apply-commit 触发的 dismiss, 替人类决策时不显示 SHA, 显示成友好占位 */

/* 被忽略规则汇总卡 (按 reason 分布) */
.reason-tbl .cell-k { max-width: 240px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.reason-tbl .cell-n { font-weight: 600; }
.reason-tbl .cell-n-hot { color: var(--warn); }
.reason-tbl .cell-r { vertical-align: top; }
.reason-wrap { display: flex; gap: 4px; flex-wrap: wrap; align-items: center; max-width: 360px; }
.reason-pill {
  display: inline-flex; align-items: center; gap: 5px;
  font-size: 11px; line-height: 1.4;
  padding: 1px 8px; border-radius: 10px;
  background: var(--surface-sunken); color: var(--ink-700);
  border: 1px solid var(--border);
  max-width: 100%;
  cursor: help;       /* hint: title 里有完整 reason */
}
.reason-label {
  max-width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.reason-pill b { color: var(--ink-500); font-weight: 600; font-size: 10.5px; }
/* 语义色 (按 reasonPillCls) */
.reason-pill.rp-test    { background: color-mix(in srgb, var(--primary) 12%, var(--surface)); color: var(--primary); border-color: color-mix(in srgb, var(--primary) 30%, var(--border)); }
.reason-pill.rp-test b  { color: var(--primary); opacity: .8; }
.reason-pill.rp-ignore  { background: var(--surface); color: var(--ink-500); border-style: dashed; }
.reason-pill.rp-warn    { background: color-mix(in srgb, var(--warn) 15%, var(--surface)); color: var(--warn); border-color: color-mix(in srgb, var(--warn) 35%, var(--border)); }
.reason-pill.rp-warn b  { color: var(--warn); opacity: .8; }
.reason-pill.rp-later   { background: color-mix(in srgb, #8b5cf6 12%, var(--surface)); color: #8b5cf6; border-color: color-mix(in srgb, #8b5cf6 30%, var(--border)); }
.reason-pill.rp-later b { color: #8b5cf6; opacity: .8; }
.reason-empty { color: var(--ink-500); font-size: 11.5px; }
.reason-more-wrap { display: inline-flex; }
.reason-more-wrap > summary {
  list-style: none; cursor: pointer; user-select: none;
  font-size: 11px; color: var(--ink-500);
  padding: 2px 8px; border-radius: 10px;
  background: var(--surface); border: 1px dashed var(--border);
  transition: color .12s, background .12s;
}
.reason-more-wrap > summary::-webkit-details-marker { display: none; }
.reason-more-wrap > summary:hover { color: var(--primary); background: var(--surface-sunken); }
.reason-more-wrap[open] > summary { color: var(--primary); background: var(--surface-sunken); border-style: solid; }
.reason-extra {
  display: flex; gap: 4px; flex-wrap: wrap; align-items: center;
  width: 100%; margin-top: 4px;
  padding-top: 4px; border-top: 1px dashed var(--border);
}
</style>
