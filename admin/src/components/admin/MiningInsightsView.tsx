import React, { useCallback, useEffect, useState } from 'react';
import { Database, RefreshCw, Users, ShoppingBasket, TrendingUp, AlertTriangle } from 'lucide-react';
import { ChartSpecView } from './ChartSpecView';
import { ChartSpec } from '../../types';
import { fetchMiningInsights, MiningInsights, MiningInsightsFailure, MiningInsightsResult } from '../../services/api';

const REASON_TEXT: Record<MiningInsightsFailure, string> = {
  ai_unconfigured: 'backend chưa cấu hình địa chỉ dịch vụ AI',
  timeout: 'dịch vụ AI không phản hồi trong thời gian chờ',
  ai_error: 'dịch vụ AI trả lỗi',
  bad_response: 'dịch vụ AI trả dữ liệu không đúng dạng',
  network: 'không gọi được backend',
  forbidden: 'chỉ tài khoản chủ cửa hàng (owner) được xem số liệu kinh doanh',
};

const CATEGORY_LABEL: Record<string, string> = {
  laptop: 'Laptop', cpu: 'CPU', memory: 'RAM', monitor: 'Màn hình', motherboard: 'Bo mạch chủ',
  mouse: 'Chuột', 'power-supply': 'Nguồn', 'video-card': 'Card đồ họa', case: 'Vỏ máy',
  'internal-hard-drive': 'Ổ cứng',
};

const vnInt = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 0 });
const vnDec = (digits: number) => new Intl.NumberFormat('vi-VN', { minimumFractionDigits: digits, maximumFractionDigits: digits });
const pct = (v: number) => `${vnDec(1).format(v * 100)}%`;
const categoryNames = (items: string[]) => items.map(c => CATEGORY_LABEL[c] ?? c).join(' + ');

function formatDayVN(iso: string, minusDays = 0): string {
  const d = new Date(`${iso}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() - minusDays);
  return `${String(d.getUTCDate()).padStart(2, '0')}/${String(d.getUTCMonth() + 1).padStart(2, '0')}/${d.getUTCFullYear()}`;
}

function monthLabel(month: string): string {
  const [y, m] = month.split('-');
  return `${m}/${y}`;
}

const panelClass = 'bg-white dark:bg-[#151c2c] p-4 sm:p-5 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs space-y-3 min-w-0';
const th = 'px-2 py-2 text-left font-semibold text-slate-500 dark:text-slate-400 whitespace-nowrap';
const td = 'px-2 py-2 text-slate-800 dark:text-slate-100 whitespace-nowrap';
const tdNum = `${td} text-right tabular-nums`;

export const MiningInsightsView: React.FC = () => {
  const [result, setResult] = useState<MiningInsightsResult | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setResult(await fetchMiningInsights());
    setLoading(false);
  }, []);

  useEffect(() => { load(); }, [load]);

  return (
    <section className="space-y-4 pt-2" aria-labelledby="mining-insights-title">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Database className="w-4 h-4 text-indigo-600" />
          <h3 id="mining-insights-title" className="text-sm font-bold text-slate-900 dark:text-slate-100">Phân tích khai phá</h3>
          <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 dark:bg-amber-950/70 dark:text-amber-300 border border-amber-300 dark:border-amber-800">
            Dữ liệu mô phỏng scenario_v1
          </span>
        </div>
        <button
          type="button"
          onClick={load}
          disabled={loading}
          className="text-xs font-semibold px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 flex items-center gap-1.5 cursor-pointer disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin motion-reduce:animate-none' : ''}`} />
          <span>{loading ? 'Đang tính…' : 'Tải lại'}</span>
        </button>
      </div>

      {loading && !result && (
        <div className={`${panelClass} flex items-center gap-3`} role="status">
          <div className="w-5 h-5 rounded-full border-2 border-slate-300 dark:border-slate-700 border-t-indigo-600 animate-spin motion-reduce:animate-none" />
          <span className="text-xs text-slate-500 dark:text-slate-400">Đang tính xu hướng, nhóm khách và luật mua kèm từ dữ liệu (lần đầu có thể mất khoảng 20 giây)…</span>
        </div>
      )}

      {result && !result.ok && (
        <div className={`${panelClass} border-red-200 dark:border-red-900/60`} role="alert">
          <div className="flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 text-red-600 flex-shrink-0 mt-0.5" />
            <div className="space-y-2">
              <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                {result.reason === 'forbidden' ? 'Không có quyền xem mục này' : 'Chưa kết nối được dịch vụ AI'}
              </p>
              <p className="text-xs text-slate-600 dark:text-slate-400">Lý do: {REASON_TEXT[result.reason]}. Mục này không hiện số khi chưa lấy được dữ liệu thật.</p>
              <button type="button" onClick={load} disabled={loading} className="text-xs font-semibold px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white cursor-pointer disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500">
                Thử lại
              </button>
            </div>
          </div>
        </div>
      )}

      {result && result.ok && result.data.status !== 'ok' && (
        <div className={panelClass} role="status">
          <p className="text-sm text-slate-700 dark:text-slate-300">{result.data.message || 'Không có dữ liệu để phân tích.'}</p>
        </div>
      )}

      {result && result.ok && result.data.status === 'ok' && <InsightsBody data={result.data} />}
    </section>
  );
};

