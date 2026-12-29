import { Link } from 'react-router-dom'
import { Download, Search, X } from 'lucide-react'
import Pagination from '@/components/Pagination'
import LoansLayout, { Note, YearBar, YearNote } from './LoansLayout'
import {
  areaNames, describe, formatDate, latestLoans, plural, selectedYear, sum, usd, useDescriptions, useLoanParams, useLoans, type Loan,
} from './loansData'

const description = 'Search development loans by project, place, lender, agency or loan ID.'
const pageSize = 25

const filters = [
  { name: 'partner', label: 'Lender', all: 'All lenders', values: (loan: Loan) => [loan.partner] },
  { name: 'agency', label: 'Agency', all: 'All agencies', values: (loan: Loan) => [loan.agency] },
  { name: 'area', label: 'Area', all: 'All areas', values: (loan: Loan) => loan.regions },
  { name: 'kind', label: 'Loan type', all: 'All types', values: (loan: Loan) => [loan.kind] },
  { name: 'status', label: 'Status', all: 'All statuses', values: (loan: Loan) => [loan.status] },
]

const sorts: Record<string, { label: string, compare: (a: Loan, b: Loan) => number }> = {
  amount: { label: 'Largest amount', compare: (a, b) => (b.net ?? -1) - (a.net ?? -1) },
  signed: { label: 'Newest signed', compare: (a, b) => (b.signed ?? '').localeCompare(a.signed ?? '') },
  closing: { label: 'Closing soonest', compare: (a, b) => (closing(a) ?? '9').localeCompare(closing(b) ?? '9') },
  title: { label: 'Title A–Z', compare: (a, b) => a.title.localeCompare(b.title) },
}

function closing(loan: Loan) {
  return loan.revised_closing ?? loan.closing
}

function downloadCsv(rows: Loan[], name: string) {
  const fields = ['year', 'loan_id', 'title', 'partner', 'agency', 'kind', 'status', 'regions', 'signed', 'effective', 'closing', 'revised_closing', 'net', 'availed'] as const
  const header = fields.map(field => field === 'net' ? 'net_commitment_usd_m' : field === 'availed' ? 'availed_usd_m' : field)
  const lines = rows.map(row => fields.map(field => {
    const value = row[field]
    return `"${String(Array.isArray(value) ? value.join('; ') : value ?? '').replace(/"/g, '""')}"`
  }).join(','))
  const url = URL.createObjectURL(new Blob(['\ufeff' + [header.join(','), ...lines].join('\n')], { type: 'text/csv;charset=utf-8' }))
  const link = document.createElement('a')
  link.href = url
  link.download = name
  link.click()
  URL.revokeObjectURL(url)
}

