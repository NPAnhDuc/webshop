import React, { useState, useEffect } from 'react';
import {
  Users,
  Search,
  Award,
  Crown,
  Filter,
  Download,
  RefreshCw
} from 'lucide-react';
import { fetchAdminCustomers } from '../../services/api';

export const CustomerManagement: React.FC = () => {
  const [customers, setCustomers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [tierFilter, setTierFilter] = useState('all');

  const loadData = () => {
    setLoading(true);
    fetchAdminCustomers()
      .then(data => setCustomers(data))
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  const exportCustomersCSV = () => {
    const headers = ['Mã KH', 'Tên Khách Hàng', 'Số Điện Thoại', 'Khu Vực', 'Tổng Đơn', 'Tổng Chi Tiêu', 'Hạng Thành Viên', 'Đơn Cuối'];
    const rows = filteredCustomers.map(c => [
      c.id,
      `"${c.name}"`,
      `"${c.phone}"`,
      `"${c.city || 'Chưa cập nhật'}"`,
      c.totalOrders,
      c.totalSpent,
      c.tier,
      c.lastOrderDate ? new Date(c.lastOrderDate).toLocaleDateString('vi-VN') : ''
    ]);

    const csvContent = 'data:text/csv;charset=utf-8,\uFEFF' + [headers.join(','), ...rows.map(e => e.join(','))].join('\n');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute('download', `techstore_customers_${new Date().toISOString().slice(0, 10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const filteredCustomers = customers.filter(c => {
    const matchesSearch = c.name.toLowerCase().includes(search.toLowerCase()) || c.phone.includes(search);
    const matchesTier = tierFilter === 'all' || c.tier === tierFilter;
    return matchesSearch && matchesTier;
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-rule">
        <div>
          <h2 className="text-xl font-bold text-ink tracking-tight flex items-center gap-2">
            <Users className="w-5 h-5 text-accent" />
            <span>Quản lý khách hàng</span>
          </h2>
          <p className="text-xs text-muted mt-0.5">
            Phân hạng thành viên: T-Standard, T-VIP (&gt;30 triệu), T-Diamond (&gt;80 triệu)
          </p>
        </div>

        <button
          type="button"
          onClick={exportCustomersCSV}
          className="min-h-[36px] px-3.5 py-1.5 bg-surface border border-field-border hover:bg-paper-2 rounded-input text-xs font-medium text-ink inline-flex items-center gap-1.5 transition-colors cursor-pointer self-start sm:self-auto"
        >
          <Download className="w-3.5 h-3.5 text-muted" />
          <span>Xuất CSV</span>
        </button>
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-surface border border-rule rounded-card p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 text-muted absolute left-3 top-2.5 pointer-events-none" />
          <input
            type="text"
            value={search}
            onChange={e => setSearch(e.target.value)}
            aria-label="Tìm khách hàng"
            placeholder="Tìm theo tên khách hàng hoặc số điện thoại…"
            className="w-full min-h-[36px] pl-9 pr-3 py-1.5 bg-surface border border-field-border focus:border-accent rounded-input text-xs text-ink placeholder:text-muted"
          />
        </div>

        <div className="flex items-center gap-1.5 overflow-x-auto scrollbar-none">
          <Filter className="w-3.5 h-3.5 text-muted flex-shrink-0" />
          {[
            { id: 'all', label: 'Tất cả hạng' },
            { id: 'T-Diamond', label: 'T-Diamond (>80Tr)' },
            { id: 'T-VIP', label: 'T-VIP (>30Tr)' },
            { id: 'T-Standard', label: 'Tiêu chuẩn' }
          ].map(t => (
            <button
              key={t.id}
              type="button"
              onClick={() => setTierFilter(t.id)}
              className={`min-h-[32px] px-3 py-1 rounded-input text-xs font-medium whitespace-nowrap transition-colors cursor-pointer border ${
                tierFilter === t.id
                  ? 'bg-accent text-accent-ink border-accent'
                  : 'bg-surface text-ink-2 border-rule hover:border-field-border hover:bg-paper'
              }`}
            >
              {t.label}
            </button>
          ))}
          <button
            type="button"
            onClick={loadData}
            aria-label="Tải lại khách hàng"
            className="min-w-[34px] min-h-[34px] inline-flex items-center justify-center rounded-input border border-field-border hover:bg-paper-2 text-ink-2 transition-colors cursor-pointer flex-shrink-0"
          >
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Customers Table */}
      <div className="bg-surface border border-rule rounded-card overflow-hidden">
        {loading ? (
          <div className="p-12 text-center text-xs text-muted">Đang tải hồ sơ khách hàng…</div>
        ) : filteredCustomers.length === 0 ? (
          <div className="p-12 text-center text-xs text-muted">Không tìm thấy khách hàng nào.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-paper-2 border-b border-rule text-xs font-semibold text-ink-2">
                <tr>
                  <th className="py-2.5 px-4">Khách hàng</th>
                  <th className="py-2.5 px-3">Số điện thoại</th>
                  <th className="py-2.5 px-3">Hạng thành viên</th>
                  <th className="py-2.5 px-3 text-right">Số đơn hàng</th>
                  <th className="py-2.5 px-3 text-right">Tổng chi tiêu</th>
                  <th className="py-2.5 px-4 text-right">Lần mua cuối</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-rule text-ink">
                {filteredCustomers.map(cust => (
                  <tr key={cust.id} className="hover:bg-paper transition-colors">
                    <td className="py-2.5 px-4 flex items-center gap-3">
                      <div className="w-8 h-8 rounded-input bg-accent-wash text-accent border border-accent-rule flex items-center justify-center font-semibold text-xs flex-shrink-0">
                        {cust.name.slice(0, 2).toUpperCase()}
                      </div>
                      <div>
                        <p className="font-semibold text-ink">{cust.name}</p>
                        <p className="text-[11px] text-muted">{cust.city || 'Toàn quốc'}</p>
                      </div>
                    </td>

                    <td className="py-2.5 px-3 num font-medium text-ink">
                      {cust.phone}
                    </td>

                    <td className="py-2.5 px-3">
                      <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-input text-[11px] font-medium border ${
                        cust.tier === 'T-Diamond'
                          ? 'bg-accent-wash text-accent border-accent-rule'
                          : cust.tier === 'T-VIP'
                          ? 'bg-warn-bg text-warn border-warn-rule'
                          : 'bg-paper-2 text-ink-2 border-rule'
                      }`}>
                        {cust.tier === 'T-Diamond' ? <Crown className="w-3 h-3" /> : <Award className="w-3 h-3" />}
                        <span>{cust.tier}</span>
                      </span>
                    </td>

                    <td className="py-2.5 px-3 text-right num font-medium text-ink">
                      {cust.totalOrders} đơn
                    </td>

                    <td className="py-2.5 px-3 text-right num font-semibold text-ink">
                      {new Intl.NumberFormat('vi-VN').format(cust.totalSpent)}₫
                    </td>

                    <td className="py-2.5 px-4 text-right num text-muted text-[11px]">
                      {cust.lastOrderDate ? new Date(cust.lastOrderDate).toLocaleDateString('vi-VN') : 'Mới tạo'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
