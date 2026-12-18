import { useState } from 'react';
import type { Draft, Message } from '../types';
import type { Calendar } from '../sla';
import { buildAttention, formatRemaining } from '../sla';
import { messageDirection, formatCategory, formatDate } from '../format';
import { requestDraft } from '../api';

interface Props {
  messages: Message[];
  now: number;
  calendar: Calendar;
}

async function copyText(text: string): Promise<void> {
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return;
    } catch {
      // Fall through to the selection-based copy.
    }
  }
  const area = document.createElement('textarea');
  area.value = text;
  area.setAttribute('readonly', '');
  document.body.appendChild(area);
  area.select();
  const copied = document.execCommand('copy');
  area.remove();
  if (!copied) throw new Error('کپی انجام نشد؛ متن را دستی کپی کنید.');
}

export default function AttentionList({ messages, now, calendar }: Props) {
  const rows = buildAttention(messages, now, calendar);
  const [drafts, setDrafts] = useState<Record<string, Draft>>({});
  const [edited, setEdited] = useState<Record<string, string>>({});
  const [failures, setFailures] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState<string | null>(null);
  const [copied, setCopied] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});

  async function onDraft(m: Message) {
    setBusy(m.message_id);
    setFailures((prev) => {
      const next = { ...prev };
      delete next[m.message_id];
      return next;
    });
    try {
      const draft = await requestDraft({
        message_id: m.message_id,
        customer_id: m.customer_id,
        subject: m.subject,
        body: m.body,
      });
      setDrafts((prev) => ({ ...prev, [m.message_id]: draft }));
      if (!draft.blocked && draft.draft) {
        setEdited((prev) => ({ ...prev, [m.message_id]: draft.draft }));
      }
    } catch (error) {
      setFailures((prev) => ({
        ...prev,
        [m.message_id]: error instanceof Error ? error.message : 'پیش‌نویس ساخته نشد.',
      }));
    } finally {
      setBusy(null);
    }
  }

  return (
    <section className="card attention-card" id="attention">
      <h2>نیاز به توجه ({rows.length})</h2>
      <p className="muted">پیام‌های شدیدِ بی‌جواب، از دیرکرده‌ترین تا نزدیک‌ترین به موعد ۲ ساعت کاری.</p>
      {rows.length === 0 ? (
        <p className="muted">پیامی در این فهرست نیست.</p>
      ) : (
        <ul className="attention-list">
          {rows.map(({ message, minutesLeft }) => {
            const draft = drafts[message.message_id];
            const failure = failures[message.message_id];
            const warning = failure || (draft?.blocked ? draft.warnings.join(' ') : '');
            const text = edited[message.message_id] ?? '';
            const direction = draft?.language === 'en' ? 'ltr' : messageDirection(message.body);
            const open = expanded[message.message_id] === true;
            const collapsedTitle = message.subject.trim() || message.body;
            return (
              <li
                key={message.message_id}
                data-testid="attention-row"
                data-message-id={message.message_id}
                data-business-minutes-left={minutesLeft}
                className={`${minutesLeft <= 0 ? 'overdue' : 'upcoming'}${open ? '' : ' is-collapsed'}`}
              >
                <button
                  type="button"
                  className="attention-toggle"
                  aria-expanded={open}
                  onClick={() => setExpanded((prev) => ({ ...prev, [message.message_id]: !prev[message.message_id] }))}
                >
                  <span className="attention-title">
                    <code>{message.message_id}</code>
                    <span dir={messageDirection(open ? message.subject : collapsedTitle)}>{open ? message.subject : collapsedTitle}</span>
                  </span>
                  <span className="attention-meta">{formatRemaining(minutesLeft)}</span>
                  {!open && <span className="attention-category">{formatCategory(message.category)}</span>}
                </button>
                {open && (
                  <>
                <div className="message-tags"><span>{formatCategory(message.category)}</span><bdi>{message.order_ref || 'بدون شناسه سفارش'}</bdi><span>{message.channel}</span></div>
                <p className="attention-body" dir={messageDirection(message.body)}>{message.body}</p>
                <details className="explanation"><summary>چرا این پیام نیاز به توجه دارد؟</summary><p>شدت بالا، بدون پاسخ در زمان فعلی و غیرتکراری. زمان دریافت: {formatDate(message.received_at)}. فقط ساعت کاری در مهلت پاسخ محاسبه می‌شود.</p><p>منبع دسته‌بندی: {message.classification_source === 'llm' ? 'مدل زبانی (ممکن است از حافظه ذخیره‌شده باشد)' : 'قواعد متنی'}. تشخیص شدت از قواعد و در صورت دسترس، مدل استفاده می‌کند؛ بررسی نهایی با شماست.</p></details>
                <button
                  type="button"
                  data-testid="draft-button"
                  disabled={busy !== null}
                  onClick={() => onDraft(message)}
                >
                  {busy === message.message_id ? 'در حال نوشتن…' : 'پیش‌نویس پاسخ'}
                </button>
                {draft && !draft.blocked && (
                  <div className="draft-box">
                    <textarea
                      data-testid="draft-text"
                      dir={direction}
                      value={text}
                      aria-label="متن پاسخ قابل ویرایش"
                      onChange={(e) => { setCopied(null); setEdited((prev) => ({ ...prev, [message.message_id]: e.target.value })); }}
                    />
                    <button
                      type="button"
                      data-testid="draft-approve"
                      disabled={!text.trim() || busy !== null}
                      onClick={() => {
                        void copyText(text).then(() => setCopied(message.message_id)).catch((error: Error) => setFailures((prev) => ({ ...prev, [message.message_id]: error.message })));
                      }}
                    >
                      {copied === message.message_id ? 'کپی شد' : 'تأیید و کپی'}
                    </button>
                  </div>
                )}
                {warning && <p className="error" data-testid="draft-warning">{warning}</p>}
                  </>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
