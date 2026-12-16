
import {
    RISK_COLORS,
    RISK_LABELS,
    RISK_ORDER,
  } from '../../constants/risk'
  
  
  export default function WeatherHeatmapLegend() {
  
    return (
      <div
        className="
          rounded-xl border border-slate-200
          bg-white p-3 shadow-sm
        "
      >
        <h4 className="mb-3 text-sm font-semibold">
          Weather risk
        </h4>
  
        <div className="space-y-2">
          {RISK_ORDER.map(level => (
            <div
              key={level}
              className="flex items-center gap-2"
            >
              <span
                className="h-3 w-3 rounded-full"
  
                style={{
                  backgroundColor:
                    RISK_COLORS[level],
                }}
              />
  
              <span className="text-xs text-slate-700">
                {RISK_LABELS[level]}
              </span>
            </div>
          ))}
        </div>
  
        <p className="mt-3 text-xs text-slate-500">
          Heatmap colors are approximate.
          Sample markers show exact risk levels.
        </p>
      </div>
    )
  }
  