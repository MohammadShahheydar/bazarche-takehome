import { useEffect, useRef, useState, type ReactNode } from 'react';
import { listMessages } from '../api';
import type { MessagePage } from '../types';
import { CATEGORIES } from '../types';
import { formatCategory, formatDate, messageDirection } from '../format';
import { readFilters, writeFilters, type ColumnFilters } from '../tableQuery';

const ORDER_REF = /(BZ-[\d۰-۹٠-٩]+)/g;
const PAGE_SIZE = 20;

function OrderText({ text }: { text: string }) {
  const parts = text.split(ORDER_REF);
  const nodes: ReactNode[] = [];
  parts.forEach((part, index) => {
    if (!part) return;
    if (part.startsWith('BZ-')) {
      nodes.push(<mark key={index} className="order-ref">{part}</mark>);
    } else {
      nodes.push(part);
    }
  });
  return <>{nodes}</>;
}

function MessagesBrowser({ analysisId }: { analysisId: string }) {
  const initial = readFilters();
  const [draft, setDraft] = useState(initial);
  const [applied, setApplied] = useState(initial);
  const [data, setData] = useState<MessagePage | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const pending = useRef(initial);
  const timer = useRef<number | null>(null);

  useEffect(() => () => {
    if (timer.current !== null) window.clearTimeout(timer.current);
  }, []);

  function update(patch: Partial<ColumnFilters>, delay = 0) {
    const next = { ...pending.current, ...patch };
    const changed = (Object.keys(patch) as (keyof ColumnFilters)[]).some(
      (key) => key !== 'page' && patch[key] !== pending.current[key],
    );
    if (changed) next.page = 1;
    pending.current = next;
    setDraft(next);
    if (timer.current !== null) window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => {
      setApplied(next);
      writeFilters(next);
    }, delay);
  }

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    listMessages(
      analysisId,
      {
        message_id: applied.message_id.trim() || undefined,
        category: applied.category || undefined,
        classification_source: applied.classification_source || undefined,
        counting: applied.counting || undefined,
        order_ref: applied.order_ref.trim() || undefined,
        channel: applied.channel || undefined,
        received_from: applied.received_from || undefined,
        received_to: applied.received_to || undefined,
        subject: applied.subject.trim() || undefined,
        body: applied.body.trim() || undefined,
        page: applied.page,
        page_size: PAGE_SIZE,
      },
      controller.signal,
    )
      .then((pageResult) => {
        if (controller.signal.aborted) return;
        setData(pageResult);
        setLoading(false);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        const message = err instanceof Error ? err.message : '';
        setError(message === 'analysis-not-found'
          ? 'این تحلیل دیگر در دسترس نیست. فایل را دوباره بارگذاری کنید.'
          : 'خواندن پیام‌ها از سرور انجام نشد.');
        setLoading(false);
      });
    return () => controller.abort();
  }, [analysisId, applied]);

  const channels = data?.channels ?? [];
  const rows = data?.messages ?? [];

  return (
    <section className="card" id="messages" aria-busy={loading}>
      <h2>همه پیام‌ها</h2>
      {error && <p className="error" role="alert">{error}</p>}
      {loading && !data && <p className="muted" role="status">در حال خواندن پیام‌ها…</p>}
      {data && (
        <p className="muted" data-testid="messages-summary">
          {data.matched} پیام از {data.total} — پیام‌های تکراری در آمار دسته‌ها محاسبه نمی‌شوند.
        </p>
      )}
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>شناسه</th>
              <th>دسته</th>
              <th>منبع دسته‌بندی</th>
              <th>وضعیت شمارش</th>
              <th>سفارش</th>
              <th>کانال</th>
              <th>زمان</th>
              <th>موضوع</th>
              <th>متن</th>
            </tr>
            <tr className="filter-row">
              <th>
                <input aria-label="فیلتر شناسه" value={draft.message_id} onChange={(event) => update({ message_id: event.target.value }, 300)} />
              </th>
              <th>
                <select aria-label="فیلتر دسته" value={draft.category} onChange={(event) => update({ category: event.target.value as ColumnFilters['category'] })}>
                  <option value="">همه</option>
                  {CATEGORIES.map((item) => <option key={item} value={item}>{formatCategory(item)}</option>)}
                </select>
              </th>
              <th>
                <select aria-label="فیلتر منبع دسته‌بندی" value={draft.classification_source} onChange={(event) => update({ classification_source: event.target.value as ColumnFilters['classification_source'] })}>
                  <option value="">همه</option>
                  <option value="llm">مدل زبانی</option>
                  <option value="rules">قواعد متنی</option>
                </select>
              </th>
              <th>
                <select aria-label="فیلتر وضعیت شمارش" value={draft.counting} onChange={(event) => update({ counting: event.target.value as ColumnFilters['counting'] })}>
                  <option value="">همه</option>
                  <option value="unique">یکتا</option>
                  <option value="duplicate">تکرار</option>
                </select>
              </th>
              <th>
                <input aria-label="فیلتر سفارش" value={draft.order_ref} onChange={(event) => update({ order_ref: event.target.value }, 300)} />
              </th>
              <th>
                <select aria-label="فیلتر کانال" value={draft.channel} onChange={(event) => update({ channel: event.target.value })}>
                  <option value="">همه</option>
                  {channels.map((item) => <option key={item} value={item}>{item}</option>)}
                  {draft.channel && !channels.includes(draft.channel) && <option value={draft.channel}>{draft.channel}</option>}
                </select>
              </th>
              <th>
                <div className="date-filter">
                  <input type="date" aria-label="از تاریخ" value={draft.received_from} onChange={(event) => update({ received_from: event.target.value })} />
                  <input type="date" aria-label="تا تاریخ" value={draft.received_to} onChange={(event) => update({ received_to: event.target.value })} />
                </div>
              </th>
              <th>
                <input aria-label="فیلتر موضوع" value={draft.subject} onChange={(event) => update({ subject: event.target.value }, 300)} />
              </th>
              <th>
                <input aria-label="فیلتر متن" value={draft.body} onChange={(event) => update({ body: event.target.value }, 300)} />
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((m) => (
              <tr key={m.message_id}>
                <td><code>{m.message_id}</code></td>
                <td>{formatCategory(m.category)}</td>
                <td>{m.classification_source === 'llm' ? 'مدل زبانی' : 'قواعد متنی'}</td>
                <td>{m.duplicate_of ? <>تکرار <bdi>{m.duplicate_of}</bdi></> : 'یکتا'}</td>
                <td>{m.order_ref ?? '—'}</td>
                <td>{m.channel}</td>
                <td>{formatDate(m.received_at)}</td>
                <td dir={messageDirection(m.subject)}>{m.subject}</td>
                <td dir={messageDirection(m.body)} className="body-cell">
                  <OrderText text={m.body} />
                </td>
              </tr>
            ))}
            {data && rows.length === 0 && (
              <tr>
                <td colSpan={9}>پیامی با این فیلتر پیدا نشد.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      {data && data.pages > 1 && (
        <nav className="pager" aria-label="صفحه‌بندی پیام‌ها">
          <button type="button" className="secondary" disabled={applied.page <= 1 || loading} onClick={() => update({ page: applied.page - 1 })}>قبلی</button>
          <span>صفحه {data.page} از {data.pages}</span>
          <button type="button" className="secondary" data-testid="messages-next" disabled={applied.page >= data.pages || loading} onClick={() => update({ page: applied.page + 1 })}>بعدی</button>
        </nav>
      )}
    </section>
  );
}

export default function MessagesTable({ analysisId }: { analysisId?: string }) {
  if (!analysisId) {
    return (
      <section className="card" id="messages">
        <h2>همه پیام‌ها</h2>
        <p className="muted">جدول پس از تحلیل فایل از سرور بارگذاری می‌شود.</p>
      </section>
    );
  }
  return <MessagesBrowser analysisId={analysisId} />;
}
