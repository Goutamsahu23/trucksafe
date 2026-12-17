
import {
  ChevronLeft,
  ChevronRight,
  Clock,
  TriangleAlert,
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

  const coverage =
    frame && data.point_count > 0
      ? Math.round(
          frame.available_points /
          data.point_count *
          100,
        )
      : 0


  function previousHour() {

    onHourChange(
      Math.max(
        0,
        selectedHour - 1,
      ),
    )
  }


  function nextHour() {

    onHourChange(
      Math.min(
        maxHour,
        selectedHour + 1,
      ),
    )
  }


  return (
    <section className="panel">

      {/* Header */}

      <div className="flex flex-wrap items-center justify-between gap-3">

        <div className="flex items-center gap-3">

          <div className="rounded-lg bg-blue-50 p-2">

            <Clock
              size={20}
              className="text-blue-600"
            />

          </div>

          <div>

            <h3 className="font-semibold text-slate-900">
              Weather forecast
            </h3>

            <p className="mt-1 text-xs text-slate-500">

              {frame
                ? formatUTCDateTime(
                    frame.forecast_time,
                  )
                : 'Forecast unavailable'}

            </p>

          </div>

        </div>

        <span className="rounded-lg bg-blue-50 px-3 py-2 text-lg font-bold text-blue-700">
          +{selectedHour}h
        </span>

      </div>


      {/* Timeline controls */}

      <div className="mt-5 flex items-center gap-3">

        <button
          type="button"

          aria-label="Previous forecast hour"

          disabled={selectedHour <= 0}

          onClick={previousHour}

          className="secondary-button"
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

          className="w-full cursor-pointer accent-blue-600"
        />


        <button
          type="button"

          aria-label="Next forecast hour"

          disabled={selectedHour >= maxHour}

          onClick={nextHour}

          className="secondary-button"
        >

          <ChevronRight size={18} />

        </button>

      </div>


      {/* Timeline labels */}

      <div className="mt-2 flex justify-between px-1 text-xs text-slate-500">

        {[0, 12, 24, 36, 48]
          .filter(hour => hour <= maxHour)
          .map(hour => (

            <button
              key={hour}

              type="button"

              onClick={() => onHourChange(hour)}

              className={
                selectedHour === hour
                  ? 'font-semibold text-blue-600'
                  : 'hover:text-blue-600'
              }
            >
              {hour}h
            </button>

          ))}

      </div>


      {/* Weather coverage */}

      <div className="mt-5 border-t border-slate-200 pt-4">

        <div className="flex items-center justify-between">

          <span className="text-sm text-slate-600">
            Weather coverage
          </span>

          <span className={
            coverage === 100
              ? 'text-sm font-semibold text-green-700'
              : 'text-sm font-semibold text-amber-700'
          }>
            {coverage}%
          </span>

        </div>


        <div
          role="progressbar"

          aria-label="Weather coverage"

          aria-valuemin={0}

          aria-valuemax={100}

          aria-valuenow={coverage}

          className="mt-2 h-2 overflow-hidden rounded-full bg-slate-100"
        >

          <div
            className={
              coverage === 100
                ? 'h-full rounded-full bg-green-500 transition-all'
                : 'h-full rounded-full bg-amber-500 transition-all'
            }

            style={{
              width: `${coverage}%`,
            }}
          />

        </div>


        {frame && (

          <div className="mt-3 flex flex-wrap justify-between gap-2 text-xs text-slate-500">

            <span>
              Available points:
              {' '}
              {frame.available_points}
              /{data.point_count}
            </span>

            <span>
              Missing points:
              {' '}
              {frame.missing_points}
            </span>

          </div>

        )}

      </div>


      {/* Missing weather warning */}

      {(!frame || frame.missing_points > 0) && (

        <div className="mt-4 flex items-start gap-2 rounded-lg bg-amber-50 p-3 text-xs text-amber-800">

          <TriangleAlert
            size={17}
            className="shrink-0"
          />

          <p>

            {!frame
              ? 'This forecast frame is unavailable.'
              : `${frame.missing_points} sample points have unavailable weather forecasts.`}

            {' '}
            Missing data must not be interpreted
            as low-risk conditions.

          </p>

        </div>

      )}


      {/* Information */}

      <p className="mt-4 text-xs leading-relaxed text-slate-500">

        Forecast hours are relative to your selected
        departure time. Changing the timeline updates
        the weather overlay, not the existing route
        recommendation.

      </p>

    </section>
  )
}
