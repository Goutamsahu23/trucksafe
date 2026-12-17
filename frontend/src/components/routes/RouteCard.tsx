
import {
    Clock,
    Route,
    ShieldAlert,
    MapPin,
  } from 'lucide-react'
  
  import type {
    EvaluatedRoute,
  } from '../../types/api.types'
  
  import {
    RISK_COLORS,
    RISK_LABELS,
    RISK_ORDER,
  } from '../../constants/risk'
  
  import {
    formatJourneyDateTime,
  } from '../../utils/datetime'
  
  
  interface RouteCardProps {
    route: EvaluatedRoute
    selected: boolean
    onSelect: () => void
    timezoneName: string
  }
  
  
  export default function RouteCard({
    route,
    selected,
    onSelect,
    timezoneName,
  }: RouteCardProps) {
  
    const summary = route.risk_summary
  
    const recommendation = route.recommendation
  
    return (
      <article className={
        selected
          ? 'panel border-blue-500 ring-1 ring-blue-200'
          : 'panel'
      }>
  
        {/* Route heading and badges */}
  
        <div className="flex flex-wrap items-center justify-between gap-2">
  
          <h3 className="font-semibold">
            {route.name}
          </h3>
  
          <div className="flex flex-wrap gap-2 text-xs">
  
            {recommendation.is_recommended && (
              <span className="rounded-full bg-green-100 px-2.5 py-1 font-semibold text-green-800">
                Recommended
              </span>
            )}
  
            {recommendation.is_fastest && (
              <span className="rounded-full bg-blue-50 px-2.5 py-1 text-blue-700">
                Fastest
              </span>
            )}
  
            {!recommendation.eligible ? (
              <span className="rounded-full bg-red-100 px-2.5 py-1 font-medium text-red-700">
                Excluded
              </span>
            ) : (
              <span className="rounded-full bg-slate-100 px-2.5 py-1 text-slate-600">
                Rank {recommendation.rank}
              </span>
            )}
  
          </div>
  
        </div>
  
  
        {/* Route summary */}
  
        <div className="mt-4 grid grid-cols-3 gap-2">
  
          <div>
  
            <Route
              size={16}
              className="text-slate-400"
            />
  
            <p className="mt-1 text-xs text-slate-500">
              Distance
            </p>
  
            <p className="font-semibold">
              {route.distance_miles.toFixed(1)} mi
            </p>
  
          </div>
  
  
          <div>
  
            <Clock
              size={16}
              className="text-slate-400"
            />
  
            <p className="mt-1 text-xs text-slate-500">
              Travel time
            </p>
  
            <p className="font-semibold">
              {route.duration_formatted}
            </p>
  
          </div>
  
  
          <div>
  
            <ShieldAlert
              size={16}
              className="text-slate-400"
            />
  
            <p className="mt-1 text-xs text-slate-500">
              Average risk
            </p>
  
            <p className="font-semibold">
              {summary.average_risk === null
                ? 'Unknown'
                : `${summary.average_risk.toFixed(2)}/4`}
            </p>
  
          </div>
  
        </div>
  
  
        {/* Risk distribution */}
  
        <div className="mt-4 border-t border-slate-100 pt-3">
  
          <h4 className="text-sm font-medium">
            Risk distribution
          </h4>
  
          <div
            className="mt-2 flex h-3 overflow-hidden rounded-full bg-slate-100"
            aria-label="Route risk distribution"
          >
  
            {RISK_ORDER.map(level => (
              <div
                key={level}
  
                title={`${RISK_LABELS[level]}: ${summary.risk_percentages[level].toFixed(1)}%`}
  
                style={{
                  width: `${summary.risk_percentages[level]}%`,
  
                  backgroundColor:
                    RISK_COLORS[level],
                }}
              />
            ))}
  
          </div>
  
  
          <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
  
            {RISK_ORDER.map(level => (
              <div
                key={level}
                className="flex items-center gap-2"
              >
  
                <span
                  className="h-2.5 w-2.5 shrink-0 rounded-full"
  
                  style={{
                    backgroundColor:
                      RISK_COLORS[level],
                  }}
                />
  
                <span className="text-slate-600">
                  {RISK_LABELS[level]}
                </span>
  
                <span className="ml-auto font-medium">
                  {summary.risk_miles[level].toFixed(1)} mi
                </span>
  
              </div>
            ))}
  
          </div>
  
        </div>
  
  
        {/* Journey details */}
  
        <div className="mt-4 space-y-2 border-t border-slate-100 pt-3 text-xs">
  
          {/* Departure in selected timezone */}
  
          <div className="flex justify-between gap-2">
  
            <span className="text-slate-500">
              Departure
            </span>
  
            <span className="text-right font-medium">
  
              {formatJourneyDateTime(
                route.departure_time,
                timezoneName,
              )}
  
            </span>
  
          </div>
  
  
          {/* Estimated arrival in selected timezone */}
  
          <div className="flex justify-between gap-2">
  
            <span className="text-slate-500">
              Estimated arrival
            </span>
  
            <span className="text-right font-medium">
  
              {formatJourneyDateTime(
                route.arrival_time,
                timezoneName,
              )}
  
            </span>
  
          </div>
  
  
          {/* Selected journey timezone */}
  
          <div className="flex justify-between gap-2">
  
            <span className="text-slate-500">
              Timezone
            </span>
  
            <span className="text-right font-medium">
              {timezoneName}
            </span>
  
          </div>
  
  
          {/* Checkpoint count */}
  
          <div className="flex justify-between">
  
            <span className="text-slate-500">
              Checkpoints
            </span>
  
            <span>
              {route.checkpoint_count}
            </span>
  
          </div>
  
  
          {/* Weather coverage */}
  
          <div className="flex justify-between">
  
            <span className="text-slate-500">
              Weather coverage
            </span>
  
            <span className={
              route.weather_coverage.complete
                ? 'text-green-700'
                : 'text-amber-700'
            }>
              {route.weather_coverage.coverage_percentage}%
            </span>
  
          </div>
  
        </div>
  
  
        {/* Route exclusion reasons */}
  
        {recommendation.exclusion_reasons.length > 0 && (
          <div className="mt-3 rounded-lg bg-red-50 p-3 text-xs text-red-700">
  
            {recommendation.exclusion_reasons.map(reason => (
              <p key={reason}>
                {reason}
              </p>
            ))}
  
          </div>
        )}
  
  
        {/* Route selection button */}
  
        <button
          type="button"
  
          onClick={onSelect}
  
          aria-pressed={selected}
  
          className="secondary-button mt-4 w-full"
        >
  
          <MapPin size={15} />
  
          {selected
            ? 'Selected on map'
            : 'View on map'}
  
        </button>
  
      </article>
    )
  }
  