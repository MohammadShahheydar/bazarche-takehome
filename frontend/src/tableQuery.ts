import { CATEGORIES, type Category } from './types';

export interface ColumnFilters {
  message_id: string;
  category: '' | Category;
  classification_source: '' | 'llm' | 'rules';
  counting: '' | 'unique' | 'duplicate';
  order_ref: string;
  channel: string;
  received_from: string;
  received_to: string;
  subject: string;
  body: string;
  page: number;
}

const FILTER_KEYS = [
  'message_id',
  'category',
  'classification_source',
  'counting',
  'order_ref',
  'channel',
  'received_from',
  'received_to',
  'subject',
  'body',
  'page',
] as const;

const DAY = /^\d{4}-\d{2}-\d{2}$/;

export function emptyFilters(): ColumnFilters {
  return {
    message_id: '',
    category: '',
    classification_source: '',
    counting: '',
    order_ref: '',
    channel: '',
    received_from: '',
    received_to: '',
    subject: '',
    body: '',
    page: 1,
  };
}

function oneOf<T extends string>(value: string | null, allowed: readonly T[]): T | '' {
  return value && (allowed as readonly string[]).includes(value) ? (value as T) : '';
}

export function readFilters(search = window.location.search): ColumnFilters {
  const params = new URLSearchParams(search);
  const page = Number(params.get('page') || '1');
  const receivedFrom = params.get('received_from') ?? '';
  const receivedTo = params.get('received_to') ?? '';
  return {
    message_id: params.get('message_id') ?? '',
    category: oneOf(params.get('category'), CATEGORIES),
    classification_source: oneOf(params.get('classification_source'), ['llm', 'rules']),
    counting: oneOf(params.get('counting'), ['unique', 'duplicate']),
    order_ref: params.get('order_ref') ?? '',
    channel: params.get('channel') ?? '',
    received_from: DAY.test(receivedFrom) ? receivedFrom : '',
    received_to: DAY.test(receivedTo) ? receivedTo : '',
    subject: params.get('subject') ?? '',
    body: params.get('body') ?? '',
    page: Number.isInteger(page) && page > 0 ? page : 1,
  };
}

function replace(params: URLSearchParams) {
  const search = params.toString();
  const next = `${window.location.pathname}${search ? `?${search}` : ''}${window.location.hash}`;
  const current = `${window.location.pathname}${window.location.search}${window.location.hash}`;
  if (next !== current) window.history.replaceState(null, '', next);
}

export function writeFilters(filters: ColumnFilters) {
  const params = new URLSearchParams(window.location.search);
  for (const key of FILTER_KEYS) params.delete(key);
  const entries: [string, string][] = [
    ['message_id', filters.message_id.trim()],
    ['category', filters.category],
    ['classification_source', filters.classification_source],
    ['counting', filters.counting],
    ['order_ref', filters.order_ref.trim()],
    ['channel', filters.channel.trim()],
    ['received_from', filters.received_from],
    ['received_to', filters.received_to],
    ['subject', filters.subject.trim()],
    ['body', filters.body.trim()],
  ];
  for (const [key, value] of entries) {
    if (value) params.set(key, value);
  }
  if (filters.page > 1) params.set('page', String(filters.page));
  replace(params);
}

export function readAnalysisId(search = window.location.search) {
  return new URLSearchParams(search).get('analysis');
}

export function readFilename(search = window.location.search) {
  return new URLSearchParams(search).get('filename') ?? '';
}

export function writeAnalysis(id: string, filename: string, resetPage: boolean) {
  const params = new URLSearchParams(window.location.search);
  params.set('analysis', id);
  if (filename) params.set('filename', filename);
  else params.delete('filename');
  if (resetPage) params.delete('page');
  replace(params);
}
