import React, { useState, useEffect, useMemo } from 'react';
import {
  TrendingUp,
  DollarSign,
  Package,
  ShoppingBag,
  Layers,
  Pin,
  SlidersHorizontal,
  BarChart3,
  Check,
  MessageSquare,
  Trash2,
  X,
  Info
} from 'lucide-react';
import { fetchAdminKPIs, fetchAdminCharts, fetchPinnedWidgets, unpinDashboardWidget } from '../../services/api';
import { ChartSpec } from '../../types';
import { ChartSpecView } from './ChartSpecView';
import { MiningInsightsView } from './MiningInsightsView';
import { sound } from '../../utils/sound';

interface DashboardViewProps {
  onNavigateToChatbot: () => void;
}

type MetricKey =
  | 'total_revenue'
  | 'total_cost'
  | 'gross_profit'
  | 'valid_orders'
  | 'aov'
  | 'inventory_value';

type SectionKey =
  | 'cogs_summary'
  | 'category_chart'
  | 'top_products'
  | 'pinned_widgets';

const DEFAULT_ENABLED_METRICS: MetricKey[] = [
  'total_revenue',
  'total_cost',
  'gross_profit',
  'valid_orders',
  'aov',
  'inventory_value'
];

const DEFAULT_ENABLED_SECTIONS: SectionKey[] = [
  'cogs_summary',
  'category_chart',
  'top_products',
  'pinned_widgets'
];

const METRICS_STORAGE_KEY = 'admin_dashboard_metrics_v3';
const SECTIONS_STORAGE_KEY = 'admin_dashboard_sections_v3';

function loadStoredKeys<T extends string>(storageKey: string, validKeys: readonly T[]): T[] {
  try {
    const raw = localStorage.getItem(storageKey);
    if (!raw) return [...validKeys];
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [...validKeys];
    const validSet = new Set<string>(validKeys);
    return parsed.filter((k): k is T => typeof k === 'string' && validSet.has(k));
  } catch {
    return [...validKeys];
  }
}

function formatDateVN(iso?: string | null): string | null {
  if (!iso) return null;
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return null;
  return `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')}/${d.getFullYear()}`;
}

