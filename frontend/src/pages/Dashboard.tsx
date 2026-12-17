
import { useState } from 'react'

import {
  CloudSun,
  LoaderCircle,
  Map,
  Layers,
  TriangleAlert,
  Truck,
} from 'lucide-react'

import Header from '../components/layout/Header'
import RoutePlannerForm from '../components/forms/RoutePlannerForm'
import RouteMap from '../components/map/RouteMap'
import RouteCard from '../components/routes/RouteCard'
import RecommendationPanel from '../components/routes/RecommendationPanel'
import ErrorMessage from '../components/common/ErrorMessage'
import ForecastSlider from '../components/weather/ForecastSlider'
import WeatherHeatmapLegend from '../components/weather/WeatherHeatmapLegend'

import {
  useRouteAnalysis,
} from '../hooks/useRouteAnalysis'

import {
  useWeatherCorridor,
} from '../hooks/useWeatherCorridor'

import {
  formatProcessingTime,
} from '../utils/analysis'

import {
  formatJourneyDateTime,
} from '../utils/datetime'

import {
  BROWSER_TIMEZONE,
  normalizeTimezone,
} from '../utils/departure'

import type {
  EvaluatedRoute,
  RouteAnalysisRequest,
} from '../types/api.types'


const EMPTY_ROUTES: EvaluatedRoute[] = []


