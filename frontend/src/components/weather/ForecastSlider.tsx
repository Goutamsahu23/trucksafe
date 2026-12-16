
import {
    ChevronLeft,
    ChevronRight,
    Clock,
  } from 'lucide-react'
  
  import type {
    WeatherCorridorResponse,
  } from '../../types/api.types'
  
  import {
    formatUTCDateTime,
  } from '../../utils/datetime'
  
  import {
    getForecastFrame,
  } from '../../utils/heatmap'
  
  
  interface ForecastSliderProps {
    data: WeatherCorridorResponse
  
    selectedHour: number
  
    onHourChange: (hour: number) => void
  }
  
  
  export default function ForecastSlider({
    data,
  
    selectedHour,
  
    onHourChange,
  }: ForecastSliderProps) {
  
    const frame = getForecastFrame(
      data.frames,
      selectedHour,
    )
  
    const maxHour = data.forecast_hours
  
    const coverage = frame && data.point_count
      ? Math.round(
          frame.available_points
          / data.point_count
          * 100,
        )
      : 0
  
    return (
      <section
        className="
          rounded-xl border border-slate-200
          bg-white p-4 shadow-sm
        "
      >
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Clock
              size={18}
              className="text-slate-500"
            />
  
            <h3 className="font-semibold text-slate-900">
              Weather forecast
            </h3>
          </div>
  
          <span className="font-semibold text-blue-600">
            +{selectedHour}h
          </span>
        </div>
  
        <p className="mt-2 text-sm text-slate-500">
          {frame
            ? formatUTCDateTime(
                frame.forecast_time,
              )
            : 'Forecast unavailable'}
        </p>
  
        <div className="mt-4 flex items-center gap-3">
          <button
            type="button"
  
            aria-label="Previous forecast hour"
  
            disabled={selectedHour === 0}
  
            onClick={() =>
              onHourChange(
                Math.max(
                  0,
                  selectedHour - 1,
                ),
              )
            }
  
            className="
              rounded-lg border border-slate-200
              p-2 disabled:opacity-30
            "
          >
            <ChevronLeft size={18} />
          </button>
  
          <input
            type="range"
  
            aria-label="Forecast hour"
  
            min={0}
  
            max={maxHour}
  
            step={1}
  
            value={selectedHour}
  
            onChange={event =>
              onHourChange(
                Number(event.target.value),
              )
            }
  
            className="w-full accent-blue-600"
          />
  
          <button
            type="button"
  
            aria-label="Next forecast hour"
  
            disabled={selectedHour === maxHour}
  
            onClick={() =>
              onHourChange(
                Math.min(
                  maxHour,
                  selectedHour + 1,
                ),
              )
            }
  
            className="
              rounded-lg border border-slate-200
              p-2 disabled:opacity-30
            "
          >
            <ChevronRight size={18} />
          </button>
        </div>
  
        <div className="mt-2 flex justify-between text-xs text-slate-500">
          <span>0h</span>
  
          <span>12h</span>
  
          <span>24h</span>
  
          <span>36h</span>
  
          <span>48h</span>
        </div>
  
        <div className="mt-4 border-t border-slate-100 pt-3">
          <div className="flex justify-between text-xs">
            <span className="text-slate-500">
              Weather coverage
            </span>
  
            <span className="font-medium">
              {coverage}%
            </span>
          </div>
  
          <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-100">
            <div
              className={
                coverage === 100
                  ? 'h-full bg-green-500'
                  : 'h-full bg-amber-500'
              }
  
              style={{
                width: `${coverage}%`,
              }}
            />
          </div>
  
          {frame && frame.missing_points > 0 && (
            <p className="mt-2 text-xs text-amber-700">
              {frame.missing_points} sample points
              have unavailable forecasts.
            </p>
          )}
        </div>
  
        <p className="mt-3 text-xs text-slate-500">
          Forecast hours are relative to the
          selected departure time.
        </p>
      </section>
    )
  }
  