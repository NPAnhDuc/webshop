import React, { useState, useEffect } from 'react';
import {
  ClipboardList,
  RefreshCw
} from 'lucide-react';
import { fetchAdminOrders, updateOrderStatus } from '../../services/api';
import { Order, OrderStatus } from '../../types';

export const OrderManagement: React.FC = () => {
  const [orders, setOrders] = useState<Order[]>([]);
  const [statusFilter, setStatusFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [selectedOrder, setSelectedOrder] = useState<Order | null>(null);

  const loadOrders = () => {
    setLoading(true);
    fetchAdminOrders(statusFilter)
      .then(data => setOrders(data))
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadOrders();
  }, [statusFilter]);

  const handleUpdateStatus = async (orderId: string, newStatus: OrderStatus) => {
    try {
      await updateOrderStatus(orderId, newStatus);
      loadOrders();
      if (selectedOrder && selectedOrder.id === orderId) {
        setSelectedOrder({ ...selectedOrder, status: newStatus });
      }
    } catch (err) {
      console.error(err);
    }
  };

  const getStatusBadge = (status: OrderStatus) => {
    switch (status) {
      case 'new':
        return <span className="px-2 py-0.5 rounded-input text-[11px] font-medium bg-accent-wash text-accent border border-accent-rule">Mới tạo</span>;
      case 'confirmed':
        return <span className="px-2 py-0.5 rounded-input text-[11px] font-medium bg-warn-bg text-warn border border-warn-rule">Đã xác nhận</span>;
      case 'shipping':
        return <span className="px-2 py-0.5 rounded-input text-[11px] font-medium bg-paper-2 text-ink border border-rule">Đang giao</span>;
      case 'completed':
        return <span className="px-2 py-0.5 rounded-input text-[11px] font-medium bg-ok-bg text-ok border border-ok-rule">Hoàn tất</span>;
      case 'cancelled':
        return <span className="px-2 py-0.5 rounded-input text-[11px] font-medium bg-paper-2 text-muted border border-rule">Đã hủy</span>;
      default:
        return null;
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-rule">
        <div>
          <h2 className="text-xl font-bold text-ink tracking-tight flex items-center gap-2">
            <ClipboardList className="w-5 h-5 text-accent" />
            <span>Quản lý đơn hàng</span>
          </h2>
          <p className="text-xs text-muted mt-0.5">
            Xử lý trạng thái đơn hàng: Mới tạo, Xác nhận, Giao hàng, Hoàn tất
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {['all', 'new', 'confirmed', 'shipping', 'completed'].map(st => (
            <button
              key={st}
              type="button"
              onClick={() => setStatusFilter(st)}
              className={`min-h-[34px] px-3 py-1 rounded-input text-xs font-medium transition-colors cursor-pointer border ${
                statusFilter === st
                  ? 'bg-accent text-accent-ink border-accent'
                  : 'bg-surface border-rule text-ink-2 hover:bg-paper-2'
              }`}
            >
              {st === 'all' ? 'Tất cả' : st === 'new' ? 'Mới' : st === 'confirmed' ? 'Đã duyệt' : st === 'shipping' ? 'Đang giao' : 'Đã xong'}
            </button>
          ))}
          <button
            type="button"
            onClick={loadOrders}
            aria-label="Tải lại đơn hàng"
            className="min-w-[34px] min-h-[34px] inline-flex items-center justify-center border border-field-border bg-surface rounded-input text-ink-2 hover:bg-paper-2 cursor-pointer"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Orders List Table */}
      <div className="bg-surface rounded-card border border-rule overflow-hidden">
        {loading ? (
          <div className="p-12 text-center text-xs text-muted">Đang tải danh sách đơn hàng…</div>
        ) : orders.length === 0 ? (
          <div className="p-12 text-center text-xs text-muted">Không có đơn hàng nào trong trạng thái này.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-ink">
              <thead className="bg-paper-2 text-xs font-semibold text-ink-2 border-b border-rule">
                <tr>
                  <th className="p-3">Mã đơn</th>
                  <th className="p-3">Khách hàng</th>
                  <th className="p-3">Sản phẩm</th>
                  <th className="p-3 text-right">Tổng tiền</th>
                  <th className="p-3">Trạng thái</th>
                  <th className="p-3 text-right">Ngày tạo</th>
                  <th className="p-3 text-right">Chuyển trạng thái</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-rule">
                {orders.map(order => (
                  <tr key={order.id} className="hover:bg-paper transition-colors">
                    <td className="p-3 font-mono font-semibold text-accent whitespace-nowrap">
                      {order.orderCode}
                    </td>
                    <td className="p-3">
                      <div className="font-semibold text-ink">{order.customerName}</div>
                      <div className="text-[11px] text-muted">{order.customerPhone} ({order.customerCity})</div>
                    </td>
                    <td className="p-3 max-w-xs">
                      <div className="line-clamp-1 text-ink-2">
                        {order.items.map(it => `${it.productName} (x${it.qty})`).join(', ')}
                      </div>
                    </td>
                    <td className="p-3 text-right num font-semibold text-ink whitespace-nowrap">
                      {new Intl.NumberFormat('vi-VN').format(order.total)}₫
                    </td>
                    <td className="p-3 whitespace-nowrap">
                      {getStatusBadge(order.status)}
                    </td>
                    <td className="p-3 text-right num text-muted text-[11px] whitespace-nowrap">
                      {new Date(order.createdAt).toLocaleDateString('vi-VN')}
                    </td>
                    <td className="p-3 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-1.5">
                        {order.status === 'new' && (
                          <button
                            type="button"
                            onClick={() => handleUpdateStatus(order.id, 'confirmed')}
                            className="min-h-[32px] px-2.5 py-1 bg-accent hover:bg-accent-hover text-accent-ink rounded-input font-semibold text-xs cursor-pointer"
                          >
                            Duyệt đơn
                          </button>
                        )}
                        {order.status === 'confirmed' && (
                          <button
                            type="button"
                            onClick={() => handleUpdateStatus(order.id, 'shipping')}
                            className="min-h-[32px] px-2.5 py-1 bg-accent hover:bg-accent-hover text-accent-ink rounded-input font-semibold text-xs cursor-pointer"
                          >
                            Giao hàng
                          </button>
                        )}
                        {order.status === 'shipping' && (
                          <button
                            type="button"
                            onClick={() => handleUpdateStatus(order.id, 'completed')}
                            className="min-h-[32px] px-2.5 py-1 bg-accent hover:bg-accent-hover text-accent-ink rounded-input font-semibold text-xs cursor-pointer"
                          >
                            Hoàn tất
                          </button>
                        )}
                        {order.status !== 'completed' && order.status !== 'cancelled' && (
                          <button
                            type="button"
                            onClick={() => handleUpdateStatus(order.id, 'cancelled')}
                            className="min-h-[32px] px-2.5 py-1 border border-field-border text-ink-2 hover:text-danger hover:border-danger-rule rounded-input text-xs font-medium cursor-pointer"
                          >
                            Hủy
                          </button>
                        )}
                      </div>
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
