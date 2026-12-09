import { describe, expect, it, vi, beforeEach } from 'vitest';
import { mount, flushPromises, type DOMWrapper } from '@vue/test-utils';

const { copyMock, successMock, errorMock, warningMock } = vi.hoisted(() => ({
  copyMock: vi.fn(async () => true),
  successMock: vi.fn(),
  errorMock: vi.fn(),
  warningMock: vi.fn(),
}));

const { routeMock, pushMock, userState, submitMock } = vi.hoisted(() => ({
  routeMock: { value: { name: 'guide', path: '/guide', fullPath: '/guide' } },
  pushMock: vi.fn(),
  userState: { token: '' },
  submitMock: vi.fn(async (p: any) => ({ ...p, id: 1, status: 'new' })),
}));

vi.mock('@/utils/clipboard', () => ({ copyToClipboard: copyMock }));
vi.mock('element-plus', () => ({
  ElMessage: { success: successMock, error: errorMock, warning: warningMock },
}));
vi.mock('vue-router', () => ({
  useRoute: () => routeMock.value,
  useRouter: () => ({ push: pushMock }),
}));
vi.mock('@/stores/user', () => ({ useUserStore: () => userState }));
vi.mock('@/api/feedback', () => ({ submitGuideFeedback: submitMock }));

import Guide from '../index.vue';

const stubs = {
  'router-link': { template: '<a><slot /></a>' },
};

function mountGuide() {
  return mount(Guide, { global: { stubs } });
}

function fbButton(scope: { findAll(selector: string): unknown[] }, label: string) {
  const btn = (scope.findAll('.gc-fb-btn') as DOMWrapper<Element>[]).find((b) => b.text() === label);
  expect(btn, `找不到反馈入口: ${label}`).toBeTruthy();
  return btn!;
}

beforeEach(() => {
  copyMock.mockClear();
  copyMock.mockImplementation(async () => true);
  successMock.mockClear();
  errorMock.mockClear();
  warningMock.mockClear();
  pushMock.mockClear();
  userState.token = '';
  submitMock.mockClear();
  submitMock.mockImplementation(async (p: any) => ({ ...p, id: 1, status: 'new' }));
});

