
import {
    Truck,
    Server,
    Database,
    RefreshCw,
    CheckCircle2,
    XCircle,
    LoaderCircle,
  } from 'lucide-react'
  
  import { useHealth } from '../hooks/useHealth'
  
  export default function Dashboard() {
    const {
      data,
      isPending,
      isError,
      isFetching,
      refetch,
    } = useHealth()
  
    const isHealthy =
      !isError && data?.status === 'healthy'
  
    const databaseConnected =
      isHealthy && data?.database === 'connected'
  
    return (
      <div className="min-h-screen bg-slate-50">
  
        <header className="border-b bg-white">
          <div className="mx-auto flex max-w-6xl items-center gap-3 px-6 py-5">
            <div className="rounded-xl bg-blue-600 p-3 text-white">
              <Truck size={26} />
            </div>
  
            <div>
              <h1 className="text-xl font-bold">
                TruckSafe
              </h1>
  
              <p className="text-sm text-slate-500">
                Weather-aware truck route planner
              </p>
            </div>
          </div>
        </header>
  
        <main className="mx-auto max-w-6xl px-6 py-10">
  
          <h2 className="text-2xl font-semibold">
            System Status
          </h2>
  
          <p className="mt-2 text-slate-500">
            Verify the application infrastructure.
          </p>
  
          <div className="mt-6 grid gap-4 md:grid-cols-3">
  
            <div className="rounded-xl border bg-white p-6">
              <Truck className="mb-4 text-blue-600" />
  
              <h3 className="font-semibold">
                React Frontend
              </h3>
  
              <div className="mt-3 flex items-center gap-2 text-green-600">
                <CheckCircle2 size={18} />
                Running
              </div>
            </div>
  
            <div className="rounded-xl border bg-white p-6">
              <Server className="mb-4 text-blue-600" />
  
              <h3 className="font-semibold">
                Django Backend
              </h3>
  
              <div className="mt-3">
                {isPending ? (
                  <span className="flex items-center gap-2 text-slate-500">
                    <LoaderCircle
                      size={18}
                      className="animate-spin"
                    />
                    Checking...
                  </span>
                ) : isHealthy ? (
                  <span className="flex items-center gap-2 text-green-600">
                    <CheckCircle2 size={18} />
                    Connected
                  </span>
                ) : (
                  <span className="flex items-center gap-2 text-red-600">
                    <XCircle size={18} />
                    Unavailable
                  </span>
                )}
              </div>
            </div>
  
            <div className="rounded-xl border bg-white p-6">
              <Database className="mb-4 text-blue-600" />
  
              <h3 className="font-semibold">
                PostgreSQL Database
              </h3>
  
              <div className="mt-3">
                {isPending ? (
                  <span className="text-slate-500">
                    Checking...
                  </span>
                ) : databaseConnected ? (
                  <span className="flex items-center gap-2 text-green-600">
                    <CheckCircle2 size={18} />
                    Connected
                  </span>
                ) : (
                  <span className="text-red-600">
                    Not verified
                  </span>
                )}
              </div>
            </div>
  
          </div>
  
          <button
            onClick={() => refetch()}
            disabled={isFetching}
            className="mt-6 flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-3 text-white hover:bg-blue-700 disabled:opacity-50"
          >
            <RefreshCw
              size={18}
              className={isFetching ? 'animate-spin' : ''}
            />
            Refresh Status
          </button>
  
          {data && !isError && (
            <pre className="mt-6 overflow-auto rounded-xl bg-slate-900 p-5 text-sm text-green-400">
              {JSON.stringify(data, null, 2)}
            </pre>
          )}
  
          {isError && (
            <div className="mt-6 rounded-lg border border-red-200 bg-red-50 p-4 text-red-700">
              Health check failed. Verify Django,
              PostgreSQL and the API configuration.
            </div>
          )}
  
        </main>
      </div>
    )
  }
  