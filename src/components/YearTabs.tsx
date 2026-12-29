import { CalendarDays } from 'lucide-react'

interface YearTabsProps {
  years: number[]
  /** Leave empty when all years are selected. */
  year?: number
  onChange: (year: number) => void
  /** Adds an "All years" tab. */
  onSelectAll?: () => void
  /** Hides the "Fiscal year" label, except from screen readers. */
  hideLabel?: boolean
}

export default function YearTabs({ years, year, onChange, onSelectAll, hideLabel }: YearTabsProps) {
  // A long list of years would take several rows on a tablet, so it stays a menu until the desktop width.
  const long = years.length > 10
  const tab = `-mt-px -ml-px min-h-10.5 border border-ed-rule-strong bg-white px-3 text-sm font-semibold whitespace-nowrap text-ed-ink-2 hover:bg-blue-50 aria-pressed:bg-ed-navy aria-pressed:text-white ${long ? 'lg:px-2' : 'lg:px-4'}`
  return (
    <div className={`flex items-center gap-2 sm:gap-3 ${long ? 'lg:min-w-200 lg:flex-1' : ''}`}>
      <span className={hideLabel ? 'sr-only' : 'eyebrow flex shrink-0 items-center gap-2'} id="fiscal-year">
        <CalendarDays size={16} className="text-ed-navy" aria-hidden="true" />
        Fiscal year
      </span>
      <select
        className={`h-10 border border-ed-rule-strong bg-white px-2 text-sm font-semibold text-ed-navy ${long ? 'lg:hidden' : 'sm:hidden'}`}
        aria-labelledby="fiscal-year"
        value={year ?? ''}
        onChange={event => event.target.value ? onChange(Number(event.target.value)) : onSelectAll?.()}
      >
        {onSelectAll && <option value="">All years</option>}
        {years.map(option => <option key={option} value={option}>{option}</option>)}
      </select>
      {/* Each tab overlaps its neighbours by the border width, so the lines stay single when the tabs wrap. */}
      <div className={`hidden flex-wrap pt-px pl-px ${long ? 'lg:flex' : 'sm:flex'}`} role="group" aria-labelledby="fiscal-year">
        {onSelectAll && <button onClick={onSelectAll} aria-pressed={year === undefined} className={tab}>All years</button>}
        {years.map(option => (
          <button key={option} onClick={() => onChange(option)} aria-pressed={option === year} className={tab}>
            {option}
          </button>
        ))}
      </div>
    </div>
  )
}
