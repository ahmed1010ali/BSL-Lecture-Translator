import { describe, expect, it } from 'vitest';
import { animationTime, formatTime } from './studioTiming';

describe('lecture master clock', () => {
  const plan = [{ start_ms: 10000, end_ms: 20000, asset: 'synthetic-joint-exercise', rate: 1 }];
  it('seeks directly to the correct animation phase, including pauses and gaps', () => {
    expect(animationTime(9, plan)).toBeNull();
    expect(animationTime(10, plan)).toBe(0);
    expect(animationTime(15.25, plan)).toBe(5.25);
    expect(animationTime(20, plan)).toBeNull();
    expect(animationTime(11, plan)).toBe(1); // Seek backwards, no accumulated clock drift.
  });
  it('formats two-hour playback without wrapping minutes', () => {
    expect(formatTime(7200000)).toBe('2:00:00');
  });
});
