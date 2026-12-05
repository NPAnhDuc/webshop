import React, { useState, useEffect } from 'react';
import {
  Boxes,
  Plus,
  AlertTriangle,
  XCircle,
  CheckCircle2,
  Search,
  PackagePlus,
  RefreshCw,
  X
} from 'lucide-react';
import { fetchAdminInventory, createStockReceipt, formatProductImageUrl, DEFAULT_PRODUCT_FALLBACK_IMAGE } from '../../services/api';

export const InventoryManagement: React.FC = () => {
  const [inventoryList, setInventoryList] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [receiptModal, setReceiptModal] = useState<{ variantId: string; productName: string; variantName: string } | null>(null);
  const [receiptQty, setReceiptQty] = useState(10);
  const [receiptNote, setReceiptNote] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const loadData = () => {
    setLoading(true);
    fetchAdminInventory()
      .then(data => setInventoryList(data))
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreateReceipt = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!receiptModal || receiptQty <= 0) return;
    setSubmitting(true);
    try {
      await createStockReceipt({
        variantId: receiptModal.variantId,
        qty: receiptQty,
        note: receiptNote || 'Phiếu nhập bổ sung hàng hóa'
      });
      setReceiptModal(null);
      setReceiptQty(10);
      setReceiptNote('');
      loadData();
    } catch (err) {
      console.error(err);
    } finally {
      setSubmitting(false);
    }
  };

  const filtered = inventoryList.filter(item =>
    item.productName.toLowerCase().includes(search.toLowerCase()) ||
    item.categoryName.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-rule">
        <div>
          <h2 className="text-xl font-bold text-ink tracking-tight flex items-center gap-2">
            <Boxes className="w-5 h-5 text-accent" />
            <span>Quản lý tồn kho &amp; phiếu nhập</span>
          </h2>
          <p className="text-xs text-muted mt-0.5">
            Theo dõi tồn khả dụng (tồn thực tế trừ lượng đang giữ cho đơn chờ)
          </p>
        </div>

        <div className="flex items-center gap-2">
          <div className="relative">
            <input
              type="text"
              value={search}
              onChange={e => setSearch(e.target.value)}
              aria-label="Tìm sản phẩm trong kho"
              placeholder="Tìm theo tên máy, danh mục…"
              className="min-h-[36px] pl-8 pr-3 py-1.5 border border-field-border rounded-input text-xs bg-surface text-ink placeholder:text-muted focus:border-accent"
            />
            <Search className="w-3.5 h-3.5 text-muted absolute left-2.5 top-2.5 pointer-events-none" />
          </div>
          <button
            type="button"
            onClick={loadData}
            aria-label="Tải lại tồn kho"
            className="min-w-[36px] min-h-[36px] inline-flex items-center justify-center border border-field-border rounded-input bg-surface text-ink-2 hover:bg-paper-2 transition-colors cursor-pointer"
            title="Tải lại dữ liệu"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Inventory Table */}
      <div className="bg-surface rounded-card border border-rule overflow-hidden">
        {loading ? (
          <div className="p-12 text-center text-xs text-muted">Đang tải dữ liệu kho…</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-ink">
              <thead className="bg-paper-2 text-xs font-semibold text-ink-2 border-b border-rule">
                <tr>
                  <th className="p-3">Sản phẩm &amp; cấu hình</th>
                  <th className="p-3">SKU</th>
                  <th className="p-3 text-right">Giá vốn</th>
                  <th className="p-3 text-right">Giá bán</th>
                  <th className="p-3 text-right">Tồn thực tế</th>
                  <th className="p-3 text-right">Đang giữ</th>
                  <th className="p-3 text-right">Khả dụng</th>
                  <th className="p-3">Trạng thái</th>
                  <th className="p-3 text-right">Thao tác</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-rule">
                {filtered.map((prod, pIdx) =>
                  prod.variants.map((v: any, vIdx: number) => (
                    <tr key={v.id} className="hover:bg-paper transition-colors">
                      <td className="p-3 flex items-center gap-3">
                        <img
                          src={formatProductImageUrl(prod.imageUrl)}
                          alt={prod.productName || ''}
                          onError={(e) => {
                            e.currentTarget.onerror = null;
                            e.currentTarget.src = DEFAULT_PRODUCT_FALLBACK_IMAGE;
                          }}
                          className="w-10 h-10 object-contain rounded-input bg-surface p-0.5 border border-rule flex-shrink-0"
                          loading={pIdx === 0 && vIdx === 0 ? 'eager' : 'lazy'}
                          fetchPriority={pIdx === 0 && vIdx === 0 ? 'high' : undefined}
                        />
                        <div>
                          <span className="font-semibold text-ink block">{prod.productName}</span>
                          <span className="text-[11px] text-muted">{v.name}</span>
                        </div>
                      </td>
                      <td className="p-3 font-mono text-ink-2 whitespace-nowrap">{v.sku}</td>
                      <td className="p-3 text-right num text-ink-2 whitespace-nowrap">
                        {new Intl.NumberFormat('vi-VN').format(v.costPrice)}₫
                      </td>
                      <td className="p-3 text-right num font-semibold text-ink whitespace-nowrap">
                        {new Intl.NumberFormat('vi-VN').format(v.price)}₫
                      </td>
                      <td className="p-3 text-right num font-semibold text-ink">{v.qtyOnHand}</td>
                      <td className="p-3 text-right num text-warn font-medium">{v.qtyReserved}</td>
                      <td className="p-3 text-right num font-bold text-accent">{v.availableQty}</td>
                      <td className="p-3 whitespace-nowrap">
                        {v.isOutOfStock ? (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-input text-[11px] font-medium bg-danger-bg text-danger border border-danger-rule">
                            <XCircle className="w-3 h-3" />
                            <span>Hết hàng</span>
                          </span>
                        ) : v.isLowStock ? (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-input text-[11px] font-medium bg-warn-bg text-warn border border-warn-rule">
                            <AlertTriangle className="w-3 h-3" />
                            <span>Sắp hết</span>
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-input text-[11px] font-medium bg-ok-bg text-ok border border-ok-rule">
                            <CheckCircle2 className="w-3 h-3" />
                            <span>Còn hàng</span>
                          </span>
                        )}
                      </td>
                      <td className="p-3 text-right whitespace-nowrap">
                        <button
                          type="button"
                          onClick={() => setReceiptModal({ variantId: v.id, productName: prod.productName, variantName: v.name })}
                          className="min-h-[32px] px-2.5 py-1 bg-surface border border-field-border hover:bg-accent-wash hover:border-accent text-accent rounded-input font-medium text-xs inline-flex items-center gap-1 ml-auto transition-colors cursor-pointer"
                        >
                          <Plus className="w-3.5 h-3.5" />
                          <span>Nhập hàng</span>
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Stock Receipt Modal */}
      {receiptModal && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 overflow-y-auto bg-ink/40 flex items-center justify-center p-4">
          <div className="bg-surface rounded-card max-w-md w-full p-6 border border-rule space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-rule">
              <h3 className="text-sm font-semibold text-ink flex items-center gap-2">
                <PackagePlus className="w-4 h-4 text-accent" />
                <span>Tạo phiếu nhập hàng</span>
              </h3>
              <button
                type="button"
                onClick={() => setReceiptModal(null)}
                aria-label="Đóng cửa sổ"
                className="min-w-[32px] min-h-[32px] inline-flex items-center justify-center rounded-input text-muted hover:text-ink hover:bg-paper-2 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div>
              <p className="text-xs font-semibold text-ink">{receiptModal.productName}</p>
              <p className="text-xs text-muted">{receiptModal.variantName}</p>
            </div>

            <form onSubmit={handleCreateReceipt} className="space-y-4 text-xs">
              <div>
                <label className="block font-semibold text-ink-2 mb-1">Số lượng nhập thêm</label>
                <input
                  type="number"
                  min="1"
                  value={receiptQty}
                  onChange={e => setReceiptQty(parseInt(e.target.value, 10) || 1)}
                  className="w-full min-h-[38px] px-3 py-2 border border-field-border focus:border-accent rounded-input text-sm font-semibold text-ink num"
                  required
                />
              </div>

              <div>
                <label className="block font-semibold text-ink-2 mb-1">Ghi chú phiếu nhập</label>
                <input
                  type="text"
                  value={receiptNote}
                  onChange={e => setReceiptNote(e.target.value)}
                  placeholder="Ví dụ: Nhập lô hàng từ nhà phân phối Synnex FPT"
                  className="w-full min-h-[38px] px-3 py-2 border border-field-border focus:border-accent rounded-input text-xs text-ink"
                />
              </div>

              <div className="pt-2 flex items-center justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setReceiptModal(null)}
                  className="min-h-[36px] px-4 py-1.5 border border-field-border text-ink-2 rounded-input font-medium hover:bg-paper-2 cursor-pointer"
                >
                  Hủy
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="min-h-[36px] px-4 py-1.5 bg-accent hover:bg-accent-hover text-accent-ink rounded-input font-semibold cursor-pointer"
                >
                  {submitting ? 'Đang cập nhật…' : 'Xác nhận nhập kho'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
