import { act, fireEvent, render, screen } from '@testing-library/react';
import App from './App';
import { analyze, requestDraft } from './api';
import type { AnalyzeResult } from './types';

vi.mock('./api', () => ({ analyze: vi.fn(), requestDraft: vi.fn() }));

it('uses browser time and crosses the exact SLA boundary without network calls', async () => {
  vi.useFakeTimers();
  vi.setSystemTime(new Date('2026-10-26T07:29:30Z'));
  const result = {
    total_unique_messages: 1, category_counts: { payment: 1 }, urgent_message_ids: [],
    messages: [{ message_id: 'M1', customer_id: 'C1', category: 'payment', high_severity: true,
      received_at: '2026-10-26T05:30:00Z', answered_at: null, duplicate_of: null,
      subject: 'Double charge', body: 'I was charged twice', channel: 'app', order_ref: null, severity_hint: null, is_urgent: false }],
  } as AnalyzeResult;
  vi.mocked(analyze).mockResolvedValue(result);
  try {
    render(<App />);
    fireEvent.change(screen.getByTestId('upload-input'), { target: { files: [new File(['csv'], 'export.csv')] } });
    await act(async () => { fireEvent.click(screen.getByTestId('analyze-button')); });
    expect(analyze).toHaveBeenCalledWith(expect.any(File), '2026-10-26T07:29:30.000Z');
    expect(screen.getByTestId('urgent-count')).toHaveTextContent('0');
    act(() => vi.advanceTimersByTime(30_000));
    expect(screen.getByTestId('attention-row')).toHaveAttribute('data-business-minutes-left', '0');
    expect(screen.getByTestId('urgent-count')).toHaveTextContent('1');
    expect(analyze).toHaveBeenCalledTimes(1);
    expect(requestDraft).not.toHaveBeenCalled();
  } finally { vi.useRealTimers(); }
});
