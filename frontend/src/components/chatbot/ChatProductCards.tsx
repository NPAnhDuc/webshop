import React from 'react';
import type { Product } from '../../types';
import { ChatProduct, isStorefrontProduct } from '../../services/customerChat';

export function ChatProductCards({ products, onSelectProduct, addToCart }: {
  products?: ChatProduct[]; onSelectProduct: (product: Product) => void; addToCart: (product: Product) => void;
}) {
  return <>
{products && products.length > 0 && (
                  <div className="mt-2.5 space-y-2 w-full max-w-[95%]">
                    {products.map(p => (
                      <div
                        key={p.id || p.sku || p.name}
                        className="bg-white dark:bg-[#151c2c] rounded-xl border border-gray-200 dark:border-slate-800 p-2.5 flex items-center space-x-3 shadow-xs hover:border-[#d70018] dark:hover:border-emerald-500 transition"
                      >
                        {p.imageUrl && <img
                          src={p.imageUrl}
                          alt={p.name}
                          className="w-14 h-14 object-contain rounded-lg bg-white dark:bg-slate-800 border border-gray-150 dark:border-slate-700 p-1 flex-shrink-0"
                        />}
                        <div className="flex-1 min-w-0">
                          <h5
                            onClick={() => { if (isStorefrontProduct(p)) onSelectProduct(p); }}
                            className="font-bold text-slate-900 dark:text-slate-100 text-xs line-clamp-1 hover:text-[#d70018] dark:hover:text-emerald-400 cursor-pointer"
                          >
                            {p.name}
                          </h5>
                          <div className="flex items-center space-x-1.5 mt-0.5">
                            <span className="font-bold text-[#d70018] dark:text-red-400 font-mono">
                              {new Intl.NumberFormat('vi-VN').format(p.price)}₫
                            </span>
                            {typeof p.specs?.panel === 'string' && (
                              <span className="text-[10px] px-1 bg-amber-50 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300 border border-amber-200 dark:border-amber-800 rounded">
                                {p.specs.panel}
                              </span>
                            )}
                          </div>
                          {isStorefrontProduct(p) && <div className="flex items-center space-x-2 mt-1">
                            <button
                              onClick={() => onSelectProduct(p)}
                              className="text-[11px] text-[#d70018] dark:text-red-400 font-semibold hover:underline cursor-pointer rounded px-0.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#d70018]"
                            >
                              Xem chi tiết &rarr;
                            </button>
                            <span className="text-slate-300 dark:text-slate-700">•</span>
                            <button
                              onClick={() => addToCart(p)}
                              className="text-[11px] text-emerald-600 dark:text-red-400 font-semibold hover:underline cursor-pointer rounded px-0.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#d70018]"
                            >
                              + Thêm giỏ
                            </button>
                          </div>}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
  </>;
}
