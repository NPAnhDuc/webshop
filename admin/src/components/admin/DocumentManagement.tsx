import React, { useState, useEffect } from 'react';
import {
  FileText,
  Upload,
  CheckCircle2,
  BookOpen,
  X
} from 'lucide-react';
import { fetchAdminDocuments, uploadStrategicDoc } from '../../services/api';
import { StrategicDocument } from '../../types';

export const DocumentManagement: React.FC = () => {
  const [docs, setDocs] = useState<StrategicDocument[]>([]);
  const [loading, setLoading] = useState(true);
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [title, setTitle] = useState('');
  const [docType, setDocType] = useState<'sales_plan' | 'marketing' | 'policy' | 'management_report'>('sales_plan');
  const [period, setPeriod] = useState('2026-Q4');
  const [version, setVersion] = useState('1.0');
  const [content, setContent] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const loadDocs = () => {
    setLoading(true);
    fetchAdminDocuments()
      .then(data => setDocs(data))
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadDocs();
  }, []);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title || !content) return;
    setSubmitting(true);
    try {
      await uploadStrategicDoc({
        title,
        docType,
        period,
        version,
        content
      });
      setShowUploadModal(false);
      setTitle('');
      setContent('');
      loadDocs();
    } catch (err) {
      console.error(err);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-rule">
        <div>
          <h2 className="text-xl font-bold text-ink tracking-tight flex items-center gap-2">
            <FileText className="w-5 h-5 text-accent" />
            <span>Tài liệu nội bộ</span>
          </h2>
          <p className="text-xs text-muted mt-0.5">
            Kế hoạch kinh doanh, chính sách giá và ngân sách dùng làm nguồn trích dẫn cho trợ lý phân tích
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowUploadModal(true)}
          className="min-h-[36px] px-4 py-1.5 bg-accent hover:bg-accent-hover text-accent-ink rounded-input text-xs font-semibold inline-flex items-center gap-1.5 transition-colors cursor-pointer self-start sm:self-auto"
        >
          <Upload className="w-4 h-4" />
          <span>Tải lên tài liệu</span>
        </button>
      </div>

      {/* Documents List */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {loading ? (
          <div className="col-span-full py-12 text-center text-xs text-muted">Đang tải danh sách tài liệu…</div>
        ) : (
          docs.map(doc => (
            <div key={doc.id} className="bg-surface rounded-card border border-rule p-5 flex flex-col justify-between gap-4 hover:border-field-border transition-colors">
              <div>
                <div className="flex justify-between items-start gap-2">
                  <span className="text-[11px] font-medium px-2 py-0.5 rounded-input bg-accent-wash text-accent border border-accent-rule">
                    {doc.docType.replace('_', ' ')}
                  </span>
                  <span className="inline-flex items-center gap-1 text-[11px] font-medium text-ok bg-ok-bg border border-ok-rule px-2 py-0.5 rounded-input">
                    <CheckCircle2 className="w-3 h-3" />
                    <span>Đã lập chỉ mục</span>
                  </span>
                </div>

                <h3 className="font-semibold text-ink text-sm mt-3 line-clamp-1">{doc.title}</h3>
                <div className="flex flex-wrap items-center gap-3 text-xs text-muted mt-1 num">
                  <span>Kỳ: <strong className="text-ink-2">{doc.period}</strong></span>
                  <span>Phiên bản: <strong className="text-ink-2">{doc.version}</strong></span>
                </div>

                <div className="mt-4 pt-3 border-t border-rule space-y-2">
                  <span className="text-xs font-semibold text-ink-2 flex items-center gap-1.5 num">
                    <BookOpen className="w-3.5 h-3.5 text-accent" />
                    <span>Các đoạn đã lập chỉ mục ({doc.chunks?.length || 0})</span>
                  </span>
                  <div className="space-y-1.5">
                    {doc.chunks?.slice(0, 2).map((ch, idx) => (
                      <div key={idx} className="p-2.5 bg-paper rounded-input border border-rule text-xs text-ink-2">
                        <strong className="text-ink block text-[11px] truncate">{ch.headingPath}</strong>
                        <p className="line-clamp-2 mt-0.5 text-muted">{ch.text}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="pt-2.5 text-[11px] text-muted border-t border-rule flex items-center justify-between gap-2 num">
                <span>Hiệu lực: {doc.effectiveFrom} đến {doc.effectiveTo}</span>
                <span className="text-accent font-medium">Đã lưu</span>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Upload Document Modal */}
      {showUploadModal && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 overflow-y-auto bg-ink/40 flex items-center justify-center p-4">
          <div className="bg-surface rounded-card max-w-lg w-full p-6 border border-rule space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-rule">
              <h3 className="text-sm font-semibold text-ink flex items-center gap-2">
                <Upload className="w-4 h-4 text-accent" />
                <span>Tải lên tài liệu nội bộ</span>
              </h3>
              <button
                type="button"
                onClick={() => setShowUploadModal(false)}
                aria-label="Đóng cửa sổ"
                className="min-w-[32px] min-h-[32px] inline-flex items-center justify-center rounded-input text-muted hover:text-ink hover:bg-paper-2 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleUpload} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-ink-2 mb-1">Tiêu đề tài liệu</label>
                <input
                  type="text"
                  value={title}
                  onChange={e => setTitle(e.target.value)}
                  placeholder="Ví dụ: Kế hoạch bán hàng và Marketing tháng 11/2026"
                  className="w-full min-h-[36px] px-3 py-1.5 border border-field-border focus:border-accent rounded-input text-xs text-ink"
                  required
                />
              </div>

              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="block font-semibold text-ink-2 mb-1">Loại</label>
                  <select
                    value={docType}
                    onChange={e => setDocType(e.target.value as any)}
                    className="w-full min-h-[36px] px-2.5 py-1.5 border border-field-border focus:border-accent rounded-input text-xs bg-surface text-ink"
                  >
                    <option value="sales_plan">Kế hoạch bán</option>
                    <option value="marketing">Marketing</option>
                    <option value="policy">Chính sách giá</option>
                    <option value="management_report">Báo cáo quản trị</option>
                  </select>
                </div>
                <div>
                  <label className="block font-semibold text-ink-2 mb-1">Kỳ áp dụng</label>
                  <input
                    type="text"
                    value={period}
                    onChange={e => setPeriod(e.target.value)}
                    className="w-full min-h-[36px] px-2.5 py-1.5 border border-field-border focus:border-accent rounded-input text-xs text-ink"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-ink-2 mb-1">Phiên bản</label>
                  <input
                    type="text"
                    value={version}
                    onChange={e => setVersion(e.target.value)}
                    className="w-full min-h-[36px] px-2.5 py-1.5 border border-field-border focus:border-accent rounded-input text-xs text-ink"
                  />
                </div>
              </div>

              <div>
                <label className="block font-semibold text-ink-2 mb-1">Nội dung văn bản (Markdown hoặc văn bản thuần)</label>
                <textarea
                  rows={8}
                  value={content}
                  onChange={e => setContent(e.target.value)}
                  placeholder="Dán nội dung kế hoạch doanh thu, ngân sách, chỉ tiêu từng nhóm hàng tại đây…"
                  className="w-full px-3 py-2 border border-field-border focus:border-accent rounded-input text-xs font-mono text-ink"
                  required
                />
              </div>

              <div className="pt-2 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowUploadModal(false)}
                  className="min-h-[36px] px-4 py-1.5 border border-field-border text-ink-2 rounded-input font-medium hover:bg-paper-2 cursor-pointer"
                >
                  Hủy
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="min-h-[36px] px-4 py-1.5 bg-accent hover:bg-accent-hover text-accent-ink rounded-input font-semibold cursor-pointer"
                >
                  {submitting ? 'Đang lập chỉ mục…' : 'Tải lên & lập chỉ mục'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
