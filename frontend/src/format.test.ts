import { formatPercent, formatCategory, formatDate, messageDirection } from './format';

describe('format helpers', () => {
  it('formats percentages', () => {
    expect(formatPercent(1, 4)).toBe('25.0%');
    expect(formatPercent(0, 0)).toBe('0.0%');
  });
  it('formats category labels', () => {
    expect(formatCategory('product_quality')).toBe('کیفیت کالا');
  });
  it('formats dates in Tehran and keeps unknown text', () => {
    expect(formatDate(null)).toBe('-');
    expect(formatDate('not-a-date')).toBe('not-a-date');
    expect(formatDate('2024-03-01T10:15:00Z')).not.toBe('-');
  });
  it('keeps English text left to right', () => {
    expect(messageDirection('Where is my order?')).toBe('ltr');
    expect(messageDirection('سفارش من کجاست؟')).toBe('rtl');
  });
});
