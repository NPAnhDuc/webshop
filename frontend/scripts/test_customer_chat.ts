import assert from 'node:assert/strict';
import { test } from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { ChatProductCards } from '../src/components/chatbot/ChatProductCards';
import { normalizeCustomerChat, requestCustomerChat } from '../src/services/customerChat';

const summary = { sku: 'ai-sku', name: 'Razer DeathAdder Essential', price: 510000 };
const response = (data: unknown) => new Response(JSON.stringify({ success: true, data }));

test('the reported budget summary renders without specs or variants and cannot create a fake cart entry', () => {
  const data = normalizeCustomerChat({ replyText: 'Mouse', products: [summary] });
  const markup = renderToStaticMarkup(React.createElement(ChatProductCards, {
    products: data.products, onSelectProduct: () => {}, addToCart: () => {},
  }));
  assert.match(markup, /Razer DeathAdder Essential/);
  assert.doesNotMatch(markup, /<button/);
});

test('real storefront cards retain detail and cart actions', () => {
  const data = normalizeCustomerChat({ replyText: 'Mouse', products: [{ ...summary,
    id: 'ai-sku', slug: 'mouse', specs: {}, variants: [{ id: 'variant', productId: 'ai-sku', price: 510000 }],
  }] });
  const markup = renderToStaticMarkup(React.createElement(ChatProductCards, {
    products: data.products, onSelectProduct: () => {}, addToCart: () => {},
  }));
  assert.equal((markup.match(/<button/g) || []).length, 2);
});

test('bad response shapes never reach React children or array maps', () => {
  assert.throws(() => normalizeCustomerChat({ replyText: {} }));
  const data = normalizeCustomerChat({ replyText: 'Text', products: [null, { name: {} }, summary], suggestedPills: [null, {}, 'Valid'] });
  assert.equal(data.products.length, 1);
  assert.deepEqual(data.suggestedPills, ['Valid']);
});

test('requests carry the same conversation id and validate HTTP failures', async () => {
  let payload: any;
  const fetchImpl = (async (_url, init) => { payload = JSON.parse(init!.body as string); return response({ replyText: 'ok' }); }) as typeof fetch;
  await requestCustomerChat({ baseUrl: '', message: 'Follow-up', sessionId: 'session', fetchImpl });
  assert.equal(payload.sessionId, 'session');
  await assert.rejects(requestCustomerChat({ baseUrl: '', message: 'x', sessionId: 's',
    fetchImpl: (async () => new Response('', { status: 503 })) as typeof fetch }), /503/);
});

test('a stalled fetch is aborted on timeout and a later request still succeeds', async () => {
  const hanging = (async (_url, init) => new Promise((_resolve, reject) => {
    init!.signal!.addEventListener('abort', () => reject(new DOMException('Stopped', 'AbortError')));
  })) as typeof fetch;
  await assert.rejects(requestCustomerChat({ baseUrl: '', message: 'x', sessionId: 's', timeoutMs: 10, fetchImpl: hanging }), { name: 'AbortError' });
  const result = await requestCustomerChat({ baseUrl: '', message: 'again', sessionId: 's', fetchImpl: (async () => response({ replyText: 'Recovered' })) as typeof fetch });
  assert.equal(result.replyText, 'Recovered');
});

test('the stop-waiting action cancels a pending request', async () => {
  const controller = new AbortController();
  const pending = requestCustomerChat({ baseUrl: '', message: 'x', sessionId: 's', signal: controller.signal,
    fetchImpl: (async (_url, init) => new Promise((_resolve, reject) => {
      init!.signal!.addEventListener('abort', () => reject(new DOMException('Stopped', 'AbortError')));
    })) as typeof fetch });
  controller.abort();
  await assert.rejects(pending, { name: 'AbortError' });
});
