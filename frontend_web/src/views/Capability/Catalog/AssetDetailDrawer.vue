<template>
  <!-- ⚠️ size 用 min(860px, 94vw) —— 写死像素在窄屏下抽屉整个跑到屏幕外;
       860px 是为了放得下「下载安装包 + 说明」那一整段不挤字 (2026-11-03) -->
  <el-drawer :model-value="modelValue" size="min(860px, 94vw)" direction="rtl"
             @update:model-value="emit('update:modelValue', $event)">
    <template #header>
      <div v-if="item" class="ad-hd">
        <span class="ad-icon">{{ item.icon }}</span>
        <div class="ad-hd-txt">
          <div class="ad-name">
            {{ item.name }}
            <span v-if="item.publish_status === 'unpublished'" class="ad-off">已下架</span>
          </div>
          <!-- ⚠️ 形态 (技能/插件/连接器) 不在这儿显示 —— 挪到下面的「适用项目」块了,
               那一块统一说"这是什么 + 谁能用", 不用在两个地方各说一半. -->
          <div class="ad-meta mono">{{ item.version }} · {{ item.category }}</div>
        </div>
      </div>
    </template>

    <template v-if="item">
      <!-- 上架审核状态 -->
      <el-alert v-if="item.publish_status === 'pending'" type="warning"
                :closable="false" show-icon class="ad-alert"
                title="该资产正在等待管理员审核, 审核通过后才会出现在扩展库里" />
      <el-alert v-else-if="item.publish_status === 'rejected'" type="error"
                :closable="false" show-icon class="ad-alert"
                :title="'审核未通过: ' + (item.review_note || '未说明原因, 请修改后重新提交')" />

      <!-- 审核端: 本次提交的文件清单 (读暂存区, 审核通过前不进扩展库) -->
      <div v-if="showReviewFiles" class="ad-block ad-rf">
        <div class="ad-block-h">
          📁 待审文件清单
          <span v-if="reviewFileRows.length" class="rf-count">{{ reviewFileRows.length }} 个文件</span>
          <span v-if="reviewFilesLoading" class="ad-loading">加载中…</span>
        </div>
        <p class="rf-tip">本次提交到暂存区的文件; 审核通过后才会进入扩展库, 通过前不影响在架版本。</p>
        <div v-if="reviewFilesError" class="ad-doc-empty">{{ reviewFilesError }}</div>
        <div v-else-if="reviewFileRows.length" class="rf-list">
          <div v-for="f in reviewFileRows" :key="f.path" class="rf-row">
            <span class="rf-path mono">📄 {{ f.path }}</span>
            <span v-if="f.size != null" class="rf-size mono">{{ fmtBytes(f.size) }}</span>
          </div>
        </div>
        <div v-else-if="!reviewFilesLoading" class="ad-doc-empty">暂无文件</div>
      </div>

      <!-- 下架申请: 等管理员确认, 确认后资产会被彻底删除 -->
      <el-alert v-if="item.publish_status === 'unpublish_pending'" type="warning"
                :closable="false" show-icon class="ad-alert"
                :title="unpublishPendingText" />
      <!-- 下架提示: 本地还装着, 但远端已下架 -->
      <el-alert v-if="item.publish_status === 'unpublished'" type="warning"
                :closable="false" show-icon class="ad-alert"
                title="该资产已被下架" />

      <!-- ① 安装卡 (吸顶: 无论滚到哪, "下载"和"怎么装"都在眼前) -->
      <div class="ad-install">
        <template v-if="item.kind !== 'mcp'">
          <!-- ⚠️ 2026-11-04 (第二十三轮): 标题行改成 **标题 | 文件名 | 下载按钮** 一行排完.
               以前下载按钮独占一行 (还 width:100% 的实心大蓝条), 整个安装卡的重心全被它抢走;
               现在跟「＋ 上传资产」同一个 .mini-btn.primary, 挤在文件名右边, 一屏看完. -->
          <div class="ins-h">
            <span class="ins-t">📦 安装包</span>
            <code class="ins-file">{{ item.code }}.zip</code>
            <!-- ⚠️ 文案必须还是纯「下载」: e2e / 单测按文本精确匹配这个按钮,
                 下载箭头走 CSS ::before (不进 textContent). -->
            <button class="mini-btn primary ins-btn" :disabled="busy" @click="doDownload">{{ busy ? '下载中…' : '下载' }}</button>
          </div>
          <!-- ⚠️ 提示写**通用话术** (2026-10-25 用户要求): 别把某个 Agent 的目录
               写死成主提示 —— 不同 Agent 的安装方式不一样, 主提示只说"下载完怎么用".
               手动安装的参考目录收在下面的折叠里, 想看的人点开看. -->
          <p class="ins-tip">下载后在 Agent 里导入这个压缩包即可安装 (Agent 支持从压缩包导入插件 / 技能)</p>
          <details class="ins-more">
            <summary>手动安装到默认目录 (Qoder)</summary>
            <div class="ins-dir">
              <span class="ins-dir-l">默认安装目录 (Qoder)</span>
              <code>{{ targetDir }}/</code>
            </div>
            <p class="ins-tip">解压到这个目录后, 重启 Qoder 会话即可使用 (其他 Agent 的目录不一样, 以其文档为准)</p>
          </details>
        </template>
        <template v-else>
          <div class="ins-h">
            <span class="ins-t">⚙️ 连接器配置</span>
            <button type="button" class="mini-btn primary" @click="copyMcpConfig">📋 复制 JSON</button>
          </div>
          <p v-if="item.builtin" class="ins-tip">
            复制下面的 JSON, 把 server 条目加到 Agent 的连接器配置里 (Qoder: 设置 → 连接器 → 添加连接器 → 自定义).
            内网 HTTP 下客户端拒绝明文 OAuth —— 去「个人中心 → 访问令牌」新建一个令牌
            (勾选该连接器需要的读写权限), 把配置里的 <code>&lt;你的API Token&gt;</code> 替换成它即可.
          </p>
          <p v-else class="ins-tip">
            连接器是配置型资产 —— 它就是一段 MCP 配置.
            复制下面的 JSON, 把里面的 server 条目加到 Agent 的 MCP 配置里即可.
          </p>
        </template>
      </div>

      <p class="ad-summary">{{ item.description || item.summary }}</p>

      <!-- 适用项目: 说清"这是什么形态 + 谁能用" —— 形态挪过来了, 一处说完 -->
      <div class="ad-scope" :class="{ proj: !!item.project }">
        <span class="sc-ic">{{ kindInfo.icon }}</span>
        <span class="sc-txt">
          <b>{{ item.project ? `${item.project} 项目专属` : '通用资产' }} · {{ kindInfo.label }}</b>
          <span class="sc-sub">{{ item.project ? `仅 ${item.project} 项目可用` : '所有项目通用' }}</span>
        </span>
      </div>

      <!-- 推荐问法: 把 use_when 按行拆成示例问句, 用户可以直接复制去问 Agent.
           ⚠️ 2026-11-15: 原「适用场景 / 不适合的场景」下线 —— 不再区分适合/不适合,
           统一成「推荐问法」; 存量资产里的一整句也按一条问法显示. -->
      <div v-if="promptList.length" class="ad-block">
        <div class="ad-block-h">💡 推荐问法</div>
        <p class="ad-prompt-tip">把下面的话直接发给 Agent</p>
        <div v-for="(p, i) in promptList" :key="i" class="ad-prompt">
          <span class="pr-ic">💬</span>
          <span class="pr-text">{{ p }}</span>
          <button type="button" class="mini-btn pr-copy" @click="copyPrompt(p)">复制</button>
        </div>
      </div>

      <!-- 连接器: 只有一段 MCP 配置 (没有 README) -->
      <div v-if="item.kind === 'mcp'" class="ad-block">
        <div class="ad-block-h">
          ⚙️ MCP 配置
          <button type="button" class="mini-btn" @click="copyMcpConfig">📋 复制</button>
        </div>
        <pre class="mcp-view mono">{{ mcpConfigText }}</pre>
      </div>

      <!-- 文档正文: SKILL.md (skill) / README.md (plugin) -->
      <div v-else class="ad-block">
        <div class="ad-block-h">
          📄 {{ doc?.filename || (item.kind === 'skill' ? 'SKILL.md' : 'README.md') }}
          <span v-if="docLoading" class="ad-loading">加载中…</span>
        </div>
        <div v-if="doc" class="ad-doc" v-html="docHtml" />
        <div v-else-if="docError" class="ad-doc-empty">{{ docError }}</div>
        <div v-else class="ad-doc-empty">暂无文档内容</div>
      </div>

      <!-- ⚠️ 权限声明的独立区块仍然没有 (2026-10-24): 上传表单里已经不让填了,
           留着只会显示"没填"却像是"确认不需要".
           ⚠️ 安装步骤区块 2026-11-15 下线 —— 顶部安装引导已覆盖 (导入压缩包 / 手动解压),
              下方再列一遍是重复信息; 表单也不再采集.
           安装后验证保留 —— 装完怎么确认可用, 顶部引导没有覆盖. -->

      <div class="ad-block">
        <div class="ad-block-h">✅ 安装后验证</div>
        <ol class="ad-steps">
          <li v-for="(s, i) in verifySteps" :key="i">{{ s }}</li>
        </ol>
        <p class="ad-verify-hint">
          不确定装没装好？<router-link to="/guide">查看指南与反馈</router-link>
        </p>
      </div>

      <div class="ad-tags">
        <span v-for="t in item.tags" :key="t" class="tag">#{{ t }}</span>
      </div>

      <div class="ad-foot mono">
        <span>作者 {{ item.author || '未知' }}</span>
        <span>更新 {{ fmtDate(item.updated_at) }}</span>
      </div>

      <!-- 技术信息: GitLab 路径 / commit / 同步状态 —— 普通用户用不上, 默认收起 -->
      <div class="ad-tech">
        <button
          type="button"
          class="tech-toggle"
          :class="{ open: techOpen }"
          :aria-expanded="techOpen"
          @click="techOpen = !techOpen"
        >
          <span>🔧 技术信息</span>
          <span class="tech-hint">{{ techOpen ? '收起' : '展开' }}</span>
          <svg class="tech-chevron" viewBox="0 0 16 16" aria-hidden="true">
            <path
              d="M6 4l4 4-4 4"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
        </button>
        <div v-show="techOpen" class="tech-body">
          <div class="tech-line mono">
            <span>资产号 {{ item.code }}</span>
            <!-- ⚠️ 2026-11-04 (第二十四轮): 连接器 (mcp) 的 download_count 语义变了 ——
                 现在记的是「MCP 配置被复制的次数」, 不是下载次数 (没有安装包). -->
            <span v-if="item.kind !== 'mcp'">下载 {{ item.download_count || 0 }} 次</span>
            <span v-else>MCP 配置已复制 {{ item.download_count || 0 }} 次</span>
          </div>
          <div v-if="item.git_path" class="ad-git mono">
            <span class="ad-git-label">GitLab 存储</span>
            <code>{{ item.git_path }}</code>
            <code v-if="item.git_commit_sha">{{ item.git_commit_sha.slice(0, 12) }}</code>
            <a v-if="item.git_web_url" class="ad-git-link" :href="item.git_web_url"
               target="_blank" rel="noopener">↗ 在 GitLab 查看</a>
            <span class="ad-sync-chip" :class="item.sync_status">{{ syncLabel }}</span>
          </div>
        </div>
      </div>

      <div v-if="item.sync_status === 'failed' && item.last_error" class="ad-err">
        <div class="ad-err-h">同步到 GitLab 失败</div>
        <pre>{{ item.last_error }}</pre>
        <p class="ad-err-hint">资产仍在本机工作区, 修复后可重试同步。</p>
      </div>

      <!-- 用户评论 (2026-11-15): 主评论最新在前; 回复挂在父评论下, 作者/管理员可回复 -->
      <div class="ad-block ad-comments">
        <div class="ad-block-h">
          💬 用户评论
          <span v-if="commentTotal" class="cm-count">{{ commentTotal }}</span>
          <span v-if="commentsLoading && !comments.length" class="ad-loading">加载中…</span>
        </div>
        <div class="cm-compose">
          <el-input v-model="commentText" type="textarea" :rows="2" maxlength="1000"
                    show-word-limit placeholder="聊聊实际用下来的感受、建议或吐槽… (1~1000 字)" />
          <div class="cm-actions">
            <button type="button" class="mini-btn primary"
                    :disabled="commentSubmitting || !commentText.trim()"
                    @click="submitComment">
              {{ commentSubmitting ? '发表中…' : '发表评论' }}
            </button>
          </div>
        </div>
        <p v-if="commentsError" class="cm-empty err">{{ commentsError }}</p>
        <p v-else-if="!comments.length && !commentsLoading" class="cm-empty">还没有评论，来说说你的真实体验吧</p>
        <div
          v-for="c in comments" :key="c.id" class="cm-item"
          :class="{ 'cm-focus': focusedId === c.id }" :data-comment-id="c.id"
        >
          <div class="cm-hd">
            <span class="cm-user">{{ c.username || '匿名' }}</span>
            <span class="cm-time mono">{{ fmtDate(c.created_at) }}</span>
            <span class="cm-btns">
              <button v-if="c.can_edit" type="button" class="mini-btn cm-edit"
                      @click="startEdit(c)">编辑</button>
              <button v-if="c.can_reply" type="button" class="mini-btn"
                      @click="startReply(c)">回复</button>
              <button v-if="c.can_delete" type="button" class="mini-btn cm-del"
                      @click="removeComment(c)">删除</button>
            </span>
          </div>
          <div v-if="editingId === c.id" class="cm-edit-form">
            <el-input v-model="editText" type="textarea" :rows="2" maxlength="1000"
                      show-word-limit />
            <div class="cm-actions">
              <button type="button" class="mini-btn" @click="cancelEdit">取消</button>
              <button type="button" class="mini-btn primary"
                      :disabled="editSubmitting || !editText.trim()"
                      @click="submitEdit(c)">
                {{ editSubmitting ? '保存中…' : '保存' }}
              </button>
            </div>
          </div>
          <p v-else class="cm-text">{{ c.content }}</p>

          <div v-if="c.replies?.length" class="cm-replies">
            <div
              v-for="r in c.replies" :key="r.id" class="cm-reply"
              :class="{ 'cm-focus': focusedId === r.id }" :data-comment-id="r.id"
            >
              <div class="cm-hd">
                <span class="cm-user">{{ r.username || '匿名' }}</span>
                <span class="cm-time mono">{{ fmtDate(r.created_at) }}</span>
                <span class="cm-btns">
                  <button v-if="r.can_edit" type="button" class="mini-btn cm-edit"
                          @click="startEdit(r)">编辑</button>
                  <button v-if="r.can_delete" type="button" class="mini-btn cm-del"
                          @click="removeReply(c, r)">删除</button>
                </span>
              </div>
              <div v-if="editingId === r.id" class="cm-edit-form">
                <el-input v-model="editText" type="textarea" :rows="2" maxlength="1000"
                          show-word-limit />
                <div class="cm-actions">
                  <button type="button" class="mini-btn" @click="cancelEdit">取消</button>
                  <button type="button" class="mini-btn primary"
                          :disabled="editSubmitting || !editText.trim()"
                          @click="submitEdit(r)">
                    {{ editSubmitting ? '保存中…' : '保存' }}
                  </button>
                </div>
              </div>
              <p v-else class="cm-text">{{ r.content }}</p>
            </div>
          </div>

          <div v-if="replyingTo === c.id" class="cm-reply-form">
            <el-input v-model="replyText" type="textarea" :rows="2" maxlength="1000" show-word-limit
                      :placeholder="`回复 ${c.username || '这条评论'}…`" />
            <div class="cm-actions">
              <button type="button" class="mini-btn" @click="cancelReply">取消</button>
              <button type="button" class="mini-btn primary"
                      :disabled="replySubmitting || !replyText.trim()"
                      @click="submitReply(c)">
                {{ replySubmitting ? '发表中…' : '发表回复' }}
              </button>
            </div>
          </div>
        </div>
        <div v-if="comments.length < commentTotal" class="cm-more">
          <button type="button" class="mini-btn" :disabled="commentsLoading" @click="loadComments(true)">
            {{ commentsLoading ? '加载中…' : `加载更多 (还有 ${commentTotal - comments.length} 条)` }}
          </button>
        </div>
      </div>

      <!-- 说明: 动作按钮放在抽屉的**固定底栏** (见文末 #footer) —— 文档再长也点得到 -->
    </template>

    <template #footer>
      <div v-if="item" class="ad-actions">
        <!-- ⚠️ 2026-11-04 (第二十四轮): 内置资产 (不落 GitLab) 没有任何作者动作 ——
             不能编辑/下架/删除, 底部只放一行说明, 别摆一堆点了就 400 的按钮. -->
        <span v-if="item.builtin" class="ad-builtin-note">
          🔒 平台内置资产 —— 随 TestMate 平台提供, 不能编辑或下架
        </span>
        <template v-else>
        <!-- ===== 审核操作 (管理员) ===== -->
        <el-button v-if="canReview && item.publish_status === 'pending'"
                   type="primary" class="ad-btn" :loading="busy" @click="doReview('approve')">
          通过审核
        </el-button>
        <el-button v-if="canReview && item.publish_status === 'pending'"
                   type="warning" plain class="ad-btn" :loading="busy" @click="doReview('reject')">
          驳回
        </el-button>
        <!-- ===== 重新提交 (作者本人) ===== -->
        <el-button v-if="canSubmit && item.publish_status === 'rejected'"
                   type="primary" class="ad-btn" :loading="busy" @click="doSubmit">
          重新提交审核
        </el-button>

        <!-- ===== 下架审核 (仅管理员) =====
             通过 = 资产被彻底删除 (不可恢复), 所以只有管理员能拍板.
             ⚠️ 没有「驳回下架」—— 管理员不点头的话申请就一直挂着, 作者可自行撤销. -->
        <el-button v-if="isAdmin && item.publish_status === 'unpublish_pending'"
                   type="danger" class="ad-btn" :loading="busy" @click="doReviewUnpublish()">
          通过下架并删除
        </el-button>
        <!-- ===== 撤销下架申请 (作者本人) ===== -->
        <el-button v-if="canEdit && item.publish_status === 'unpublish_pending'"
                   class="ad-btn" :loading="busy" @click="doCancelUnpublish">
          撤销下架申请
        </el-button>

        <!-- ⚠️ 「下载」不在这里 —— 它跟"装到哪"放一起了 (见顶部安装卡).
             不做「装到本地 / 重新安装 / 卸载」那一套 —— 服务器不该替用户管磁盘. -->
        <!-- ⚠️ 2026-10-30: 「编辑信息」—— 只改说明文字 (名字/简介/说明/标签),
             **不碰安装包, 不发新版本**. 跟「发布新版本」分开两个按钮:
             用户想改一句话, 不该被逼着重新上传一遍包. -->
        <el-button v-if="canEdit" class="ad-btn" @click="emit('edit-meta', item)">编辑信息</el-button>
        <el-button v-if="canEdit" class="ad-btn" @click="emit('edit', item)">发布新版本</el-button>
        <el-button v-if="canEdit && item.publish_status === 'published'"
                   class="ad-btn" type="warning" plain @click="doApplyUnpublish">
          {{ reviewOn ? '申请下架' : '下架' }}
        </el-button>
        <!-- ⚠️ 2026-10-30: 这个按钮以前**没有** loading 绑定 ——
             点了看不出点没点上, 网络稍慢就连点两次 → 弹两条一模一样的「已重新上架」.
             同文件其它异步按钮都有 :loading="busy", 这里补上 (最小改动). -->
        <el-button v-if="canEdit && item.publish_status === 'unpublished'"
                   class="ad-btn" type="primary" plain :loading="busy" @click="doRepublish">
          重新上架
        </el-button>
        <!-- ⚠️ 2026-11-05: 在架资产发新版本/改信息 → 待审核/被驳回期间,
             作者可以「恢复在架」—— 放弃这次修改, 回到货架上的老版本
             (待审内容只存在暂存区, 恢复 = 作废它, 老版本本来就没动过). -->
        <el-button v-if="canRevert" class="ad-btn" type="primary" plain :loading="busy" @click="doRevert">
          恢复在架版本
        </el-button>
        <!-- ⚠️ 作者删自己**从没上架过**的资产 (待审核 / 被驳回, 且是新建):
             没对外可见过, 直接删是安全的, 不用走下架审核.
             在架资产发新版本/改信息待审的**不能删** (canDiscard 已挡) ——
             那种要放弃修改走上面的「恢复在架」. -->
        <el-button v-if="canDiscard" class="ad-btn danger" :loading="busy" @click="doDiscard">
          删除
        </el-button>
        <!--
          ⚠️ 这里**没有**「彻底删除」按钮 (2026-10-24 起) ——
             删除是不可逆的动作, 必须走「申请下架 → 管理员确认」, 有人拍板.
        -->
        </template>
      </div>
    </template>
  </el-drawer>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import {
  cancelUnpublish, createAssetComment, deleteAssetComment, deleteAsset,
  downloadAssetPackage, getAssetDoc, getAssetFiles, listAssetComments, publishAsset,
  recordMcpCopy, revertAsset, reviewAsset, reviewUnpublish, submitForReview,
  unpublishAsset, updateAssetComment,
  type AssetComment, type AssetDoc, type AssetFileNode, type AssetItem,
} from '@/api/assets';
import { useUserStore } from '@/stores/user';
import { renderMarkdown } from '@/utils/markdown';
import { downloadBlob } from '@/utils/download';
import { kindMeta } from './kindMeta';
import { downloadFileName } from './assetForm';
import { isAuthor } from './identity';
import { errorDetail, errorStatus, httpErrorText } from '@/utils/httpError';
import { fmtDate } from '@/utils/format';
import { copyToClipboard } from '@/utils/clipboard';

const props = withDefaults(defineProps<{
  modelValue: boolean;
  item: AssetItem | null;
  canEdit?: boolean;
  /**
   * 审核总开关的**生效值** (后端 /extensions/config 给的) —— 关 = 免审核.
   *
   * ⚠️ 必须显式 `default: undefined` —— Vue 对 **Boolean 类型的 prop** 有一条
   *    "缺省强转成 false" 的规则 (Boolean casting): 父组件没传这个 prop 时,
   *    不声明默认值的话 `props.reviewEnabled` 会是 `false` 而不是 `undefined`,
   *    于是"取不到开关 → 保守按开着处理"变成"取不到 → 按免审处理" ——
   *    方向正好反了 (拿不准时该多走一次审核, 而不是少走).
   */
  reviewEnabled?: boolean | undefined;
  /** 深链定位: 从站内通知点进来时要滚到并高亮的评论 id (回复则定位回复本身) */
  focusCommentId?: number;
}>(), { reviewEnabled: undefined });
const emit = defineEmits<{
  (e: 'update:modelValue', v: boolean): void;
  /** 发布新版本 (要重新传安装包) */
  (e: 'edit', item: AssetItem): void;
  /** 只改元信息 (2026-10-30) —— 不碰安装包, 不碰版本号 */
  (e: 'edit-meta', item: AssetItem): void;
  (e: 'changed'): void;
  /** 资产被删除了 —— 父组件不要再拿它去刷新 (会 404) */
  (e: 'deleted'): void;
}>();

const doc = ref<AssetDoc | null>(null);
const docLoading = ref(false);
const docError = ref('');
/** 审核端待审文件清单 (技能/插件) —— 数据来自暂存区, 不是工作区老包 */
const reviewFiles = ref<AssetFileNode[]>([]);
const reviewFilesLoading = ref(false);
const reviewFilesError = ref('');
/**
 * 审核总开关是否开着 —— 关 = 免审核 (上架直接生效, 下架也自助完成).
 *
 * ⚠️ 缺省按"开着"算: 后端取不到开关时宁可多走一次审核,
 *    也不能在没确认的情况下让用户以为"点一下就生效".
 */
const reviewOn = computed(() => props.reviewEnabled !== false);
const busy = ref(false);
/** 技术信息 (GitLab 路径/commit/同步状态) 默认收起 —— 普通用户用不上 */
const techOpen = ref(false);
/** 连接器的 MCP 配置 (格式化后展示) */
const mcpConfigText = computed(() => {
  const cfg = props.item?.mcp_config;
  if (!cfg) return '';
  try {
    return JSON.stringify(cfg, null, 2);
  } catch {
    return String(cfg);
  }
});
async function copyMcpConfig() {
  const it = props.item;
  if (!it) return;
  const text = mcpConfigText.value;
  if (!text) {
    ElMessage.warning('这个连接器没有 MCP 配置');
    return;
  }
  // ⚠️ 2026-11-04 (第二十四轮): 用全局 copyToClipboard —— 内网 IP + HTTP
  //    不是安全上下文, navigator.clipboard 是 undefined → 一律失败.
  const ok = await copyToClipboard(text);
  if (ok) {
    ElMessage.success('MCP 配置已复制');
    // ⚠️ 2026-11-04: 每复制一次计一次数 (两个「复制」按钮走同一个函数, 各 +1).
    //    计数落在 download_count 上 —— 连接器没有安装包, 下载接口永远 400,
    //    这个字段对连接器恒为 0, 正好借来当"复制次数" (卡片上的 ⬇ 展示它).
    //    ⚠️ 失败只回滚提示, 不打断复制成功的事实 (复制已经成了).
    try {
      const r = await recordMcpCopy(it.code);
      it.download_count = r.copy_count;
    } catch { /* 计数失败不影响复制成功 */ }
  } else {
    ElMessage.error('复制失败, 请手动选中复制');
  }
}

const userStore = useUserStore();
/** 审核人是管理员 */
const isAdmin = computed(() => userStore.user?.role === 'admin');
/** 能不能审 —— 管理员, 或被授权的审核人 (item.can_review 由后端算).
 *  ⚠️ 之前只看 isAdmin, 团队里被授权的审核人点不了审核按钮. */
const canReview = computed(() => isAdmin.value || !!props.item?.can_review);
/**
 * 审核端文件清单 —— 只在**待审 + 当前人可审核 + 技能/插件**时展示.
 *
 * ⚠️ 存量「只改信息」待审 (pending_action=meta) 不展示: 暂存区里只有 manifest,
 *    文件仍是工作区里的老包, 当成"本次提交内容"会误导审核人.
 * ⚠️ 审核通过后 publish_status 变 published, 这块自动消失, 不影响在架详情.
 */
const showReviewFiles = computed(() => {
  const it = props.item;
  return !!it && it.publish_status === 'pending' && canReview.value
    && it.kind !== 'mcp' && it.pending_action !== 'meta';
});
/** 只列文件; 目录从路径里自然体现, 不单独占一行 */
const reviewFileRows = computed(() =>
  reviewFiles.value.filter((f) => f.type !== 'tree'));

function fmtBytes(n: number): string {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / 1024 / 1024).toFixed(1)} MB`;
}
/** 能不能重新提交审核 —— 资产作者本人 (或管理员) */
const canSubmit = computed(() => {
  const a = props.item;
  if (!a) return false;
  if (isAdmin.value) return true;
  // ⚠️ 走 isAuthor (短名/全邮箱都认) —— 用户名是邮箱式, 存量资产 author 可能还是短名
  return isAuthor(a.author, userStore.user?.username);
});

/**
 * 作者能不能直接删掉这个资产 —— 只限**从没上架过**的 (待审核 / 被驳回, 且是新建).
 *
 * ⚠️ 2026-11-05: 在架资产发新版本/改信息待审时 (pending_action = update / meta),
 *    它**有在架老版本** —— 那时不能直接删 (等于绕过下架审核), 要走「恢复在架」.
 *    pending_action 空 = 旧流程数据, 按可删显示 (真删会被后端按索引拦下来).
 */
const canDiscard = computed(() => {
  const a = props.item;
  if (!a) return false;
  const ps = a.publish_status;
  if (ps !== 'pending' && ps !== 'rejected') return false;
  if (a.pending_action === 'update' || a.pending_action === 'meta') return false;
  if (isAdmin.value) return true;
  // ⚠️ 走 isAuthor (短名/全邮箱都认) —— 别写 `author === me`
  return isAuthor(a.author, userStore.user?.username);
});

/** 作者能不能「恢复在架」—— 在架资产发新版本/改信息待审期间, 放弃这次修改 */
const canRevert = computed(() => {
  const a = props.item;
  if (!a) return false;
  const ps = a.publish_status;
  if (ps !== 'pending' && ps !== 'rejected') return false;
  if (a.pending_action !== 'update' && a.pending_action !== 'meta') return false;
  if (isAdmin.value) return true;
  return isAuthor(a.author, userStore.user?.username);
});

/** 作者删掉自己没上架过的资产 */
async function doDiscard() {
  const it = props.item;
  if (!it) return;
  try {
    await ElMessageBox.confirm(
      `确定删除「${it.name}」吗？它还没上架过, 这次提交的内容会一起清掉, 不可恢复。`,
      '删除未上架的资产',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    );
  } catch {
    return;   // 用户取消了
  }
  busy.value = true;
  try {
    await deleteAsset(it.code, '作者删除未上架的资产');
    ElMessage.success('已删除');
    emit('deleted');
    emit('changed');
  } catch (e: any) {
    ElMessage.error('删除失败: ' + (httpErrorText(errorStatus(e), errorDetail(e))));
  } finally {
    busy.value = false;
  }
}

/** 放弃待审的修改, 恢复在架版本 (2026-11-05) */
async function doRevert() {
  const it = props.item;
  if (!it) return;
  try {
    await ElMessageBox.confirm(
      `放弃这次修改, 恢复在架版本？待审的内容会被丢弃, 资产回到货架上的老版本。`,
      '恢复在架版本',
      { type: 'warning', confirmButtonText: '恢复', cancelButtonText: '取消' },
    );
  } catch {
    return;   // 用户取消了
  }
  busy.value = true;
  try {
    await revertAsset(it.code);
    ElMessage.success('已恢复在架版本');
    emit('changed');
  } catch (e: any) {
    ElMessage.error('恢复失败: ' + (httpErrorText(errorStatus(e), errorDetail(e))));
  } finally {
    busy.value = false;
  }
}

/**
 * 文档正文里的「安装步骤」小节不展示 (2026-11-15) ——
 * 顶部已有统一安装引导, 种子资产的 SKILL.md / README 里这段是重复信息.
 * 只去掉标题及它到下一个同级/更高级标题之间的内容, 其余原样保留.
 */
function stripInstallSection(md: string): string {
  const out: string[] = [];
  let skipLevel = 0;
  for (const line of md.split('\n')) {
    const m = /^(#{1,6})\s+(.*)$/.exec(line);
    if (m) {
      const level = m[1].length;
      if (skipLevel && level <= skipLevel) skipLevel = 0;
      if (!skipLevel && m[2].trim() === '安装步骤') {
        skipLevel = level;
        continue;
      }
    }
    if (!skipLevel) out.push(line);
  }
  return out.join('\n');
}

const docHtml = computed(() => renderMarkdown(stripInstallSection(doc.value?.content || '')));

/**
 * 推荐问法 —— use_when 按行拆成多条示例问句.
 *
 * ⚠️ 2026-11-15: 原「适用场景 / 不适合的场景」合并成「推荐问法」,
 *    不再区分适合与不适合; 存量资产里的一整句也按一条问法展示.
 */
const promptList = computed(() =>
  (props.item?.use_when || '')
    .split('\n')
    .map((s) => s.trim())
    .filter(Boolean),
);

async function copyPrompt(text: string) {
  const ok = await copyToClipboard(text);
  if (ok) {
    ElMessage.success('已复制');
  } else {
    ElMessage.error('复制失败, 请手动选中复制');
  }
}

// ---------- 用户评论 (2026-11-15) ----------
const COMMENTS_PAGE = 10;
const comments = ref<AssetComment[]>([]);
const commentTotal = ref(0);
const commentsLoading = ref(false);
const commentsError = ref('');
const commentText = ref('');
const commentSubmitting = ref(false);
/** 正在回复哪条主评论 (null = 没打开回复框) */
const replyingTo = ref<number | null>(null);
const replyText = ref('');
const replySubmitting = ref(false);
/** 正在编辑哪条评论/回复 (null = 没在编辑); 同一时间只开一个 */
const editingId = ref<number | null>(null);
const editText = ref('');
const editSubmitting = ref(false);
/** 请求序号 —— 快速切资产时, 慢的旧响应不能覆盖新资产的评论 */
let commentSeq = 0;
/** 深链目标评论 —— 加载完成后高亮并滚过去 (只影响首次加载) */
const focusedId = ref<number | null>(null);

async function loadComments(more = false) {
  const it = props.item;
  if (!it) return;
  const focus = more ? undefined : props.focusCommentId;
  if (!more) {
    commentSeq += 1;
    comments.value = [];
    commentTotal.value = 0;
    commentsError.value = '';
    commentText.value = '';
    replyingTo.value = null;
    replyText.value = '';
    editingId.value = null;
    editText.value = '';
    focusedId.value = null;
  }
  const seq = commentSeq;
  commentsLoading.value = true;
  try {
    const r = await listAssetComments(it.code, {
      limit: COMMENTS_PAGE,
      offset: more ? comments.value.length : 0,
      ...(focus ? { focus_comment_id: focus } : {}),
    });
    if (seq !== commentSeq) return;
    comments.value = more ? [...comments.value, ...r.items] : r.items;
    commentTotal.value = r.total;
    if (focus) {
      focusedId.value = focus;
      await nextTick();
      const el = document.querySelector(`[data-comment-id="${focus}"]`) as HTMLElement | null;
      el?.scrollIntoView?.({ block: 'center', behavior: 'smooth' });
    }
  } catch (e: any) {
    if (seq !== commentSeq) return;
    commentsError.value = '评论加载失败: '
      + httpErrorText(errorStatus(e), errorDetail(e), '请稍后重试');
  } finally {
    if (seq === commentSeq) commentsLoading.value = false;
  }
}

async function submitComment() {
  const it = props.item;
  const text = commentText.value.trim();
  if (!it) return;
  if (!text) {
    ElMessage.warning('先写点什么再发表');
    return;
  }
  commentSubmitting.value = true;
  try {
    const c = await createAssetComment(it.code, text);
    comments.value = [c, ...comments.value];
    commentTotal.value += 1;
    commentText.value = '';
    ElMessage.success('已发表');
  } catch (e: any) {
    ElMessage.error('发表失败: ' + httpErrorText(errorStatus(e), errorDetail(e)));
  } finally {
    commentSubmitting.value = false;
  }
}

async function removeComment(c: AssetComment) {
  const it = props.item;
  if (!it) return;
  try {
    await ElMessageBox.confirm('删除这条评论？删除后无法恢复。', '删除评论', {
      type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消',
    });
  } catch {
    return;   // 用户取消了
  }
  try {
    await deleteAssetComment(it.code, c.id);
    comments.value = comments.value.filter((x) => x.id !== c.id);
    commentTotal.value = Math.max(0, commentTotal.value - 1);
    ElMessage.success('已删除');
  } catch (e: any) {
    ElMessage.error('删除失败: ' + httpErrorText(errorStatus(e), errorDetail(e)));
  }
}

function startEdit(c: AssetComment) {
  editingId.value = c.id;
  editText.value = c.content;
  // 编辑和回复互斥, 免得两个输入框同时占着
  replyingTo.value = null;
  replyText.value = '';
}

function cancelEdit() {
  editingId.value = null;
  editText.value = '';
}

async function submitEdit(c: AssetComment) {
  const it = props.item;
  const text = editText.value.trim();
  if (!it) return;
  if (!text) {
    ElMessage.warning('先写点什么再保存');
    return;
  }
  if (text === c.content) {
    cancelEdit();
    return;
  }
  editSubmitting.value = true;
  try {
    const r = await updateAssetComment(it.code, c.id, text);
    c.content = r.content;
    cancelEdit();
    ElMessage.success('已保存');
  } catch (e: any) {
    ElMessage.error('保存失败: ' + httpErrorText(errorStatus(e), errorDetail(e)));
  } finally {
    editSubmitting.value = false;
  }
}

function startReply(c: AssetComment) {
  replyingTo.value = c.id;
  replyText.value = '';
  // 回复和编辑互斥
  editingId.value = null;
  editText.value = '';
}

function cancelReply() {
  replyingTo.value = null;
  replyText.value = '';
}

async function submitReply(c: AssetComment) {
  const it = props.item;
  const text = replyText.value.trim();
  if (!it) return;
  if (!text) {
    ElMessage.warning('先写点什么再回复');
    return;
  }
  replySubmitting.value = true;
  try {
    const r = await createAssetComment(it.code, text, c.id);
    c.replies = [...(c.replies || []), r];
    cancelReply();
    ElMessage.success('已回复');
  } catch (e: any) {
    ElMessage.error('回复失败: ' + httpErrorText(errorStatus(e), errorDetail(e)));
  } finally {
    replySubmitting.value = false;
  }
}

async function removeReply(root: AssetComment, r: AssetComment) {
  const it = props.item;
  if (!it) return;
  try {
    await ElMessageBox.confirm('删除这条回复？删除后无法恢复。', '删除回复', {
      type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消',
    });
  } catch {
    return;
  }
  try {
    await deleteAssetComment(it.code, r.id);
    root.replies = (root.replies || []).filter((x) => x.id !== r.id);
    ElMessage.success('已删除');
  } catch (e: any) {
    ElMessage.error('删除失败: ' + httpErrorText(errorStatus(e), errorDetail(e)));
  }
}

/** 安装后验证 —— 不同形态的"怎么算装好了"不一样 */
const verifySteps = computed(() => {
  const it = props.item;
  if (!it) return [];
  if (it.kind === 'mcp') {
    return [
      'MCP 配置已复制到 Agent',
      it.builtin ? '配置里的 <你的API Token> 已替换成真实 token' : '连接器配置已加入 Agent 的 MCP 配置',
      '在 Agent 中确认连接器已连接',
      '先用一个只读工具调用验证返回的数据范围',
    ];
  }
  return [
    '安装包已下载并导入 Agent',
    it.kind === 'skill' ? '在 Agent 中确认技能已出现' : '在 Agent 中确认插件已出现',
    '用一个低风险小任务验证输出',
  ];
});

/** 待下架审核时的提示 —— 管理员看到的是"等你拍板", 作者看到的是"等管理员确认" */
const unpublishPendingText = computed(() => {
  const it = props.item;
  if (!it) return '';
  const who = it.author || '发布者';
  if (isAdmin.value) {
    return `「${who}」申请下架这个资产 —— 通过后资产会被彻底删除 (不可恢复)`;
  }
  return '已申请下架, 等管理员确认 —— 确认后资产会被彻底删除';
});

const syncLabel = computed(() => {
  switch (props.item?.sync_status) {
    case 'staged': return '🕐 待同步';
    case 'pushed': return '✓ 已同步到 GitLab';
    case 'failed': return '❌ 同步失败';
    default: return '—';
  }
});


// 请求序号: 快速切资产时, 慢的旧文档响应会覆盖新文档 (抽屉里显示的是上一个资产的说明).
// 另外两个 watch (切资产 / 开抽屉) 还会触发重复请求 —— 序号保证只有最后一次的结果算数.
let docSeq = 0;
async function loadDoc(code: string) {
  const seq = ++docSeq;
  // ⚠️ 连接器没有文档 (只有一段 MCP 配置) —— 别去请求, 否则 404 会弹红条
  if (props.item?.kind === 'mcp') {
    doc.value = null;
    docError.value = '';
    docLoading.value = false;
    return;
  }
  docLoading.value = true;
  docError.value = '';
  doc.value = null;
  try {
    const d = await getAssetDoc(code);
    if (seq !== docSeq) return;   // 已有更新的请求在飞, 丢弃本次
    doc.value = d;
  } catch (e: any) {
    if (seq !== docSeq) return;   // 过期请求的失败不该改页面
    docError.value = httpErrorText(errorStatus(e), errorDetail(e), '文档读取失败');
  } finally {
    if (seq === docSeq) docLoading.value = false;
  }
}

watch(() => props.item?.code, (c) => {
  if (c && props.modelValue) {
    loadDoc(c);
    loadComments();
  }
}, { immediate: true });

watch(() => props.modelValue, (open) => {
  if (open && props.item?.code) {
    loadDoc(props.item.code);
    loadComments();
  }
});

// 请求序号: 切资产 / 审核状态变化时, 慢的旧响应不能覆盖当前清单
let reviewFilesSeq = 0;
function clearReviewFiles() {
  reviewFilesSeq += 1;
  reviewFiles.value = [];
  reviewFilesError.value = '';
  reviewFilesLoading.value = false;
}

async function loadReviewFiles(code: string) {
  const seq = ++reviewFilesSeq;
  reviewFilesLoading.value = true;
  reviewFilesError.value = '';
  reviewFiles.value = [];
  try {
    const r = await getAssetFiles(code);
    if (seq !== reviewFilesSeq) return;
    reviewFiles.value = r.files || [];
  } catch (e: any) {
    if (seq !== reviewFilesSeq) return;
    reviewFilesError.value = '文件清单读取失败: '
      + httpErrorText(errorStatus(e), errorDetail(e), '请刷新后重试');
  } finally {
    if (seq === reviewFilesSeq) reviewFilesLoading.value = false;
  }
}

watch(
  () => [props.modelValue, props.item?.code, showReviewFiles.value] as const,
  ([open, code, show]) => {
    if (open && code && show) {
      loadReviewFiles(code);
    } else {
      clearReviewFiles();
    }
  },
  { immediate: true },
);

/**
 * 手动安装的**参考目录** (2026-10-25: 降级成次要信息).
 *
 * ⚠️ 主提示已改成通用话术 ("在 Agent 里导入压缩包即可安装") ——
 *    不同 Agent 的安装方式/目录不一样, 把某个 Agent 的路径写死在主提示上
 *    会误导用别的 Agent 的人. 这个路径只当"手动装的话放这儿"供参考.
 * ⚠️ 路径本身是 **Qoder 专用**的 (别的 Agent 不是这个目录) ——
 *    所以标签上写明「默认安装目录 (Qoder)」, 别让人以为所有资产都装在这儿.
 */
const targetDir = computed(() => {
  const it = props.item;
  if (!it) return '';
  return it.kind === 'skill'
    ? `~/.qoder-cn/skills/${it.code}`
    : `~/.qoder-cn/plugins/cache/qoder-marketplace/${it.code}/${it.version}`;
});

/** 形态元信息 (图标 + 中文名) —— 头部不显示了, 挪到「适用项目」块里 */
const kindInfo = computed(() => kindMeta(props.item?.kind));

/**
 * 下载安装包 —— 落到浏览器的默认下载目录, 用户自己解压.
 *
 * ⚠️ 不做"装到本地": 浏览器写盘要用户逐次授权家目录 (权限问题太多),
 *    服务端写盘又要求服务器能操作用户磁盘 (权限边界不清).
 *    下载是最省心、也最没有争议的一条路.
 */
async function doDownload() {
  const it = props.item;
  if (!it) return;
  busy.value = true;
  try {
    const blob = await downloadAssetPackage(it.code, it.version);
    // ⚠️ 文件名**不带版本号** —— 下载到本地就该是 xxx.zip, 不是 xxx-1.0.0.zip
    const fileName = downloadFileName(it.code, blob.type);
    downloadBlob(blob, fileName);
    // ⚠️ 不记任何安装状态 —— 安装只是下载, 后端不知道用户到底装没装,
    //    记了也是虚假语义 ("已安装" 徽标会骗人)
    ElMessage.success(
      `已下载 ${fileName} —— 在 Agent 里导入这个压缩包即可安装`,
    );
  } catch (e: any) {
    ElMessage.error('下载失败: ' + (httpErrorText(errorStatus(e), errorDetail(e))));
  } finally {
    busy.value = false;
  }
}

/**
 * **申请下架** —— 不可逆的动作, 所以:
 *   1. 要手打资产 code 确认 (跟"彻底删除"一样的门槛)
 *   2. 提交后不是立刻删, 而是进「待下架审核」, 等管理员拍板
 *
 * 为什么不是点了就删: 扩展是**共享**的 —— 资产下架了别人第二天就装不上,
 * 得有人确认 (管理员通过后资产会被彻底删除).
 */
async function doApplyUnpublish() {
  const it = props.item;
  if (!it) return;
  const code = it.code;
  const name = it.name;
  // ⚠️ 免审时走的是**自助下架** (立刻生效, 文件保留) —— 确认框和成功提示
  //    都要说清楚, 别让用户以为"还要等管理员", 回头才发现资产已经没了.
  const instant = !reviewOn.value;
  try {
    // ⚠️ ElMessageBox 是**纯文本**, 不渲染 Markdown —— 别写 `**强调**`,
    //    星号会原样显示出来 (设置页的 description 才是走 Markdown 的).
    await ElMessageBox.prompt(
      instant
        ? `下架「${name}」?\n`
          + `当前「免审核」, 下架「立刻生效」: 资产马上从扩展库消失, `
          + `卡片会标「已下架」。\n`
          + `GitLab 上的文件会「保留」, 随时可以「重新上架」, 不会丢。\n`
          + `请输入资产 code「${code}」以确认。`
        : `申请下架「${name}」?\n`
          + `下架是「不可逆」的: 管理员确认后资产会被彻底删除 —— `
          + `GitLab 上的文件、索引与记录都会消失。\n`
          + `请输入资产 code「${code}」以确认。`,
      instant ? '下架' : '申请下架',
      {
        type: 'warning',
        confirmButtonText: instant ? '确认下架' : '提交下架申请',
        cancelButtonText: '取消',
        inputPlaceholder: code,
        inputValidator: (v: string) => (v || '').trim() === code || '输入与 code 不一致',
      },
    );
  } catch {
    return;  // 用户取消
  }
  busy.value = true;
  try {
    await unpublishAsset(code, code, instant ? '自助下架 (免审核)' : '申请下架');
    ElMessage.success(instant ? '已下架 (免审核), 文件保留, 可随时重新上架' : '下架申请已提交, 等管理员确认');
    emit('changed');
  } catch (e: any) {
    ElMessage.error('申请失败: ' + (httpErrorText(errorStatus(e), errorDetail(e))));
  } finally {
    busy.value = false;
  }
}

/**
 * 管理员审核下架申请: 通过 = 彻底删除.
 *
 * ⚠️ 没有「驳回」—— 管理员不点头的话申请就一直挂着, 作者可以自己撤销.
 */
async function doReviewUnpublish() {
  const it = props.item;
  if (!it) return;
  const code = it.code;
  const name = it.name;
  try {
    await ElMessageBox.confirm(
      `确认通过「${name}」的下架申请?\n`
      + `通过后资产会被「彻底删除」: GitLab 上的文件、索引与记录都会消失, 不可恢复。\n`
      + `已下载到用户本机的安装包不会被清理。`,
      '通过下架申请',
      { type: 'error', confirmButtonText: '确认删除', cancelButtonText: '取消' },
    );
  } catch {
    return;
  }
  busy.value = true;
  try {
    await reviewUnpublish(code, 'approve');
    ElMessage.success('已通过下架申请, 资产已删除');
    emit('update:modelValue', false);
    emit('deleted');
    emit('changed');
  } catch (e: any) {
    ElMessage.error('审核失败: ' + (httpErrorText(errorStatus(e), errorDetail(e))));
  } finally {
    busy.value = false;
  }
}

/** 作者撤销自己的下架申请 */
async function doCancelUnpublish() {
  const it = props.item;
  if (!it) return;
  try {
    await ElMessageBox.confirm(
      `撤销「${it.name}」的下架申请? 撤销后资产保持上架, 不用等管理员处理。`,
      '撤销下架申请',
      { type: 'info', confirmButtonText: '撤销申请', cancelButtonText: '取消' },
    );
  } catch {
    return;
  }
  busy.value = true;
  try {
    await cancelUnpublish(it.code, '作者撤销下架申请');
    ElMessage.success('已撤销, 资产保持上架');
    emit('changed');
  } catch (e: any) {
    ElMessage.error('撤销失败: ' + (httpErrorText(errorStatus(e), errorDetail(e))));
  } finally {
    busy.value = false;
  }
}

/** 重新上架 (已下架的资产恢复在架) */
async function doRepublish() {
  const it = props.item;
  if (!it) return;
  busy.value = true;
  try {
    await publishAsset(it.code);
    ElMessage.success('已重新上架');
    emit('changed');
  } catch (e: any) {
    ElMessage.error('操作失败: ' + (httpErrorText(errorStatus(e), errorDetail(e))));
  } finally {
    busy.value = false;
  }
}

/** 管理员审核: 通过 / 驳回 */
async function doReview(decision: 'approve' | 'reject') {
  if (!props.item) return;
  const code = props.item.code;
  const name = props.item.name;
  let comment = '';
  if (decision === 'reject') {
    try {
      const r = await ElMessageBox.prompt(
        `驳回「${name}」需要给发布者一个理由 (理由会显示在资产详情里)`,
        '驳回上架',
        {
          type: 'warning', confirmButtonText: '驳回', cancelButtonText: '取消',
          inputPlaceholder: '例如: 权限声明与实际行为不符, 请补充后重提',
          inputValidator: (v: string) => (v || '').trim() ? true : '请填写驳回理由',
        },
      );
      comment = r.value || '';
    } catch {
      return;  // 用户取消
    }
  } else {
    try {
      await ElMessageBox.confirm(
        `确认通过「${name}」的审核? 通过后它会出现在扩展库里。`,
        '通过审核',
        { type: 'success', confirmButtonText: '通过', cancelButtonText: '取消' },
      );
    } catch {
      return;
    }
  }
  busy.value = true;
  try {
    await reviewAsset(code, decision, comment);
    ElMessage.success(decision === 'approve' ? '已通过审核, 资产已上架' : '已驳回, 理由可在资产详情里查看');
    emit('changed');
  } catch (e: any) {
    ElMessage.error('审核失败: ' + (httpErrorText(errorStatus(e), errorDetail(e))));
  } finally {
    busy.value = false;
  }
}

/** 作者把被驳回的资产重新提交审核 */
async function doSubmit() {
  if (!props.item) return;
  busy.value = true;
  try {
    await submitForReview(props.item.code, '修改后重新提交');
    ElMessage.success('已重新提交, 等待管理员审核');
    emit('changed');
  } catch (e: any) {
    ElMessage.error('提交失败: ' + (httpErrorText(errorStatus(e), errorDetail(e))));
  } finally {
    busy.value = false;
  }
}

/*
 * ⚠️ 这里**没有**「彻底删除」函数了 (2026-10-24 起).
 *    删除是不可逆的动作, 必须走「申请下架 → 管理员确认」, 有人拍板:
 *      作者: 申请下架 (打 code 确认) → 资产进「待下架审核」
 *      管理员: 通过 → 资产被彻底删除 / 驳回 → 恢复在架
 *    后端的 DELETE /{code} 还在, 但**只允许管理员**用 (运维清理), 前端不暴露.
 */
</script>

<style scoped>
.ad-hd { display: flex; align-items: center; gap: 10px; }
.ad-icon {
  width: 36px; height: 36px; border-radius: 10px; font-size: 18px;
  background: var(--primary-grad); display: flex; align-items: center; justify-content: center;
  flex-shrink: 0; box-shadow: var(--primary-shadow);
}
.ad-hd-txt { min-width: 0; }
.ad-name { font-size: 15px; font-weight: 700; color: var(--ink-900); display: flex; align-items: center; gap: 8px; }
.ad-off {
  font-size: 10.5px; font-weight: 600; color: var(--warn);
  background: rgba(245, 158, 11, 0.14); padding: 2px 7px; border-radius: var(--radius-pill);
}
.ad-meta { font-size: 11px; color: var(--ink-500); margin-top: 2px; }

.ad-alert { margin-bottom: 12px; }
.ad-summary {
  margin: 0 0 14px; font-size: 13px; color: var(--ink-700); line-height: 1.65; white-space: pre-wrap;
}

/* 适用项目 (通用 / 项目专属) —— 单行紧凑条, 不再占一大块 */
.ad-scope {
  display: flex; align-items: center; gap: 7px;
  padding: 6px 10px; margin-bottom: 10px;
  background: var(--surface-sunken); border: 1px solid var(--border);
  border-radius: var(--radius-sm);
}
.ad-scope.proj { border-color: rgba(20, 184, 166, 0.35); }
.ad-scope .sc-ic { font-size: 13px; line-height: 1; }
.ad-scope .sc-txt { display: flex; align-items: baseline; gap: 6px; flex-wrap: wrap; }
.ad-scope .sc-txt b { font-size: 12px; color: var(--ink-900); }
.ad-scope .sc-txt .sc-sub { font-size: 11px; color: var(--ink-500); }
.ad-scope.proj .sc-txt b { color: var(--primary-2); }

.ad-block { margin-bottom: 14px; }
.ad-block-h {
  font-size: 12px; font-weight: 700; color: var(--ink-700);
  padding-bottom: 5px; border-bottom: 1px dashed var(--border); margin-bottom: 7px;
  display: flex; align-items: center; gap: 8px;
}
.ad-block-h.ok { color: var(--ok); }
.ad-block-h.warn { color: var(--warn); }
.ad-block-h.perm { color: var(--ink-900); }
.ad-block-b { font-size: 12.5px; color: var(--ink-700); line-height: 1.6; }
.ad-block-b.muted { color: var(--ink-500); font-style: italic; }

/* 审核端待审文件清单 —— 读暂存区, 审核通过后即消失 */
.ad-rf {
  padding: 9px 11px; border: 1px solid var(--border);
  border-radius: var(--radius-sm); background: var(--surface-sunken);
}
.ad-rf .rf-count { font-weight: 400; font-size: 11px; color: var(--ink-500); }
.rf-tip { margin: 0 0 7px; font-size: 11.5px; color: var(--ink-500); line-height: 1.55; }
.rf-list { max-height: 220px; overflow: auto; }
.rf-row {
  display: flex; align-items: center; gap: 10px;
  padding: 4px 0; border-top: 1px dashed var(--border);
}
.rf-row:first-child { border-top: none; }
.rf-path { flex: 1; min-width: 0; font-size: 11.5px; color: var(--ink-700); word-break: break-all; }
.rf-size { flex-shrink: 0; font-size: 11px; color: var(--ink-500); }

/* 推荐问法 —— 每条一行, 可一键复制 */
.ad-prompt-tip { margin: 0 0 6px; font-size: 11px; color: var(--ink-500); }
.ad-prompt + .ad-prompt { margin-top: 5px; }
.ad-prompt .pr-ic { flex-shrink: 0; font-size: 12px; }
.ad-prompt .pr-text { flex: 1; min-width: 0; white-space: pre-wrap; word-break: break-word; }
.ad-prompt button { flex-shrink: 0; }
.ad-steps li { margin-bottom: 3px; }
.ad-verify-hint { margin: 8px 0 0; font-size: 11.5px; color: var(--ink-500); }
.ad-verify-hint a { color: var(--primary); text-decoration: none; }
.ad-verify-hint a:hover { text-decoration: underline; }
.ad-loading { font-size: 11px; color: var(--ink-500); font-weight: 400; }

/* 文档正文 — 内容已由 DOMPurify 消毒 */
.ad-doc {
  font-size: 13px; color: var(--ink-700); line-height: 1.7;
  max-height: 320px; overflow-y: auto;
  background: var(--surface-sunken); border-radius: var(--radius-sm);
  padding: 12px 14px;
}
.ad-doc :deep(h1) { font-size: 16px; font-weight: 700; color: var(--ink-900); margin: 0 0 10px; }
.ad-doc :deep(h2) { font-size: 14px; font-weight: 700; color: var(--ink-900); margin: 14px 0 7px; }
.ad-doc :deep(h3) { font-size: 13px; font-weight: 700; color: var(--ink-900); margin: 12px 0 6px; }
.ad-doc :deep(p) { margin: 0 0 8px; }
.ad-doc :deep(ul), .ad-doc :deep(ol) { margin: 0 0 8px; padding-left: 20px; }
.ad-doc :deep(li) { margin-bottom: 3px; }
.ad-doc :deep(code) {
  font-family: var(--font-mono); font-size: 11.5px;
  background: var(--surface); border: 1px solid var(--border);
  padding: 1px 5px; border-radius: 4px;
}
.ad-doc :deep(pre) {
  background: var(--surface); border: 1px solid var(--border);
  padding: 9px 11px; border-radius: var(--radius-sm); overflow-x: auto;
}
.ad-doc :deep(pre code) { background: transparent; border: 0; padding: 0; }
.ad-doc :deep(table) { border-collapse: collapse; width: 100%; margin-bottom: 8px; }
.ad-doc :deep(th), .ad-doc :deep(td) {
  border: 1px solid var(--border); padding: 4px 7px; font-size: 12px; text-align: left;
}
.ad-doc :deep(a) { color: var(--primary); }
.ad-doc-empty {
  font-size: 12px; color: var(--ink-500); font-style: italic;
  background: var(--surface-sunken); padding: 10px 12px; border-radius: var(--radius-sm);
}
.mcp-view {
  margin: 0; padding: 10px 12px; border-radius: var(--radius-sm);
  background: var(--surface-sunken); border: 1px solid var(--border);
  font-family: var(--font-mono); font-size: 11.5px; line-height: 1.65;
  color: var(--ink-800); white-space: pre-wrap; word-break: break-all;
  max-height: 320px; overflow: auto;
}

.ad-perm {
  background: rgba(245, 158, 11, 0.07);
  border: 1px solid rgba(245, 158, 11, 0.25);
  border-radius: var(--radius-card); padding: 10px 12px;
}
.ad-perm.is-empty { background: var(--surface-sunken); border-color: var(--border); }
.perm-count {
  font-size: 10.5px; font-weight: 600;
  background: rgba(245, 158, 11, 0.16); color: var(--warn);
  padding: 2px 7px; border-radius: var(--radius-pill);
}
.perm-none { font-size: 10.5px; color: var(--ok); font-weight: 600; }
.perm-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 6px; }
.perm-list li { display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; }
.perm-label { font-size: 11px; color: var(--ink-500); min-width: 52px; flex-shrink: 0; }
.perm-val {
  font-family: var(--font-mono); font-size: 11px;
  background: var(--surface); border: 1px solid var(--border);
  padding: 1px 6px; border-radius: var(--radius-sm); color: var(--ink-700);
}

.steps { margin: 0; padding-left: 18px; display: flex; flex-direction: column; gap: 5px; }
.steps li { font-size: 12.5px; color: var(--ink-700); line-height: 1.6; }

.ad-tags { display: flex; flex-wrap: wrap; gap: 5px; margin: 4px 0 12px; }
.tag {
  font-size: 10.5px; color: var(--ink-500);
  background: var(--surface-sunken); padding: 2px 7px;
  border-radius: var(--radius-sm); font-family: var(--font-mono);
}

.ad-foot {
  display: flex; gap: 14px; flex-wrap: wrap;
  font-size: 11px; color: var(--ink-500);
  padding-top: 10px; border-top: 1px dashed var(--border);
}

/* ---------- 用户评论 ---------- */
.ad-comments { margin-top: 14px; }
.cm-count {
  font-size: 10.5px; font-weight: 600; color: var(--ink-500);
  background: var(--surface-sunken); padding: 1px 7px; border-radius: var(--radius-pill);
}
.cm-compose { margin-bottom: 10px; }
.cm-actions { display: flex; justify-content: flex-end; margin-top: 6px; }
.cm-empty { margin: 8px 0; font-size: 12px; color: var(--ink-500); }
.cm-empty.err { color: var(--err); }
.cm-item {
  padding: 8px 0; border-top: 1px dashed var(--border);
}
.cm-item, .cm-reply { border-radius: 6px; }
/* 从站内通知点进来时闪一下 —— 让人一眼看到是哪条 */
.cm-focus {
  animation: cm-focus 2.6s ease;
  scroll-margin: 60px;
}
@keyframes cm-focus {
  0%, 35% { background: color-mix(in srgb, var(--primary) 16%, transparent); }
  100% { background: transparent; }
}
.cm-hd { display: flex; align-items: center; gap: 8px; margin-bottom: 3px; }
.cm-user { font-size: 12px; font-weight: 600; color: var(--ink-700); }
.cm-time { font-size: 10.5px; color: var(--ink-500); }
.cm-btns { display: flex; align-items: center; gap: 6px; margin-left: auto; }
.cm-text {
  margin: 0; font-size: 12.5px; color: var(--ink-700); line-height: 1.6;
  white-space: pre-wrap; word-break: break-word;
}
/* 回复: 缩进 + 左竖线, 与主评论区分层级 */
.cm-replies {
  margin-top: 6px; padding-left: 10px;
  border-left: 2px solid var(--border);
}
.cm-reply { padding: 6px 0; }
.cm-reply + .cm-reply { border-top: 1px dashed var(--border); }
.cm-reply-form,
.cm-edit-form { margin-top: 8px; padding: 8px 10px; background: var(--surface-sunken); border-radius: var(--radius-sm); }
.cm-more { display: flex; justify-content: center; margin-top: 8px; }

.ad-git {
  display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
  margin-top: 12px; font-size: 11px;
}
.ad-git-label { color: var(--ink-500); }
.ad-git code {
  background: var(--surface-sunken); border: 1px solid var(--border);
  padding: 2px 7px; border-radius: var(--radius-sm); color: var(--ink-700);
}
.ad-sync-chip { padding: 2px 8px; border-radius: var(--radius-pill); font-size: 10.5px; font-weight: 600; }
.ad-sync-chip.staged { background: rgba(245, 158, 11, 0.14); color: var(--warn); }
.ad-sync-chip.pushed { background: rgba(16, 185, 129, 0.12); color: var(--ok); }
.ad-sync-chip.failed { background: rgba(239, 68, 68, 0.12); color: var(--err); }
.ad-git-link {
  font-size: 11px; color: var(--primary); text-decoration: none;
  border-bottom: 1px dashed currentColor;
}
.ad-git-link:hover { color: var(--ink-900); }

.ad-err {
  margin-top: 10px; padding: 10px 12px;
  background: rgba(239, 68, 68, 0.07);
  border: 1px solid rgba(239, 68, 68, 0.25);
  border-radius: var(--radius-sm);
}
.ad-err-h { font-size: 12px; font-weight: 700; color: var(--err); margin-bottom: 5px; }
.ad-err pre { margin: 0; font-size: 11px; color: var(--ink-700); white-space: pre-wrap; word-break: break-word; }
.ad-err-hint { margin: 6px 0 0; font-size: 11px; color: var(--ink-500); }

/* ===== 安装卡 (吸顶: 下载 + 装到哪, 永远在眼前) ===== */
.ad-install {
  position: sticky; top: 0; z-index: 5;
  background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--radius-card); padding: 11px 13px; margin-bottom: 12px;
  box-shadow: 0 1px 0 rgba(0, 0, 0, 0.02);
}
.ins-h { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.ins-t { font-size: 12.5px; font-weight: 700; color: var(--ink-900); flex-shrink: 0; }
.ins-file {
  font-family: var(--font-mono); font-size: 11px; color: var(--ink-500);
  /* ⚠️ 2026-11-04: 文件名紧跟标题、占满中间 —— 长 code 省略, 按钮不被挤出卡片.
     2026-11-17: 试过浅底 chip, 用户嫌不好看 —— 回到纯文本. */
  flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
/* ⚠️ 2026-11-04 (第二十三轮): 跟着「＋ 上传资产」同一套 .mini-btn.primary 走,
   **不再撑满整行** (以前 width:100% 的 el-button 是一整块实心大蓝条).
   下载箭头走 ::before —— 不进 textContent, e2e/单测按纯文本「下载」匹配不受影响.
   ⚠️ flex-shrink:0 —— 文件名很长时该被省略的是文件名, 不是按钮. */
.ins-btn::before { content: '⬇'; font-size: 13px; line-height: 1; }
.ins-btn { flex-shrink: 0; }
.ins-dir {
  display: flex; align-items: baseline; gap: 6px; margin-top: 9px;
  font-size: 11.5px; color: var(--ink-600);
}
.ins-dir-l { flex-shrink: 0; }
.ins-dir code {
  font-family: var(--font-mono); font-size: 11px; color: var(--ink-800);
  background: var(--surface-sunken); padding: 2px 6px; border-radius: 4px;
  word-break: break-all;
}
.ins-tip { margin: 7px 0 0; font-size: 11px; color: var(--ink-500); line-height: 1.6; }
.ins-tip code { font-family: var(--font-mono); font-size: 10.5px; }
/* 手动安装目录 (折叠) —— 主提示是通用话术, 这里是给要手动装的人看的参考 */
.ins-more { margin-top: 7px; }
.ins-more > summary {
  font-size: 11px; color: var(--ink-500); cursor: pointer;
  list-style: none; user-select: none;
}
.ins-more > summary::-webkit-details-marker { display: none; }
.ins-more > summary::before { content: '▸ '; }
.ins-more[open] > summary::before { content: '▾ '; }
.ins-more > summary:hover { color: var(--ink-700); }
.ins-more .ins-dir { margin-top: 6px; }

/* ===== 技术信息 (折叠) ===== */
.ad-tech { margin: 4px 0 8px; }
/* 整行都是点击区 —— 只有一个小箭头时用户看不出这里能展开 */
.tech-toggle {
  display: flex; align-items: center; gap: 8px; width: 100%;
  background: none; border: 0; padding: 8px 10px; cursor: pointer;
  font-family: inherit; font-size: 12px; color: var(--ink-600);
  border-radius: var(--radius-sm); text-align: left;
}
.tech-toggle:hover { color: var(--ink-900); background: var(--surface-sunken); }
.tech-toggle:focus-visible { outline: 2px solid var(--brand, #2f6fed); outline-offset: 1px; }
.tech-hint { margin-left: auto; font-size: 11px; color: var(--ink-500); }
.tech-chevron {
  width: 14px; height: 14px; flex-shrink: 0; color: var(--ink-500);
  transition: transform .15s ease;
}
.tech-toggle:hover .tech-chevron { color: var(--ink-700); }
.tech-toggle.open .tech-chevron { transform: rotate(90deg); }
.tech-body { padding: 2px 10px 8px; }
.tech-line {
  display: flex; gap: 14px; font-size: 11.5px; color: var(--ink-600); margin-bottom: 7px;
}

.ad-actions { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
/* ⚠️ 2026-11-04: 内置资产底栏的说明行 (替代动作按钮) */
.ad-builtin-note {
  font-size: 11.5px; color: var(--ink-500);
  padding: 7px 10px; border-radius: var(--radius-sm);
  background: var(--surface-sunken); border: 1px dashed var(--border);
}
.ad-btn { flex: 1; min-width: 120px; }
.ad-btn.danger { color: var(--err); border-color: rgba(239, 68, 68, 0.4); }
.ad-btn.danger:hover { border-color: var(--err); background: rgba(239, 68, 68, 0.08); color: var(--err); }
.ad-upd { font-size: 11px; color: var(--warn); font-weight: 600; }

.ad-proto-note {
  margin-top: 12px; font-size: 11px; color: var(--ink-500);
  background: var(--surface-sunken); padding: 8px 10px; border-radius: var(--radius-sm);
}
</style>
