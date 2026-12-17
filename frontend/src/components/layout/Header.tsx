
import {
    Truck,
    ShieldCheck,
    Circle,
  } from 'lucide-react'
  
  import { useHealth } from '../../hooks/useHealth'
  
  export default function Header() {
    const health = useHealth()
  
    const connected =
      health.data?.status === 'healthy'
  
    return (
      <header className="border-b border-slate-800 bg-slate-900 text-white">
        <div className="mx-auto flex max-w-[1800px] flex-wrap items-center justify-between gap-4 px-4 py-4 lg:px-6">
  
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-blue-600 p-3">
              <Truck size={24} />
            </div>
  
            <div>
              <h1 className="text-xl font-bold">
                TruckSafe
              </h1>
  
              <p className="text-xs text-slate-400">
                Weather-aware truck route planner
              </p>
            </div>
          </div>
  
          <div className="flex items-center gap-4">
            <div className="hidden items-center gap-2 text-xs text-slate-300 sm:flex">
              <ShieldCheck size={16} />
              Risk-based route planning
            </div>
  
            <div className="flex items-center gap-2 rounded-full bg-slate-800 px-3 py-2 text-xs">
              <Circle
                size={9}
                className={
                  connected
                    ? 'fill-green-400 text-green-400'
                    : health.isPending
                      ? 'fill-amber-400 text-amber-400'
                      : 'fill-red-400 text-red-400'
                }
              />
  
              {connected
                ? 'API connected'
                : health.isPending
                  ? 'Connecting'
                  : 'API unavailable'}
            </div>
          </div>
  
        </div>
      </header>
    )
  }
  