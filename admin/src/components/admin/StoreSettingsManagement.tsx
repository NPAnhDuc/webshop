import React, { useState, useEffect } from 'react';
import {
  Settings,
  Store,
  MapPin,
  Save,
  CheckCircle2,
  Bell
} from 'lucide-react';
import { fetchAdminSettings, updateAdminSettings } from '../../services/api';

export const StoreSettingsManagement: React.FC = () => {
  const [settings, setSettings] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [savedSuccess, setSavedSuccess] = useState(false);

  useEffect(() => {
    fetchAdminSettings()
      .then(data => setSettings(data))
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await updateAdminSettings(settings);
      if (res.success) {
        setSettings(res.data);
        setSavedSuccess(true);
        setTimeout(() => setSavedSuccess(false), 3000);
      }
    } catch (err) {
      console.error(err);
      alert('Không thể lưu cấu hình, vui lòng thử lại.');
    }
  };

  if (loading || !settings) {
    return <div className="p-12 text-center text-xs text-muted">Đang tải cấu hình hệ thống…</div>;
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-rule">
        <div>
          <h2 className="text-xl font-bold text-ink tracking-tight flex items-center gap-2">
            <Settings className="w-5 h-5 text-accent" />
            <span>Cài đặt cửa hàng</span>
          </h2>
          <p className="text-xs text-muted mt-0.5">
            Cập nhật thông tin thương hiệu, hotline, thông báo đầu trang và danh sách chi nhánh
          </p>
        </div>

        {savedSuccess && (
          <div className="px-3.5 py-1.5 bg-ok-bg text-ok border border-ok-rule rounded-input text-xs font-medium inline-flex items-center gap-1.5">
            <CheckCircle2 className="w-4 h-4" />
            <span>Đã lưu cấu hình</span>
          </div>
        )}
      </div>

      <form onSubmit={handleSave} className="space-y-5">
        <div className="bg-surface border border-rule rounded-card p-5 space-y-4">
          <h3 className="text-xs font-semibold text-ink-2 flex items-center gap-2">
            <Store className="w-4 h-4 text-accent" />
            <span>Thông tin thương hiệu &amp; tổng đài</span>
          </h3>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div>
              <label className="block font-semibold text-ink-2 mb-1">Tên chuỗi cửa hàng</label>
              <input
                type="text"
                value={settings.storeName}
                onChange={e => setSettings({ ...settings, storeName: e.target.value })}
                className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border focus:border-accent rounded-input text-ink font-semibold"
              />
            </div>

            <div>
              <label className="block font-semibold text-ink-2 mb-1">Khẩu hiệu</label>
              <input
                type="text"
                value={settings.slogan}
                onChange={e => setSettings({ ...settings, slogan: e.target.value })}
                className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border focus:border-accent rounded-input text-ink"
              />
            </div>

            <div>
              <label className="block font-semibold text-ink-2 mb-1">Hotline bán hàng &amp; tư vấn PC</label>
              <input
                type="text"
                value={settings.hotlineSales}
                onChange={e => setSettings({ ...settings, hotlineSales: e.target.value })}
                className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border focus:border-accent rounded-input text-ink num"
              />
            </div>

            <div>
              <label className="block font-semibold text-ink-2 mb-1">Hotline bảo hành &amp; khiếu nại</label>
              <input
                type="text"
                value={settings.hotlineWarranty}
                onChange={e => setSettings({ ...settings, hotlineWarranty: e.target.value })}
                className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border focus:border-accent rounded-input text-ink num"
              />
            </div>
          </div>
        </div>

        <div className="bg-surface border border-rule rounded-card p-5 space-y-4">
          <h3 className="text-xs font-semibold text-ink-2 flex items-center gap-2">
            <Bell className="w-4 h-4 text-accent" />
            <span>Thông báo đầu trang &amp; chính sách vận chuyển</span>
          </h3>

          <div className="space-y-3 text-xs">
            <div>
              <label className="block font-semibold text-ink-2 mb-1">Nội dung thông báo đầu trang</label>
              <input
                type="text"
                value={settings.marqueeText}
                onChange={e => setSettings({ ...settings, marqueeText: e.target.value })}
                className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border focus:border-accent rounded-input text-ink"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block font-semibold text-ink-2 mb-1">Hạn mức miễn phí vận chuyển (VND)</label>
                <input
                  type="number"
                  value={settings.freeShippingThreshold}
                  onChange={e => setSettings({ ...settings, freeShippingThreshold: Number(e.target.value) })}
                  className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border focus:border-accent rounded-input text-ink num"
                />
              </div>

              <div>
                <label className="block font-semibold text-ink-2 mb-1">Thuế VAT mặc định (%)</label>
                <input
                  type="number"
                  value={settings.vatPercent}
                  onChange={e => setSettings({ ...settings, vatPercent: Number(e.target.value) })}
                  className="w-full min-h-[36px] px-3 py-1.5 bg-surface border border-field-border focus:border-accent rounded-input text-ink num"
                />
              </div>
            </div>
          </div>
        </div>

        <div className="bg-surface border border-rule rounded-card p-5 space-y-4">
          <h3 className="text-xs font-semibold text-ink-2 flex items-center gap-2">
            <MapPin className="w-4 h-4 text-accent" />
            <span>Địa chỉ &amp; số điện thoại chi nhánh</span>
          </h3>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            {settings.showrooms?.map((sr: any, idx: number) => (
              <div key={idx} className="p-3 bg-paper rounded-input border border-rule space-y-2">
                <input
                  type="text"
                  value={sr.name}
                  onChange={e => {
                    const next = [...settings.showrooms];
                    next[idx].name = e.target.value;
                    setSettings({ ...settings, showrooms: next });
                  }}
                  className="w-full font-semibold text-ink bg-surface px-2.5 py-1.5 rounded border border-field-border focus:border-accent"
                />
                <input
                  type="text"
                  value={sr.address}
                  onChange={e => {
                    const next = [...settings.showrooms];
                    next[idx].address = e.target.value;
                    setSettings({ ...settings, showrooms: next });
                  }}
                  className="w-full text-ink-2 bg-surface px-2.5 py-1.5 rounded border border-field-border focus:border-accent text-xs"
                />
                <input
                  type="text"
                  value={sr.phone}
                  onChange={e => {
                    const next = [...settings.showrooms];
                    next[idx].phone = e.target.value;
                    setSettings({ ...settings, showrooms: next });
                  }}
                  className="w-full text-accent font-medium bg-surface px-2.5 py-1.5 rounded border border-field-border focus:border-accent text-xs num"
                />
              </div>
            ))}
          </div>
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            className="min-h-[38px] px-5 py-2 bg-accent hover:bg-accent-hover text-accent-ink rounded-input text-xs font-semibold inline-flex items-center gap-1.5 transition-colors cursor-pointer"
          >
            <Save className="w-4 h-4" />
            <span>Lưu cấu hình</span>
          </button>
        </div>
      </form>
    </div>
  );
};
