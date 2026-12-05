import React, { useState, useEffect } from 'react';
import {
  Tag,
  Plus,
  Calendar,
  ToggleLeft,
  ToggleRight,
  Trash2,
  X
} from 'lucide-react';
import { fetchAdminPromotions, createAdminPromotion, toggleAdminPromotion, deleteAdminPromotion } from '../../services/api';

export const PromotionManagement: React.FC = () => {
  const [promotions, setPromotions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showAddModal, setShowAddModal] = useState(false);

  const [formData, setFormData] = useState({
    name: 'TECH500',
    type: 'fixed_amount',
    value: 500000,
    description: 'Giảm ngay 500k cho đơn hàng từ 15 triệu',
    startsAt: new Date().toISOString().slice(0, 10),
    endsAt: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString().slice(0, 10),
    isFlashSale: false
  });

  const loadData = () => {
    setLoading(true);
    fetchAdminPromotions()
      .then(data => setPromotions(data))
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreatePromo = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.name || !formData.value) return;
    try {
      await createAdminPromotion({
        ...formData,
        startsAt: new Date(formData.startsAt).toISOString(),
        endsAt: new Date(formData.endsAt).toISOString()
      });
      setShowAddModal(false);
      loadData();
    } catch (err) {
      console.error(err);
    }
  };

  const handleToggle = async (id: string) => {
    try {
      await toggleAdminPromotion(id);
      loadData();
    } catch (err) {
      console.error(err);
    }
  };

  const handleDelete = async (id: string, name: string) => {
    if (window.confirm(`Xác nhận xóa mã khuyến mãi "${name}"?`)) {
      try {
        await deleteAdminPromotion(id);
        loadData();
      } catch (err) {
        console.error(err);
      }
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-rule">
        <div>
          <h2 className="text-xl font-bold text-ink tracking-tight flex items-center gap-2">
            <Tag className="w-5 h-5 text-accent" />
            <span>Quản lý khuyến mãi</span>
          </h2>
          <p className="text-xs text-muted mt-0.5">
            Quản lý mã giảm giá áp dụng tại giỏ hàng và thanh toán
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowAddModal(true)}
          className="min-h-[36px] px-4 py-1.5 bg-accent hover:bg-accent-hover text-accent-ink rounded-input text-xs font-semibold inline-flex items-center gap-1.5 transition-colors cursor-pointer self-start sm:self-auto"
        >
          <Plus className="w-4 h-4" />
          <span>Tạo mã mới</span>
        </button>
      </div>

      {/* Promotions Grid */}
      {loading ? (
        <div className="p-12 text-center text-xs text-muted">Đang tải danh sách khuyến mãi…</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {promotions.map(promo => {
            const isActive = new Date(promo.endsAt) > new Date();
            return (
              <div
                key={promo.id}
                className="bg-surface border border-rule rounded-card p-4 space-y-3"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="px-2.5 py-1 bg-accent-wash text-accent border border-accent-rule rounded-input font-semibold text-xs">
                      {promo.name}
                    </span>
                    {promo.isFlashSale && (
                      <span className="px-1.5 py-0.5 bg-warn-bg text-warn border border-warn-rule font-medium text-[11px] rounded">
                        Flash Sale
                      </span>
                    )}
                  </div>

                  <span className={`px-2 py-0.5 rounded-input text-[11px] font-medium border ${
                    isActive
                      ? 'bg-ok-bg text-ok border-ok-rule'
                      : 'bg-paper-2 text-muted border-rule'
                  }`}>
                    {isActive ? 'Đang hiệu lực' : 'Hết hạn'}
                  </span>
                </div>

                <div>
                  <h4 className="font-semibold text-ink text-xs num">
                    Mức giảm: {promo.type === 'percentage' ? `${promo.value}%` : `${new Intl.NumberFormat('vi-VN').format(promo.value)}₫`}
                  </h4>
                  <p className="text-xs text-muted mt-1 line-clamp-2">
                    {promo.description || 'Chương trình ưu đãi cửa hàng'}
                  </p>
                </div>

                <div className="pt-2 border-t border-rule flex items-center justify-between text-xs text-muted">
                  <div className="flex items-center gap-1 num">
                    <Calendar className="w-3.5 h-3.5" />
                    <span>Hạn: {new Date(promo.endsAt).toLocaleDateString('vi-VN')}</span>
                  </div>

                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => handleToggle(promo.id)}
                      aria-label={isActive ? 'Tạm ngưng mã' : 'Kích hoạt mã'}
                      className="min-w-[32px] min-h-[32px] inline-flex items-center justify-center hover:bg-paper-2 rounded-input text-ink-2 cursor-pointer"
                      title={isActive ? 'Tạm ngưng mã' : 'Kích hoạt lại'}
                    >
                      {isActive ? <ToggleRight className="w-5 h-5 text-accent" /> : <ToggleLeft className="w-5 h-5 text-muted" />}
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(promo.id, promo.name)}
                      aria-label={`Xóa mã ${promo.name}`}
                      className="min-w-[32px] min-h-[32px] inline-flex items-center justify-center hover:bg-danger-bg rounded-input text-danger cursor-pointer"
                      title="Xóa mã"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Add Coupon Modal */}
      {showAddModal && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 bg-ink/40 flex items-center justify-center p-4">
          <div className="bg-surface rounded-card max-w-md w-full p-6 border border-rule space-y-4">
            <div className="flex items-center justify-between border-b border-rule pb-3">
              <h3 className="text-sm font-semibold text-ink flex items-center gap-2">
                <Tag className="w-4 h-4 text-accent" />
                <span>Tạo mã khuyến mãi mới</span>
              </h3>
              <button
                type="button"
                onClick={() => setShowAddModal(false)}
                aria-label="Đóng cửa sổ"
                className="min-w-[32px] min-h-[32px] inline-flex items-center justify-center rounded-input text-muted hover:text-ink hover:bg-paper-2 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreatePromo} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-ink-2 mb-1">Mã giảm giá (viết liền) *</label>
                <input
                  type="text"
                  required
                  value={formData.name}
                  onChange={e => setFormData({ ...formData, name: e.target.value.toUpperCase() })}
                  placeholder="VD: GAMING2026, TECH1000…"
                  className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent font-mono font-semibold text-ink"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-ink-2 mb-1">Hình thức</label>
                  <select
                    value={formData.type}
                    onChange={e => setFormData({ ...formData, type: e.target.value })}
                    className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent text-ink"
                  >
                    <option value="fixed_amount">Số tiền cố định (VND)</option>
                    <option value="percentage">Phần trăm (%)</option>
                  </select>
                </div>

                <div>
                  <label className="block font-semibold text-ink-2 mb-1">Giá trị giảm *</label>
                  <input
                    type="number"
                    required
                    value={formData.value}
                    onChange={e => setFormData({ ...formData, value: Number(e.target.value) })}
                    className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent text-ink num"
                  />
                </div>
              </div>

              <div>
                <label className="block font-semibold text-ink-2 mb-1">Điều kiện áp dụng</label>
                <input
                  type="text"
                  value={formData.description}
                  onChange={e => setFormData({ ...formData, description: e.target.value })}
                  placeholder="VD: Giảm 500k cho đơn từ 15 triệu…"
                  className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent text-ink"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-ink-2 mb-1">Ngày bắt đầu</label>
                  <input
                    type="date"
                    value={formData.startsAt}
                    onChange={e => setFormData({ ...formData, startsAt: e.target.value })}
                    className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent text-ink"
                  />
                </div>

                <div>
                  <label className="block font-semibold text-ink-2 mb-1">Ngày kết thúc</label>
                  <input
                    type="date"
                    value={formData.endsAt}
                    onChange={e => setFormData({ ...formData, endsAt: e.target.value })}
                    className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border rounded-input focus:border-accent text-ink"
                  />
                </div>
              </div>

              <div className="pt-3 border-t border-rule flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="min-h-[36px] px-4 py-1.5 bg-surface border border-field-border hover:bg-paper-2 rounded-input font-medium text-ink-2 cursor-pointer"
                >
                  Hủy
                </button>
                <button
                  type="submit"
                  className="min-h-[36px] px-4 py-1.5 bg-accent hover:bg-accent-hover text-accent-ink rounded-input font-semibold cursor-pointer"
                >
                  Lưu mã khuyến mãi
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
