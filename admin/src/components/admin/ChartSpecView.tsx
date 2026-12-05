import React, { useEffect, useMemo, useRef, useState } from 'react';
import { ChartSpec } from '../../types';

interface ChartSpecViewProps {
  spec: ChartSpec;
  showTitle?: boolean;
  height?: number;
}

interface NormalizedSeries {
  name: string;
  field: string;
  style: 'solid' | 'dashed';
  color: string;
}

interface NormalizedChartData {
  xField: string;
  rows: Record<string, any>[];
  totalRows: number;
  series: NormalizedSeries[];
  yFormat: 'currency' | 'number' | 'percent';
}

const DEFAULT_PALETTE = ['#2563eb', '#059669', '#d97706', '#7c3aed', '#0891b2'];
const NEGATIVE_BAR_COLOR = '#dc2626';
const MAX_GROUPS = 24;

function isFiniteNumber(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value);
}

function toFiniteNumber(value: unknown): number | null {
  if (isFiniteNumber(value)) return value;
  if (typeof value === 'string' && value.trim() !== '') {
    const parsed = Number(value);
    if (Number.isFinite(parsed)) return parsed;
  }
  return null;
}

/**
 * Định dạng giá trị tiền, số hoặc phần trăm theo chuẩn Việt Nam trên trục và nhãn.
 */
export function formatAxisValue(
  value: number,
  format: 'currency' | 'number' | 'percent' = 'number'
): string {
  if (!Number.isFinite(value)) return '';
  const cleanZero = Object.is(value, -0) ? 0 : value;

  if (format === 'currency') {
    if (cleanZero === 0) return '0 ₫';
    const sign = cleanZero < 0 ? '-' : '';
    const abs = Math.abs(cleanZero);

    if (abs >= 1_000_000_000) {
      const n = Number((abs / 1_000_000_000).toFixed(2));
      return `${sign}${String(n).replace('.', ',')} tỷ`;
    }
    if (abs >= 1_000_000) {
      const n = Number((abs / 1_000_000).toFixed(1));
      if (n >= 1000) {
        const b = Number((abs / 1_000_000_000).toFixed(2));
        return `${sign}${String(b).replace('.', ',')} tỷ`;
      }
      return `${sign}${String(n).replace('.', ',')} tr`;
    }
    if (abs >= 1_000) {
      const n = Number((abs / 1_000).toFixed(1));
      return `${sign}${String(n).replace('.', ',')} nghìn`;
    }
    return `${sign}${new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 0 }).format(Math.round(abs))} ₫`;
  }

  if (format === 'percent') {
    const n = Number(cleanZero.toFixed(1));
    return `${String(n).replace('.', ',')}%`;
  }

  return new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 2 }).format(cleanZero);
}

/**
 * Định dạng giá trị đầy đủ hiển thị trong tooltip khi di chuột hoặc chạm.
 */
export function formatTooltipValue(
  value: number,
  format: 'currency' | 'number' | 'percent' = 'number'
): string {
  if (!Number.isFinite(value)) return '';
  const cleanZero = Object.is(value, -0) ? 0 : value;

  if (format === 'currency') {
    return `${new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 0 }).format(Math.round(cleanZero))} ₫`;
  }
  if (format === 'percent') {
    const n = Number(cleanZero.toFixed(2));
    return `${String(n).replace('.', ',')}%`;
  }
  return new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 2 }).format(cleanZero);
}

function niceStep(rawStep: number): number {
  if (rawStep <= 0 || !Number.isFinite(rawStep)) return 1;
  const exp = Math.floor(Math.log10(rawStep));
  const pow = Math.pow(10, exp);
  const frac = rawStep / pow;

  let niceFrac = 10;
  if (frac <= 1) niceFrac = 1;
  else if (frac <= 1.5) niceFrac = 1.5;
  else if (frac <= 2) niceFrac = 2;
  else if (frac <= 2.5) niceFrac = 2.5;
  else if (frac <= 3) niceFrac = 3;
  else if (frac <= 4) niceFrac = 4;
  else if (frac <= 5) niceFrac = 5;
  else if (frac <= 6) niceFrac = 6;
  else if (frac <= 8) niceFrac = 8;

  return niceFrac * pow;
}

