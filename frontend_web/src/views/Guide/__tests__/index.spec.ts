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

describe('指南与反馈骨架', () => {
  it('首版七篇指南都有入口', () => {
    const w = mountGuide();
    const text = w.text();
    for (const title of [
      '5 分钟上手能力墙',
      '扩展库：怎么挑、怎么装、怎么上架',
      '知识库：数据集 / 文档 / 分段 / 检索',
      '软件库：怎么找、怎么发新版本',
      '代码检视看板怎么看',
      'MCP 授权与访问令牌',
      '常见故障与反馈',
    ]) {
      expect(text).toContain(title);
    }
    w.unmount();
  });

  it('顶部交代匿名边界, 并标注最近更新 (2026-12-08)', () => {
    const w = mountGuide();
    const text = w.text();
    expect(text).toContain('匿名');
    expect(text).toContain('登录');
    expect(text).toContain('最近更新 2026-12-08');
    w.unmount();
  });

  it('每张卡给出"完成后能做什么"和预计耗时, 不只介绍功能', () => {
    const w = mountGuide();
    const first = w.findAll('.guide-card')[0];
    expect(first.text()).toContain('跑通一次');
    expect(first.text()).toContain('约 5 分钟');
    // 7 篇都带耗时
    expect(w.findAll('.gc-time')).toHaveLength(7);
    w.unmount();
  });

  it('排障区闭环: 没解决可以直接反馈 (预填"不同情况"模板)', async () => {
    const w = mountGuide();
    const btn = w.find('.note-fb-btn');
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
    // 7 篇 × 3 个入口
    expect(w.findAll('.gc-fb-btn')).toHaveLength(21);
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