import { describe, expect, it, vi, beforeEach } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';

const { listMock, updateMock, successMock, errorMock } = vi.hoisted(() => ({
  listMock: vi.fn(),
  updateMock: vi.fn(),
  successMock: vi.fn(),
  errorMock: vi.fn(),
}));

vi.mock('@/api/feedback', () => ({
  listGuideFeedback: listMock,
  updateGuideFeedbackStatus: updateMock,
}));
vi.mock('element-plus', () => ({ ElMessage: { success: successMock, error: errorMock } }));

import Panel from '../components/GuideFeedbackPanel.vue';

function rows() {
  return [
    {
      id: 1,
      kind: 'share',
      guide_title: '扩展库：怎么挑、怎么装、怎么上架',
      guide_path: '/guide',
      content: '我是先看适用场景，再决定装不装。',
      user_id: 2,
      username: '张三',
      role: 'tester',
      status: 'new',
      created_at: '2026-12-08T02:00:00Z',
    },
    {
      id: 2,
      kind: 'suggest',
      guide_title: '知识库：数据集 / 文档 / 分段 / 检索',
      guide_path: '/guide',
      content: '希望增加按类型筛选。',
      user_id: 3,
      username: '李四',
      role: 'viewer',
      status: 'done',
      created_at: '2026-12-07T02:00:00Z',
    },
  ];
}

beforeEach(() => {
  listMock.mockReset();
  updateMock.mockReset();
  successMock.mockReset();
  errorMock.mockReset();
  listMock.mockResolvedValue({ items: rows(), total: 2, pending: 1 });
  updateMock.mockImplementation(async (id: number, status: string) => ({ ...rows()[0], id, status }));
});

describe('设置页 · 指南反馈面板', () => {
  it('加载列表: 类型/指南/内容/提交人都能看到, 并上报待处理数', async () => {
    const w = mount(Panel);
    await flushPromises();

    expect(listMock).toHaveBeenCalledWith({ kind: undefined, status: 'new', limit: 100 });
    const text = w.text();
    expect(text).toContain('分享用法');
    expect(text).toContain('扩展库：怎么挑、怎么装、怎么上架');
    expect(text).toContain('我是先看适用场景，再决定装不装。');
    expect(text).toContain('张三');
    expect(text).toContain('希望增加按类型筛选。');

    expect(w.emitted('loaded')?.[0]).toEqual([{ total: 2, pending: 1 }]);
    w.unmount();
  });

  it('标记已处理: 调用接口, 状态和待处理数同步更新', async () => {
    const w = mount(Panel);
    await flushPromises();

    await w.find('.gf-done').trigger('click');
    await flushPromises();

    expect(updateMock).toHaveBeenCalledWith(1, 'done');
    expect(successMock).toHaveBeenCalled();
    expect(w.findAll('.gf-status.done')).toHaveLength(2);
    expect(w.find('.gf-summary').text()).toContain('待处理 0');
    w.unmount();
  });

  it('取消「只看待处理」→ 重新拉全部', async () => {
    const w = mount(Panel);
    await flushPromises();

    await w.find('.gf-pending input').setValue(false);
    await flushPromises();

    expect(listMock).toHaveBeenLastCalledWith({ kind: undefined, status: undefined, limit: 100 });
    w.unmount();
  });

  it('加载失败: 显示错误和重试, 不把失败当空列表', async () => {
    listMock.mockRejectedValueOnce(new Error('boom'));
    const w = mount(Panel);
    await flushPromises();

    expect(w.find('.gf-error').exists()).toBe(true);
    expect(w.find('.gf-error').text()).toContain('反馈列表加载失败');

    await w.find('.gf-retry').trigger('click');
    await flushPromises();
    expect(w.find('.gf-error').exists()).toBe(false);
    expect(w.findAll('.gf-item')).toHaveLength(2);
    w.unmount();
  });
});