describe('指南与反馈 · AI 概念区', () => {
  it('概念卡默认展示大白话, 技术细节按需展开', async () => {
    const w = mountGuide();
    expect(w.findAll('.cc-analogy')).toHaveLength(4);

    const buttons = w.findAll('.cc-more');
    const details = w.findAll('.cc-detail');
    expect(buttons).toHaveLength(4);
    expect(details.every((detail) => (detail.element as HTMLElement).style.display === 'none')).toBe(true);
    expect(buttons[0].attributes('aria-expanded')).toBe('false');

    await buttons[0].trigger('click');
    expect(buttons[0].attributes('aria-expanded')).toBe('true');
    expect((details[0].element as HTMLElement).style.display).not.toBe('none');

    await buttons[0].trigger('click');
    expect(buttons[0].attributes('aria-expanded')).toBe('false');
    expect((details[0].element as HTMLElement).style.display).toBe('none');
    w.unmount();
  });

  it('每张概念卡都给出角色、场景、短流程和实践入口', () => {
    const w = mountGuide();
    expect(w.findAll('.concept')).toHaveLength(4);
    expect(w.findAll('.cc-role')).toHaveLength(4);
    expect(w.findAll('.cc-when')).toHaveLength(4);
    expect(w.findAll('.cc-flow')).toHaveLength(4);
    expect(w.findAll('.cc-go')).toHaveLength(4);
    w.unmount();
  });

  it('概念区按 10 分钟设计, 不展示避坑块', () => {
    const w = mountGuide();
    expect(w.find('.guide-concepts h2').text()).toContain('10 分钟');
    expect(w.find('.guide-hero').text()).toContain('10 分钟');
    expect(w.findAll('.cc-pitfall')).toHaveLength(0);
    expect(w.find('.guide-concepts').text()).not.toContain('最容易踩');
    w.unmount();
  });

  it('Qoder 示例独立放在折叠详情中, 不混入通用原理', () => {
    const w = mountGuide();
    const examples = w.findAll('.cc-example');
    expect(examples).toHaveLength(4);
    expect(examples[0].text()).toContain('User / Workspace');
    expect(examples[0].text()).toContain('Repo Wiki');
    expect(examples[1].text()).toContain('/skill-creator');
    expect(examples[1].text()).toContain('~/.qoder/skills');
    expect(examples[1].text()).toContain('<repo>/.qoder/skills');
    expect(examples[2].text()).toContain('/plugin-creator:skills');
    expect(examples[2].text()).toContain('.qoder-plugin/plugin.json');
    expect(examples[3].text()).toContain('~/.qoder/settings.json');
    expect(examples[3].text()).toContain('mcpServers');
    expect(examples[3].text()).toContain('~/.qoder-cn');

    const genericDetails = w.findAll('.cc-detail-row').map((row) => row.text()).join('\n');
    for (const s of ['~/.qoder', '/skill-creator', '/plugin-creator:skills', 'settings.json', '.qoder-plugin']) {
      expect(genericDetails).not.toContain(s);
    }
    expect(w.find('.guide-concepts').text()).not.toContain('软件库');
    w.unmount();
  });

  it('概念细节覆盖通用原理、加载授权、作用域与交付边界', () => {
    const w = mountGuide();
    const details = w.findAll('.cc-detail').map((detail) => detail.text());
    expect(details[0]).toContain('片段');
    expect(details[0]).toContain('注入上下文');
    expect(details[0]).toContain('作用域');
    expect(details[1]).toContain('元数据');
    expect(details[1]).toContain('按需加载');
    expect(details[1]).toContain('用户级');
    expect(details[1]).toContain('项目级');
    expect(details[2]).toContain('插件清单');
    expect(details[2]).toContain('Hook');
    expect(details[2]).toContain('交付单位');
    expect(details[2]).toContain('安装、加载、认证、可用');
    expect(details[3]).toContain('command');
    expect(details[3]).toContain('OAuth/API Key');
    expect(details[3]).toContain('read/write');
    expect(details[3]).toContain('撤销');
    w.unmount();
  });

  it('概念说明保持通用, 不把 Agent 产品专属实现写成概念本身', () => {
    const w = mountGuide();
    const text = w.find('.guide-concepts').text();
    for (const s of ['PingCode', 'PLM', 'RAGFlow', 'GitLab', 'viewer', 'tester']) {
      expect(text).not.toContain(s);
    }
    expect(text).toContain('具体入口、配置位置和作用域以你使用的 Agent 产品为准');
    expect(w.findAll('.cc-role')[2].text()).toBe('能分发');
    w.unmount();
  });

  it('按"缺什么"给出场景到方案的决策路径, 并说明可以组合', () => {
    const w = mountGuide();
    expect(w.findAll('.pick-list li')).toHaveLength(5);
    const text = w.find('.pick').text();
    for (const s of ['缺内部资料', '缺固定流程', '缺真实系统动作', '要让全组', '资料、流程、动作都要', '组合使用']) {
      expect(text).toContain(s);
    }
    expect(w.findAll('.pick-note')).toHaveLength(5);
    for (const s of ['插件管有没有', '技能管怎么做', 'RAG管凭什么', 'MCP管做得到']) {
      expect(text).toContain(s);
    }
    w.unmount();
  });

  it('运行时分层: 插件只作外壳, 技能 / RAG / MCP 真正参与任务', () => {
    const w = mountGuide();
    const box = w.find('.compose');
    expect(box.exists()).toBe(true);
    expect(box.text()).toContain('缺陷');

    const shell = box.find('.cp-shell');
    expect(shell.exists()).toBe(true);
    expect(shell.text()).toContain('插件');
    expect(shell.text()).toContain('分发层');

    const stages = box.findAll('.cp-stage').map((stage) => stage.text()).join('\n');
    expect(box.findAll('.cp-stage')).toHaveLength(4);
    for (const s of ['技能', 'RAG', 'MCP', '回读']) expect(stages).toContain(s);
    expect(stages).not.toContain('插件');
    expect(box.findAll('.cp-io')).toHaveLength(2);

    expect(box.findAll('.cp-check')).toHaveLength(4);
    expect(box.findAll('.cp-debug')).toHaveLength(5);
    expect(box.text()).toContain('启用 ≠ 认证 ≠ 可用');
    expect(box.text()).toContain('调用成功 ≠ 结果正确');
    w.unmount();
  });
});

