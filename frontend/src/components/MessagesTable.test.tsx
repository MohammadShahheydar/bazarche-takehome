import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import MessagesTable from './MessagesTable';
import { listMessages } from '../api';
import type { MessagePage } from '../types';

vi.mock('../api', () => ({ listMessages: vi.fn() }));

function page(overrides: Partial<MessagePage> = {}): MessagePage {
  return {
    analysis_id: 'abc',
    page: 1,
    page_size: 20,
    pages: 2,
    matched: 21,
    total: 21,
    channels: ['app', 'email'],
    messages: [{
      message_id: 'M001',
      customer_id: 'C1',
      category: 'payment',
      is_urgent: false,
      order_ref: 'BZ-1',
      duplicate_of: null,
      channel: 'email',
      received_at: '2026-10-26T08:00:00Z',
      answered_at: null,
      subject: 'Charge',
      body: 'Charged twice',
      severity_hint: null,
      high_severity: false,
      classification_source: 'rules',
    }],
    ...overrides,
  };
}

beforeEach(() => {
  window.history.replaceState(null, '', '/');
});

it('loads filters from the URL and writes the next page back', async () => {
  window.history.replaceState(null, '', '/?category=payment&page=2#messages');
  vi.mocked(listMessages).mockResolvedValue(page());
  render(<MessagesTable analysisId="abc" />);
  expect(await screen.findByText('M001')).toBeInTheDocument();
  expect(listMessages).toHaveBeenCalledWith(
    'abc',
    expect.objectContaining({ category: 'payment', page: 2, page_size: 20 }),
    expect.any(AbortSignal),
  );
  expect(screen.getByLabelText('فیلتر دسته')).toHaveValue('payment');

  fireEvent.change(screen.getByLabelText('فیلتر وضعیت شمارش'), { target: { value: 'unique' } });
  await waitFor(() => {
    expect(listMessages).toHaveBeenCalledWith(
      'abc',
      expect.objectContaining({ category: 'payment', counting: 'unique', page: 1 }),
      expect.any(AbortSignal),
    );
  });
  const params = new URLSearchParams(window.location.search);
  expect(params.get('category')).toBe('payment');
  expect(params.get('counting')).toBe('unique');
  expect(params.get('page')).toBeNull();
  expect(window.location.hash).toBe('#messages');
});

it('keeps a column search in the URL after the debounce', async () => {
  vi.mocked(listMessages).mockResolvedValue(page({ pages: 1, matched: 1, total: 4 }));
  render(<MessagesTable analysisId="abc" />);
  expect(await screen.findByText('M001')).toBeInTheDocument();
  const callsBeforeSearch = vi.mocked(listMessages).mock.calls.length;
  fireEvent.change(screen.getByLabelText('فیلتر شناسه'), { target: { value: 'BZ' } });
  expect(listMessages).toHaveBeenCalledTimes(callsBeforeSearch);
  await waitFor(() => {
    expect(listMessages).toHaveBeenCalledWith(
      'abc',
      expect.objectContaining({ message_id: 'BZ', page: 1 }),
      expect.any(AbortSignal),
    );
  });
  expect(new URLSearchParams(window.location.search).get('message_id')).toBe('BZ');
});