function computeNiceScale(minValue: number, maxValue: number): {
  domainMin: number;
  domainMax: number;
  ticks: number[];
} {
  const safeMin = Math.min(0, minValue);
  const safeMax = Math.max(0, maxValue);

  if (safeMin === 0 && safeMax === 0) {
    return { domainMin: 0, domainMax: 10, ticks: [0, 5, 10] };
  }

  const maxAbs = Math.max(Math.abs(safeMin), Math.abs(safeMax));
  const step = niceStep(maxAbs / 4);

  let domainMax = safeMax > 0 ? Math.ceil(safeMax / step) * step : 0;
  let domainMin = safeMin < 0 ? -Math.ceil(Math.abs(safeMin) / step) * step : 0;

  if (domainMax === domainMin) {
    domainMax = step;
  }

  const ticks: number[] = [];
  const count = Math.round((domainMax - domainMin) / step);
  const safeCount = Math.min(10, Math.max(1, count));
  for (let i = 0; i <= safeCount; i++) {
    const t = domainMin + i * step;
    ticks.push(Math.abs(t) < step * 1e-6 ? 0 : Number(t.toPrecision(12)));
  }
  if (!ticks.includes(0) && domainMin <= 0 && domainMax >= 0) {
    ticks.push(0);
    ticks.sort((a, b) => a - b);
  }

  return { domainMin, domainMax, ticks };
}

function resolveChartData(spec: ChartSpec): NormalizedChartData | null {
  if (!spec || !Array.isArray(spec.data) || spec.data.length === 0) {
    return null;
  }

  const totalRows = spec.data.length;
  const rows = spec.data.slice(0, MAX_GROUPS).filter(r => r && typeof r === 'object');
  if (rows.length === 0) return null;

  const allKeys: string[] = [];
  for (const row of rows) {
    for (const key of Object.keys(row)) {
      if (!allKeys.includes(key)) allKeys.push(key);
    }
  }

  let xField = '';
  if (spec.x && typeof spec.x.field === 'string' && spec.x.field.trim() !== '') {
    const declaredX = spec.x.field.trim();
    if (!rows.some(r => r[declaredX] !== undefined && r[declaredX] !== null && String(r[declaredX]).trim() !== '')) {
      return null;
    }
    xField = declaredX;
  } else {
    const firstStringKey = allKeys.find(k =>
      rows.some(r => typeof r[k] === 'string' && r[k].trim() !== '' && toFiniteNumber(r[k]) === null)
    );
    const anyStringKey = allKeys.find(k =>
      rows.some(r => typeof r[k] === 'string' && r[k].trim() !== '')
    );
    xField = firstStringKey || anyStringKey || allKeys[0] || '';
  }

  if (!xField) return null;

  let resolvedSeries: NormalizedSeries[] = [];
  if (Array.isArray(spec.series) && spec.series.length > 0) {
    resolvedSeries = spec.series
      .filter(s => s && typeof s.field === 'string' && s.field.trim() !== '')
      .filter(s => rows.some(r => toFiniteNumber(r[s.field]) !== null))
      .map((s, idx) => ({
        name: s.name || s.field,
        field: s.field,
        style: s.style === 'dashed' ? 'dashed' : 'solid',
        color: s.color || DEFAULT_PALETTE[idx % DEFAULT_PALETTE.length]
      }));
    if (resolvedSeries.length === 0) {
      return null;
    }
  } else {
    const firstNumberKey = allKeys.find(
      k => k !== xField && rows.some(r => toFiniteNumber(r[k]) !== null)
    );
    if (!firstNumberKey) return null;

    resolvedSeries = [
      {
        name: spec.y?.label || firstNumberKey,
        field: firstNumberKey,
        style: 'solid',
        color: DEFAULT_PALETTE[0]
      }
    ];
  }

  const yFormat = spec.y?.format === 'currency' || spec.y?.format === 'percent' ? spec.y.format : 'number';

  return {
    xField,
    rows,
    totalRows,
    series: resolvedSeries,
    yFormat
  };
}