export const DashboardView: React.FC<DashboardViewProps> = ({ onNavigateToChatbot }) => {
  const [kpis, setKpis] = useState<any>(null);
  const [charts, setCharts] = useState<ChartSpec[]>([]);
  const [pinnedWidgets, setPinnedWidgets] = useState<ChartSpec[]>([]);
  const [unpinningId, setUnpinningId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const [showConfigModal, setShowConfigModal] = useState(false);
  const [enabledMetrics, setEnabledMetrics] = useState<MetricKey[]>(() =>
    loadStoredKeys(METRICS_STORAGE_KEY, DEFAULT_ENABLED_METRICS)
  );
  const [enabledSections, setEnabledSections] = useState<SectionKey[]>(() =>
    loadStoredKeys(SECTIONS_STORAGE_KEY, DEFAULT_ENABLED_SECTIONS)
  );

  const handleSaveConfig = () => {
    try {
      localStorage.setItem(METRICS_STORAGE_KEY, JSON.stringify(enabledMetrics));
      localStorage.setItem(SECTIONS_STORAGE_KEY, JSON.stringify(enabledSections));
      sound.playVoucherSuccess();
      setShowConfigModal(false);
    } catch (e) {
      console.error('Failed to save dashboard preferences', e);
    }
  };

  const handleResetConfig = () => {
    setEnabledMetrics(DEFAULT_ENABLED_METRICS);
    setEnabledSections(DEFAULT_ENABLED_SECTIONS);
    localStorage.removeItem(METRICS_STORAGE_KEY);
    localStorage.removeItem(SECTIONS_STORAGE_KEY);
    sound.playClick();
  };

  const toggleMetric = (key: MetricKey) => {
    setEnabledMetrics(prev =>
      prev.includes(key) ? prev.filter(k => k !== key) : [...prev, key]
    );
  };

  const toggleSection = (key: SectionKey) => {
    setEnabledSections(prev =>
      prev.includes(key) ? prev.filter(k => k !== key) : [...prev, key]
    );
  };

  const handleUnpinWidget = async (chartId: string, title?: string) => {
    if (!chartId || unpinningId) return;
    if (!window.confirm(`Bạn có chắc muốn gỡ biểu đồ "${title || chartId}" khỏi trang Tổng quan?`)) {
      return;
    }
    setUnpinningId(chartId);
    try {
      const updated = await unpinDashboardWidget(chartId);
      setPinnedWidgets(updated);
      sound.playClick();
    } catch (err) {
      console.error('Failed to unpin widget', err);
    } finally {
      setUnpinningId(null);
    }
  };

  useEffect(() => {
    Promise.all([fetchAdminKPIs(), fetchAdminCharts(), fetchPinnedWidgets()])
      .then(([kpiData, chartData, pinnedData]) => {
        setKpis(kpiData);
        setCharts(Array.isArray(chartData) ? chartData : []);
        setPinnedWidgets(Array.isArray(pinnedData) ? pinnedData : []);
      })
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  }, []);

  const categoryChart = useMemo(
    () => charts.find(c => c.chart_id === 'category_breakdown') || charts[0],
    [charts]
  );

  const categoryRows: Array<{ category: string; revenue: number; units: number; share: number }> = useMemo(() => {
    const raw = categoryChart?.data;
    if (!Array.isArray(raw)) return [];
    return raw.map((row: any) => ({
      category: String(row.category || 'Khác'),
      revenue: Number(row.revenue || 0),
      units: Number(row.units || 0),
      share: Number(row.share || 0)
    }));
  }, [categoryChart]);

  const categoryItemRevenueTotal = useMemo(
    () => categoryRows.reduce((acc, r) => acc + r.revenue, 0),
    [categoryRows]
  );

  const formatVND = (num: number) => `${new Intl.NumberFormat('vi-VN').format(num)}₫`;
  const startDateText = formatDateVN(kpis?.orderDateStart);
  const endDateText = formatDateVN(kpis?.orderDateEnd);

  if (loading) {
    return (
      <div className="py-24 flex flex-col items-center justify-center gap-3" role="status">
        <div className="w-7 h-7 rounded-full border-2 border-rule border-t-accent animate-spin motion-reduce:animate-none" />
        <span className="text-xs text-muted font-medium">
          Đang tổng hợp số liệu từ đơn hàng và tồn kho web demo…
        </span>
      </div>
    );
  }

  return (
    <div className="space-y-6 text-ink">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between pb-4 border-b border-rule gap-4">
        <div className="space-y-1">
          <h1 className="text-xl font-bold text-ink tracking-tight">
            Tổng quan kinh doanh
          </h1>
          <p className="text-xs text-muted">
            Số liệu đơn hàng, giá vốn, tồn kho của web demo và phân tích khai phá từ shop.sqlite
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => {
              setShowConfigModal(true);
              sound.playPop();
            }}
            className="min-h-[36px] px-3 py-1.5 bg-surface hover:bg-paper-2 border border-field-border text-ink rounded-input text-xs font-medium inline-flex items-center gap-1.5 transition-colors cursor-pointer"
            title="Chọn chỉ số và khối dữ liệu hiển thị"
          >
            <SlidersHorizontal className="w-3.5 h-3.5 text-muted" />
            <span className="num">Tùy chỉnh ({enabledMetrics.length + enabledSections.length})</span>
          </button>

          <button
            type="button"
            onClick={onNavigateToChatbot}
            className="min-h-[36px] px-3.5 py-1.5 bg-accent hover:bg-accent-hover text-accent-ink rounded-input text-xs font-semibold inline-flex items-center gap-1.5 transition-colors cursor-pointer"
          >
            <MessageSquare className="w-3.5 h-3.5" />
            <span>Mở trợ lý phân tích</span>
          </button>
        </div>
      </div>

      {/* Source Notice Banner */}
      <div
        role="note"
        className="bg-surface border border-rule rounded-card px-4 py-3 text-xs text-ink-2 flex items-start gap-2.5"
      >
        <Info className="w-4 h-4 text-accent flex-shrink-0 mt-0.5" />
        <p className="leading-relaxed">
          <strong className="text-ink font-semibold">Nguồn số liệu phần KPI và bảng bên dưới:</strong>{' '}
          tính trực tiếp từ đơn hàng và tồn kho của web demo (không phải dữ liệu shop.sqlite của đề tài)
          {startDateText && endDateText && (
            <span className="num">
              {', '}toàn bộ {kpis?.allOrdersCount ?? kpis?.totalOrders ?? 0} đơn ghi nhận từ {startDateText} đến {endDateText}
            </span>
          )}
          .
        </p>
      </div>

      {/* KPI Cards (computed strictly from demo web store orders + inventory) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
        {enabledMetrics.includes('total_revenue') && (
          <div className="bg-surface p-4 rounded-card border border-rule space-y-1.5">
            <div className="flex items-center justify-between text-muted text-xs font-medium">
              <span>Doanh thu đơn hàng</span>
              <DollarSign className="w-4 h-4 text-accent" />
            </div>
            <div className="text-xl font-bold text-ink num tracking-tight">
              {formatVND(kpis?.totalRevenue || 0)}
            </div>
            <p className="text-xs text-muted num">
              Tổng thanh toán {kpis?.totalOrders || 0} đơn không hủy/hoàn (trước giảm giá: {formatVND(kpis?.totalSubtotal || 0)})
            </p>
          </div>
        )}

        {enabledMetrics.includes('total_cost') && (
          <div className="bg-surface p-4 rounded-card border border-rule space-y-1.5">
            <div className="flex items-center justify-between text-muted text-xs font-medium">
              <span>Giá vốn hàng bán (COGS)</span>
              <BarChart3 className="w-4 h-4 text-accent" />
            </div>
            <div className="text-xl font-bold text-ink num tracking-tight">
              {formatVND(kpis?.totalCost || 0)}
            </div>
            <p className="text-xs text-muted num">
              Tỷ lệ giá vốn: <strong className="text-ink font-semibold">{kpis?.costRatioPercent || '0.0'}%</strong> doanh thu
            </p>
          </div>
        )}

        {enabledMetrics.includes('gross_profit') && (
          <div className="bg-surface p-4 rounded-card border border-rule space-y-1.5">
            <div className="flex items-center justify-between text-muted text-xs font-medium">
              <span>Lợi nhuận gộp</span>
              <TrendingUp className="w-4 h-4 text-accent" />
            </div>
            <div className="text-xl font-bold text-ink num tracking-tight">
              {formatVND(kpis?.grossProfit || 0)}
            </div>
            <p className="text-xs text-muted num">
              Biên lãi gộp: <strong className="text-ink font-semibold">{kpis?.grossMarginPercent || '0.0'}%</strong> (= (Doanh thu − Giá vốn) / Doanh thu)
            </p>
          </div>
        )}

        {enabledMetrics.includes('valid_orders') && (
          <div className="bg-surface p-4 rounded-card border border-rule space-y-1.5">
            <div className="flex items-center justify-between text-muted text-xs font-medium">
              <span>Số đơn không hủy/hoàn</span>
              <ShoppingBag className="w-4 h-4 text-accent" />
            </div>
            <div className="text-xl font-bold text-ink num tracking-tight">
              {kpis?.totalOrders || 0} đơn ({kpis?.totalUnitsSold || 0} sản phẩm)
            </div>
            <p className="text-xs text-muted num">
              Hoàn tất: <strong className="text-ink font-medium">{kpis?.completedOrdersCount || 0}</strong>, đang xử lý: <strong className="text-ink font-medium">{kpis?.inProgressOrdersCount || 0}</strong>, hủy/hoàn: <strong className="text-ink font-medium">{kpis?.cancelledOrReturnedCount || 0}</strong>
            </p>
          </div>
        )}

        {enabledMetrics.includes('aov') && (
          <div className="bg-surface p-4 rounded-card border border-rule space-y-1.5">
            <div className="flex items-center justify-between text-muted text-xs font-medium">
              <span>Giá trị đơn trung bình (AOV)</span>
              <Layers className="w-4 h-4 text-accent" />
            </div>
            <div className="text-xl font-bold text-ink num tracking-tight">
              {formatVND(kpis?.aov || 0)}
            </div>
            <p className="text-xs text-muted num">
              = Doanh thu / {kpis?.totalOrders || 0} đơn không hủy/hoàn
            </p>
          </div>
        )}

        {enabledMetrics.includes('inventory_value') && (
          <div className="bg-surface p-4 rounded-card border border-rule space-y-1.5">
            <div className="flex items-center justify-between text-muted text-xs font-medium">
              <span>Vốn tồn kho hiện có</span>
              <Package className="w-4 h-4 text-accent" />
            </div>
            <div className="text-xl font-bold text-ink num tracking-tight">
              {formatVND(kpis?.inventoryValue || 0)}
            </div>
            <p className="text-xs text-muted num">
              {kpis?.totalProductsCount || 0} mã ({kpis?.totalAvailableQty || 0} chiếc khả dụng; {kpis?.outOfStockCount || 0} hết, {kpis?.lowStockCount || 0} sắp hết)
            </p>
          </div>
        )}
      </div>

      {/* Revenue / COGS / Gross Profit Breakdown */}
      {enabledSections.includes('cogs_summary') && (
        <div className="bg-surface p-5 rounded-card border border-rule space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-rule gap-2">
            <div>
              <h3 className="text-sm font-semibold text-ink flex items-center gap-2">
                <BarChart3 className="w-4 h-4 text-accent" />
                <span>Đối soát doanh thu và giá vốn (đơn web demo)</span>
              </h3>
              <p className="text-xs text-muted mt-0.5 num">
                Tổng hợp toàn bộ {kpis?.totalOrders || 0} đơn không hủy/hoàn từ web demo (chưa trừ chi phí vận hành ngoài hệ thống)
              </p>
            </div>
            <span className="text-xs font-semibold px-2.5 py-1 rounded-input bg-paper-2 border border-rule text-ink-2 self-start sm:self-auto num">
              Giảm giá theo đơn: -{formatVND(kpis?.totalDiscount || 0)}
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 divide-y md:divide-y-0 md:divide-x divide-rule border border-rule rounded-input overflow-hidden bg-paper text-xs">
            <div className="p-3.5 space-y-2">
              <span className="text-xs text-ink-2 block font-semibold">1. Doanh thu đơn hàng</span>
              <div className="text-lg font-bold text-ink num">
                {formatVND(kpis?.totalRevenue || 0)}
              </div>
              <div className="text-[11px] text-muted space-y-0.5 border-t border-rule pt-1.5 num">
                <p>Tiền hàng trước giảm: {formatVND(kpis?.totalSubtotal || 0)}</p>
                <p>Giảm giá áp dụng: -{formatVND(kpis?.totalDiscount || 0)}</p>
              </div>
            </div>

            <div className="p-3.5 space-y-2">
              <span className="text-xs text-ink-2 block font-semibold">2. Tổng giá vốn (COGS)</span>
              <div className="text-lg font-bold text-ink num">
                -{formatVND(kpis?.totalCost || 0)}
              </div>
              <div className="text-[11px] text-muted space-y-0.5 border-t border-rule pt-1.5 num">
                <p>Tỷ lệ giá vốn: <strong className="text-ink font-semibold">{kpis?.costRatioPercent || '0.0'}%</strong></p>
                <p>Tính trực tiếp: Tổng giá vốn / Doanh thu</p>
              </div>
            </div>

            <div className="bg-accent-wash p-3.5 space-y-2">
              <span className="text-xs text-accent block font-semibold">3. Lợi nhuận gộp</span>
              <div className="text-lg font-bold text-accent num">
                {formatVND(kpis?.grossProfit || 0)}
              </div>
              <div className="text-[11px] text-ink-2 space-y-0.5 border-t border-accent-rule pt-1.5 num">
                <p>Biên lãi gộp: <strong className="font-semibold">{kpis?.grossMarginPercent || '0.0'}%</strong></p>
                <p>= Doanh thu − Tổng giá vốn</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Real Category Breakdown from Demo Orders */}
      {enabledSections.includes('category_chart') && categoryRows.length > 0 && (
        <div className="bg-surface p-5 rounded-card border border-rule space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-2.5 border-b border-rule">
            <h3 className="text-sm font-semibold text-ink">
              Cơ cấu doanh số hàng bán theo danh mục (đơn web demo)
            </h3>
            <span className="text-[11px] text-muted num">
              Tổng tiền hàng: {formatVND(categoryItemRevenueTotal)} ({kpis?.totalUnitsSold || 0} chiếc)
            </span>
          </div>

          <div className="space-y-3.5">
            {categoryRows.map((cat, idx) => (
              <div key={idx} className="space-y-1.5">
                <div className="flex flex-wrap justify-between gap-2 text-xs font-medium text-ink-2">
                  <span className="text-ink font-semibold">{cat.category}</span>
                  <span className="text-ink font-semibold num">
                    {formatVND(cat.revenue)} ({cat.units} chiếc, {cat.share}%)
                  </span>
                </div>
                <div className="w-full bg-paper-2 h-2 rounded-full overflow-hidden">
                  <div className="bg-accent h-full rounded-full" style={{ width: `${cat.share}%` }} />
                </div>
              </div>
            ))}
          </div>

          <p className="text-xs text-muted pt-3 border-t border-rule num">
            Tính trực tiếp từ tổng giá bán × số lượng của {kpis?.totalOrders || 0} đơn không hủy/hoàn trên web demo (trước giảm giá theo đơn {formatVND(kpis?.totalDiscount || 0)}).
          </p>
        </div>
      )}

      {/* Top 5 Products Table */}
      {enabledSections.includes('top_products') && kpis?.topSellingProducts && (
        <div className="bg-surface p-5 rounded-card border border-rule space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-2.5 border-b border-rule">
            <div className="flex items-center gap-2">
              <Package className="w-4 h-4 text-accent" />
              <h3 className="text-sm font-semibold text-ink">Top 5 sản phẩm doanh số cao nhất (đơn web demo)</h3>
            </div>
            <span className="text-[11px] text-muted num">Tính trên {kpis.totalOrders} đơn không hủy/hoàn</span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-paper-2 text-ink-2 font-semibold border-y border-rule">
                <tr>
                  <th className="py-2.5 px-3">Hạng</th>
                  <th className="py-2.5 px-3">Tên sản phẩm</th>
                  <th className="py-2.5 px-3">Danh mục</th>
                  <th className="py-2.5 px-3 text-right">Số lượng bán</th>
                  <th className="py-2.5 px-3 text-right">Doanh số hàng bán</th>
                  <th className="py-2.5 px-3 text-right">Tồn khả dụng</th>
                  <th className="py-2.5 px-3 text-right">Trạng thái kho</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-rule">
                {kpis.topSellingProducts.map((p: any, idx: number) => {
                  const status = p.stockStatus as 'out_of_stock' | 'low_stock' | 'in_stock';
                  const statusMeta =
                    status === 'out_of_stock'
                      ? { label: 'Hết hàng', cls: 'bg-danger-bg text-danger border-danger-rule' }
                      : status === 'low_stock'
                        ? { label: 'Sắp hết', cls: 'bg-warn-bg text-warn border-warn-rule' }
                        : { label: 'Còn hàng', cls: 'bg-ok-bg text-ok border-ok-rule' };

                  return (
                    <tr key={p.productId || idx} className="hover:bg-paper transition-colors">
                      <td className="py-2.5 px-3 num font-medium text-muted">#{idx + 1}</td>
                      <td className="py-2.5 px-3 font-semibold text-ink">{p.name}</td>
                      <td className="py-2.5 px-3 text-ink-2">{p.category}</td>
                      <td className="py-2.5 px-3 text-right num font-medium text-ink">{p.qty} cái</td>
                      <td className="py-2.5 px-3 text-right num font-semibold text-ink">{formatVND(p.revenue)}</td>
                      <td className="py-2.5 px-3 text-right num font-medium text-ink">{p.availableQty ?? 0} chiếc</td>
                      <td className="py-2.5 px-3 text-right">
                        <span className={`inline-block px-2 py-0.5 rounded-input text-[11px] font-medium border ${statusMeta.cls}`}>
                          {statusMeta.label}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <p className="text-xs text-muted num">
            Ngưỡng trạng thái tồn khả dụng (= tồn thực tế − giữ chỗ): Hết hàng = 0; Sắp hết = 1–3; Còn hàng ≥ 4.
          </p>
        </div>
      )}

      {/* Pinned Widgets */}
      {enabledSections.includes('pinned_widgets') && pinnedWidgets.length > 0 && (
        <div className="space-y-3 pt-1">
          <div className="flex items-center gap-2">
            <Pin className="w-4 h-4 text-accent" />
            <h3 className="text-sm font-semibold text-ink num">
              Biểu đồ đã ghim từ trợ lý phân tích ({pinnedWidgets.length})
            </h3>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {pinnedWidgets.map((w, i) => (
              <div key={w.chart_id || i} className="bg-surface p-4 sm:p-5 rounded-card border border-rule space-y-3 min-w-0">
                <div className="flex justify-between items-start gap-2">
                  <h4 className="text-xs font-semibold text-ink min-w-0">{w.title}</h4>
                  <div className="flex items-center gap-1.5 flex-shrink-0">
                    <span className="text-[11px] bg-accent-wash text-accent border border-accent-rule px-2 py-0.5 rounded-input font-medium">
                      Đã ghim
                    </span>
                    <button
                      type="button"
                      disabled={unpinningId === w.chart_id}
                      onClick={() => handleUnpinWidget(w.chart_id, w.title)}
                      className="min-h-[32px] text-[11px] bg-danger-bg hover:bg-paper-2 text-danger border border-danger-rule px-2.5 py-0.5 rounded-input font-medium inline-flex items-center gap-1 cursor-pointer disabled:opacity-50"
                    >
                      <Trash2 className="w-3 h-3" />
                      <span>Gỡ</span>
                    </button>
                  </div>
                </div>
                <ChartSpecView spec={w} height={210} />
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Mining Insights (honest metrics/tables/caveats from AI service / shop.sqlite) */}
      <MiningInsightsView />

      {/* Customizer Modal */}
      {showConfigModal && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 overflow-y-auto bg-ink/40 flex items-center justify-center p-4"
        >
          <div className="bg-surface text-ink rounded-card max-w-xl w-full p-6 border border-rule relative space-y-5">
            <div className="flex items-center justify-between pb-3 border-b border-rule gap-2">
              <div className="flex items-center gap-2">
                <SlidersHorizontal className="w-4 h-4 text-accent" />
                <div>
                  <h3 className="text-sm font-semibold text-ink">
                    Tùy chỉnh thẻ chỉ số &amp; khối phân tích
                  </h3>
                  <p className="text-xs text-muted">
                    Chọn các chỉ số tính từ dữ liệu web demo hiển thị trên trang Tổng quan
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setShowConfigModal(false)}
                aria-label="Đóng cửa sổ"
                className="min-w-[32px] min-h-[32px] inline-flex items-center justify-center rounded-input hover:bg-paper-2 text-muted hover:text-ink cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-2.5">
              <h4 className="text-xs font-semibold text-ink-2 flex items-center justify-between">
                <span>1. Thẻ chỉ số web demo</span>
                <span className="text-[11px] text-muted font-normal num">Đã chọn {enabledMetrics.length} thẻ</span>
              </h4>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
                {[
                  { key: 'total_revenue' as MetricKey, label: 'Doanh thu đơn hàng' },
                  { key: 'total_cost' as MetricKey, label: 'Giá vốn hàng bán (COGS)' },
                  { key: 'gross_profit' as MetricKey, label: 'Lợi nhuận gộp' },
                  { key: 'valid_orders' as MetricKey, label: 'Số đơn không hủy/hoàn' },
                  { key: 'aov' as MetricKey, label: 'Giá trị đơn trung bình (AOV)' },
                  { key: 'inventory_value' as MetricKey, label: 'Vốn tồn kho hiện có' }
                ].map(item => {
                  const isChecked = enabledMetrics.includes(item.key);
                  return (
                    <button
                      key={item.key}
                      type="button"
                      onClick={() => toggleMetric(item.key)}
                      aria-pressed={isChecked}
                      className={`min-h-[36px] p-2.5 rounded-input border text-xs flex items-center justify-between cursor-pointer transition-colors text-left ${
                        isChecked
                          ? 'border-accent bg-accent-wash text-ink font-semibold'
                          : 'border-rule bg-surface text-ink-2 hover:bg-paper'
                      }`}
                    >
                      <span>{item.label}</span>
                      <span className={`w-4 h-4 rounded flex items-center justify-center border ${isChecked ? 'bg-accent border-accent text-accent-ink' : 'border-field-border'}`}>
                        {isChecked && <Check className="w-3 h-3" />}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="space-y-2.5 pt-2 border-t border-rule">
              <h4 className="text-xs font-semibold text-ink-2 flex items-center justify-between">
                <span>2. Các khối phân tích</span>
                <span className="text-[11px] text-muted font-normal num">Đã chọn {enabledSections.length} khối</span>
              </h4>

              <div className="space-y-1.5 text-xs">
                {[
                  { key: 'cogs_summary' as SectionKey, label: 'Đối soát doanh thu và giá vốn' },
                  { key: 'category_chart' as SectionKey, label: 'Cơ cấu doanh số theo danh mục' },
                  { key: 'top_products' as SectionKey, label: 'Top 5 sản phẩm doanh số cao nhất' },
                  { key: 'pinned_widgets' as SectionKey, label: 'Biểu đồ đã ghim từ trợ lý phân tích' }
                ].map(item => {
                  const isChecked = enabledSections.includes(item.key);
                  return (
                    <button
                      key={item.key}
                      type="button"
                      onClick={() => toggleSection(item.key)}
                      aria-pressed={isChecked}
                      className={`w-full min-h-[36px] p-2.5 rounded-input border text-xs flex items-center justify-between cursor-pointer transition-colors text-left ${
                        isChecked
                          ? 'border-accent bg-accent-wash text-ink font-semibold'
                          : 'border-rule bg-surface text-ink-2 hover:bg-paper'
                      }`}
                    >
                      <span>{item.label}</span>
                      <span className={`w-4 h-4 rounded flex items-center justify-center border ${isChecked ? 'bg-accent border-accent text-accent-ink' : 'border-field-border'}`}>
                        {isChecked && <Check className="w-3 h-3" />}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="flex justify-between items-center pt-3 border-t border-rule">
              <button
                type="button"
                onClick={handleResetConfig}
                className="min-h-[34px] px-2 text-xs text-muted hover:text-ink font-medium underline cursor-pointer"
              >
                Khôi phục mặc định
              </button>

              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setShowConfigModal(false)}
                  className="min-h-[36px] px-4 py-1.5 border border-field-border rounded-input text-xs font-medium text-ink-2 hover:bg-paper-2 cursor-pointer"
                >
                  Hủy
                </button>
                <button
                  type="button"
                  onClick={handleSaveConfig}
                  className="min-h-[36px] px-4 py-1.5 bg-accent hover:bg-accent-hover text-accent-ink rounded-input text-xs font-semibold transition-colors cursor-pointer"
                >
                  Áp dụng cấu hình
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