export default function LoansBrowser() {
  const { data, failed } = useLoans()
  const descriptions = useDescriptions()
  const [params, update] = useLoanParams()
  if (!data) return <LoansLayout title="Browse loans" description={description} failed={failed} loading />

  const year = params.get('year') === 'all' ? 'all' : selectedYear(params, data.years)
  const inYear = year === 'all' ? latestLoans(data.loans) : data.loans.filter(loan => loan.year === year)
  const query = params.get('q') ?? ''
  const words = query.toLowerCase().split(/\s+/).filter(Boolean)
  const sort = sorts[params.get('sort') ?? ''] ? params.get('sort')! : 'amount'
  const active = filters.filter(({ name }) => params.get(name))

  const rows = inYear.filter(loan => {
    if (active.some(({ name, values }) => !values(loan).includes(params.get(name)!))) return false
    if (!words.length) return true
    const text = [loan.title, loan.loan_id, loan.partner, loan.agency, ...loan.regions.map(area => areaNames[area]), describe(descriptions, loan)]
      .join(' ').toLowerCase()
    return words.every(word => text.includes(word))
  }).sort(sorts[sort].compare)

  const pages = Math.ceil(rows.length / pageSize)
  const page = Math.max(1, Math.min(pages, Math.floor(Number(params.get('page'))) || 1))
  const start = (page - 1) * pageSize
  const total = sum(rows)
  const showAvailed = rows.some(loan => loan.availed !== null)
  const clear = () => update({ q: '', ...Object.fromEntries(filters.map(({ name }) => [name, ''])) })

  return (
    <LoansLayout title="Browse loans" description={description} year={year}>
      <YearBar years={data.years} year={year} allYears onChange={value => update({ year: value })}>
        <label className="relative w-full md:max-w-md">
          <Search size={18} className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-ed-ink-2" aria-hidden="true" />
          <input
            type="search"
            aria-label="Search loans"
            placeholder="Search loans, places or agencies"
            value={query}
            onChange={event => update({ q: event.target.value })}
            className="h-11 w-full border border-ed-rule-strong bg-white pr-3 pl-10 text-base sm:text-sm"
          />
        </label>
      </YearBar>
      <main className="page-width flex-1 py-6">
        <div className="grid grid-cols-2 gap-3 border border-ed-rule bg-ed-paper-2 p-4 md:grid-cols-3 xl:grid-cols-6">
          {filters.map(({ name, label, all, values }) => {
            const selected = params.get(name) ?? ''
            const options = [...new Set([...inYear.flatMap(values), selected])].filter((value): value is string => Boolean(value))
            if (name === 'area') {
              const order = Object.keys(areaNames)
              options.sort((a, b) => order.indexOf(a) - order.indexOf(b))
            } else options.sort((a, b) => a.localeCompare(b))
            return (
              <label key={name} className="min-w-0 text-xs font-medium">
                {label}
                <select
                  value={selected}
                  disabled={!options.length}
                  onChange={event => update({ [name]: event.target.value })}
                  className="mt-1 h-10 w-full border border-ed-rule-strong bg-white px-2 text-sm font-normal disabled:bg-ed-paper-3 disabled:text-ed-ink-2"
                >
                  <option value="">{options.length ? all : 'Not in this list'}</option>
                  {options.map(option => <option key={option} value={option}>{areaNames[option] ?? option}</option>)}
                </select>
              </label>
            )
          })}
          <label className="min-w-0 text-xs font-medium">
            Sort by
            <select
              value={sort}
              onChange={event => update({ sort: event.target.value })}
              className="mt-1 h-10 w-full border border-ed-rule-strong bg-white px-2 text-sm font-normal"
            >
              {Object.entries(sorts).map(([value, { label }]) => <option key={value} value={value}>{label}</option>)}
            </select>
          </label>
        </div>

        <div className="my-4 flex flex-wrap items-center justify-between gap-3 text-sm">
          <p role="status">
            {rows.length ? <>Showing <strong>{start + 1}–{Math.min(start + pageSize, rows.length)}</strong> of {plural(rows.length, 'loan')}{total > 0 && year !== 'all' && <> worth <strong>{usd(total)}</strong></>}</>
              : 'No matching loans. Try another word, filter or year.'}
          </p>
          <div className="flex gap-2">
            {(query || active.length > 0) && (
              <button className="btn btn-outline min-h-10 gap-2 px-3" onClick={clear}><X size={16} aria-hidden="true" /> Clear</button>
            )}
            <button className="btn btn-outline min-h-10 gap-2 px-3" disabled={!rows.length} onClick={() => downloadCsv(rows, `oda-loans-${year}.csv`)}>
              <Download size={16} aria-hidden="true" /> Download CSV
            </button>
          </div>
        </div>
        <div className="mb-4 space-y-2">
          <YearNote year={year} />
          {year === 'all' && <Note>Each loan appears once, with the figures from the last yearly list that includes it.</Note>}
        </div>

        {rows.length > 0 && (
          <div className="border border-ed-rule">
            <table className="w-full text-sm tabular-nums">
              <thead className="bg-ed-paper-2 text-left max-md:sr-only">
                <tr>
                  <th scope="col" className="px-4 py-3">Loan</th>
                  <th scope="col" className="px-4 py-3">Lender</th>
                  <th scope="col" className="px-4 py-3">Agency</th>
                  <th scope="col" className="px-4 py-3 max-lg:hidden">Area</th>
                  <th scope="col" className="px-4 py-3 max-xl:hidden">Signed</th>
                  <th scope="col" className="px-4 py-3 max-xl:hidden">Closing</th>
                  <th scope="col" className="px-4 py-3 text-right">Net commitment</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-ed-rule">
                {rows.slice(start, start + pageSize).map((loan, index) => (
                  <tr key={start + index} className="align-top hover:bg-ed-paper-2 max-md:grid max-md:gap-1 max-md:p-4">
                    <th scope="row" className="text-left font-medium wrap-anywhere max-md:pb-1 md:w-2/5 md:px-4 md:py-3">
                      <Link to={`/loans/projects/${loan.project}`} className="text-ed-navy hover:underline">{loan.title}</Link>
                      <span className="mt-1 block text-xs font-normal text-ed-ink-2">
                        {[loan.loan_id || 'No ID printed', loan.kind && `${loan.kind} loan`, loan.status, year === 'all' && `Last listed ${loan.year}`].filter(Boolean).join(' · ')}
                      </span>
                    </th>
                    <td className="max-md:text-right md:px-4 md:py-3"><span className="float-left text-ed-ink-2 md:hidden">Lender</span>{loan.partner}</td>
                    <td className="max-md:text-right md:px-4 md:py-3"><span className="float-left text-ed-ink-2 md:hidden">Agency</span>{loan.agency ?? '—'}</td>
                    <td className="max-md:text-right md:max-lg:hidden md:px-4 md:py-3"><span className="float-left text-ed-ink-2 md:hidden">Area</span>{loan.regions.join(', ') || '—'}</td>
                    <td className="whitespace-nowrap max-xl:hidden md:px-4 md:py-3">{formatDate(loan.signed)}</td>
                    <td className="whitespace-nowrap max-xl:hidden md:px-4 md:py-3">{formatDate(closing(loan))}</td>
                    <td className="text-right md:px-4 md:py-3">
                      <span className="float-left text-ed-ink-2 md:hidden">Net commitment</span>
                      <strong className="whitespace-nowrap">{usd(loan.net)}</strong>
                      {showAvailed && loan.availed !== null && loan.net !== null && loan.net > 0 && (
                        <span className="block text-xs text-ed-ink-2">{Math.round(loan.availed / loan.net * 100)}% released</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <Pagination page={page} pages={pages} onChange={next => {
          update({ page: String(next) })
          window.scrollTo({ top: 0 })
        }} />
      </main>
    </LoansLayout>
  )
}