function truncateLabel(text: string, maxChars: number): string {
  if (text.length <= maxChars) return text;
  if (maxChars <= 2) return text.slice(0, maxChars);
  return `${text.slice(0, maxChars - 1)}…`;
}

function formatFooterMetadata(spec: ChartSpec): { sourcesText: string; periodText: string } {
  const sourceLabels = (spec.sources || [])
    .map(s => s?.name || s?.title || '')
    .map(s => s.trim())
    .filter(Boolean);
  const sourcesText = Array.from(new Set(sourceLabels)).join(', ');

  let periodText = '';
  const filters = spec.filters || {};
  if (filters.start && filters.end_exclusive) {
    periodText = `${filters.start} đến trước ${filters.end_exclusive}`;
  } else if (filters.start && filters.end) {
    periodText = `${filters.start} đến ${filters.end}`;
  } else if (filters.start) {
    periodText = `từ ${filters.start}`;
  } else if (filters.period) {
    periodText = filters.period;
  }

  return { sourcesText, periodText };
}

export const ChartSpecView: React.FC<ChartSpecViewProps> = ({
  spec,
  showTitle = false,
  height = 240
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const [containerWidth, setContainerWidth] = useState<number>(() =>
    typeof window !== 'undefined' && window.innerWidth < 640 ? 296 : 520
  );
  const [activeIndex, setActiveIndex] = useState<number | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const updateWidth = () => {
      const measured = Math.floor(el.getBoundingClientRect().width);
      if (measured > 0) {
        setContainerWidth(Math.max(260, measured));
      }
    };

    updateWidth();

    if (typeof ResizeObserver !== 'undefined') {
      const observer = new ResizeObserver(entries => {
        for (const entry of entries) {
          const w = Math.floor(entry.contentRect.width);
          if (w > 0) setContainerWidth(Math.max(260, w));
        }
      });
      observer.observe(el);
      return () => observer.disconnect();
    }

    window.addEventListener('resize', updateWidth);
    return () => window.removeEventListener('resize', updateWidth);
  }, []);

  const normalized = useMemo(() => resolveChartData(spec), [spec]);
  const { sourcesText, periodText } = useMemo(() => formatFooterMetadata(spec), [spec]);

  if (!normalized) {
    return (
      <div className="bg-white dark:bg-slate-900/70 rounded-lg border border-slate-200 dark:border-slate-800 p-4 text-center space-y-2">
        {showTitle && spec?.title && (
          <h4 className="font-bold text-slate-900 dark:text-slate-100 text-xs text-left">{spec.title}</h4>
        )}
        <p className="text-xs text-slate-500 dark:text-slate-400 py-6">Không có dữ liệu để vẽ</p>
        {(sourcesText || periodText) && (
          <div className="text-[11px] text-slate-400 dark:text-slate-500 text-left border-t border-slate-100 dark:border-slate-800 pt-2">
            {sourcesText && <span>Nguồn: {sourcesText}</span>}
            {sourcesText && periodText && <span className="mx-1.5">•</span>}
            {periodText && <span>Kỳ: {periodText}</span>}
          </div>
        )}
      </div>
    );
  }

  const { xField, rows, totalRows, series, yFormat } = normalized;
  const chartType = spec.type === 'line' ? 'line' : 'bar';

  const allValues: number[] = [];
  for (const row of rows) {
    for (const s of series) {
      const val = toFiniteNumber(row[s.field]);
      if (val !== null) allValues.push(val);
    }
  }

  if (allValues.length === 0) {
    return (
      <div className="bg-white dark:bg-slate-900/70 rounded-lg border border-slate-200 dark:border-slate-800 p-4 text-center">
        <p className="text-xs text-slate-500 dark:text-slate-400 py-6">Không có dữ liệu để vẽ</p>
      </div>
    );
  }

  const minVal = Math.min(...allValues);
  const maxVal = Math.max(...allValues);
  const hasNegative = minVal < 0;
  const { domainMin, domainMax, ticks } = computeNiceScale(minVal, maxVal);

  const maxTickLabelLen = Math.max(
    ...ticks.map(t => formatAxisValue(t, yFormat).length),
    4
  );
  const prelimPlotW = Math.max(140, containerWidth - 74);
  const prelimSlotW = prelimPlotW / rows.length;
  const rawLabels = rows.map(r => String(r[xField] ?? ''));
  const maxRawLabelLen = Math.max(...rawLabels.map(l => l.length), 1);

  const shouldRotateX = rows.length > 6 || maxRawLabelLen * 6.2 > prelimSlotW - 6;
  const minMarginLeft = shouldRotateX && (rawLabels[0]?.length || 0) > 8 ? 64 : 54;
  const marginLeft = Math.min(86, Math.max(minMarginLeft, maxTickLabelLen * 6.4 + 12));
  const marginRight = containerWidth < 380 ? 14 : 20;
  const marginTop = 26;

  const plotWidth = Math.max(140, containerWidth - marginLeft - marginRight);
  const slotWidth = plotWidth / rows.length;

  const maxXLabelChars = shouldRotateX
    ? rows.length > 16
      ? 11
      : containerWidth >= 460 && rows.length <= 14
        ? 20
        : 15
    : Math.max(4, Math.floor((slotWidth - 4) / 6));
  const displayLabels = rawLabels.map(lbl => truncateLabel(lbl, maxXLabelChars));
  const longestDisplayLen = Math.max(...displayLabels.map(l => l.length), 1);

  const marginBottom = shouldRotateX
    ? Math.min(104, Math.max(54, Math.ceil(longestDisplayLen * 4.4) + 18))
    : 32;

  const extraNegativeSpace = hasNegative ? 18 : 0;
  const baseChartHeight = containerWidth < 360 ? Math.min(height, 170) : height;
  const svgHeight = Math.max(195, baseChartHeight + (shouldRotateX ? 28 : 0) + extraNegativeSpace);
  const plotHeight = Math.max(100, svgHeight - marginTop - marginBottom);
  const valueSpan = domainMax - domainMin || 1;

  const yPos = (v: number) => marginTop + ((domainMax - v) / valueSpan) * plotHeight;
  const yZero = yPos(0);

  const showPointValueLabels =
    series.length === 1 &&
    (chartType === 'line' ? rows.length <= 6 && slotWidth >= 40 : slotWidth >= 36 || rows.length <= 5);

  const activeRow = activeIndex !== null ? rows[activeIndex] : null;
  const activeAnchorX = activeIndex !== null ? marginLeft + (activeIndex + 0.5) * slotWidth : 0;

  return (
    <div
      ref={containerRef}
      className="relative w-full bg-white dark:bg-slate-900/70 rounded-lg border border-slate-200 dark:border-slate-800 p-2.5 sm:p-3 space-y-2 select-none"
      onMouseLeave={() => setActiveIndex(null)}
    >
      {showTitle && spec.title && (
        <h4 className="font-bold text-slate-900 dark:text-slate-100 text-xs">{spec.title}</h4>
      )}

      {(series.length > 1 || spec.y?.label) && (
        <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-600 dark:text-slate-300 px-1">
          <div className="flex flex-wrap items-center gap-3">
            {series.length > 1 &&
              series.map(s => (
                <span key={s.field} className="inline-flex items-center gap-1.5 font-medium">
                  {chartType === 'line' ? (
                    <svg width="16" height="8" viewBox="0 0 16 8" aria-hidden="true">
                      <line
                        x1="0"
                        y1="4"
                        x2="16"
                        y2="4"
                        stroke={s.color}
                        strokeWidth="2.5"
                        strokeDasharray={s.style === 'dashed' ? '4 2' : undefined}
                      />
                    </svg>
                  ) : (
                    <span
                      className="inline-block w-2.5 h-2.5 rounded-xs"
                      style={{ backgroundColor: s.color }}
                    />
                  )}
                  <span>{s.name}</span>
                </span>
              ))}
          </div>
          {spec.y?.label && (
            <span className="text-[10px] text-slate-400 dark:text-slate-500 ml-auto">
              {spec.y.label}
            </span>
          )}
        </div>
      )}

      <div className="relative w-full overflow-hidden">
        {activeRow && activeIndex !== null && (
          <div
            className="pointer-events-none absolute top-1 z-20 bg-slate-900/95 dark:bg-slate-950 text-white text-[11px] px-2.5 py-1.5 rounded-lg shadow-lg border border-slate-700/80 max-w-[240px]"
            style={{
              left: `${Math.min(
                Math.max(activeAnchorX, 70),
                Math.max(70, containerWidth - 70)
              )}px`,
              transform: 'translateX(-50%)'
            }}
          >
            <div className="font-bold text-slate-100 truncate">
              {String(activeRow[xField] ?? '')}
            </div>
            <div className="mt-0.5 space-y-0.5">
              {series.map(s => {
                const v = toFiniteNumber(activeRow[s.field]);
                if (v === null) return null;
                const dotColor = chartType === 'bar' && v < 0 ? NEGATIVE_BAR_COLOR : s.color;
                return (
                  <div key={s.field} className="flex items-center justify-between gap-2.5">
                    <span className="inline-flex items-center gap-1 text-slate-300">
                      <span
                        className="w-2 h-2 rounded-full flex-shrink-0"
                        style={{ backgroundColor: dotColor }}
                      />
                      <span>{s.name}:</span>
                    </span>
                    <span className="font-mono font-bold text-white whitespace-nowrap">
                      {formatTooltipValue(v, yFormat)}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        <svg
          width={containerWidth}
          height={svgHeight}
          viewBox={`0 0 ${containerWidth} ${svgHeight}`}
          className="block w-full h-auto overflow-visible"
          role="img"
          aria-label={spec.title || 'Biểu đồ dữ liệu'}
        >
          {/* Horizontal grid lines & Y axis labels */}
          {ticks.map((tick, idx) => {
            const y = yPos(tick);
            const isZero = tick === 0;
            return (
              <g key={`tick-${idx}`}>
                <line
                  x1={marginLeft}
                  y1={y}
                  x2={marginLeft + plotWidth}
                  y2={y}
                  className={
                    isZero
                      ? 'stroke-slate-400 dark:stroke-slate-500'
                      : 'stroke-slate-200 dark:stroke-slate-800'
                  }
                  strokeWidth={isZero ? 1.25 : 1}
                  strokeDasharray={isZero ? undefined : '3 3'}
                />
                <text
                  x={marginLeft - 7}
                  y={y + 3.5}
                  textAnchor="end"
                  className="fill-slate-500 dark:fill-slate-400 text-[10px] font-medium"
                >
                  {formatAxisValue(tick, yFormat)}
                </text>
              </g>
            );
          })}

          {/* Hover vertical guideline */}
          {activeIndex !== null && (
            <line
              x1={marginLeft + (activeIndex + 0.5) * slotWidth}
              y1={marginTop}
              x2={marginLeft + (activeIndex + 0.5) * slotWidth}
              y2={marginTop + plotHeight}
              className="stroke-blue-300 dark:stroke-blue-700"
              strokeWidth={1}
              strokeDasharray="3 3"
            />
          )}

          {/* Bar chart (also temporary fallback for pie) */}
          {chartType === 'bar' &&
            rows.map((row, rowIdx) => {
              const groupCenter = marginLeft + (rowIdx + 0.5) * slotWidth;
              const innerWidth = Math.min(slotWidth * 0.72, series.length * 36);
              const barGap = series.length > 1 ? 3 : 0;
              const barWidth = Math.max(
                6,
                (innerWidth - barGap * (series.length - 1)) / series.length
              );
              const startX =
                groupCenter - (barWidth * series.length + barGap * (series.length - 1)) / 2;

              return (
                <g key={`bar-group-${rowIdx}`}>
                  {series.map((s, sIdx) => {
                    const val = toFiniteNumber(row[s.field]);
                    if (val === null) return null;

                    const isNeg = val < 0;
                    const yTarget = yPos(val);
                    const rawHeight = Math.abs(yZero - yTarget);
                    const visualHeight = val === 0 ? 1 : Math.max(3, rawHeight);
                    const rectY = isNeg ? yZero : yZero - visualHeight;
                    const rectX = startX + sIdx * (barWidth + barGap);
                    const fill = isNeg ? NEGATIVE_BAR_COLOR : s.color;
                    const isActive = activeIndex === rowIdx;

                    return (
                      <g key={`${rowIdx}-${s.field}`}>
                        <rect
                          x={rectX}
                          y={rectY}
                          width={barWidth}
                          height={visualHeight}
                          rx={isNeg ? 2 : 3}
                          fill={fill}
                          opacity={activeIndex === null || isActive ? 0.92 : 0.6}
                          className="transition-opacity duration-150 cursor-pointer"
                        >
                          <title>
                            {`${rawLabels[rowIdx]} - ${s.name}: ${formatTooltipValue(val, yFormat)}`}
                          </title>
                        </rect>

                        {showPointValueLabels && (
                          <text
                            x={rectX + barWidth / 2}
                            y={isNeg ? rectY + visualHeight + 11 : rectY - 5}
                            textAnchor="middle"
                            className={`text-[9.5px] font-bold pointer-events-none ${
                              isNeg
                                ? 'fill-red-600 dark:fill-red-400'
                                : 'fill-slate-700 dark:fill-slate-200'
                            }`}
                          >
                            {formatAxisValue(val, yFormat)}
                          </text>
                        )}
                      </g>
                    );
                  })}
                </g>
              );
            })}

          {/* Line chart */}
          {chartType === 'line' &&
            series.map(s => {
              const points = rows
                .map((row, rowIdx) => {
                  const val = toFiniteNumber(row[s.field]);
                  if (val === null) return null;
                  return {
                    rowIdx,
                    val,
                    x: marginLeft + (rowIdx + 0.5) * slotWidth,
                    y: yPos(val)
                  };
                })
                .filter((p): p is { rowIdx: number; val: number; x: number; y: number } => p !== null);

              if (points.length === 0) return null;
              const polyPoints = points.map(p => `${p.x},${p.y}`).join(' ');

              return (
                <g key={`line-${s.field}`}>
                  {points.length > 1 && (
                    <polyline
                      fill="none"
                      stroke={s.color}
                      strokeWidth={2.5}
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeDasharray={s.style === 'dashed' ? '6 4' : undefined}
                      points={polyPoints}
                    />
                  )}

                  {points.map((p, idx) => {
                    const isActive = activeIndex === p.rowIdx;
                    const prev = idx > 0 ? points[idx - 1] : null;
                    const next = idx < points.length - 1 ? points[idx + 1] : null;
                    const isValley = Boolean(prev && next && prev.val > p.val && next.val > p.val);
                    const placeBelow = (p.y - 9 < marginTop - 6) || (isValley && p.y + 18 <= marginTop + plotHeight);
                    const labelY = placeBelow ? p.y + 16 : p.y - 9;

                    return (
                      <g key={`pt-${s.field}-${p.rowIdx}`}>
                        <circle
                          cx={p.x}
                          cy={p.y}
                          r={isActive ? 5.5 : 4}
                          fill={p.val < 0 ? NEGATIVE_BAR_COLOR : s.color}
                          stroke="#ffffff"
                          strokeWidth={1.75}
                          className="cursor-pointer transition-all duration-150"
                        >
                          <title>
                            {`${rawLabels[p.rowIdx]} - ${s.name}: ${formatTooltipValue(p.val, yFormat)}`}
                          </title>
                        </circle>

                        {showPointValueLabels && (
                          <text
                            x={p.x}
                            y={labelY}
                            textAnchor="middle"
                            className="fill-slate-700 dark:fill-slate-200 text-[10px] font-bold pointer-events-none"
                          >
                            {formatAxisValue(p.val, yFormat)}
                          </text>
                        )}
                      </g>
                    );
                  })}
                </g>
              );
            })}

          {/* X axis labels */}
          {rows.map((_, idx) => {
            const xCenter = marginLeft + (idx + 0.5) * slotWidth;
            const yLabelBase = marginTop + plotHeight + 14;
            return (
              <g key={`xlabel-${idx}`}>
                {shouldRotateX ? (
                  <text
                    x={xCenter}
                    y={yLabelBase}
                    textAnchor="end"
                    transform={`rotate(-35 ${xCenter} ${yLabelBase})`}
                    className="fill-slate-600 dark:fill-slate-400 text-[10px] font-medium cursor-default"
                  >
                    {displayLabels[idx]}
                    <title>{rawLabels[idx]}</title>
                  </text>
                ) : (
                  <text
                    x={xCenter}
                    y={yLabelBase}
                    textAnchor="middle"
                    className="fill-slate-600 dark:fill-slate-400 text-[10px] font-medium cursor-default"
                  >
                    {displayLabels[idx]}
                    <title>{rawLabels[idx]}</title>
                  </text>
                )}
              </g>
            );
          })}

          {/* Invisible interactive hit columns for smooth hover/tap */}
          {rows.map((_, idx) => (
            <rect
              key={`hit-${idx}`}
              x={marginLeft + idx * slotWidth}
              y={marginTop}
              width={slotWidth}
              height={plotHeight + marginBottom}
              fill="transparent"
              className="cursor-pointer"
              onMouseEnter={() => setActiveIndex(idx)}
              onClick={() => setActiveIndex(prev => (prev === idx ? null : idx))}
              onTouchStart={() => setActiveIndex(idx)}
            >
              <title>
                {`${rawLabels[idx]}: ${series
                  .map(s => {
                    const v = toFiniteNumber(rows[idx][s.field]);
                    return v !== null ? `${s.name} ${formatTooltipValue(v, yFormat)}` : '';
                  })
                  .filter(Boolean)
                  .join(' | ')}`}
              </title>
            </rect>
          ))}
        </svg>
      </div>

      {/* Sources & Period Footer */}
      {(sourcesText || periodText || totalRows > MAX_GROUPS) && (
        <div className="pt-1.5 border-t border-slate-100 dark:border-slate-800 flex flex-wrap items-center justify-between gap-x-3 gap-y-1 text-[10px] sm:text-[11px] text-slate-500 dark:text-slate-400">
          <div className="flex flex-wrap items-center gap-x-2.5 gap-y-0.5">
            {sourcesText && (
              <span>
                Nguồn: <strong className="font-semibold text-slate-600 dark:text-slate-300">{sourcesText}</strong>
              </span>
            )}
            {sourcesText && periodText && (
              <span className="hidden sm:inline" aria-hidden="true">•</span>
            )}
            {periodText && (
              <span>
                Kỳ: <strong className="font-semibold text-slate-600 dark:text-slate-300">{periodText}</strong>
              </span>
            )}
          </div>
          {totalRows > MAX_GROUPS && (
            <span className="text-amber-600 dark:text-amber-400">
              Hiển thị {MAX_GROUPS}/{totalRows} nhóm đầu
            </span>
          )}
        </div>
      )}
    </div>
  );
};
