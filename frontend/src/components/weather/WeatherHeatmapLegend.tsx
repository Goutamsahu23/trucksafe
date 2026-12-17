
import {
  Layers,
  Info,
} from 'lucide-react'

import {
  RISK_COLORS,
  RISK_LABELS,
  RISK_DESCRIPTIONS,
  RISK_ORDER,
} from '../../constants/risk'


export default function WeatherHeatmapLegend() {

  return (
    <section className="panel">

      <div className="mb-4 flex items-center gap-2">

        <Layers
          size={19}
          className="text-slate-500"
        />

        <h3 className="font-semibold text-slate-900">
          Weather risk legend
        </h3>

      </div>


      <div className="space-y-4">

        {RISK_ORDER.map(level => (

          <div
            key={level}

            className="flex items-start gap-3"
          >

            <span
              className="mt-1 h-3.5 w-3.5 shrink-0 rounded-full"

              style={{
                backgroundColor:
                  RISK_COLORS[level],
              }}
            />

            <div>

              <p className="text-sm font-medium text-slate-800">

                {RISK_LABELS[level]}

              </p>

              <p className="mt-0.5 text-xs leading-relaxed text-slate-500">

                {RISK_DESCRIPTIONS[level]}

              </p>

            </div>

          </div>

        ))}

      </div>


      <div className="mt-4 flex items-start gap-2 border-t border-slate-200 pt-4">

        <Info
          size={16}
          className="mt-0.5 shrink-0 text-slate-400"
        />

        <p className="text-xs leading-relaxed text-slate-500">

          Each corridor cell shows the risk at its
          nearest forecast sample. Individual
          sample markers show the calculated
          risk category.

          Unknown conditions should not be
          considered low risk.

        </p>

      </div>

    </section>
  )
}
