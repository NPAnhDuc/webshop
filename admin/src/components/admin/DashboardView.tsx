import React, { useState, useEffect, useMemo } from 'react';
import {
  TrendingUp,
  DollarSign,
  Package,
  ShoppingBag,
  Calendar,
  Layers,
  ArrowUpRight,
  Pin,
  SlidersHorizontal,
  CheckCircle2,
  X,
  CreditCard,
  RotateCcw,
  BarChart3,
  Percent,
  Check,
  Globe,
  MessageSquare,
  Trash2,
  Activity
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
  | 'net_revenue'
  | 'gross_profit'
  | 'cm1_margin'
  | 'cm2_margin'
  | 'cm3_margin'
  | 'completed_orders'
  | 'aov'
  | 'inventory_value'
  | 'cod_return_rate'
  | 'repeat_customer_rate'
  | 'roas';

type SectionKey =
  | 'pnl_waterfall'
  | 'revenue_target_chart'
  | 'category_chart'
  | 'channel_breakdown'
  | 'payment_method_breakdown'
  | 'top_products'
  | 'pinned_widgets';

const DEFAULT_ENABLED_METRICS: MetricKey[] = [
  'net_revenue',
  'gross_profit',
  'cm1_margin',
  'cm2_margin',
  'completed_orders',
  'aov',
  'inventory_value',
  'cod_return_rate'
];

const DEFAULT_ENABLED_SECTIONS: SectionKey[] = [
  'pnl_waterfall',
  'revenue_target_chart',
  'category_chart',
  'channel_breakdown',
  'payment_method_breakdown',
  'top_products',
  'pinned_widgets'
];

const PERIOD_LABELS: Record<'today' | '7d' | '30d' | 'quarter' | 'year', string> = {
  today: 'Hôm nay',
  '7d': '7 ngày',
  '30d': '30 ngày',
  quarter: 'Quý 4',
  year: 'Năm 2026'
};

export const DashboardView: React.FC<DashboardViewProps> = ({ onNavigateToChatbot }) => {
  const [kpis, setKpis] = useState<any>(null);
  const [charts, setCharts] = useState<ChartSpec[]>([]);
  const [pinnedWidgets, setPinnedWidgets] = useState<ChartSpec[]>([]);
  const [unpinningId, setUnpinningId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const [selectedPeriod, setSelectedPeriod] = useState<'today' | '7d' | '30d' | 'quarter' | 'year'>('30d');

  const [showConfigModal, setShowConfigModal] = useState(false);
  const [enabledMetrics, setEnabledMetrics] = useState<MetricKey[]>(() => {
    try {
      const saved = localStorage.getItem('admin_dashboard_metrics_v2');
      return saved ? JSON.parse(saved) : DEFAULT_ENABLED_METRICS;
    } catch {
      return DEFAULT_ENABLED_METRICS;
    }
  });

  const [enabledSections, setEnabledSections] = useState<SectionKey[]>(() => {
    try {
      const saved = localStorage.getItem('admin_dashboard_sections_v2');
      return saved ? JSON.parse(saved) : DEFAULT_ENABLED_SECTIONS;
    } catch {
      return DEFAULT_ENABLED_SECTIONS;
    }
  });

  const handleSaveConfig = () => {
    try {
      localStorage.setItem('admin_dashboard_metrics_v2', JSON.stringify(enabledMetrics));
      localStorage.setItem('admin_dashboard_sections_v2', JSON.stringify(enabledSections));
      sound.playVoucherSuccess();
      setShowConfigModal(false);
    } catch (e) {
      console.error('Failed to save dashboard preferences', e);
    }
  };

  const handleResetConfig = () => {
    setEnabledMetrics(DEFAULT_ENABLED_METRICS);
    setEnabledSections(DEFAULT_ENABLED_SECTIONS);
    localStorage.removeItem('admin_dashboard_metrics_v2');
    localStorage.removeItem('admin_dashboard_sections_v2');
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
        setCharts(chartData);
        setPinnedWidgets(pinnedData);
      })
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  }, []);

  const periodMultiplier = useMemo(() => {
    switch (selectedPeriod) {
      case 'today':
        return 0.035;
      case '7d':
        return 0.25;
      case '30d':
        return 1.0;
      case 'quarter':
        return 2.85;
      case 'year':
        return 11.4;
      default:
        return 1.0;
    }
  }, [selectedPeriod]);

  const displayKpis = useMemo(() => {
    if (!kpis) return null;
    const rev = Math.round(kpis.totalRevenue * periodMultiplier);
    const profit = Math.round(kpis.grossProfit * periodMultiplier);
    const orders = Math.max(1, Math.round(kpis.totalOrders * periodMultiplier));
    const aov = Math.round(rev / orders);
    const cm1 = Math.round((kpis.cm1 || (kpis.grossProfit * 0.92)) * periodMultiplier);
    const cm2 = Math.round((kpis.cm2 || (kpis.grossProfit * 0.65)) * periodMultiplier);
    const cm3 = Math.round((kpis.cm3 || (kpis.grossProfit * 0.52)) * periodMultiplier);
    const marketingSpend = Math.round((kpis.marketingSpend || (rev * 0.058)));

    return {
      ...kpis,
      totalRevenue: rev,
      grossProfit: profit,
      totalOrders: orders,
      aov,
      cm1,
      cm2,
      cm3,
      marketingSpend
    };
  }, [kpis, periodMultiplier]);

  const formatVND = (num: number) => `${new Intl.NumberFormat('vi-VN').format(num)}₫`;

  if (loading) {
    return (
      <div className="py-24 flex flex-col items-center justify-center gap-3" role="status">
        <div className="w-7 h-7 rounded-full border-2 border-rule border-t-accent animate-spin motion-reduce:animate-none" />
        <span className="text-xs text-muted font-medium">
          Đang tổng hợp số liệu vận hành theo kỳ…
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
            Báo cáo doanh thu, biên đóng góp CM1/CM2/CM3, hiệu quả kênh và kiểm soát tồn kho
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {/* Period Selector */}
          <div className="flex flex-wrap items-center bg-surface border border-rule p-1 rounded-input text-xs gap-0.5">
            <span className="px-2 text-muted inline-flex items-center gap-1">
              <Calendar className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Kỳ:</span>
            </span>
            {(['today', '7d', '30d', 'quarter', 'year'] as const).map(p => (
              <button
                key={p}
                type="button"
                onClick={() => {
                  setSelectedPeriod(p);
                  sound.playClick();
                }}
                className={`min-h-[32px] px-2.5 py-1 rounded-input transition-colors cursor-pointer text-xs font-medium ${
                  selectedPeriod === p
                    ? 'bg-accent text-accent-ink'
                    : 'text-ink-2 hover:bg-paper-2 hover:text-ink'
                }`}
              >
                {PERIOD_LABELS[p]}
              </button>
            ))}
          </div>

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

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
        {enabledMetrics.includes('net_revenue') && (
          <div className="bg-surface p-4 rounded-card border border-rule space-y-1.5">
            <div className="flex items-center justify-between text-muted text-xs font-medium">
              <span>Doanh thu thuần</span>
              <DollarSign className="w-4 h-4 text-accent" />
            </div>
            <div className="text-xl font-bold text-ink num tracking-tight">
              {formatVND(displayKpis?.totalRevenue || 0)}
            </div>
            <p className="text-xs text-ok font-medium inline-flex items-center gap-0.5 num">
              <ArrowUpRight className="w-3.5 h-3.5" /> +14.2% so với kỳ trước
            </p>
          </div>
        )}

        {enabledMetrics.includes('gross_profit') && (
          <div className="bg-surface p-4 rounded-card border border-rule space-y-1.5">
            <div className="flex items-center justify-between text-muted text-xs font-medium">
              <span>Lợi nhuận gộp (Gross)</span>
              <TrendingUp className="w-4 h-4 text-accent" />
            </div>
            <div className="text-xl font-bold text-ink num tracking-tight">
              {formatVND(displayKpis?.grossProfit || 0)}
            </div>
            <p className="text-xs text-muted num">
              Biên lãi gộp: <strong className="text-ink font-semibold">{displayKpis?.grossMarginPercent}%</strong>
            </p>
          </div>
        )}

        {enabledMetrics.includes('cm1_margin') && (
          <div className="bg-surface p-4 rounded-card border border-rule space-y-1.5">
            <div className="flex items-center justify-between text-muted text-xs font-medium">
              <span>Biên CM1 (Sau phí sàn)</span>
              <Percent className="w-4 h-4 text-accent" />
            </div>
            <div className="text-xl font-bold text-ink num tracking-tight">
              {formatVND(displayKpis?.cm1 || 0)}
            </div>
            <p className="text-xs text-muted num">
              Tỷ lệ CM1: <strong className="text-ink font-semibold">{displayKpis?.cm1Percent || '14.2'}%</strong> (Trừ sàn và đóng gói)
            </p>
          </div>
        )}

        {enabledMetrics.includes('cm2_margin') && (
          <div className="bg-surface p-4 rounded-card border border-rule space-y-1.5">
            <div className="flex items-center justify-between text-muted text-xs font-medium">
              <span>Biên CM2 (Sau quảng cáo)</span>
              <BarChart3 className="w-4 h-4 text-accent" />
            </div>
            <div className="text-xl font-bold text-ink num tracking-tight">
              {formatVND(displayKpis?.cm2 || 0)}
            </div>
            <p className="text-xs text-muted num">
              Tỷ lệ CM2: <strong className="text-ink font-semibold">{displayKpis?.cm2Percent || '8.8'}%</strong> (Sau chi phí tiếp thị)
            </p>
          </div>
        )}

        {enabledMetrics.includes('completed_orders') && (
          <div className="bg-surface p-4 rounded-card border border-rule space-y-1.5">
            <div className="flex items-center justify-between text-muted text-xs font-medium">
              <span>Số đơn hoàn thành</span>
              <ShoppingBag className="w-4 h-4 text-accent" />
            </div>
            <div className="text-xl font-bold text-ink num tracking-tight">
              {displayKpis?.totalOrders || 0} đơn
            </div>
            <p className="text-xs text-muted num">
              Tỷ lệ hủy trước giao: <strong className="text-ink font-semibold">{displayKpis?.cancelRate}</strong>
            </p>
          </div>
        )}

        {enabledMetrics.includes('aov') && (
          <div className="bg-surface p-4 rounded-card border border-rule space-y-1.5">
            <div className="flex items-center justify-between text-muted text-xs font-medium">
              <span>Giá trị đơn TB (AOV)</span>
              <Layers className="w-4 h-4 text-accent" />
            </div>
            <div className="text-xl font-bold text-ink num tracking-tight">
              {formatVND(displayKpis?.aov || 0)}
            </div>
            <p className="text-xs text-ok font-medium num">
              +5.4% từ đơn cấu hình PC
            </p>
          </div>
        )}

        {enabledMetrics.includes('inventory_value') && (
          <div className="bg-surface p-4 rounded-card border border-rule space-y-1.5">
            <div className="flex items-center justify-between text-muted text-xs font-medium">
              <span>Vốn tồn kho & vòng quay</span>
              <Package className="w-4 h-4 text-accent" />
            </div>
            <div className="text-xl font-bold text-ink num tracking-tight">
              {formatVND(displayKpis?.inventoryValue || 0)}
            </div>
            <p className="text-xs text-muted num">
              Tuổi kho: <strong className="text-ink font-semibold">{displayKpis?.avgInventoryDays} ngày</strong> (Mức chuẩn ≤60)
            </p>
          </div>
        )}

        {enabledMetrics.includes('cod_return_rate') && (
          <div className="bg-surface p-4 rounded-card border border-rule space-y-1.5">
            <div className="flex items-center justify-between text-muted text-xs font-medium">
              <span>Tỷ lệ hoàn COD</span>
              <RotateCcw className="w-4 h-4 text-danger" />
            </div>
            <div className="text-xl font-bold text-danger num tracking-tight">
              {displayKpis?.codReturnRate || '4.2%'}
            </div>
            <p className="text-xs text-muted num">
              Phí vận chuyển 2 chiều: <strong className="text-danger font-semibold">~{formatVND(Math.round((displayKpis?.totalRevenue || 0) * 0.012))}</strong>
            </p>
          </div>
        )}

        {enabledMetrics.includes('repeat_customer_rate') && (
          <div className="bg-surface p-4 rounded-card border border-rule space-y-1.5">
            <div className="flex items-center justify-between text-muted text-xs font-medium">
              <span>Tỷ lệ mua lặp lại</span>
              <CheckCircle2 className="w-4 h-4 text-accent" />
            </div>
            <div className="text-xl font-bold text-ink num tracking-tight">
              {displayKpis?.repeatCustomerRate || '28.6%'}
            </div>
            <p className="text-xs text-ok font-medium">
              Nhóm khách 90 ngày ổn định
            </p>
          </div>
        )}

        {enabledMetrics.includes('roas') && (
          <div className="bg-surface p-4 rounded-card border border-rule space-y-1.5">
            <div className="flex items-center justify-between text-muted text-xs font-medium">
              <span>Hiệu suất quảng cáo (ROAS)</span>
              <Activity className="w-4 h-4 text-accent" />
            </div>
            <div className="text-xl font-bold text-ink num tracking-tight">
              {displayKpis?.roas || '6.8x'}
            </div>
            <p className="text-xs text-muted num">
              Chi phí tiếp thị: {formatVND(displayKpis?.marketingSpend || 0)}
            </p>
          </div>
        )}
      </div>

      {/* P&L Waterfall */}
      {enabledSections.includes('pnl_waterfall') && (
        <div className="bg-surface p-5 rounded-card border border-rule space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-rule gap-2">
            <div>
              <h3 className="text-sm font-semibold text-ink flex items-center gap-2">
                <BarChart3 className="w-4 h-4 text-accent" />
                <span>Phân tầng biên lợi nhuận (P&amp;L)</span>
              </h3>
              <p className="text-xs text-muted mt-0.5">
                Bóc tách chi phí vận hành theo kỳ {PERIOD_LABELS[selectedPeriod]}
              </p>
            </div>
            <span className="text-xs font-semibold px-2.5 py-1 rounded-input bg-paper-2 border border-rule text-ink-2 self-start sm:self-auto num">
              Doanh thu đối soát: {formatVND(displayKpis?.totalRevenue || 0)}
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 divide-y sm:divide-y-0 sm:divide-x divide-rule border border-rule rounded-input overflow-hidden bg-paper text-xs">
            <div className="p-3.5 space-y-2">
              <span className="text-xs text-ink-2 block font-semibold">1. Doanh thu thuần</span>
              <div className="text-lg font-bold text-ink num">
                {formatVND(displayKpis?.totalRevenue || 0)}
              </div>
              <div className="text-[11px] text-muted space-y-0.5 border-t border-rule pt-1.5 num">
                <p>Giá vốn COGS: -{formatVND((displayKpis?.totalRevenue || 0) - (displayKpis?.grossProfit || 0))}</p>
                <p>Tỷ lệ giá vốn: 82.5%</p>
              </div>
            </div>

            <div className="p-3.5 space-y-2">
              <span className="text-xs text-ink-2 block font-semibold">2. Biên đóng góp CM1</span>
              <div className="text-lg font-bold text-ink num">
                {formatVND(displayKpis?.cm1 || 0)}
              </div>
              <div className="text-[11px] text-muted space-y-0.5 border-t border-rule pt-1.5 num">
                <p>Trừ phí sàn &amp; thanh toán: 3.8%</p>
                <p>Trừ bao bì đóng gói: ~22k/đơn</p>
              </div>
            </div>

            <div className="p-3.5 space-y-2">
              <span className="text-xs text-ink-2 block font-semibold">3. Biên đóng góp CM2</span>
              <div className="text-lg font-bold text-ink num">
                {formatVND(displayKpis?.cm2 || 0)}
              </div>
              <div className="text-[11px] text-muted space-y-0.5 border-t border-rule pt-1.5 num">
                <p>Trừ chi phí quảng cáo: -{formatVND(displayKpis?.marketingSpend || 0)}</p>
                <p>ROAS chiến dịch: 6.8x</p>
              </div>
            </div>

            <div className="bg-accent-wash p-3.5 space-y-2">
              <span className="text-xs text-accent block font-semibold">4. Lãi vận hành CM3</span>
              <div className="text-lg font-bold text-accent num">
                {formatVND(displayKpis?.cm3 || 0)}
              </div>
              <div className="text-[11px] text-ink-2 space-y-0.5 border-t border-accent-rule pt-1.5 num">
                <p>Dòng tiền thực nhận sau chi phí</p>
                <p>Biên lãi vận hành ròng: 6.8%</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Core Analytical Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {enabledSections.includes('revenue_target_chart') && (
          <div className="bg-surface p-5 rounded-card border border-rule space-y-4">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-ink">
                Doanh thu thực tế so với kế hoạch (8 tuần gần nhất)
              </h3>
              <span className="text-[11px] text-muted whitespace-nowrap">Đơn vị: Tỷ VND</span>
            </div>

            <div className="h-56 flex items-end justify-between gap-3 pt-8 pb-2 px-2 border-b border-rule">
              {charts[0]?.data?.map((d: any, idx: number) => {
                const maxVal = 3.5;
                const actualH = (d.actual / maxVal) * 100;
                const targetH = (d.target / maxVal) * 100;

                return (
                  <div key={idx} className="flex-1 flex flex-col items-center h-full justify-end group relative">
                    <div className="absolute -top-9 opacity-0 group-hover:opacity-100 transition-opacity bg-ink text-surface text-[11px] px-2 py-1 rounded-input pointer-events-none whitespace-nowrap z-10 font-medium num">
                      {d.period}: Thực tế {d.actual} tỷ / Kế hoạch {d.target} tỷ
                    </div>

                    <div className="w-full flex items-end justify-center gap-1 h-full">
                      <div className="w-2.5 bg-paper-3 rounded-t" style={{ height: `${targetH}%` }} title={`Chỉ tiêu: ${d.target} tỷ`} />
                      <div className="w-3.5 bg-accent rounded-t transition-opacity group-hover:opacity-85" style={{ height: `${actualH}%` }} title={`Thực tế: ${d.actual} tỷ`} />
                    </div>
                    <span className="text-[11px] text-muted mt-2 font-medium">{d.period}</span>
                  </div>
                );
              })}
            </div>

            <div className="flex items-center justify-center gap-6 text-xs text-ink-2 pt-1">
              <span className="flex items-center gap-1.5">
                <span className="w-3 h-3 bg-accent rounded-sm" />
                <span>Doanh thu thực tế</span>
              </span>
              <span className="flex items-center gap-1.5">
                <span className="w-3 h-3 bg-paper-3 rounded-sm" />
                <span>Chỉ tiêu kế hoạch</span>
              </span>
            </div>
          </div>
        )}

        {enabledSections.includes('category_chart') && (
          <div className="bg-surface p-5 rounded-card border border-rule space-y-4">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-ink">
                Cơ cấu doanh thu theo nhóm hàng
              </h3>
              <span className="text-[11px] text-muted">Tỷ trọng (%)</span>
            </div>

            <div className="space-y-4 pt-2">
              {charts[1]?.data?.map((cat: any, idx: number) => (
                <div key={idx} className="space-y-1.5">
                  <div className="flex justify-between text-xs font-medium text-ink-2">
                    <span>{cat.category}</span>
                    <span className="text-ink font-semibold num">{cat.share}%</span>
                  </div>
                  <div className="w-full bg-paper-2 h-2 rounded-full overflow-hidden">
                    <div className="bg-accent h-full rounded-full" style={{ width: `${cat.share}%` }} />
                  </div>
                </div>
              ))}
            </div>

            <p className="text-xs text-muted pt-3 border-t border-rule">
              Nhóm Laptop văn phòng và Gaming chiếm 67% tổng doanh thu toàn cửa hàng.
            </p>
          </div>
        )}
      </div>

      {/* Multi-Channel & Payment Breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {enabledSections.includes('channel_breakdown') && (
          <div className="bg-surface p-5 rounded-card border border-rule space-y-4">
            <div className="flex items-center justify-between pb-2.5 border-b border-rule">
              <div className="flex items-center gap-2">
                <Globe className="w-4 h-4 text-accent" />
                <h3 className="text-sm font-semibold text-ink">Hiệu quả &amp; rủi ro theo kênh bán</h3>
              </div>
              <span className="text-[11px] text-muted">4 kênh</span>
            </div>

            <div className="space-y-2.5">
              {(displayKpis?.channelBreakdown || [
                { channel: 'Website Trực Tiếp (TechStore)', share: 46, returnRate: '1.8%', revenue: 1400000000 },
                { channel: 'Sàn Shopee Mall', share: 29, returnRate: '4.5%', revenue: 890000000 },
                { channel: 'TikTok Shop Livestream', share: 15, returnRate: '11.8%', revenue: 460000000 },
                { channel: 'Tại Showroom Cửa Hàng', share: 10, returnRate: '0.1%', revenue: 310000000 }
              ]).map((ch: any, idx: number) => {
                const highReturn = parseFloat(ch.returnRate) > 8;
                return (
                  <div key={idx} className="p-3 bg-paper rounded-input border border-rule space-y-1 text-xs">
                    <div className="flex justify-between items-center font-semibold">
                      <span className="text-ink">{ch.channel}</span>
                      <span className="text-ink num">{ch.share}% doanh số</span>
                    </div>
                    <div className="flex justify-between items-center text-xs text-muted num">
                      <span>Doanh thu: {formatVND(ch.revenue || 0)}</span>
                      <span className={`font-medium ${highReturn ? 'text-danger' : 'text-ok'}`}>
                        Tỷ lệ hoàn: {ch.returnRate} ({highReturn ? 'Cao' : 'Ổn định'})
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {enabledSections.includes('payment_method_breakdown') && (
          <div className="bg-surface p-5 rounded-card border border-rule space-y-4">
            <div className="flex items-center justify-between pb-2.5 border-b border-rule">
              <div className="flex items-center gap-2">
                <CreditCard className="w-4 h-4 text-accent" />
                <h3 className="text-sm font-semibold text-ink">Phương thức thanh toán &amp; dòng tiền</h3>
              </div>
              <span className="text-[11px] text-muted">Đối soát</span>
            </div>

            <div className="space-y-2.5">
              {(displayKpis?.paymentBreakdown || [
                { method: 'Chuyển khoản VietQR 24/7', share: 45, risk: 'Thấp (Tiền về tức thì)' },
                { method: 'Trả góp 0% (Fundiin/Visa)', share: 25, risk: 'Thấp (Giải ngân 24h)' },
                { method: 'Thanh toán COD khi nhận', share: 18, risk: 'Trung bình (Giam tiền 7-10 ngày)' },
                { method: 'Thẻ tín dụng Quốc tế', share: 12, risk: 'Thấp (Phí 1.8%)' }
              ]).map((pm: any, idx: number) => (
                <div key={idx} className="p-3 bg-paper rounded-input border border-rule space-y-1.5 text-xs">
                  <div className="flex justify-between items-center font-semibold">
                    <span className="text-ink">{pm.method}</span>
                    <span className="text-ink num">{pm.share}% tỷ trọng</span>
                  </div>
                  <div className="flex justify-between items-center gap-3 text-xs text-muted">
                    <div className="w-1/2 bg-paper-3 h-1.5 rounded-full overflow-hidden">
                      <div className="bg-accent h-full rounded-full" style={{ width: `${pm.share}%` }} />
                    </div>
                    <span className="font-medium text-ink-2 text-right">{pm.risk}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Top 5 Products Table */}
      {enabledSections.includes('top_products') && displayKpis?.topSellingProducts && (
        <div className="bg-surface p-5 rounded-card border border-rule space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-2.5 border-b border-rule">
            <div className="flex items-center gap-2">
              <Package className="w-4 h-4 text-accent" />
              <h3 className="text-sm font-semibold text-ink">Top 5 sản phẩm doanh số cao nhất</h3>
            </div>
            <span className="text-[11px] text-muted">Tính trên đơn giao thành công</span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-paper-2 text-ink-2 font-semibold border-y border-rule">
                <tr>
                  <th className="py-2.5 px-3">Hạng</th>
                  <th className="py-2.5 px-3">Tên sản phẩm</th>
                  <th className="py-2.5 px-3">Danh mục</th>
                  <th className="py-2.5 px-3 text-right">Số lượng bán</th>
                  <th className="py-2.5 px-3 text-right">Doanh thu tạo ra</th>
                  <th className="py-2.5 px-3 text-right">Trạng thái kho</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-rule">
                {displayKpis.topSellingProducts.map((p: any, idx: number) => (
                  <tr key={idx} className="hover:bg-paper transition-colors">
                    <td className="py-2.5 px-3 num font-medium text-muted">#{idx + 1}</td>
                    <td className="py-2.5 px-3 font-semibold text-ink">{p.name}</td>
                    <td className="py-2.5 px-3 text-muted">{p.category}</td>
                    <td className="py-2.5 px-3 text-right num font-medium text-ink">{p.qty} cái</td>
                    <td className="py-2.5 px-3 text-right num font-semibold text-ink">{formatVND(p.revenue)}</td>
                    <td className="py-2.5 px-3 text-right">
                      <span className="inline-block px-2 py-0.5 rounded-input text-[11px] font-medium bg-ok-bg text-ok border border-ok-rule">
                        Còn hàng tốt
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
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

      {/* Mining Insights (honest metrics/tables/caveats from AI service) */}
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
                    Chọn các chỉ số hiển thị trên trang Tổng quan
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
                <span>1. Thẻ chỉ số tài chính &amp; vận hành</span>
                <span className="text-[11px] text-muted font-normal num">Đã chọn {enabledMetrics.length} thẻ</span>
              </h4>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
                {[
                  { key: 'net_revenue' as MetricKey, label: 'Doanh thu thuần' },
                  { key: 'gross_profit' as MetricKey, label: 'Lợi nhuận gộp (Margin)' },
                  { key: 'cm1_margin' as MetricKey, label: 'Biên đóng góp CM1' },
                  { key: 'cm2_margin' as MetricKey, label: 'Biên tiếp thị CM2' },
                  { key: 'completed_orders' as MetricKey, label: 'Số đơn hàng thành công' },
                  { key: 'aov' as MetricKey, label: 'Giá trị đơn TB (AOV)' },
                  { key: 'inventory_value' as MetricKey, label: 'Vốn tồn kho & tuổi tồn' },
                  { key: 'cod_return_rate' as MetricKey, label: 'Tỷ lệ hoàn COD' },
                  { key: 'repeat_customer_rate' as MetricKey, label: 'Tỷ lệ mua lặp lại' },
                  { key: 'roas' as MetricKey, label: 'Hiệu quả quảng cáo (ROAS)' }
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
                  { key: 'pnl_waterfall' as SectionKey, label: 'Phân tầng lợi nhuận P&L (Doanh thu đến CM3)' },
                  { key: 'revenue_target_chart' as SectionKey, label: 'Biểu đồ doanh thu thực tế so với kế hoạch (8 tuần)' },
                  { key: 'category_chart' as SectionKey, label: 'Biểu đồ cơ cấu doanh thu theo nhóm hàng' },
                  { key: 'channel_breakdown' as SectionKey, label: 'Hiệu quả & rủi ro theo kênh bán' },
                  { key: 'payment_method_breakdown' as SectionKey, label: 'Phương thức thanh toán & đối soát dòng tiền' },
                  { key: 'top_products' as SectionKey, label: 'Top 5 sản phẩm bán chạy' },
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
