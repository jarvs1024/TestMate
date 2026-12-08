import { describe, expect, it, vi, beforeEach } from 'vitest';
import { mount } from '@vue/test-utils';

const { routeMock } = vi.hoisted(() => ({
  routeMock: { value: { name: 'home' as string, path: '/' } },
}));

vi.mock('vue-router', () => ({
  useRoute: () => routeMock.value,
}));

import GuideFab from '../GuideFab.vue';

const stubs = {
  'router-link': {
    props: ['to'],
    template: '<a class="route-stub" :href="to"><slot /></a>',
  },
};

beforeEach(() => {
  routeMock.value = { name: 'home', path: '/' };
});

describe('右下角 · 指南与反馈悬浮入口', () => {
  it('固定在右下角, 圆形问号按钮, 点进 /guide', () => {
    const w = mount(GuideFab, { global: { stubs } });
    const a = w.find('.guide-fab');
    expect(a.exists()).toBe(true);
    expect(a.attributes('href')).toBe('/guide');
    expect(a.attributes('aria-label')).toBe('指南与反馈');
    expect(a.attributes('title')).toBe('指南与反馈');
    w.unmount();
  });

  it('指南页自身不再显示 (没有自己链自己)', () => {
    routeMock.value = { name: 'guide', path: '/guide' };
    const w = mount(GuideFab, { global: { stubs } });
    expect(w.find('.guide-fab').exists()).toBe(false);
    w.unmount();
  });
});