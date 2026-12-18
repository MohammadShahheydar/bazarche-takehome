import bundled from './calendar.json';

export interface Calendar {
  utcOffsetMinutes: number;
  openHour: number;
  closeHour: number;
  weekdays: number[];
  slaMinutes: number;
  holidays: string[];
}

export const defaultCalendar = bundled as Calendar;

export interface AttentionMessage {
  message_id: string;
  duplicate_of: string | null;
  high_severity?: boolean;
  received_at: string | null;
  answered_at: string | null;
}

export interface AttentionRow<T extends AttentionMessage = AttentionMessage> {
  message: T;
  minutesLeft: number;
}

function pythonWeekday(utcMidnight: Date): number {
  // Python: Monday=0 … Sunday=6. JavaScript: Sunday=0 … Saturday=6.
  return (utcMidnight.getUTCDay() + 6) % 7;
}

function wallClock(instant: Date, offsetMinutes: number): { date: string; minutes: number } {
  const shifted = new Date(instant.getTime() + offsetMinutes * 60_000);
  const date = shifted.toISOString().slice(0, 10);
  const minutes =
    shifted.getUTCHours() * 60 +
    shifted.getUTCMinutes() +
    shifted.getUTCSeconds() / 60 +
    shifted.getUTCMilliseconds() / 60_000;
  return { date, minutes };
}

function nextDate(iso: string): string {
  const [year, month, day] = iso.split('-').map(Number);
  const cursor = new Date(Date.UTC(year, month - 1, day));
  cursor.setUTCDate(cursor.getUTCDate() + 1);
  return cursor.toISOString().slice(0, 10);
}

function isBusinessDay(iso: string, calendar: Calendar): boolean {
  const [year, month, day] = iso.split('-').map(Number);
  const weekday = pythonWeekday(new Date(Date.UTC(year, month - 1, day)));
  return calendar.weekdays.includes(weekday) && !calendar.holidays.includes(iso);
}

export function businessMinutesBetween(start: Date, end: Date, calendar: Calendar): number {
  if (end.getTime() <= start.getTime()) return 0;
  const startWall = wallClock(start, calendar.utcOffsetMinutes);
  const endWall = wallClock(end, calendar.utcOffsetMinutes);
  const open = calendar.openHour * 60;
  const close = calendar.closeHour * 60;
  let total = 0;
  let cursor = startWall.date;
  while (cursor <= endWall.date) {
    if (isBusinessDay(cursor, calendar)) {
      let lo = open;
      let hi = close;
      if (cursor === startWall.date) lo = Math.max(open, startWall.minutes);
      if (cursor === endWall.date) hi = Math.min(close, endWall.minutes);
      if (hi > lo) total += hi - lo;
    }
    if (cursor === endWall.date) break;
    cursor = nextDate(cursor);
  }
  return total;
}

export function minutesLeft(receivedAt: Date, now: Date, calendar: Calendar): number {
  const elapsed = Math.floor(businessMinutesBetween(receivedAt, now, calendar) + 1e-6);
  return calendar.slaMinutes - elapsed;
}

export function buildAttention<T extends AttentionMessage>(
  messages: T[],
  nowMs: number,
  calendar: Calendar,
): AttentionRow<T>[] {
  const now = new Date(nowMs);
  const rows: AttentionRow<T>[] = [];
  for (const message of messages) {
    if (message.duplicate_of || !message.high_severity || !message.received_at) continue;
    if (message.answered_at && Date.parse(message.answered_at) <= nowMs) continue;
    const received = new Date(message.received_at);
    if (Number.isNaN(received.getTime())) continue;
    rows.push({ message, minutesLeft: minutesLeft(received, now, calendar) });
  }
  rows.sort((a, b) => a.minutesLeft - b.minutesLeft || a.message.message_id.localeCompare(b.message.message_id));
  return rows;
}

export function formatRemaining(minutes: number): string {
  const abs = Math.abs(minutes);
  const hours = Math.floor(abs / 60);
  const rest = abs % 60;
  const parts: string[] = [];
  if (hours) parts.push(`${hours} ساعت`);
  if (rest || !hours) parts.push(`${rest} دقیقه`);
  const amount = parts.join(' و ');
  return minutes > 0 ? `${amount} مانده` : minutes === 0 ? 'همین حالا دیر شده' : `${amount} دیرکرد`;
}
