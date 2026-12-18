import { useEffect, useMemo, useRef, useState } from 'react';
import { analyze, loadAnalysis } from './api';
import type { AnalyzeResult } from './types';
import { readAnalysisId, readFilename, writeAnalysis } from './tableQuery';
import UploadForm from './components/UploadForm';
import SummaryTiles from './components/SummaryTiles';
import CategoryBreakdown from './components/CategoryBreakdown';
import AttentionList from './components/AttentionList';
import MessagesTable from './components/MessagesTable';
import { buildAttention, defaultCalendar } from './sla';
import TrustPanel from './components/TrustPanel';
import { demoFile, downloadReport } from './report';

export default function App() {
  const [result, setResult] = useState<AnalyzeResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [uploadVersion, setUploadVersion] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [now, setNow] = useState(() => Date.now());
  const [filename, setFilename] = useState('');
  const request = useRef(0);

  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 30_000);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    const id = readAnalysisId();
    if (!id) return;
    const ticket = ++request.current;
    setLoading(true);
    setError(null);
    loadAnalysis(id)
      .then((report) => {
        if (ticket !== request.current) return;
        setResult(report);
        setFilename(readFilename());
        setNow(Date.now());
      })
      .catch((err: unknown) => {
        if (ticket !== request.current) return;
        const message = err instanceof Error ? err.message : '';
        setError(message === 'analysis-not-found'
          ? 'این تحلیل دیگر در دسترس نیست. فایل را دوباره بارگذاری کنید.'
          : 'خواندن تحلیل ذخیره‌شده انجام نشد.');
      })
      .finally(() => {
        if (ticket === request.current) setLoading(false);
      });
  }, []);

  async function handleSubmit(file: File) {
    const ticket = ++request.current;
    setLoading(true);
    setError(null);
    try {
      const report = await analyze(file, new Date().toISOString());
      if (ticket !== request.current) return;
      if (report.analysis_id) writeAnalysis(report.analysis_id, file.name, true);
      setResult(report);
      setFilename(file.name);
      setNow(Date.now());
      setUploadVersion((version) => version + 1);
    } catch (e) {
      setResult(null);
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      if (ticket === request.current) setLoading(false);
    }
  }

  const calendar = result?.calendar ?? defaultCalendar;
  const attention = useMemo(
    () => (result ? buildAttention(result.messages, now, calendar) : []),
    [result, now, calendar],
  );
  const urgent = attention.filter((row) => row.minutesLeft <= 0).length;

  return (
    <main className="container" id="top">
      <a className="skip-link" href="#workspace">رفتن به فضای کار</a>
      <header className="topbar"><a className="brand" href="#top"><span className="brand-icon" aria-hidden="true">ب</span><strong>بازارچه<span>فضای کار پشتیبانی</span></strong></a><nav aria-label="ناوبری اصلی"><a href="#attention">نیاز به توجه</a><a href="#messages">همه پیام‌ها</a></nav><span className="live-badge"><i aria-hidden="true" /> ساعت تهران</span></header>
      <div className="hero"><div><span className="eyebrow">هر پیام، یک مشتری منتظر</span><h1>اولویت امروز، روشن‌تر.</h1><p className="muted">مسئله‌های مشتری‌ها را ببینید؛ پیش از پایان مهلت پاسخ، اقدام کنید.</p></div><div className="calendar-note"><strong>۲ ساعت کاری</strong><span>مهلت پاسخ به مسائل شدید</span><small>شنبه تا چهارشنبه · ۹ تا ۱۷ · به‌جز تعطیلات</small></div></div>
      <div className="import-area" id="workspace"><UploadForm onSubmit={handleSubmit} loading={loading} /><button className="secondary" type="button" disabled={loading} onClick={() => handleSubmit(demoFile(Date.now()))}>امتحان با دادهٔ نمایشی</button></div>
      {loading && <p className="notice" role="status">در حال خواندن پیام‌ها و بررسی موارد تکراری…</p>}
      {error && <p className="error notice" role="alert">{error}</p>}
      {!result && !loading && <section className="empty-state"><span className="empty-icon" aria-hidden="true">↗</span><h2>از یک خروجی روزانه شروع کنید</h2><p>فایل CSV را انتخاب کنید یا با شش پیام ساختگی، فضای کار را امتحان کنید.</p><div className="steps"><span>۱ · بارگذاری پیام‌ها</span><span>۲ · مرور صف توجه</span><span>۳ · بررسی و تأیید پاسخ</span></div><p className="muted">دادهٔ نمایشی از همان مسیر تحلیل فایل شما عبور می‌کند.</p></section>}
      {result && (
        <>
          <div className="report-toolbar"><p><bdi>{filename}</bdi>{filename === 'demo-synthetic.csv' && <span className="demo-label">دادهٔ ساختگی</span>}<small> شمارش زنده · هر ۳۰ ثانیه</small></p><button className="secondary" onClick={() => downloadReport(result, Date.now(), filename)}>دریافت گزارش تصمیم‌ها</button></div>
          <div className="metrics"><SummaryTiles total={result.total_unique_messages} urgent={urgent} /><div className="card tile"><div className="tile-label">در مهلت پاسخ</div><div className="tile-value">{attention.length - urgent}</div><small>شدید و هنوز بی‌جواب</small></div><div className="card tile"><div className="tile-label">پیام‌های تکراری</div><div className="tile-value">{result.messages.length - result.total_unique_messages}</div><small>حذف‌شده از آمار</small></div></div>
          {!!result.warnings?.length && <div role="alert" className="error">زمان بعضی پیام‌ها معتبر نیست؛ شمارش فوریت ممکن است ناقص باشد.<ul>{result.warnings.map((warning) => <li key={warning} dir="ltr">{warning}</li>)}</ul></div>}
          <div className="workspace-grid"><AttentionList key={uploadVersion} messages={result.messages} now={now} calendar={calendar} /><aside><CategoryBreakdown counts={result.category_counts} total={result.total_unique_messages} /><TrustPanel result={result} /></aside></div>
          <MessagesTable key={result.analysis_id ?? uploadVersion} analysisId={result.analysis_id} />
        </>
      )}
      <footer>بازارچه · تصمیم نهایی با تیم پشتیبانی است.<span>پاسخ فقط با تأیید شما کپی می‌شود.</span></footer>
    </main>
  );
}
