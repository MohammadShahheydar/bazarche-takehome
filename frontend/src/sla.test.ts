import cases from './sla.cases.json';
import { businessMinutesBetween, buildAttention, defaultCalendar, minutesLeft } from './sla';
import type { Message } from './types';

describe('business calendar', () => {
  it('matches the shared cases', () => {
    for (const item of cases) {
      const minutes = businessMinutesBetween(new Date(item.start), new Date(item.end), defaultCalendar);
      expect(minutes).toBeCloseTo(item.minutes, 5);
    }
  });

  it('treats exactly two business hours as due', () => {
    const received = new Date('2026-10-26T06:30:00Z');
    const due = new Date('2026-10-26T08:30:00Z');
    expect(minutesLeft(received, due, defaultCalendar)).toBe(0);
  });
});

function message(partial: Partial<Message> & Pick<Message, 'message_id'>): Message {
  return {
    category: 'payment',
    is_urgent: false,
    order_ref: null,
    duplicate_of: null,
    customer_id: 'C1',
    channel: 'app',
    received_at: '2026-10-26T06:30:00Z',
    answered_at: null,
    subject: 'موضوع',
    body: 'متن',
    severity_hint: 'low',
    high_severity: true,
    ...partial,
  };
}

describe('attention list', () => {
  const now = Date.parse('2026-10-26T09:30:00Z');

  it('puts the most overdue message first and drops resends and answered messages', () => {
    const rows = buildAttention(
      [
        message({ message_id: 'soon', received_at: '2026-10-26T07:30:00Z' }),
        message({ message_id: 'late', received_at: '2026-10-26T06:00:00Z' }),
        message({ message_id: 'copy', duplicate_of: 'late' }),
        message({ message_id: 'done', answered_at: '2026-10-26T08:00:00Z' }),
        message({ message_id: 'mild', high_severity: false }),
      ],
      now,
      defaultCalendar,
    );
    expect(rows.map((row) => row.message.message_id)).toEqual(['late', 'soon']);
    expect(rows[0].minutesLeft).toBeLessThan(rows[1].minutesLeft);
    expect(rows[0].minutesLeft).toBeLessThanOrEqual(0);
  });
});
