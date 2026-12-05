import React, { useState, useEffect } from 'react';
import {
  Star,
  MessageSquare,
  Eye,
  EyeOff,
  Package,
  Calendar,
  RefreshCw
} from 'lucide-react';
import { fetchAdminReviews, toggleAdminReviewStatus, replyAdminReview } from '../../services/api';

export const ReviewManagement: React.FC = () => {
  const [reviews, setReviews] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const loadData = () => {
    setLoading(true);
    fetchAdminReviews()
      .then(data => setReviews(data))
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleToggleStatus = async (id: string) => {
    try {
      const res = await toggleAdminReviewStatus(id);
      if (res.success && res.data) {
        setReviews(prev => prev.map(r => r.id === id ? res.data : r));
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleReply = async (id: string, customerName: string) => {
    const replyText = window.prompt(`Nhập nội dung phản hồi tới khách hàng ${customerName}:`);
    if (!replyText || !replyText.trim()) return;

    try {
      const res = await replyAdminReview(id, replyText.trim());
      if (res.success && res.data) {
        setReviews(prev => prev.map(r => r.id === id ? res.data : r));
        alert(`Đã gửi phản hồi tới ${customerName}.`);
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
            <Star className="w-5 h-5 text-accent" />
            <span>Quản lý đánh giá</span>
          </h2>
          <p className="text-xs text-muted mt-0.5">
            Kiểm duyệt nhận xét và phản hồi thắc mắc kỹ thuật từ người mua hàng
          </p>
        </div>

        <button
          type="button"
          onClick={loadData}
          aria-label="Tải lại đánh giá"
          className="min-w-[36px] min-h-[36px] inline-flex items-center justify-center border border-field-border bg-surface rounded-input text-ink-2 hover:bg-paper-2 transition-colors self-start sm:self-auto cursor-pointer"
          title="Tải lại dữ liệu"
        >
          <RefreshCw className="w-4 h-4" />
        </button>
      </div>

      {loading ? (
        <div className="p-12 text-center text-xs text-muted">Đang tải danh sách đánh giá…</div>
      ) : (
        <div className="space-y-3">
          {reviews.map(review => {
            const isApproved = review.status === 'approved';
            return (
              <div
                key={review.id}
                className="bg-surface border border-rule rounded-card p-4 space-y-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-3">
                    <div className="w-8 h-8 rounded-input bg-paper-2 border border-rule text-ink-2 flex items-center justify-center font-semibold text-xs">
                      {review.customerName.slice(0, 2).toUpperCase()}
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <strong className="text-ink text-xs font-semibold">{review.customerName}</strong>
                        <span className="text-[11px] text-ok bg-ok-bg border border-ok-rule px-1.5 py-0.5 rounded font-medium">
                          Đã mua hàng
                        </span>
                      </div>
                      <span className="text-[11px] text-muted flex items-center gap-1 mt-0.5">
                        <Package className="w-3 h-3" />
                        <span>Sản phẩm: <strong className="text-ink-2 font-medium">{review.productName}</strong></span>
                      </span>
                    </div>
                  </div>

                  <div className="flex items-center gap-3">
                    <div className="flex items-center gap-0.5" aria-label={`${review.rating} trên 5 sao`}>
                      {[...Array(5)].map((_, i) => (
                        <Star
                          key={i}
                          className={`w-3.5 h-3.5 ${i < review.rating ? 'fill-warn text-warn' : 'text-rule'}`}
                        />
                      ))}
                    </div>

                    <span className={`px-2 py-0.5 rounded-input text-[11px] font-medium border ${
                      isApproved
                        ? 'bg-ok-bg text-ok border-ok-rule'
                        : 'bg-paper-2 text-muted border-rule'
                    }`}>
                      {isApproved ? 'Đang hiển thị' : 'Đang ẩn'}
                    </span>
                  </div>
                </div>

                <p className="text-xs text-ink bg-paper p-3 rounded-input border border-rule leading-relaxed">
                  {review.comment}
                </p>

                {review.reply && (
                  <div className="text-xs bg-accent-wash p-2.5 rounded-input border-l-2 border-accent text-ink">
                    <strong className="block text-[11px] font-semibold text-accent mb-0.5">Phản hồi từ cửa hàng:</strong>
                    <span>{review.reply}</span>
                  </div>
                )}

                <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted pt-2 border-t border-rule">
                  <span className="flex items-center gap-1 num">
                    <Calendar className="w-3.5 h-3.5" />
                    <span>Ngày gửi: {new Date(review.createdAt).toLocaleDateString('vi-VN')}</span>
                  </span>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handleToggleStatus(review.id)}
                      className="min-h-[32px] px-3 py-1 rounded-input text-xs font-medium inline-flex items-center gap-1.5 cursor-pointer bg-surface border border-field-border hover:bg-paper-2 text-ink"
                    >
                      {isApproved ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                      <span>{isApproved ? 'Ẩn đánh giá' : 'Duyệt hiển thị'}</span>
                    </button>

                    <button
                      type="button"
                      onClick={() => handleReply(review.id, review.customerName)}
                      className="min-h-[32px] px-3 py-1 rounded-input text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer bg-accent hover:bg-accent-hover text-accent-ink"
                    >
                      <MessageSquare className="w-3.5 h-3.5" />
                      <span>Trả lời</span>
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
