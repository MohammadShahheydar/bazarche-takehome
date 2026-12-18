import type { AnalyzeResult, Draft, MessageListParams, MessagePage } from './types';

export async function analyze(file: File, now?: string): Promise<AnalyzeResult> {
  const form = new FormData();
  form.append('file', file);
  const qs = now ? `?now=${encodeURIComponent(now)}` : '';
  const res = await fetch(`/api/analyze${qs}`, { method: 'POST', body: form });
  if (!res.ok) {
    throw new Error(`Analyze failed (${res.status}): ${await res.text()}`);
  }
  return res.json();
}

export async function listMessages(
  analysisId: string,
  params: MessageListParams,
  signal?: AbortSignal,
): Promise<MessagePage> {
  const query = new URLSearchParams();
  if (params.q) query.set('q', params.q);
  if (params.message_id) query.set('message_id', params.message_id);
  if (params.order_ref) query.set('order_ref', params.order_ref);
  if (params.subject) query.set('subject', params.subject);
  if (params.body) query.set('body', params.body);
  if (params.category) query.set('category', params.category);
  if (params.classification_source) query.set('classification_source', params.classification_source);
  if (params.counting) query.set('counting', params.counting);
  if (params.channel) query.set('channel', params.channel);
  if (params.received_from) query.set('received_from', params.received_from);
  if (params.received_to) query.set('received_to', params.received_to);
  query.set('page', String(params.page ?? 1));
  query.set('page_size', String(params.page_size ?? 20));
  const res = await fetch(`/api/analyses/${encodeURIComponent(analysisId)}/messages?${query}`, { signal });
  if (res.status === 404) {
    throw new Error('analysis-not-found');
  }
  if (!res.ok) {
    throw new Error(`Messages failed (${res.status})`);
  }
  return res.json();
}

export async function loadAnalysis(analysisId: string): Promise<AnalyzeResult> {
  const res = await fetch(`/api/analyses/${encodeURIComponent(analysisId)}`);
  if (res.status === 404) {
    throw new Error('analysis-not-found');
  }
  if (!res.ok) {
    throw new Error(`Analysis failed (${res.status})`);
  }
  return res.json();
}

export async function requestDraft(m: {
  message_id: string;
  customer_id: string;
  subject: string;
  body: string;
}): Promise<Draft> {
  const res = await fetch('/api/draft', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(m),
  });
  if (!res.ok) {
    throw new Error(`Draft failed (${res.status})`);
  }
  return res.json();
}
