"use client";

import { useEffect, useRef } from "react";
import {
  AreaSeries,
  CandlestickSeries,
  ColorType,
  HistogramSeries,
  LineSeries,
  createChart,
} from "lightweight-charts";

export interface OHLCBar {
  date: string | number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume?: number;
}

export interface IndicatorPoint {
  date: string | number;
  sma?: number | null;
  ema?: number | null;
  bb_upper?: number | null;
  bb_lower?: number | null;
}

interface TradingChartProps {
  bars: OHLCBar[];
  chartType?: "candlestick" | "line" | "area";
  indicators?: IndicatorPoint[];
  showSMA?: boolean;
  showEMA?: boolean;
  showBB?: boolean;
  showVolume?: boolean;
}

export default function TradingChart({
  bars,
  chartType = "candlestick",
  indicators = [],
  showSMA = false,
  showEMA = false,
  showBB = false,
  showVolume = true,
}: TradingChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!containerRef.current || !bars.length) return;

    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: "#0f172a" },
        textColor: "#94a3b8",
      },
      grid: {
        vertLines: { color: "#1e293b" },
        horzLines: { color: "#1e293b" },
      },
      width: containerRef.current.clientWidth,
      height: 380,
    });

    if (chartType === "candlestick") {
      const s = chart.addSeries(CandlestickSeries, {
        upColor: "#10b981",
        downColor: "#ef4444",
        borderVisible: false,
        wickUpColor: "#10b981",
        wickDownColor: "#ef4444",
      });
      s.setData(bars.map((b) => ({ time: b.date as any, open: b.open, high: b.high, low: b.low, close: b.close })));
    } else if (chartType === "line") {
      const s = chart.addSeries(LineSeries, { color: "#10b981", lineWidth: 2 });
      s.setData(bars.map((b) => ({ time: b.date as any, value: b.close })));
    } else {
      const s = chart.addSeries(AreaSeries, {
        lineColor: "#10b981",
        topColor: "rgba(16, 185, 129, 0.35)",
        bottomColor: "rgba(16, 185, 129, 0.02)",
      });
      s.setData(bars.map((b) => ({ time: b.date as any, value: b.close })));
    }

    if (showVolume) {
      const volSeries = chart.addSeries(HistogramSeries, {
        color: "#334155",
        priceFormat: { type: "volume" },
        priceScaleId: "",
      });
      volSeries.priceScale().applyOptions({ scaleMargins: { top: 0.8, bottom: 0 } });
      volSeries.setData(
        bars.map((b) => ({
          time: b.date as any,
          value: b.volume || 0,
          color: b.close >= b.open ? "rgba(16,185,129,0.35)" : "rgba(239,68,68,0.35)",
        }))
      );
    }

    if (indicators.length) {
      if (showSMA) {
        const smaS = chart.addSeries(LineSeries, { color: "#f59e0b", lineWidth: 1 });
        smaS.setData(indicators.filter((p) => p.sma != null).map((p) => ({ time: p.date as any, value: p.sma! })));
      }
      if (showEMA) {
        const emaS = chart.addSeries(LineSeries, { color: "#3b82f6", lineWidth: 1 });
        emaS.setData(indicators.filter((p) => p.ema != null).map((p) => ({ time: p.date as any, value: p.ema! })));
      }
      if (showBB) {
        const upperS = chart.addSeries(LineSeries, { color: "#8b5cf6", lineWidth: 1 });
        const lowerS = chart.addSeries(LineSeries, { color: "#8b5cf6", lineWidth: 1 });
        upperS.setData(indicators.filter((p) => p.bb_upper != null).map((p) => ({ time: p.date as any, value: p.bb_upper! })));
        lowerS.setData(indicators.filter((p) => p.bb_lower != null).map((p) => ({ time: p.date as any, value: p.bb_lower! })));
      }
    }

    chart.timeScale().fitContent();

    const handleResize = () => {
      if (containerRef.current) {
        chart.applyOptions({ width: containerRef.current.clientWidth });
      }
    };
    window.addEventListener("resize", handleResize);

    return () => {
      window.removeEventListener("resize", handleResize);
      chart.remove();
    };
  }, [bars, chartType, indicators, showSMA, showEMA, showBB, showVolume]);

  return <div ref={containerRef} className="w-full rounded-lg overflow-hidden border border-slate-800" />;
}
