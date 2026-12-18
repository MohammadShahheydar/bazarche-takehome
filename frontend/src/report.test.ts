import { reportSnapshot, demoFile } from './report';
import type { AnalyzeResult, Message } from './types';

it('exports current urgency without customer text or drafts', () => {
  const message = { message_id: 'M1', high_severity: true, received_at: '2026-10-26T05:30:00Z', answered_at: null,
    duplicate_of: null, category: 'payment', body: 'private customer message', subject: 'private subject', is_urgent: false } as Message;
  const result = { total_unique_messages: 1, category_counts: { payment: 1 }, messages: [message], urgent_message_ids: [] } as AnalyzeResult;
  const before = reportSnapshot(result, Date.parse('2026-10-26T07:29:59Z'), 'review.csv');
  const after = reportSnapshot(result, Date.parse('2026-10-26T07:30:00Z'), 'review.csv');
  expect(before.urgent_message_ids).toEqual([]);
  expect(after.urgent_message_ids).toEqual(['M1']);
  expect(after.messages[0].is_urgent).toBe(true);
  expect(JSON.stringify(after)).not.toContain('private');
  expect(result.messages[0].is_urgent).toBe(false);
});

it('creates an explicitly named synthetic CSV, not a precomputed report', () => {
  const file = demoFile(Date.parse('2026-10-26T07:30:00Z'));
  expect(file.name).toBe('demo-synthetic.csv');
  expect(file.type).toBe('text/csv');
  expect(file.size).toBeGreaterThan(500);
});
