import type { AnalyzeResult } from '../types';

export default function TrustPanel({ result }: { result: AnalyzeResult }) {
  const info = result.classification;
  return <section className="card trust-panel">
    <span className="eyebrow">شفافیت تحلیل</span><h2>این اعداد از کجا آمده‌اند؟</h2>
    <dl><div><dt>ردیف‌های پیام</dt><dd>{result.messages.length}</dd></div>
      <div><dt>تکرارهای کنارگذاشته‌شده از آمار</dt><dd>{result.messages.length - result.total_unique_messages}</dd></div>
      <div><dt>دسته‌بندی با مدل یا حافظهٔ مدل</dt><dd>{info?.llm_messages ?? '—'}</dd></div>
      <div><dt>دسته‌بندی با قواعد متنی</dt><dd>{info?.rule_messages ?? '—'}</dd></div></dl>
    {info && <p className="notice">{!info.llm_configured ? 'مدل متصل نیست؛ دسته‌بندی با قواعد انجام شده و پیش‌نویس AI در دسترس نیست.' : info.rule_messages > 0 ? 'بخشی از پیام‌ها نتیجهٔ قابل‌استفاده از مدل نداشتند؛ قواعد متنی برای آن‌ها استفاده شده است.' : 'دسته‌بندی همهٔ پیام‌های یکتا از خروجی مدل است. درستی نتیجه همچنان به بررسی انسانی نیاز دارد.'}</p>}
    <p className="muted">فوریت با تقویم کاری محاسبه می‌شود. هیچ درصد اطمینان تخمینی به شما نشان نمی‌دهیم.</p>
  </section>;
}
