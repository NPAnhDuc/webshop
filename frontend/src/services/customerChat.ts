import type { Product } from '../types';

export interface ChatProduct {
  sku?: string;
  id?: string;
  slug?: string;
  name: string;
  price: number;
  imageUrl?: string;
  specs?: Product['specs'];
  variants?: Product['variants'];
}

export interface CustomerChatResponse {
  replyText: string;
  products: ChatProduct[];
  suggestedPills: string[];
  action?: string;
}

export function isStorefrontProduct(product: ChatProduct): product is Product {
  return typeof product.id === 'string' && typeof product.slug === 'string'
    && !!product.specs && Array.isArray(product.variants) && product.variants.length > 0
    && product.variants.every(v => v && typeof v.id === 'string' && v.productId === product.id
      && Number.isFinite(v.price));
}

export function normalizeCustomerChat(value: unknown): CustomerChatResponse {
  const data = value as Record<string, unknown> | null;
  if (!data || typeof data.replyText !== 'string' || !data.replyText.trim()) {
    throw new Error('Phản hồi chat không hợp lệ. Bạn vui lòng thử lại.');
  }
  return {
    replyText: data.replyText,
    products: Array.isArray(data.products) ? data.products.filter((p): p is ChatProduct =>
      p && typeof p === 'object' && typeof p.name === 'string' && typeof p.price === 'number'
      && Number.isFinite(p.price) && p.price >= 0).map(p => ({
        ...p,
        specs: p.specs && typeof p.specs === 'object' && !Array.isArray(p.specs) ? p.specs : undefined,
        variants: Array.isArray(p.variants) ? p.variants : undefined,
        imageUrl: typeof p.imageUrl === 'string' ? p.imageUrl : undefined,
      })) : [],
    suggestedPills: Array.isArray(data.suggestedPills)
      ? data.suggestedPills.filter((p): p is string => typeof p === 'string') : [],
    action: typeof data.action === 'string' ? data.action : undefined,
  };
}

export async function requestCustomerChat({ baseUrl, message, pageContext, sessionId, signal,
  timeoutMs = 95000, fetchImpl = fetch }: {
  baseUrl: string; message: string; pageContext?: unknown; sessionId: string;
  signal?: AbortSignal; timeoutMs?: number; fetchImpl?: typeof fetch;
}): Promise<CustomerChatResponse> {
  const controller = new AbortController();
  const cancel = () => controller.abort();
  if (signal?.aborted) cancel();
  signal?.addEventListener('abort', cancel, { once: true });
  const timeout = setTimeout(cancel, timeoutMs);
  try {
    const response = await fetchImpl(`${baseUrl}/api/chat/customer`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, pageContext, sessionId }), signal: controller.signal,
    });
    if (!response.ok) throw new Error(`Không gửi được tin nhắn (HTTP ${response.status}).`);
    const json = await response.json();
    if (json.success === false) throw new Error('Máy chủ chưa xử lý được tin nhắn.');
    return normalizeCustomerChat(json.data);
  } finally {
    clearTimeout(timeout);
    signal?.removeEventListener('abort', cancel);
  }
}
