import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { ScanLine, BarChart3, CarFront, X, Menu, Sun, Moon, PanelLeftClose, PanelLeftOpen } from 'lucide-react'
import { cn } from '../../utils/helpers'
import { useTheme } from '../../context/ThemeContext'

const nav = [
  { to: '/', label: 'Recognition', icon: ScanLine, end: true },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
]

export default function DashboardLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [mobileOpen, setMobileOpen] = useState(false)
  const { theme, toggleTheme } = useTheme()

  return (
    <div className="min-h-screen bg-surface dark:bg-slate-950">
      {mobileOpen && <div className="fixed inset-0 z-40 bg-slate-900/40 lg:hidden" onClick={() => setMobileOpen(false)} />}
      <aside className={cn(
        'fixed inset-y-0 left-0 z-50 flex flex-col border-r border-line bg-white dark:bg-slate-900 dark:border-slate-800 transition-all duration-200',
        sidebarOpen ? 'w-64' : 'w-[76px]',
        mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
      )}>
        <div className="flex h-16 items-center justify-between border-b border-line dark:border-slate-800 px-4">
          <div className="flex items-center gap-3 overflow-hidden">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-brand text-white"><CarFront size={22} /></div>
            {sidebarOpen && <div className="min-w-0"><p className="text-sm font-bold tracking-wide text-navy dark:text-white">ANPR</p><p className="text-[11px] text-muted truncate">Plate Recognition</p></div>}
          </div>
          <button className="lg:hidden text-slate-500" onClick={() => setMobileOpen(false)}><X size={20} /></button>
        </div>
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {nav.map((item) => {
            const Icon = item.icon
            return (
              <NavLink key={item.to} to={item.to} end={item.end} onClick={() => setMobileOpen(false)} title={!sidebarOpen ? item.label : undefined}
                className={({ isActive }) => cn('group flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors', isActive ? 'bg-blue-50 text-brand dark:bg-blue-950/30' : 'text-slate-600 hover:bg-slate-50 hover:text-navy dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white')}>
                {({ isActive }) => (<><Icon size={20} className={cn('shrink-0', isActive ? 'text-brand' : 'text-slate-400 group-hover:text-slate-600 dark:group-hover:text-slate-200')} />{sidebarOpen && <span className="truncate">{item.label}</span>}</>)}
              </NavLink>
            )
          })}
        </nav>
      </aside>

      <div className={cn('min-w-0 transition-[padding] duration-200', sidebarOpen ? 'lg:pl-64' : 'lg:pl-[76px]')}>
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-line bg-white/90 px-4 backdrop-blur dark:bg-slate-900/90 dark:border-slate-800 sm:px-6">
          <div className="flex items-center gap-3">
            <button className="lg:hidden btn-secondary p-2" onClick={() => setMobileOpen(true)} aria-label="Open menu"><Menu size={18} /></button>
            <button className="hidden lg:inline-flex btn-secondary p-2" onClick={() => setSidebarOpen((v) => !v)} aria-label="Toggle sidebar">{sidebarOpen ? <PanelLeftClose size={18} /> : <PanelLeftOpen size={18} />}</button>
            <h1 className="text-base font-semibold text-navy dark:text-white">ANPR System</h1>
          </div>
          <div className="flex items-center gap-2 sm:gap-3">
            <button className="btn-secondary p-2.5" onClick={toggleTheme} aria-label="Toggle theme">{theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}</button>
          </div>
        </header>
        <main className="p-4 sm:p-6"><div className="mx-auto max-w-7xl"><Outlet /></div></main>
      </div>
    </div>
  )
}
