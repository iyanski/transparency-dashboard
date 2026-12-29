import { useState } from 'react'
import { FileText, FolderKanban, Landmark, Wallet } from 'lucide-react'
import Summary from '@/components/Summary'
import BudgetRanking from '@/components/budget/BudgetRanking'
import LoanGroupTable from './LoanGroupTable'
import LoansLayout, { ArrowLink, LoansTrend, Note, SearchBox, summaryLayout, YearBar, YearNote } from './LoansLayout'
import { groupLoans, plural, selectedYear, sum, topTen, usd, useLoanParams, useLoans } from './loansData'

const description = 'See how much the Philippines borrows for development, who lends it, and which programs and projects it pays for.'

export default function LoansOverview() {
  const { data, failed } = useLoans()
  const [params, update] = useLoanParams()
  const [query, setQuery] = useState('')
  if (!data) return <LoansLayout title="Development loans" description={description} failed={failed} loading />

  const year = selectedYear(params, data.years)
  const rows = data.loans.filter(loan => loan.year === year)
  const total = data.totals.find(row => row.year === year)!
  const previous = data.totals.find(row => row.year === year - 1)
  const change = previous && (total.net / previous.net - 1) * 100
  const listed = sum(rows)
  // The 2014 list has no usable amounts, so its rankings go by number of loans.
  const byCount = !listed
  const lenders = groupLoans(rows, 'partner', [year])
  const agencies = groupLoans(rows, 'agency', [year]).filter(agency => agency.title.toLowerCase().includes(query.trim().toLowerCase()))
  const selectYear = (value: string | number) => update({ year: String(value) })

  return (
    <LoansLayout title="Development loans" description={description} year={year}>
      <YearBar years={data.years} year={year} onChange={selectYear}>
        <div className="text-sm"><ArrowLink to={`/loans/browse?year=${year}`}>Search loans</ArrowLink></div>
      </YearBar>
      <main className="page-width flex-1 space-y-6 py-6">
        <Summary className={summaryLayout} items={[
          {
            label: 'Net commitment', icon: Wallet, value: usd(total.net),
            detail: change === undefined ? 'All active loans' : <><strong>{change > 0 ? '+' : ''}{change.toFixed(1)}%</strong> from {year - 1}</>,
          },
          { label: 'Active loans', icon: FileText, value: total.count, detail: <ArrowLink to={`/loans/browse?year=${year}`}>Browse loans</ArrowLink> },
          {
            label: 'Projects', icon: FolderKanban, value: new Set(rows.map(loan => loan.project)).size,
            detail: <ArrowLink to={`/loans/projects?year=${year}`}>View projects</ArrowLink>,
          },
        ]} />
        <YearNote year={year} />
        <div className="grid gap-5 lg:grid-cols-2">
          <LoansTrend totals={data.totals} year={year} onSelect={selectYear} />
          <BudgetRanking
            title={`${lenders.length > 10 ? 'Top 10 lenders' : 'Lenders'} by ${byCount ? 'number of loans' : 'net commitment'}`}
            format={byCount ? amount => plural(amount, 'loan') : usd}
            items={topTen(lenders, byCount)}
          />
        </div>

        <section aria-labelledby="agency-loans" className="border border-ed-rule">
          <div className="flex flex-wrap items-center justify-between gap-4 px-4 py-4 lg:px-5">
            <div>
              <h2 id="agency-loans" className="flex items-center gap-2 text-lg font-semibold">
                <Landmark className="text-ed-navy" size={18} aria-hidden="true" />
                Loans by agency
              </h2>
              <p className="mt-1 text-sm text-ed-ink-2">Select an agency to view the loans it implements.</p>
            </div>
            <SearchBox label="Search agencies" value={query} onChange={setQuery} />
          </div>
          {agencies.length > 0 && (
            <div className="border-t border-ed-rule">
              <LoanGroupTable label="Agency" groups={agencies} shareOf={listed ? { net: listed } : { loans: rows.length }} />
            </div>
          )}
          {!agencies.length && <p className="p-5 text-sm" role="status">No matching agencies. Try another name.</p>}
        </section>
        <Note>
          Source: ODA Portfolio Reviews by the Department of Economy, Planning, and Development (formerly NEDA), 2001 to 2025.
          These reviews cover official development assistance only, not all government debt.
        </Note>
      </main>
    </LoansLayout>
  )
}
