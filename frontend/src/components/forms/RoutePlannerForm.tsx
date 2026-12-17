
import {
    Controller,
    useForm,
  } from 'react-hook-form'
  
  import {
    zodResolver,
  } from '@hookform/resolvers/zod'
  
  import {
    Route,
    LoaderCircle,
  } from 'lucide-react'
  
  import LocationAutocomplete from './LocationAutocomplete'
  
  import {
    routeFormSchema,
    type RouteFormValues,
  } from '../../schemas/route.schema'
  
  import {
    BROWSER_TIMEZONE,
    DEPARTURE_TIMEZONES,
    getDefaultDeparture,
    resolveDeparture,
  } from '../../utils/departure'
  
  import type {
    RouteAnalysisRequest,
    CheckpointInterval,
  } from '../../types/api.types'
  
  interface RoutePlannerFormProps {
    onAnalyze: (
      payload: RouteAnalysisRequest,
      timezoneName: string,
    ) => void
  
    isPending: boolean
  
    disabled?: boolean
  }
  
  export default function RoutePlannerForm({
    onAnalyze,
    isPending,
    disabled = false,
  }: RoutePlannerFormProps) {
  
    const {
      control,
      register,
      handleSubmit,
      formState: { errors },
    } = useForm<RouteFormValues>({
      resolver: zodResolver(routeFormSchema),
  
      defaultValues: {
        origin: null,
        destination: null,
  
        departureLocal: getDefaultDeparture(),
  
        timezone: BROWSER_TIMEZONE,
  
        loadWeight: 20000,
  
        checkpointInterval: 25,
      },
    })
  
    function submit(values: RouteFormValues) {
      if (!values.origin || !values.destination) {
        return
      }
  
      const payload: RouteAnalysisRequest = {
        origin: values.origin,
  
        destination: values.destination,
  
        departure_time: resolveDeparture(
          values.departureLocal,
          values.timezone,
        ),
  
        load_weight_lbs: values.loadWeight,
  
        checkpoint_interval_miles:
          values.checkpointInterval,
      }
  
      onAnalyze(
        payload,
        values.timezone,
      )
    }
  
    return (
      <section className="panel">
  
        <div className="mb-5 flex items-center gap-2">
          <Route
            size={20}
            className="text-blue-600"
          />
  
          <h2 className="text-lg font-semibold">
            Plan your journey
          </h2>
        </div>
  
        <form onSubmit={handleSubmit(submit)} noValidate>
  
          <fieldset
            disabled={isPending || disabled}
            className="space-y-5 disabled:opacity-70"
          >
  
            <Controller
              name="origin"
              control={control}
              render={({ field }) => (
                <LocationAutocomplete
                  id="origin"
                  label="Origin"
                  placeholder="Search starting location"
                  value={field.value}
                  onChange={field.onChange}
                  error={errors.origin?.message}
                />
              )}
            />
  
            <Controller
              name="destination"
              control={control}
              render={({ field }) => (
                <LocationAutocomplete
                  id="destination"
                  label="Destination"
                  placeholder="Search destination"
                  value={field.value}
                  onChange={field.onChange}
                  error={errors.destination?.message}
                />
              )}
            />
  
            <div>
              <label
                htmlFor="departure"
                className="field-label"
              >
                Departure date and time
              </label>
  
              <input
                id="departure"
                type="datetime-local"
                className="field-input"
                {...register('departureLocal')}
              />
  
              {errors.departureLocal && (
                <p className="field-error">
                  {errors.departureLocal.message}
                </p>
              )}
            </div>
  
            <div>
              <label
                htmlFor="timezone"
                className="field-label"
              >
                Departure timezone
              </label>
  
              <select
                id="timezone"
                className="field-input"
                {...register('timezone')}
              >
                {DEPARTURE_TIMEZONES.map(zone => (
                  <option key={zone} value={zone}>
                    {zone.replaceAll('_', ' ')}
                  </option>
                ))}
              </select>
  
              <p className="mt-1 text-xs text-slate-500">
                Select the local timezone of your origin.
              </p>
            </div>
  
            <div>
              <label
                htmlFor="load-weight"
                className="field-label"
              >
                Cargo weight (lbs)
              </label>
  
              <input
                id="load-weight"
                type="number"
                min={0}
                step="any"
                placeholder="Enter load weight"
                className="field-input"
                {...register('loadWeight', {
                  valueAsNumber: true,
                })}
              />
  
              <p className="mt-1 text-xs text-slate-500">
                Cargo weight, not gross vehicle weight.
              </p>
  
              {errors.loadWeight && (
                <p className="field-error">
                  {errors.loadWeight.message}
                </p>
              )}
            </div>
  
            <div>
              <span className="field-label">
                Checkpoint interval
              </span>
  
              <Controller
                name="checkpointInterval"
                control={control}
                render={({ field }) => (
                  <div className="grid grid-cols-3 gap-2">
                    {([10, 25, 50] as CheckpointInterval[])
                      .map(interval => (
                        <button
                          key={interval}
                          type="button"
                          aria-pressed={
                            field.value === interval
                          }
                          onClick={() =>
                            field.onChange(interval)
                          }
                          className={
                            field.value === interval
                              ? 'rounded-lg border border-blue-500 bg-blue-50 p-2.5 text-sm font-semibold text-blue-700'
                              : 'secondary-button'
                          }
                        >
                          {interval} mi
                        </button>
                      ))}
                  </div>
                )}
              />
  
              <p className="mt-2 text-xs text-slate-500">
                Smaller intervals provide more detailed
                sampling but require more weather data.
              </p>
            </div>
  
          </fieldset>
  
          <button
            type="submit"
            disabled={isPending || disabled}
            className="primary-button mt-6 w-full"
          >
            {isPending ? (
              <LoaderCircle
                size={18}
                className="animate-spin"
              />
            ) : (
              <Route size={18} />
            )}
  
            {isPending
              ? 'Analyzing routes...'
              : 'Analyze routes'}
          </button>
  
        </form>
  
      </section>
    )
  }
  