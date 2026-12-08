/**
 * 能力相关的纯函数 —— 不依赖 Vue, 方便单测.
 *
 * 2026-10-25 首页改成「能力墙」之后, 这些规则从组件里抽出来:
 *   排序规则 (规划中的沉底) / 搜索匹配 / 路由解析 / 相对时间,
 *   都是"页面之外的约定", 放组件里会被复制到好几处.
 */
import type { Capability } from '@/api/capabilities';
import { isPlanned, kindMeta } from '@/constants/capabilityKinds';
import { parseApiTime } from '@/utils/format';

/**
 * 能力卡片的排序规则.
 *
 * 规则 (2026-10-25, 2026-11-15 加角色分组):
 *   ① **规划中的沉底** —— 不可用的东西不该占首屏黄金位;
 *   ② **按角色分组** —— 资产 → 工具 → 看板 (同侧栏分组顺序).
 *      ⚠️ 2026-11-15: 以前精选优先, 精选的代码检视 (看板) 压在所有资产卡前面;
 *         用户要求「代码检视放软件库后面」—— 角色是首页的**大结构**,
 *         精选只该在同一角色内起作用, 不能跨角色插队.
 *   ③ 同角色内精选优先;
 *   ④ 再按注册顺序 (id) —— 稳定, 不会每次刷新乱跳.
 */
export function sortCapabilities(list: Capability[]): Capability[] {
  return [...list].sort((a, b) => {
    const pa = isPlanned(a.status) ? 1 : 0;
    const pb = isPlanned(b.status) ? 1 : 0;
    if (pa !== pb) return pa - pb;
    const ka = kindMeta(a.kind).order;
    const kb = kindMeta(b.kind).order;
    if (ka !== kb) return ka - kb;
    if (a.is_featured !== b.is_featured) return a.is_featured ? -1 : 1;
    return a.id - b.id;
  });
}

/** 关键词匹配 —— 名称 / 摘要 / 标签 任一命中即可 */
export function matchesKeyword(c: Capability, keyword: string): boolean {
  const k = keyword.trim().toLowerCase();
  if (!k) return true;
  return (
    c.name.toLowerCase().includes(k) ||
    (c.summary || '').toLowerCase().includes(k) ||
    (c.use_when || '').toLowerCase().includes(k) ||
    (c.not_for || '').toLowerCase().includes(k) ||
    (c.tags || []).some((t) => t.toLowerCase().includes(k))
  );
}

/**
 * 能力 → 前端路由名.
 *
 * 后端 route 形如 "page:code-review" 表示跳自定义路由 (看板 / 资产),
 * 空则走工具型的运行页.
 */
export function capabilityRouteName(c: Capability): string {
  if (c.route && c.route.startsWith('page:')) {
    const name = c.route.slice('page:'.length);
    // 旧能力行可能还存着 page:market (DB 迁移前的数据), 统一落到新路由名.
    return name === 'market' ? 'extensions' : name;
  }
  return 'tool-runner';
}

/**
 * 卡片动作词 —— **每张卡自带** (后端 cta 字段), 空则回落到角色默认词.
 *
 * 为什么 CTA 不能由角色决定: 资产组里几张卡的动法完全不同 ——
 * 扩展是"浏览资产", 知识库是"检索语料", 软件库是"浏览软件".
 * 角色只说"扮演什么", 说不出"点下去干嘛".
 */
export function capabilityCta(c: { kind: string; cta?: string | null }): string {
  const own = (c.cta || '').trim();
  return own || kindMeta(c.kind).cta;
}

/**
 * 资产卡的取数来源 —— 同属资产组, 但一个数插件技能一个数语料一个数软件.
 *
 * ⚠️ 按 code 而不是按 category: 取数逻辑是**这张卡自己的实现细节**
 * (数什么、去哪个接口), 不是业务域的通用属性.
 */
export type MetaSource = 'assets' | 'kb' | 'software';

export const PLATFORM_META_SOURCE: Record<string, MetaSource> = {
  'ext-library': 'assets',
  'kb-inventory': 'kb',
  'software-library': 'software',
};

/** 相对时间 —— "刚刚 / 12 分钟前 / 3 小时前 / 2 天前" */
export function relativeTime(iso: string | null | undefined): string {
  if (!iso) return '还没用过';
  // ⚠️ 后端给的是 **UTC** —— 别让 `new Date()` 按本地时区解析 (差 8 小时)
  const d = parseApiTime(iso);
  if (!d) return '—';
  const diff = Date.now() - d.getTime();
  if (Number.isNaN(diff)) return '—';
  const m = Math.floor(diff / 60000);
  if (m < 1) return '刚刚';
  if (m < 60) return `${m} 分钟前`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h} 小时前`;
  return `${Math.floor(h / 24)} 天前`;
}

/** 引擎名 —— 卡上显示用的短名 */
export function engineLabel(engine: string | undefined | null): string {
  switch (engine) {
    case 'n8n': return 'n8n';
    case 'builtin': return '平台内置';
    // Dify 2026-10-25 已整个下线. 存量行由迁移 0019 改成 builtin,
    // 这里再兜一层 —— 万一有环境漏跑迁移, 也不能让 "Dify" 这个词漏到界面上.
    case 'dify': return 'AI 引擎';
    default: return engine || '—';
  }
}
