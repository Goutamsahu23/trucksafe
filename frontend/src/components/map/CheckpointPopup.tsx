
import type {
    RiskCheckpoint,
  } from '../../types/api.types'
  
  import {
    RISK_COLORS,
    RISK_LABELS,
  } from '../../constants/risk'
  
  import {
    getWeatherDescription,
  } from '../../constants/weather'
  
  import {
    formatJourneyDateTime,
  } from '../../utils/datetime'
  
  interface CheckpointPopupProps {
    checkpoint: RiskCheckpoint
    routeName: string
    timezoneName: string
  }
  
  function formatValue(
    value: number | null,
    unit: string,
    digits = 1,
  ): string {
    return value === null
      ? 'Unavailable'
      : `${value.toFixed(digits)} ${unit}`
  }
  
  export default function CheckpointPopup({
    checkpoint,
    routeName,
    timezoneName,
  }: CheckpointPopupProps) {
    const { weather, risk } = checkpoint
  
    const fields = [
      {
        label: 'Wind',
        value: formatValue(
          weather.wind_speed_mph,
          'mph',
        ),
      },
      {
        label: 'Wind gusts',
        value: formatValue(
          weather.wind_gusts_mph,
          'mph',
        ),
      },
      {
        label: 'Rainfall',
        value: formatValue(
          weather.rainfall_inches_per_hour,
          'in/hr',
          3,
        ),
      },
      {
        label: 'Snowfall',
        value: formatValue(
          weather.snowfall_inches_per_hour,
          'in/hr',
          3,
        ),
      },
      {
        label: 'Temperature',
        value: formatValue(
          weather.temperature_fahrenheit,
          '°F',
        ),
      },
    ]
  
    return (
      <div className="w-[240px] text-slate-800">
  
        <div className="text-xs text-slate-500">
          {routeName}
        </div>
  
        <h3 className="mt-1 text-base font-semibold">
          {checkpoint.type === 'origin'
            ? 'Origin'
            : checkpoint.type === 'destination'
              ? 'Destination'
              : `Checkpoint ${checkpoint.index}`}
        </h3>
  
        <div className="mt-2 text-xs">
          {checkpoint.distance_miles.toFixed(1)} mi
          {' · '}
          {formatJourneyDateTime(
  checkpoint.eta,
  timezoneName,
)}

<p className="mt-1 text-xs text-slate-500">
  Timezone: {timezoneName}
</p>
        </div>
  
        <div className="mt-3 flex items-center gap-2">
          <span
            className="h-3 w-3 rounded-full"
            style={{
              backgroundColor: RISK_COLORS[risk.level],
            }}
          />
  
          <strong>
            {RISK_LABELS[risk.level]} risk
          </strong>
        </div>
  
        <div className="my-3 border-t border-slate-200" />
  
        <div className="text-xs font-medium">
          {getWeatherDescription(weather.weather_code)}
        </div>
  
        <dl className="mt-2 space-y-2 text-xs">
          {fields.map(field => (
            <div
              key={field.label}
              className="flex justify-between gap-3"
            >
              <dt className="text-slate-500">
                {field.label}
              </dt>
  
              <dd className="font-medium">
                {field.value}
              </dd>
            </div>
          ))}
        </dl>
  
        <div className="my-3 border-t border-slate-200" />
  
        <strong className="text-xs">
          Risk assessment
        </strong>
  
        <ul className="mt-2 list-disc space-y-1 pl-4 text-xs">
          {risk.reasons.map(reason => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
  
        {risk.warnings.length > 0 && (
          <div className="mt-3 rounded-md bg-amber-50 p-2 text-xs text-amber-800">
            {risk.warnings.map(warning => (
              <div key={warning}>
                {warning}
              </div>
            ))}
          </div>
        )}
  
      </div>
    )
  }
  