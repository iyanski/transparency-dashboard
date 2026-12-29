import type { ReactNode } from 'react'
import { Helmet } from '@dr.pogodin/react-helmet'
import { CalendarDays, Info } from 'lucide-react'
import Navigation from '@/components/Navigation'
import Footer from '@/components/Footer'
import PageMasthead from '@/components/PageMasthead'
import { yearNotes } from './loansData'

interface LoansLayoutProps {
  title: string
  description: string
  year?: number | 'all'
  failed?: boolean
  loading?: boolean
  children?: ReactNode
}

export default function LoansLayout({ title, description, year, failed, loading, children }: LoansLayoutProps) {
  return (
    <div className="flex min-h-screen flex-col">
      <Helmet>
        <title>{title} | BetterGov.ph Transparency Dashboard</title>
        <meta name="description" content={description} />
      </Helmet>
      <Navigation />
      <PageMasthead
        eyebrow="Official development assistance"
        title={title}
        description={description}
        meta={year && (year === 'all' ? 'All years' : `FY ${year}`)}
      />
      {failed || loading ? (
        <main className="page-width flex-1 py-10">
          <p role="status">{failed ? 'Could not load the loans data. Please reload the page.' : 'Loading loans…'}</p>
        </main>
      ) : children}
      <Footer />
    </div>
  )
}

interface YearBarProps {
  years: number[]
  year: number | 'all'
  onChange: (year: string) => void
  allYears?: boolean
  children?: ReactNode
}

export function YearBar({ years, year, onChange, allYears, children }: YearBarProps) {
  return (
    <div className="border-b border-ed-rule bg-ed-paper-2">
      <div className="page-width flex flex-wrap items-center justify-between gap-3 py-4">
        <label className="flex items-center gap-3">
          <span className="eyebrow flex items-center gap-2">
            <CalendarDays size={16} className="text-ed-navy" aria-hidden="true" />
            Fiscal year
          </span>
          <select
            value={year}
            onChange={event => onChange(event.target.value)}
            className="h-11 min-w-28 border border-ed-rule-strong bg-white px-2 text-sm font-semibold text-ed-navy"
          >
            {allYears && <option value="all">All years</option>}
            {years.map(option => <option key={option} value={option}>{option}</option>)}
          </select>
        </label>
        {children}
      </div>
    </div>
  )
}

export function Note({ children }: { children: ReactNode }) {
  return (
    <div className="flex items-start gap-2 text-sm text-ed-ink-2">
      <Info size={16} aria-hidden="true" className="mt-0.5 shrink-0 text-ed-navy" />
      <p>{children}</p>
    </div>
  )
}

export function YearNote({ year }: { year: number | 'all' }) {
  return year !== 'all' && yearNotes[year] ? <Note>{yearNotes[year]}</Note> : null
}
