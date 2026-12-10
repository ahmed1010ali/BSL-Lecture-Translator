export type Segment = { start_ms: number; end_ms: number; asset: string; rate: number };
export function animationTime(seconds: number, plan: Segment[]): number | null {
  const time = seconds * 1000;
  const item = plan.find(segment => segment.start_ms <= time && time < segment.end_ms);
  return item ? (time - item.start_ms) / 1000 : null;
}
export function formatTime(milliseconds: number) {
  const seconds = Math.floor(milliseconds / 1000);
  return `${Math.floor(seconds / 3600)}:${String(Math.floor(seconds / 60) % 60).padStart(2, '0')}:${String(seconds % 60).padStart(2, '0')}`;
}