export default function Dashboard() {

  // API mutations

  const analysisMutation = useRouteAnalysis()

  const corridorMutation = useWeatherCorridor()


  // Dashboard state


  const [selectedRouteId, setSelectedRouteId] =
    useState<string | null>(null)

  const [selectedHour, setSelectedHour] =
    useState(0)

  const [showHeatmap, setShowHeatmap] =
    useState(true)

  const [showAllCheckpoints, setShowAllCheckpoints] =
    useState(false)

  const [showRiskSegments, setShowRiskSegments] =
    useState(true)

  const [journeyTimezone, setJourneyTimezone] =
    useState(BROWSER_TIMEZONE)


  // API response data

  const analysis = analysisMutation.data

  const corridor = corridorMutation.data
  const forecastRetrievedFrom = corridor?.forecast_fetched_from
    ? formatJourneyDateTime(corridor.forecast_fetched_from, journeyTimezone)
    : null
  const forecastRetrievedTo = corridor?.forecast_fetched_to
    ? formatJourneyDateTime(corridor.forecast_fetched_to, journeyTimezone)
    : null

  const routes = analysis?.routes ?? EMPTY_ROUTES

  const busy =
    analysisMutation.isPending ||
    corridorMutation.isPending


  // Handle route analysis

  function handleAnalyze(
    payload: RouteAnalysisRequest,
    timezoneName: string,
  ) {

    if (busy) {
      return
    }

    // Clear the previous weather corridor.

    corridorMutation.reset()

    // Preserve the timezone associated with
    // the submitted journey.

    setJourneyTimezone(
      normalizeTimezone(timezoneName),
    )

    setSelectedRouteId(null)

    setSelectedHour(0)

    analysisMutation.mutate(
      payload,
      {
        onSuccess: result => {

          const selected =
            result.routes.find(
              route =>
                route.id === result.recommended_route_id,
            ) ?? result.routes[0]

          setSelectedRouteId(
            selected?.id ?? null,
          )
        },
      },
    )
  }


  // Load weather corridor

  function handleLoadCorridor() {

    if (
      !analysis ||
      busy
    ) {
      return
    }

    const payload = { snapshot: analysis.corridor_snapshot }

    setSelectedHour(0)

    setShowHeatmap(true)

    corridorMutation.mutate(payload)
  }


  return (
    <div className="min-h-screen">

      <Header />

      <main className="mx-auto max-w-[1800px] px-4 py-6 lg:px-6">

        {/* Dashboard heading */}

        <div className="mb-6">

          <h2 className="text-2xl font-bold tracking-tight">
            Route planning dashboard
          </h2>

          <p className="mt-1 text-sm text-slate-500">
            Compare truck routes using forecasted
            weather, cargo weight and travel time.
          </p>

        </div>


        <div className="grid items-start gap-5 lg:grid-cols-[340px_minmax(0,1fr)] xl:grid-cols-[370px_minmax(0,1fr)]">

          {/* Left sidebar */}

          <aside className="space-y-4">

            <RoutePlannerForm
              onAnalyze={handleAnalyze}
              isPending={analysisMutation.isPending}
              disabled={corridorMutation.isPending}
            />

            <WeatherHeatmapLegend />


            {/* Analysis information */}

            {analysis && (
              <section className="panel">

                <h3 className="font-semibold">
                  Analysis information
                </h3>

                <dl className="mt-3 space-y-3 text-sm">

                  <div className="flex justify-between">
                    <dt className="text-slate-500">
                      Routes found
                    </dt>

                    <dd>
                      {analysis.route_count}
                    </dd>
                  </div>


                  <div className="flex justify-between">
                    <dt className="text-slate-500">
                      Eligible routes
                    </dt>

                    <dd>
                      {analysis.eligible_route_count}
                    </dd>
                  </div>


                  <div className="flex justify-between">
                    <dt className="text-slate-500">
                      Cargo weight
                    </dt>

                    <dd>
                      {analysis.load_weight_lbs.toLocaleString()}
                      {' lbs'}
                    </dd>
                  </div>


                  <div className="flex justify-between">
                    <dt className="text-slate-500">
                      Sampling interval
                    </dt>

                    <dd>
                      {analysis.checkpoint_interval_miles} mi
                    </dd>
                  </div>


                  {/* Selected journey timezone */}

                  <div className="flex justify-between gap-2">
                    <dt className="text-slate-500">
                      Journey timezone
                    </dt>

                    <dd className="text-right font-medium">
                      {journeyTimezone}
                    </dd>
                  </div>


                  <div className="flex justify-between">
                    <dt className="text-slate-500">
                      Processing time
                    </dt>

                    <dd>
                      {formatProcessingTime(
                        analysis.metadata.processing_time_ms,
                      )}
                    </dd>
                  </div>


                  <div className="border-t border-slate-100 pt-3">

                    <dt className="text-xs text-slate-500">
                      Analysis generated at
                    </dt>

                    <dd className="mt-1 text-xs font-medium">
                      {formatJourneyDateTime(
                        analysis.metadata.generated_at,
                        journeyTimezone,
                      )}
                    </dd>

                  </div>

                </dl>

              </section>
            )}

          </aside>


          {/* Main dashboard */}

          <div className="min-w-0 space-y-5">


            {/* Analysis error */}

            {analysisMutation.isError && (
              <ErrorMessage
                error={analysisMutation.error}
                title="Route analysis failed"
              />
            )}


            {/* Analysis loading state */}

            {analysisMutation.isPending && (
              <section
                role="status"
                className="panel"
              >

                <div className="flex items-center gap-3">

                  <LoaderCircle
                    size={24}
                    className="animate-spin text-blue-600"
                  />

                  <div>

                    <h3 className="font-semibold">
                      Analyzing your journey
                    </h3>

                    <p className="mt-1 text-sm text-slate-500">
                      Generating truck routes, retrieving
                      forecasts and evaluating weather risks.
                    </p>

                  </div>

                </div>

              </section>
            )}


            {/* Interactive route map */}

            <section className="panel">

              <div className="mb-4 flex flex-wrap items-center justify-between gap-3">

                <div className="flex items-center gap-2">

                  <Map
                    size={20}
                    className="text-blue-600"
                  />

                  <h2 className="font-semibold">
                    Route map
                  </h2>

                </div>


                {/* Load / toggle weather heatmap */}

                {analysis && (
                  <button
                    type="button"

                    disabled={busy}

                    onClick={
                      corridor
                        ? () => setShowHeatmap(
                            previous => !previous,
                          )
                        : handleLoadCorridor
                    }

                    className="secondary-button"
                  >

                    {corridorMutation.isPending ? (

                      <LoaderCircle
                        size={16}
                        className="animate-spin"
                      />

                    ) : (

                      <CloudSun size={16} />

                    )}

                    {corridorMutation.isPending
                      ? 'Loading weather...'
                      : corridor
                        ? showHeatmap
                          ? 'Hide heatmap'
                          : 'Show heatmap'
                        : 'Load weather heatmap'}

                  </button>
                )}

              </div>


              {/* Submitted journey information */}

              {analysis && (
                <div className="mb-4 rounded-lg bg-slate-50 p-3">

                  <div className="text-sm font-medium">

                    {analysis.origin.label ??
                      'Selected origin'}

                    {' → '}

                    {analysis.destination.label ??
                      'Selected destination'}

                  </div>


                  {/* Departure in selected timezone */}

                  <p className="mt-1 text-xs text-slate-500">

                    Departure:
                    {' '}

                    {formatJourneyDateTime(
                      analysis.departure_time,
                      journeyTimezone,
                    )}

                  </p>


                  <p className="mt-1 text-xs text-slate-500">
                    Timezone: {journeyTimezone}
                  </p>

                </div>
              )}


              {/* Route map with journey timezone */}

              <RouteMap
  routes={routes}
  selectedRouteId={selectedRouteId}
  onRouteSelect={setSelectedRouteId}
  corridor={corridor}
  selectedHour={selectedHour}
  showHeatmap={showHeatmap}
  showAllCheckpoints={showAllCheckpoints}
  showRiskSegments={showRiskSegments}
  timezoneName={journeyTimezone}
/>


              {/* Map layer controls */}

              {analysis && (
                <div className="mt-4 flex flex-wrap items-center gap-4 text-sm text-slate-600">

                  <Layers size={17} />


                  <label className="flex items-center gap-2">

                    <input
                      type="checkbox"

                      checked={showRiskSegments}

                      onChange={event =>
                        setShowRiskSegments(
                          event.target.checked,
                        )
                      }

                      className="accent-blue-600"
                    />

                    Risk-colored roads

                  </label>


                  <label className="flex items-center gap-2">

                    <input
                      type="checkbox"

                      checked={showAllCheckpoints}

                      onChange={event =>
                        setShowAllCheckpoints(
                          event.target.checked,
                        )
                      }

                      className="accent-blue-600"
                    />

                    All route checkpoints

                  </label>

                </div>
              )}

            </section>


            {/* Weather corridor error */}

            {corridorMutation.isError && (
              <ErrorMessage
                error={corridorMutation.error}

                title="Weather heatmap unavailable"

                onRetry={handleLoadCorridor}
              />
            )}


            {/* Weather forecast timeline */}

            {corridor && showHeatmap && (
              <>

<ForecastSlider
  data={corridor}
  selectedHour={selectedHour}
  onHourChange={setSelectedHour}
  timezoneName={journeyTimezone}
/>


                {/* Corridor information */}

                <div className="flex flex-wrap gap-4 text-xs text-slate-500">

                  <span>
                    Sample points: {corridor.point_count}
                  </span>

                  <span>
                    Corridor buffer:
                    {' '}{corridor.buffer_miles} mi
                  </span>

                  {forecastRetrievedFrom && (
                    <span>
                      Forecast retrieved {forecastRetrievedFrom}
                      {forecastRetrievedTo && forecastRetrievedFrom !== forecastRetrievedTo &&
                        ' to ' + forecastRetrievedTo}
                    </span>
                  )}

                  <span>
                    Grid spacing:
                    {' '}{corridor.grid_spacing_miles} mi
                  </span>

                </div>


                {/* Corridor warnings */}

                {corridor.warnings.length > 0 && (
                  <details className="panel text-xs text-slate-600">

                    <summary className="cursor-pointer font-medium">
                      Weather corridor notes
                    </summary>

                    <ul className="mt-3 list-disc space-y-1 pl-4">

                      {corridor.warnings.map(warning => (
                        <li key={warning}>
                          {warning}
                        </li>
                      ))}

                    </ul>

                  </details>
                )}

              </>
            )}


            {/* Recommended route */}

            {analysis && (
              <RecommendationPanel
                analysis={analysis}
              />
            )}


            {/* Route comparison */}

            {analysis && (
              <section>

                <div className="mb-3 flex items-center justify-between">

                  <h2 className="text-lg font-semibold">
                    Compare routes
                  </h2>

                  <span className="text-sm text-slate-500">
                    {analysis.route_count} available
                  </span>

                </div>


                <div className="grid gap-4 xl:grid-cols-2 2xl:grid-cols-3">

                  {routes.map(route => (

<RouteCard
  key={route.id}
  route={route}
  selected={route.id === selectedRouteId}
  onSelect={() => setSelectedRouteId(route.id)}
  timezoneName={journeyTimezone}
/>

                  ))}

                </div>

              </section>
            )}


            {/* Analysis warnings */}

            {analysis &&
              analysis.warnings.length > 0 && (

                <section className="rounded-xl border border-amber-200 bg-amber-50 p-4">

                  <div className="flex items-center gap-2 text-amber-900">

                    <TriangleAlert size={18} />

                    <h3 className="font-semibold">
                      Analysis warnings
                    </h3>

                  </div>


                  <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-amber-800">

                    {analysis.warnings.map(warning => (

                      <li key={warning}>
                        {warning}
                      </li>

                    ))}

                  </ul>

                </section>

              )}


            {/* Empty state */}

            {!analysis &&
              !analysisMutation.isPending &&
              !analysisMutation.isError && (

                <section className="panel py-10 text-center">

                  <Truck
                    size={36}
                    className="mx-auto text-slate-400"
                  />

                  <h3 className="mt-4 font-semibold">
                    Ready to plan your journey?
                  </h3>

                  <p className="mx-auto mt-2 max-w-md text-sm text-slate-500">
                    Select your origin, destination,
                    departure time and cargo weight to
                    compare available truck routes.
                  </p>

                </section>

              )}

          </div>

        </div>


        {/* Footer */}

        <footer className="mt-8 border-t border-slate-200 pt-4 text-center text-xs text-slate-500">

          TruckSafe is a forecast-based planning tool.
          Always follow official road restrictions,
          weather advisories and professional driving
          guidance.

        </footer>

      </main>

    </div>
  )
}
