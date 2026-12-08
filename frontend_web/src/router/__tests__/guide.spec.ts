import { describe, expect, it } from 'vitest';
import router from '../index';

describe('/guide 指南与反馈骨架', () => {
  it('挂在主布局下，匿名可读', () => {
    const r = router.resolve('/guide');
    expect(r.name).toBe('guide');
    expect(r.meta.title).toBe('指南与反馈');
    expect(r.meta.publicRead).toBe(true);
    expect(r.matched[0]?.path).toBe('/');
  });
});