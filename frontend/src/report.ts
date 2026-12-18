import type { AnalyzeResult } from './types';
import { buildAttention, defaultCalendar } from './sla';

/** An explicit snapshot of browser time, never stale upload-time urgency. */
export function reportSnapshot(result: AnalyzeResult, now: number, filename: string) {
  const attention = buildAttention(result.messages, now, result.calendar ?? defaultCalendar);
  const urgent = new Set(attention.filter(row => row.minutesLeft <= 0).map(row => row.message.message_id));
  return {
    schema_version: 1,
    source_file: filename,
    as_of: new Date(now).toISOString(),
    total_unique_messages: result.total_unique_messages,
    category_counts: result.category_counts,
    classification: result.classification,
    warnings: result.warnings ?? [],
    calendar: result.calendar ?? defaultCalendar,
    urgent_message_ids: [...urgent],
    attention: attention.map(row => ({ message_id: row.message.message_id, business_minutes_left: row.minutesLeft })),
    // Export decisions and identifiers, not customer message bodies or drafts.
    messages: result.messages.map(m => ({ message_id: m.message_id, category: m.category,
      classification_source: m.classification_source, duplicate_of: m.duplicate_of,
      order_ref: m.order_ref, is_urgent: urgent.has(m.message_id) })),
  };
}

export function downloadReport(result: AnalyzeResult, now: number, filename: string) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(reportSnapshot(result, now, filename), null, 2)], { type: 'application/json' }));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'bazarcheh-report.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function demoFile(now: number): File {
  const old = new Date(now - 7 * 86400_000).toISOString();
  const recent = new Date(now).toISOString();
  const rows = [
    ['DEMO-1', 'C1', 'app', old, '', 'برداشت دوباره', 'مبلغ دو بار از کارتم کسر شده؛ لطفاً بررسی کنید.', 'BZ-۱۲۳', 'low'],
    ['DEMO-2', 'C1', 'email', recent, '', 'پیگیری', 'مبلغ دو بار از کارتم کسر شده؛ لطفاً بررسی کنید.', 'BZ-۱۲۳', 'low'],
    ['DEMO-3', 'C2', 'web', recent, '', 'Account access', 'Someone else logged into my account.', '', 'low'],
    ['DEMO-4', 'C3', 'app', old, recent, 'تحویل', 'بسته تحویل شده ولی به دستم نرسیده', 'BZ-456', 'high'],
    ['DEMO-5', 'C4', 'telegram', recent, '', 'پیگیری سفارش', 'salam sefaresham narisid lotfan check konid', 'BZ-789', 'low'],
    ['DEMO-6', 'C5', 'email', recent, '', 'کیفیت کالا', 'کالای ارسال شده شکسته است', '', 'low'],
  ];
  const header = 'message_id,customer_id,channel,received_at,answered_at,subject,body,order_ref,severity_hint';
  return new File([header + '\n' + rows.map(row => row.map(cell => '"' + cell.replace(/"/g, '""') + '"').join(',')).join('\n')], 'demo-synthetic.csv', { type: 'text/csv' });
}
