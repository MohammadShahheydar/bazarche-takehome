import { readFilters, writeAnalysis, writeFilters } from './tableQuery';

beforeEach(() => {
  window.history.replaceState(null, '', '/#attention');
});

it('keeps analysis and the hash while replacing column filters', () => {
  writeAnalysis('abc', 'export.csv', true);
  writeFilters({
    message_id: ' M1 ',
    category: 'payment',
    classification_source: '',
    counting: 'duplicate',
    order_ref: '',
    channel: '',
    received_from: '2026-10-26',
    received_to: '',
    subject: 'سلام',
    body: '',
    page: 3,
  });
  const params = new URLSearchParams(window.location.search);
  expect(params.get('analysis')).toBe('abc');
  expect(params.get('filename')).toBe('export.csv');
  expect(params.get('message_id')).toBe('M1');
  expect(params.get('subject')).toBe('سلام');
  expect(params.get('page')).toBe('3');
  expect(window.location.hash).toBe('#attention');
  expect(readFilters().category).toBe('payment');
  expect(readFilters().page).toBe(3);
});

it('ignores a filter value the API would reject', () => {
  window.history.replaceState(null, '', '/?category=nope&received_from=tomorrow&page=0');
  const filters = readFilters();
  expect(filters.category).toBe('');
  expect(filters.received_from).toBe('');
  expect(filters.page).toBe(1);
});