describe('指南与反馈骨架', () => {
  it('首版九篇指南都有入口', () => {
    const w = mountGuide();
    const text = w.text();
    for (const title of [
      '5 分钟上手能力墙',
      '扩展库：怎么挑、怎么装、怎么上架',
      '知识库：数据集 / 文档 / 分段 / 检索',
      '知识库用户空间：多空间怎么切',
      '软件库：怎么找、怎么发新版本',
      '代码检视看板怎么看',
      'MCP 授权与访问令牌',
      '个人中心：PingCode / PLM 集成账号',
      '站内消息：评论与回复提醒',
    ]) {
      expect(text).toContain(title);
    }
    w.unmount();
  });

  it('每张指南卡都有默认收起的 3 步路径和完成标志', () => {
    const w = mountGuide();
    const cards = w.findAll('.guide-card');
    expect(cards).toHaveLength(9);

    for (const card of cards) {
      const steps = card.find('details.gc-steps');
      expect(steps.exists()).toBe(true);
      expect(steps.attributes('open')).toBeUndefined();
      expect(steps.find('summary').text()).toContain('3 步最短路径');
      expect(steps.findAll('.gc-step')).toHaveLength(3);
      expect(steps.find('.gc-done').text()).toContain('完成标志');
    }
    expect(cards[0].find('.gc-steps').text()).toContain('认三类卡');
    w.unmount();
  });

  it('顶部交代匿名边界, 并标注最近更新 (2026-12-09)', () => {
    const w = mountGuide();
    const text = w.text();
    expect(text).toContain('匿名');
    expect(text).toContain('登录');
    expect(text).toContain('最近更新 2026-12-09');
    w.unmount();
  });

  it('hero 不再重复任务卡入口 —— 概念区与任务卡已在下方', () => {
    const w = mountGuide();
    expect(w.find('.gh-quick').exists()).toBe(false);
    w.unmount();
  });

  it('每张卡给出"完成后能做什么"和预计耗时, 不只介绍功能', () => {
    const w = mountGuide();
    const first = w.findAll('.guide-card')[0];
    expect(first.text()).toContain('跑通一次');
    expect(first.text()).toContain('约 5 分钟');
    // 9 篇都带耗时
    expect(w.findAll('.gc-time')).toHaveLength(9);
    w.unmount();
  });

  it('极简反馈: 不再展示故障分类, 只保留直接反馈入口', async () => {
    const w = mountGuide();
    expect(w.find('#troubleshooting').exists()).toBe(false);
    expect(w.find('.guide-note').exists()).toBe(false);
    expect(w.text()).not.toContain('遇到问题先看这三类');

    const btn = w.find('.quick-fb-btn');
    expect(btn.exists()).toBe(true);
    await btn.trigger('click');

    expect(w.find('.fb-panel').exists()).toBe(true);
    const text = (w.find('.fb-text').element as HTMLTextAreaElement).value;
    expect(text).toContain('预期结果');
    expect(text).toContain('实际结果');
    w.unmount();
  });

  it('每篇指南底部都有三个反馈入口', () => {
    const w = mountGuide();
    // 9 篇 × 3 个入口
    expect(w.findAll('.gc-fb-btn')).toHaveLength(27);
    expect(w.findAll('.gc-fb-btn').map((b) => b.text())).toEqual(
      expect.arrayContaining(['分享我的用法', '我遇到了不同情况', '提个建议']),
    );
    w.unmount();
  });
});

