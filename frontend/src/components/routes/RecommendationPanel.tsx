
import {
    ShieldCheck,
    TriangleAlert,
  } from 'lucide-react'
  
  import type {
    RouteAnalysisResponse,
  } from '../../types/api.types'
  
  import {
    getRecommendedRoute,
    formatTravelDuration,
  } from '../../utils/analysis'
  
  interface RecommendationPanelProps {
    analysis: RouteAnalysisResponse
  }
  
  function formatSigned(
    value: number | null,
    unit: string,
  ): string {
    if (value === null) {
      return 'Unavailable'
    }
  
    return `${value > 0 ? '+' : ''}${value.toFixed(1)} ${unit}`
  }
  
  export default function RecommendationPanel({
    analysis,
  }: RecommendationPanelProps) {
  
    const recommendation =
      analysis.recommendation
  
    const route =
      getRecommendedRoute(analysis)
  
    if (!route) {
      return (
        <section className="rounded-xl border border-red-200 bg-red-50 p-4">
          <div className="flex items-start gap-3">
            <TriangleAlert
              size={24}
              className="shrink-0 text-red-600"
            />
  
            <div>
              <h2 className="font-semibold text-red-900">
                No eligible route available
              </h2>
  
              <p className="mt-2 text-sm text-red-700">
                {recommendation.explanation}
              </p>
  
              <p className="mt-2 text-xs text-red-700">
                Consider changing your departure time
                and checking official weather advisories
                and road conditions.
              </p>
            </div>
          </div>
        </section>
      )
    }
  
    const comparison =
      recommendation.comparison_with_fastest
  
    const severeMiles =
      route.risk_summary.risk_miles.severe
  
    const highMiles =
      route.risk_summary.risk_miles.high
  
    return (
      <section className="panel">
  
        <div className="flex items-start gap-3">
  
          <div className="rounded-lg bg-green-100 p-2">
            <ShieldCheck
              size={24}
              className="text-green-700"
            />
          </div>
  
          <div>
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
              Recommended route
            </p>
  
            <h2 className="text-xl font-bold">
              {route.name}
            </h2>
  
            <p className="mt-2 text-sm text-slate-600">
              {recommendation.explanation}
            </p>
          </div>
  
        </div>
  
        <div className="mt-5 grid grid-cols-3 gap-3">
          <div>
            <p className="text-xs text-slate-500">
              Distance
            </p>
  
            <p className="text-lg font-semibold">
              {route.distance_miles.toFixed(1)} mi
            </p>
          </div>
  
          <div>
            <p className="text-xs text-slate-500">
              Duration
            </p>
  
            <p className="text-lg font-semibold">
              {route.duration_formatted}
            </p>
          </div>
  
          <div>
            <p className="text-xs text-slate-500">
              Average risk
            </p>
  
            <p className="text-lg font-semibold">
              {route.risk_summary.average_risk?.toFixed(2) ?? 'N/A'}
            </p>
          </div>
        </div>
  
        {comparison &&
          !comparison.same_as_fastest && (
            <div className="mt-5 border-t border-slate-200 pt-4">
  
              <h3 className="text-sm font-medium">
                Compared with the fastest route
              </h3>
  
              {!comparison.fastest_route_eligible && (
                <p className="mt-2 text-xs text-amber-700">
                  The fastest route was excluded by
                  our recommendation rules.
                </p>
              )}
  
              <div className="mt-3 grid grid-cols-2 gap-3">
  
                <div className="rounded-lg bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">
                    Additional travel time
                  </p>
  
                  <p className="mt-1 font-semibold">
                    {formatTravelDuration(
                      comparison.additional_duration_seconds,
                    )}
                  </p>
                </div>
  
                <div className="rounded-lg bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">
                    Severe miles saved
                  </p>
  
                  <p className="mt-1 font-semibold">
                    {formatSigned(
                      comparison.severe_miles_saved,
                      'mi',
                    )}
                  </p>
                </div>
  
                <div className="rounded-lg bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">
                    High-risk miles saved
                  </p>
  
                  <p className="mt-1 font-semibold">
                    {formatSigned(
                      comparison.high_miles_saved,
                      'mi',
                    )}
                  </p>
                </div>
  
                <div className="rounded-lg bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">
                    Additional distance
                  </p>
  
                  <p className="mt-1 font-semibold">
                    {formatSigned(
                      comparison.additional_distance_miles,
                      'mi',
                    )}
                  </p>
                </div>
  
              </div>
            </div>
          )}
  
        {(severeMiles > 0 || highMiles > 0) && (
          <div className="mt-4 flex gap-2 rounded-lg bg-amber-50 p-3 text-xs text-amber-800">
            <TriangleAlert size={18} className="shrink-0" />
  
            <p>
              The recommended route still contains
              {' '}{severeMiles.toFixed(1)} severe-risk miles
              and
              {' '}{highMiles.toFixed(1)} high-risk miles.
            </p>
          </div>
        )}
  
        <p className="mt-4 text-xs text-slate-500">
          Recommended under the configured risk model.
          This does not guarantee safe driving conditions.
        </p>
  
      </section>
    )
  }
  