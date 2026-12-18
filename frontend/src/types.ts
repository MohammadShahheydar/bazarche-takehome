export const CATEGORIES = [
  'delivery',
  'payment',
  'refund',
  'product_quality',
  'account',
  'other',
] as const;

export type Category = (typeof CATEGORIES)[number];

export interface Calendar {
  utcOffsetMinutes: number;
  openHour: number;
  closeHour: number;
  weekdays: number[];
  slaMinutes: number;
  holidays: string[];
}

export interface Message {
  message_id: string;
  category: Category;
  is_urgent: boolean;
  order_ref: string | null;
  duplicate_of: string | null;
  customer_id: string;
  channel: string;
  received_at: string | null;
  answered_at: string | null;
  subject: string;
  body: string;
  severity_hint: string | null;
  high_severity: boolean;
  classification_source?: 'rules' | 'llm';
}

export interface AnalyzeResult {
  total_unique_messages: number;
  category_counts: Partial<Record<Category, number>>;
  urgent_message_ids: string[];
  messages: Message[];
  analysis_id?: string;
  calendar?: Calendar;
  warnings?: string[];
  classification?: { llm_configured: boolean; llm_messages: number; rule_messages: number };
}

export interface MessageListParams {
  q?: string;
  message_id?: string;
  order_ref?: string;
  subject?: string;
  body?: string;
  category?: string;
  classification_source?: 'llm' | 'rules';
  counting?: 'unique' | 'duplicate';
  channel?: string;
  received_from?: string;
  received_to?: string;
  page?: number;
  page_size?: number;
}

export interface MessagePage {
  analysis_id: string;
  page: number;
  page_size: number;
  pages: number;
  matched: number;
  total: number;
  channels: string[];
  messages: Message[];
}

export interface Draft {
  message_id: string;
  draft: string;
  language: 'fa' | 'en' | string;
  blocked: boolean;
  warnings: string[];
}