describe('指南联动 · 反馈弹窗', () => {
  it('点「分享我的用法」→ 打开弹窗, 带当前指南标题和分享模板', async () => {
    const w = mountGuide();
    const card = w.findAll('.guide-card').find((c) => c.text().includes('知识库：数据集'))!;
    await fbButton(card, '分享我的用法').trigger('click');

    const panel = w.find('.fb-panel');
    expect(panel.exists()).toBe(true);
    const text = (w.find('.fb-text').element as HTMLTextAreaElement).value;
    expect(text).toContain('知识库：数据集 / 文档 / 分段 / 检索');
    expect(text).toContain('使用场景');
    expect(text).toContain('我的做法');
    w.unmount();
  });

  it('点「我遇到了不同情况」→ 模板换成排障三段（预期/实际/复现）', async () => {
    const w = mountGuide();
    const card = w.findAll('.guide-card')[0];
    await fbButton(card, '我遇到了不同情况').trigger('click');

    const text = (w.find('.fb-text').element as HTMLTextAreaElement).value;
    expect(text).toContain('预期结果');
    expect(text).toContain('实际结果');
    expect(text).toContain('我做了什么');
    w.unmount();
  });

  it('点「提个建议」→ 模板换成建议三段（感受/希望/原因）', async () => {
    const w = mountGuide();
    await fbButton(w.findAll('.guide-card')[1], '提个建议').trigger('click');

    const text = (w.find('.fb-text').element as HTMLTextAreaElement).value;
    expect(text).toContain('目前的感受');
    expect(text).toContain('希望改成');
    w.unmount();
  });

  it('模板可编辑, 「复制内容」复制的是编辑后的文本', async () => {
    const w = mountGuide();
    await fbButton(w.findAll('.guide-card')[0], '分享我的用法').trigger('click');

    const ta = w.find('.fb-text');
    await ta.setValue('我改过的内容');
    await w.find('.fb-copy').trigger('click');
    await flushPromises();

    expect(copyMock).toHaveBeenCalledWith('我改过的内容');
    expect(successMock).toHaveBeenCalled();
    w.unmount();
  });

  it('复制失败时给出手动复制的提示', async () => {
    copyMock.mockImplementation(async () => false);
    const w = mountGuide();
    await fbButton(w.findAll('.guide-card')[0], '提个建议').trigger('click');

    await w.find('.fb-copy').trigger('click');
    await flushPromises();

    expect(errorMock).toHaveBeenCalled();
    w.unmount();
  });

  it('未登录: 主按钮是「登录后提交」, 点击带 redirect 去登录页', async () => {
    const w = mountGuide();
    await fbButton(w.findAll('.guide-card')[0], '分享我的用法').trigger('click');

    const submit = w.find('.fb-submit');
    expect(submit.text()).toContain('登录后提交');
    await submit.trigger('click');

    expect(pushMock).toHaveBeenCalledWith({ path: '/login', query: { redirect: '/guide' } });
    expect(submitMock).not.toHaveBeenCalled();
    w.unmount();
  });

  it('已登录: 提交反馈 → 调用接口, 成功后关闭弹窗', async () => {
    userState.token = 'test-token';
    const w = mountGuide();
    await fbButton(w.findAll('.guide-card')[1], '提个建议').trigger('click');
    await w.find('.fb-text').setValue('希望增加按类型筛选');

    await w.find('.fb-submit').trigger('click');
    await flushPromises();

    expect(submitMock).toHaveBeenCalledWith({
      kind: 'suggest',
      guide_title: '扩展库：怎么挑、怎么装、怎么上架',
      guide_path: '/guide',
      content: '希望增加按类型筛选',
    });
    expect(successMock).toHaveBeenCalled();
    expect(w.find('.fb-panel').exists()).toBe(false);
    w.unmount();
  });

  it('提交失败: 提示错误, 弹窗保留, 内容不丢', async () => {
    userState.token = 'test-token';
    submitMock.mockRejectedValue(new Error('boom'));
    const w = mountGuide();
    await fbButton(w.findAll('.guide-card')[0], '我遇到了不同情况').trigger('click');
    await w.find('.fb-text').setValue('预期能检索到，实际为空');

    await w.find('.fb-submit').trigger('click');
    await flushPromises();

    expect(errorMock).toHaveBeenCalled();
    expect(w.find('.fb-panel').exists()).toBe(true);
    expect((w.find('.fb-text').element as HTMLTextAreaElement).value).toBe('预期能检索到，实际为空');
    w.unmount();
  });
});