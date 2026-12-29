import { Link } from 'react-router-dom'
import { FileText, Globe, MapPin } from 'lucide-react'
import Summary from '@/components/Summary'
import BudgetRanking from '@/components/budget/BudgetRanking'
import LoanGroupTable from './LoanGroupTable'
import LoansLayout, { Note, SearchBox, summaryLayout, YearBar, YearNote } from './LoansLayout'
import { groupLoans, plural, selectedYear, topTen, usd, useLoanParams, useLoans } from './loansData'

const title = 'Loans by area'
const description = 'Find the loans that cover each region of the Philippines.'

export default function LoanAreasPage() {
  const { data, failed } = useLoans()
  const [params, update] = useLoanParams()
  if (!data) return <LoansLayout title={title} description={description} failed={failed} loading />

  const year = selectedYear(params, data.years)
  const loans = data.loans.filter(loan => loan.year === year)
  const located = loans.filter(loan => loan.regions.length).length
  const query = params.get('q') ?? ''
  const areas = groupLoans(loans, 'area', year)
  const shown = areas.filter(area => area.title.toLowerCase().includes(query.trim().toLowerCase()))

  return (
    <LoansLayout title={title} description={description} year={year}>
      <YearBar years={data.years} year={year} onChange={value => update({ year: value })}>
        <SearchBox label="Search areas" value={query} onChange={value => update({ q: value })} />
      </YearBar>
      <main className="page-width flex-1 space-y-6 py-6">
        {/* Earlier lists name no areas; only the few loans that stayed active until later lists have one. */}
        {located <= loans.length / 2 ? (
          <p role="status">
            The {year} list does not say which areas its loans cover. Areas are available from 2019.{' '}
            <button className="font-semibold text-ed-navy hover:underline" onClick={() => update({ year: '' })}>Open {data.years[0]}</button>
          </p>
        ) : (
          <>
            <Summary className={summaryLayout} items={[
              { label: 'Active loans', icon: FileText, value: loans.length, detail: located < loans.length ? `${loans.length - located} without an area` : 'All with an area' },
              { label: 'Regions', icon: MapPin, value: areas.filter(area => area.name !== 'Nationwide').length, detail: 'Named by at least one loan' },
              { label: 'Nationwide', icon: Globe, value: areas.find(area => area.name === 'Nationwide')?.loans.length ?? 0, detail: 'Loans that cover the whole country' },
            ]} />
            <YearNote year={year} />
            <Note>
              The source names regions, not provinces, and does not split a loan between them. A loan that covers several
              regions counts in full in each one, so do not add the amounts together.{' '}
              {year < 2021 && 'Areas for this year come from later lists of the same loans. '}
              To look for a province or city, <Link to={`/loans/browse?year=${year}`} className="font-semibold text-ed-navy hover:underline">search the loans</Link> by name.
            </Note>
            <div className="grid gap-5 lg:grid-cols-2">
              <BudgetRanking title="Top 10 areas by number of loans" items={topTen(areas, true)} format={count => plural(count, 'loan')} />
              <BudgetRanking title="Top 10 areas by total of their loans" items={topTen(areas, false)} format={usd} />
            </div>
            {shown.length ? (
              <div className="border border-ed-rule">
                <LoanGroupTable label="Area" groups={shown} shareOf={{ loans: loans.length }} amountLabel="Total of these loans" />
              </div>
            ) : <p role="status" className="text-sm">No matching areas. Try another region name.</p>}
          </>
        )}
      </main>
    </LoansLayout>
  )
}
