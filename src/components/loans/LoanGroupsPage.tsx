import { Link } from 'react-router-dom'
import { Search } from 'lucide-react'
import Pagination from '@/components/Pagination'
import LoansLayout, { Note, YearBar, YearNote } from './LoansLayout'
import { areaNames, groupBy, plural, selectedYear, usd, useLoanParams, useLoans, type Loan } from './loansData'

const pageSize = 25

const views = {
  projects: {
    title: 'Loans by project',
    description: 'See which programs and projects the loans pay for. One project can have several loans.',
    label: 'Project',
    noun: 'project',
  },
  areas: {
    title: 'Loans by area',
    description: 'Find the loans that cover each region of the Philippines.',
    label: 'Area',
    noun: 'area',
  },
}

const unique = (values: (string | null)[]) => [...new Set(values.filter(Boolean))]

export default function LoanGroupsPage({ view }: { view: keyof typeof views }) {
  const { title, description, label, noun } = views[view]
  const { data, failed } = useLoans()
  const [params, update] = useLoanParams()
  if (!data) return <LoansLayout title={title} description={description} failed={failed} loading />

  const areas = view === 'areas'
  const year = selectedYear(params, data.years)
  const inYear = data.loans.filter(loan => loan.year === year)
  const query = (params.get('q') ?? '')
  const nameOf = (name: string, loans: Loan[]) => areas ? areaNames[name] ?? name : loans[0].title
  const groups = groupBy(inYear, loan => areas ? loan.regions : [loan.project])
    .map(group => ({ ...group, title: nameOf(group.name, group.loans) }))
    .filter(group => (group.title + ' ' + group.loans.map(loan => `${loan.title} ${loan.loan_id} ${loan.agency} ${loan.partner}`).join(' ')).toLowerCase().includes(query.trim().toLowerCase()))
  if (areas) groups.sort((a, b) => b.loans.length - a.loans.length)
  const located = inYear.filter(loan => loan.regions.length).length
  // Earlier lists name no areas; only the few loans that stayed active until later lists have one.
  const enoughAreas = located > inYear.length / 2
  const pages = Math.ceil(groups.length / pageSize)
  const page = Math.max(1, Math.min(pages, Math.floor(Number(params.get('page'))) || 1))
  const start = (page - 1) * pageSize
  const shown = areas && !enoughAreas ? [] : groups.slice(start, start + pageSize)

  return (
    <LoansLayout title={title} description={description} year={year}>
      <YearBar years={data.years} year={year} onChange={value => update({ year: value })}>
        <label className="relative w-full md:max-w-md">
          <Search size={18} className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-ed-ink-2" aria-hidden="true" />
          <input
            type="search"
            aria-label={areas ? 'Search areas and their loans' : 'Search projects'}
            placeholder={areas ? 'Search areas or loans' : 'Search projects'}
            value={query}
            onChange={event => update({ q: event.target.value })}
            className="h-11 w-full border border-ed-rule-strong bg-white pr-3 pl-10 text-base sm:text-sm"
          />
        </label>
      </YearBar>
      <main className="page-width flex-1 space-y-4 py-6">
        {areas && !enoughAreas ? (
          <p role="status">
            The {year} list does not say which areas its loans cover. Areas are available from 2019.{' '}
            <button className="font-semibold text-ed-navy hover:underline" onClick={() => update({ year: '' })}>Open {data.years[0]}</button>
          </p>
        ) : (
          <p role="status" className="text-sm">
            {groups.length ? <>Showing <strong>{start + 1}–{Math.min(start + pageSize, groups.length)}</strong> of {plural(groups.length, noun)}</>
              : `No matching ${noun}s. Try another word or year.`}
          </p>
        )}
        <YearNote year={year} />
        {areas && enoughAreas && (
          <Note>
            The source names regions, not provinces, and does not split a loan between them. A loan that covers several
            regions counts in full in each one, so do not add the amounts together.{' '}
            {located < inYear.length && `${plural(inYear.length - located, 'loan')} of ${inYear.length} have no area. `}
            {year < 2021 && 'Areas for this year come from later lists of the same loans. '}
            To look for a province or city, <Link to={`/loans/browse?year=${year}`} className="font-semibold text-ed-navy hover:underline">search the loans</Link> by name.
          </Note>
        )}
        {shown.length > 0 && (
          <div className="border border-ed-rule">
            <table className="w-full text-sm tabular-nums">
              <thead className="bg-ed-paper-2 text-left max-md:sr-only">
                <tr>
                  <th scope="col" className="px-4 py-3">{label}</th>
                  <th scope="col" className="px-4 py-3">Lenders</th>
                  {!areas && <th scope="col" className="px-4 py-3">Agency</th>}
                  <th scope="col" className="px-4 py-3 text-right">Loans</th>
                  <th scope="col" className="px-4 py-3 text-right">{areas ? 'Total of these loans' : 'Net commitment'}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-ed-rule">
                {shown.map(group => (
                  <tr key={group.name} className="align-top hover:bg-ed-paper-2 max-md:grid max-md:gap-1 max-md:p-4">
                    <th scope="row" className="text-left font-medium wrap-anywhere max-md:pb-1 md:w-1/2 md:px-4 md:py-3">
                      <Link
                        className="text-ed-navy hover:underline"
                        to={areas ? `/loans/browse?${new URLSearchParams({ year: String(year), area: group.name })}` : `/loans/projects/${group.name}`}
                      >
                        {group.title}
                      </Link>
                    </th>
                    <td className="max-md:text-right md:px-4 md:py-3">
                      <span className="float-left text-ed-ink-2 md:hidden">Lenders</span>{unique(group.loans.map(loan => loan.partner)).join(', ')}
                    </td>
                    {!areas && (
                      <td className="max-md:text-right md:px-4 md:py-3">
                        <span className="float-left text-ed-ink-2 md:hidden">Agency</span>{unique(group.loans.map(loan => loan.agency)).join(', ') || '—'}
                      </td>
                    )}
                    <td className="text-right md:px-4 md:py-3">
                      <span className="float-left text-ed-ink-2 md:hidden">Loans</span>{group.loans.length}
                    </td>
                    <td className="text-right whitespace-nowrap md:px-4 md:py-3">
                      <span className="float-left text-ed-ink-2 md:hidden">{areas ? 'Total of these loans' : 'Net commitment'}</span>
                      <strong>{group.loans.some(loan => loan.net !== null) ? usd(group.net) : '—'}</strong>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {shown.length > 0 && <Pagination page={page} pages={pages} onChange={next => {
          update({ page: String(next) })
          window.scrollTo({ top: 0 })
        }} />}
      </main>
    </LoansLayout>
  )
}
