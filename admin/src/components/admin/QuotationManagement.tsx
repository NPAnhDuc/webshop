import React, { useState, useEffect } from 'react';
import {
  SlidersHorizontal,
  CheckCircle2,
  Printer,
  RefreshCw
} from 'lucide-react';
import { fetchAdminQuotations, updateAdminQuotationStatus } from '../../services/api';

export const QuotationManagement: React.FC = () => {
  const [quotations, setQuotations] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedQuote, setSelectedQuote] = useState<any | null>(null);

  const loadData = () => {
    setLoading(true);
    fetchAdminQuotations()
      .then(data => {
        setQuotations(data);
        if (data.length > 0 && !selectedQuote) {
          setSelectedQuote(data[0]);
        }
      })
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleApproveQuote = async (id: string) => {
    try {
      const res = await updateAdminQuotationStatus(id, 'approved');
      if (res.success && res.data) {
        setQuotations(prev => prev.map(q => q.id === id ? res.data : q));
        setSelectedQuote(res.data);
        alert(`Đã duyệt cấu hình ${res.data.id}.`);
      }
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-rule">
        <div>
          <h2 className="text-xl font-bold text-ink tracking-tight flex items-center gap-2">
            <SlidersHorizontal className="w-5 h-5 text-accent" />
            <span>Quản lý báo giá PC</span>
          </h2>
          <p className="text-xs text-muted mt-0.5">
            Kiểm tra tương thích và duyệt cấu hình do khách hàng lập từ PC Builder
          </p>
        </div>

        <button
          type="button"
          onClick={loadData}
          aria-label="Tải lại báo giá"
          className="min-w-[36px] min-h-[36px] inline-flex items-center justify-center border border-field-border bg-surface rounded-input text-ink-2 hover:bg-paper-2 transition-colors self-start sm:self-auto cursor-pointer"
          title="Tải lại dữ liệu"
        >
          <RefreshCw className="w-4 h-4" />
        </button>
      </div>

      {loading ? (
        <div className="p-12 text-center text-xs text-muted">Đang tải danh sách báo giá…</div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-5 space-y-3">
            <h3 className="text-xs font-semibold text-ink-2 num">
              Danh sách báo giá gần đây ({quotations.length})
            </h3>

            <div className="space-y-2">
              {quotations.map(quote => {
                const isSelected = selectedQuote?.id === quote.id;
                return (
                  <button
                    key={quote.id}
                    type="button"
                    onClick={() => setSelectedQuote(quote)}
                    className={`w-full text-left p-3.5 rounded-card border transition-colors cursor-pointer ${
                      isSelected
                        ? 'bg-accent-wash border-accent'
                        : 'bg-surface border-rule hover:border-field-border'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono font-semibold text-xs text-accent">
                        {quote.id}
                      </span>
                      <span className={`px-2 py-0.5 rounded-input text-[11px] font-medium border ${
                        quote.status === 'approved'
                          ? 'bg-ok-bg text-ok border-ok-rule'
                          : 'bg-warn-bg text-warn border-warn-rule'
                      }`}>
                        {quote.status === 'approved' ? 'Đã duyệt' : 'Chờ duyệt'}
                      </span>
                    </div>

                    <h4 className="font-semibold text-ink text-xs mt-1.5 line-clamp-1">
                      {quote.title}
                    </h4>

                    <div className="flex items-center justify-between text-xs text-muted mt-2">
                      <span>KH: <strong className="text-ink-2">{quote.customerName}</strong> ({quote.phone})</span>
                      <span className="num font-semibold text-ink">
                        {new Intl.NumberFormat('vi-VN').format(quote.totalPrice)}₫
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="lg:col-span-7">
            {selectedQuote ? (
              <div className="bg-surface border border-rule rounded-card p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between border-b border-rule pb-3 gap-2">
                  <div>
                    <span className="text-[11px] text-muted block">Phiếu kiểm tra cấu hình</span>
                    <h3 className="text-base font-bold text-ink">
                      {selectedQuote.title}
                    </h3>
                  </div>

                  <button
                    type="button"
                    onClick={() => window.print()}
                    className="min-h-[34px] px-3 py-1.5 bg-surface border border-field-border hover:bg-paper-2 rounded-input text-xs font-medium text-ink inline-flex items-center gap-1.5 cursor-pointer"
                  >
                    <Printer className="w-3.5 h-3.5 text-muted" />
                    <span>In phiếu kỹ thuật</span>
                  </button>
                </div>

                <div className="grid grid-cols-3 gap-2.5 text-center text-xs">
                  <div className="p-2.5 bg-paper rounded-input border border-rule">
                    <span className="text-[11px] text-muted block">Công suất nguồn</span>
                    <strong className="text-ink text-sm font-semibold num">{selectedQuote.totalWatts}W</strong>
                  </div>
                  <div className="p-2.5 bg-paper rounded-input border border-rule">
                    <span className="text-[11px] text-muted block">Nguồn đề xuất</span>
                    <strong className="text-accent text-sm font-semibold num">{selectedQuote.recommendedPsu}</strong>
                  </div>
                  <div className="p-2.5 bg-paper rounded-input border border-rule">
                    <span className="text-[11px] text-muted block">Độ tương thích</span>
                    <strong className="text-ok text-sm font-semibold num">{selectedQuote.compatibilityScore}% chuẩn</strong>
                  </div>
                </div>

                <div className="space-y-2">
                  <h4 className="text-xs font-semibold text-ink-2 num">
                    Linh kiện trong cấu hình ({selectedQuote.parts?.length || 0})
                  </h4>
                  <div className="divide-y divide-rule border border-rule rounded-input overflow-hidden text-xs">
                    {selectedQuote.parts?.map((part: any, idx: number) => (
                      <div key={idx} className="p-2.5 flex items-center justify-between gap-2 bg-surface">
                        <div className="flex items-center gap-2 min-w-0">
                          <span className="px-2 py-0.5 bg-paper-2 border border-rule text-ink-2 rounded font-medium text-[11px] min-w-[64px] text-center">
                            {part.type}
                          </span>
                          <span className="font-medium text-ink truncate">{part.name}</span>
                        </div>
                        <span className="num font-semibold text-ink whitespace-nowrap">
                          {new Intl.NumberFormat('vi-VN').format(part.price)}₫
                        </span>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="pt-3 border-t border-rule flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <span className="text-xs text-muted block">Tổng giá trị cấu hình</span>
                    <span className="text-lg font-bold text-ink num">
                      {new Intl.NumberFormat('vi-VN').format(selectedQuote.totalPrice)}₫
                    </span>
                  </div>

                  <button
                    type="button"
                    onClick={() => handleApproveQuote(selectedQuote.id)}
                    disabled={selectedQuote.status === 'approved'}
                    className={`min-h-[38px] px-4 py-2 rounded-input text-xs font-semibold inline-flex items-center gap-1.5 transition-colors cursor-pointer ${
                      selectedQuote.status === 'approved'
                        ? 'bg-ok-bg text-ok border border-ok-rule cursor-default'
                        : 'bg-accent hover:bg-accent-hover text-accent-ink'
                    }`}
                  >
                    <CheckCircle2 className="w-4 h-4" />
                    <span>{selectedQuote.status === 'approved' ? 'Đã duyệt & giữ linh kiện' : 'Duyệt cấu hình & giữ linh kiện'}</span>
                  </button>
                </div>
              </div>
            ) : (
              <div className="p-12 bg-surface border border-rule rounded-card text-center text-xs text-muted">
                Chọn một báo giá bên trái để xem chi tiết linh kiện.
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
