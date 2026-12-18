import { fireEvent, render, screen } from '@testing-library/react';
import SummaryTiles from './components/SummaryTiles';
import CategoryBreakdown from './components/CategoryBreakdown';
import AttentionList from './components/AttentionList';
import { defaultCalendar } from './sla';
import type { Message } from './types';
import { requestDraft } from './api';

vi.mock('./api', () => ({
  requestDraft: vi.fn(),
}));

describe('SummaryTiles', () => {
  it('shows totals', () => {
    render(<SummaryTiles total={1200} urgent={7} />);
    expect(screen.getByTestId('urgent')).toHaveTextContent('7');
    expect(screen.getByTestId('urgent-count')).toHaveTextContent('7');
  });
});

describe('CategoryBreakdown', () => {
  it('renders all six categories when all are present', () => {
    const counts = { delivery: 4, payment: 2, refund: 1, product_quality: 1, account: 1, other: 1 };
    render(<CategoryBreakdown counts={counts} total={10} />);
    expect(screen.getAllByRole('listitem')).toHaveLength(6);
    expect(screen.getByText('40.0%')).toBeInTheDocument();
  });

  it('treats a missing category as zero', () => {
    render(<CategoryBreakdown counts={{ delivery: 1 }} total={1} />);
    expect(screen.getAllByRole('listitem')).toHaveLength(6);
    expect(screen.getAllByText('0.0%').length).toBeGreaterThan(0);
  });
});

describe('AttentionList drafts', () => {
  it('shows a warning instead of an unsafe draft', async () => {
    vi.mocked(requestDraft).mockResolvedValue({
      message_id: 'M1',
      draft: '',
      language: 'fa',
      blocked: true,
      warnings: ['پیش‌نویس عدد یا مبلغ داشت.'],
    });
    const message: Message = {
      message_id: 'M1',
      category: 'payment',
      is_urgent: true,
      order_ref: null,
      duplicate_of: null,
      customer_id: 'C1',
      channel: 'app',
      received_at: '2026-10-26T06:30:00Z',
      answered_at: null,
      subject: 'برداشت دوباره',
      body: 'مبلغ دو بار از کارتم کسر شده',
      severity_hint: 'low',
      high_severity: true,
    };
    render(
      <AttentionList
        messages={[message]}
        now={Date.parse('2026-10-26T09:30:00Z')}
        calendar={defaultCalendar}
      />,
    );
    const row = screen.getByTestId('attention-row');
    expect(row).toHaveAttribute('data-message-id', 'M1');
    expect(Number(row.getAttribute('data-business-minutes-left'))).toBeLessThanOrEqual(0);
    expect(screen.queryByTestId('draft-button')).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /برداشت دوباره/ }));
    fireEvent.click(screen.getByTestId('draft-button'));
    expect(await screen.findByTestId('draft-warning')).toHaveTextContent('مبلغ');
    expect(screen.queryByTestId('draft-text')).not.toBeInTheDocument();
  });

  it('uses the body as the collapsed title when the subject is empty', () => {
    const message: Message = {
      message_id: 'M2',
      category: 'account',
      is_urgent: true,
      order_ref: null,
      duplicate_of: null,
      customer_id: 'C2',
      channel: 'web',
      received_at: '2026-10-26T06:30:00Z',
      answered_at: null,
      subject: '   ',
      body: 'Someone else logged into my account.',
      severity_hint: 'low',
      high_severity: true,
    };
    render(
      <AttentionList
        messages={[message]}
        now={Date.parse('2026-10-26T09:30:00Z')}
        calendar={defaultCalendar}
      />,
    );
    expect(screen.getByRole('button', { name: /Someone else logged into my account/ })).toBeInTheDocument();
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
    expect(screen.queryByText('Someone else logged into my account.')).toBeInTheDocument();
  });
});