const InsightsBody: React.FC<{ data: MiningInsights }> = ({ data }) => {
  const rows = data.trend?.rows ?? [];
  const chartRows = rows.map(r => ({ ...r, label: monthLabel(r.month) }));
  const moneySpec: ChartSpec = {
    chart_id: 'mining-trend-money', type: 'line', title: 'Doanh thu và lãi gộp theo tháng',
    x: { field: 'label', label: 'Tháng' }, y: { label: 'VND', format: 'currency' }, data: chartRows,
    series: [{ name: 'Doanh thu', field: 'revenue' }, { name: 'Lãi gộp', field: 'gross_profit', style: 'dashed' }],
    pinnable: false,
  };
  const orderSpec: ChartSpec = {
    chart_id: 'mining-trend-orders', type: 'bar', title: 'Số đơn theo tháng',
    x: { field: 'label', label: 'Tháng' }, y: { label: 'Đơn', format: 'number' }, data: chartRows,
    series: [{ name: 'Số đơn', field: 'orders' }], pinnable: false,
  };
  const seg = data.segments;
  const basket = data.basket_rules;

  return (
    <div className="space-y-4">
      <div className={panelClass}>
        <div className="flex items-center gap-2">
          <TrendingUp className="w-4 h-4 text-blue-600" />
          <h4 className="text-xs font-bold text-slate-900 dark:text-slate-100">Xu hướng theo tháng</h4>
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="min-w-0"><ChartSpecView spec={moneySpec} height={220} /></div>
          <div className="min-w-0"><ChartSpecView spec={orderSpec} height={220} /></div>
        </div>
        {data.trend?.formulas && (
          <p className="text-[11px] text-slate-500 dark:text-slate-400">
            Doanh thu: {data.trend.formulas.revenue}. Lãi gộp: {data.trend.formulas.gross_profit}.
          </p>
        )}
      </div>

      {seg && (seg.silhouette === null || seg.clusters.length === 0) && (
        <div className={panelClass} role="status">
          <p className="text-xs text-slate-600 dark:text-slate-400">
            Chưa phân được nhóm khách cho kỳ này ({vnInt.format(seg.customers)} khách có đơn; trạng thái: {seg.status ?? 'không rõ'}).
          </p>
        </div>
      )}

      {seg && seg.silhouette !== null && seg.clusters.length > 0 && (
        <div className={panelClass}>
          <div className="flex items-center gap-2">
            <Users className="w-4 h-4 text-emerald-600" />
            <h4 className="text-xs font-bold text-slate-900 dark:text-slate-100">Nhóm khách theo RFM (K-Means)</h4>
          </div>
          <p className="text-xs text-slate-600 dark:text-slate-400">
            {vnInt.format(seg.customers)} khách có đơn · K = {seg.selected_k} · silhouette {vnDec(3).format(seg.silhouette)} · kiểm theo hai nửa năm:{' '}
            <strong className={seg.temporal_check?.conclusion === 'ổn định' ? 'text-emerald-700 dark:text-emerald-400' : 'text-amber-700 dark:text-amber-400'}>
              {seg.temporal_check?.conclusion ?? 'chưa kiểm'}
            </strong>
            {seg.temporal_check?.adjusted_rand_index !== undefined && ` (ARI ${vnDec(3).format(seg.temporal_check.adjusted_rand_index)})`}
          </p>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead className="border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className={th}>Cụm</th>
                  <th className={`${th} text-right`}>Số khách</th>
                  <th className={`${th} text-right`}>Số ngày từ lần mua cuối (trung vị)</th>
                  <th className={`${th} text-right`}>Số đơn mỗi khách (trung vị)</th>
                  <th className={`${th} text-right`}>Chi tiêu mỗi khách (trung vị, VND)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {seg.clusters.map(c => (
                  <tr key={c.cluster}>
                    <td className={td}>Cụm {c.cluster}</td>
                    <td className={tdNum}>{vnInt.format(c.customers)}</td>
                    <td className={tdNum}>{vnInt.format(c.median_days_since_last_purchase)}</td>
                    <td className={tdNum}>{vnDec(c.median_orders_per_customer % 1 ? 1 : 0).format(c.median_orders_per_customer)}</td>
                    <td className={tdNum}>{vnInt.format(c.median_total_spend_per_customer_vnd)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {seg.caveat && <p className="text-[11px] text-slate-500 dark:text-slate-400">{seg.caveat}</p>}
        </div>
      )}

      {basket && (
        <div className={panelClass}>
          <div className="flex items-center gap-2">
            <ShoppingBasket className="w-4 h-4 text-violet-600" />
            <h4 className="text-xs font-bold text-slate-900 dark:text-slate-100">Luật mua kèm theo nhóm hàng (Apriori)</h4>
          </div>
          <p className="text-xs text-slate-600 dark:text-slate-400">
            {vnInt.format(basket.transactions)} đơn
            {basket.multi_item_transactions !== undefined && `, ${vnInt.format(basket.multi_item_transactions)} đơn có từ 2 nhóm hàng`}
            {basket.thresholds && ` · ngưỡng: support ≥ ${pct(basket.thresholds.min_support)}, ít nhất ${vnInt.format(basket.thresholds.min_count)} đơn, confidence ≥ ${pct(basket.thresholds.min_confidence)}`}
          </p>
          {basket.rules.length === 0 ? (
            <p className="text-xs text-slate-600 dark:text-slate-400">Không có luật nào đạt ngưỡng.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead className="border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className={th}>A → B</th>
                    <th className={`${th} text-right`}>Số đơn cùng mua</th>
                    <th className={`${th} text-right`}>Support</th>
                    <th className={`${th} text-right`}>Confidence</th>
                    <th className={`${th} text-right`}>Lift</th>
                    <th className={th}>Kiểm theo quý</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {basket.rules.map((r, i) => (
                    <tr key={i}>
                      <td className={td}>{categoryNames(r.antecedent)} → {categoryNames(r.consequent)}</td>
                      <td className={tdNum}>{vnInt.format(r.cooccurrence_count)}</td>
                      <td className={tdNum}>{pct(r.support)}</td>
                      <td className={tdNum}>{pct(r.confidence)}</td>
                      <td className={tdNum}>{vnDec(2).format(r.lift)}</td>
                      <td className={td}>{r.quarterly_check ?? '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {basket.caveat && <p className="text-[11px] text-slate-500 dark:text-slate-400">{basket.caveat}</p>}
        </div>
      )}

      <p className="text-[11px] text-slate-500 dark:text-slate-400">
        {data.period && `Kỳ dữ liệu: ${formatDayVN(data.period.start_inclusive)} – ${formatDayVN(data.period.end_exclusive, 1)}. `}
        {data.source && `Nguồn: ${data.source}. `}
        {data.database && `DB ${data.database.file}, sha256 ${data.database.sha256.slice(0, 12)}. `}
        {data.note} Số ở mục này tính từ shop.sqlite, khác nguồn với các thẻ KPI phía trên (đơn hàng của web demo).
      </p>
    </div>
  );
};
