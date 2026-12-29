import { Link } from 'react-router-dom'
import { ArrowRight, Building2, ChartBar, FileText, Handshake, Landmark, TrendingUp, Wallet, type LucideIcon } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import Summary from '@/components/Summary'
import { ReportPanel } from '@/components/revenue/RevenueControls'
import LoansLayout, { Note, YearBar, YearNote } from './LoansLayout'
import { groupBy, plural, selectedYear, sum, usd, useLoanParams, useLoans, type Group, type YearTotal } from './loansData'

const description = 'See how much the Philippines borrows for development, who lends it, and which programs and projects it pays for.'

function Trend({ totals, year, onSelect }: { totals: YearTotal[], year: number, onSelect: (year: number) => void }) {
  return (
    <ReportPanel
      icon={TrendingUp}
      title="Active loans by fiscal year"
      description="Net commitment of every loan active in the year. Select a bar to open that year."
    >
      <div className="h-72 p-4 lg:p-5" aria-hidden="true">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={totals} margin={{ right: 8, top: 8 }}>
            <CartesianGrid vertical={false} stroke="var(--color-ed-rule)" />
            <XAxis dataKey="year" tickLine={false} axisLine={false} tickMargin={10} tick={{ fontSize: 11 }} />
            <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 11 }} width={60} tickFormatter={value => value ? usd(value, 0) : '0'} />
            <Tooltip
              cursor={{ fill: 'var(--color-ed-paper-2)' }}
              formatter={(value, _, item) => [`${usd(Number(value))} · ${plural(item.payload.count, 'loan')}`, 'Net commitment']}
              contentStyle={{ border: '1px solid var(--color-ed-rule-strong)', fontSize: 14 }}
            />
            <Bar dataKey="net" isAnimationActive={false} tabIndex={-1}>
              {totals.map(row => (
                <Cell
                  key={row.year}
                  fill={row.year === year ? 'var(--color-ed-navy)' : 'var(--color-ed-rule-strong)'}
                  cursor={row.listed ? 'pointer' : undefined}
                  onClick={() => { if (row.listed) onSelect(row.year) }}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      <ul className="sr-only">
        {totals.map(row => <li key={row.year}>{row.year}: {usd(row.net)}, {plural(row.count, 'loan')}</li>)}
      </ul>
      <p className="border-t border-ed-rule px-4 py-3 text-xs text-ed-ink-2 lg:px-5">
        A loan counts in every year it stays active, so do not add years together. The reports for 2001 to 2005 and
        2016 to 2018 give totals but no loan list.
      </p>
    </ReportPanel>
  )
}

interface RankingProps {
  title: string
  icon: LucideIcon
  groups: Group[]
  href: (name: string) => string
  byCount: boolean
}

function Ranking({ title, icon, groups, href, byCount }: RankingProps) {
  const size = (group: Group) => byCount ? group.loans.length : group.net
  const top = [...groups].sort((a, b) => size(b) - size(a)).slice(0, 8)
  return (
    <ReportPanel icon={icon} title={title} description={byCount ? 'By number of loans' : 'By net commitment'}>
      <ol className="space-y-3 p-4 text-sm lg:px-5">
        {top.map(group => (
          <li key={group.name}>
            <div className="flex justify-between gap-3">
              <Link to={href(group.name)} className="min-w-0 truncate text-ed-navy hover:underline" title={group.name}>{group.name}</Link>
              <span className="shrink-0 tabular-nums">
                {!byCount && <strong className="mr-2">{usd(group.net)}</strong>}
                <span className="text-ed-ink-2">{plural(group.loans.length, 'loan')}</span>
              </span>
            </div>
            <div className="mt-1 h-1.5 bg-ed-paper-2">
              <div className="h-full bg-ed-navy" style={{ width: `${100 * size(group) / size(top[0])}%` }} />
            </div>
          </li>
        ))}
      </ol>
    </ReportPanel>
  )
}

export default function LoansOverview() {
  const { data, failed } = useLoans()
  const [params, update] = useLoanParams()
  if (!data) return <LoansLayout title="Development loans" description={description} failed={failed} loading />

  const year = selectedYear(params, data.years)
  const rows = data.loans.filter(loan => loan.year === year)
  const total = data.totals.find(row => row.year === year)!
  const previous = data.totals.find(row => row.year === year - 1)
  const change = previous && (total.net / previous.net - 1) * 100
  const partners = groupBy(rows, loan => [loan.partner])
  const agencies = groupBy(rows, loan => [loan.agency])
  const kinds = groupBy(rows, loan => [loan.kind])
  const hasStatus = rows.some(loan => loan.status)
  const byCount = !sum(rows)
  const browse = (name: string) => (value: string) => `/loans/browse?${new URLSearchParams({ year: String(year), [name]: value })}`
  const largest = [...rows].sort((a, b) => (b.net ?? 0) - (a.net ?? 0)).slice(0, 5)
  const program = kinds.find(group => group.name === 'Program')

  return (
    <LoansLayout title="Development loans" description={description} year={year}>
      <YearBar years={data.years} year={year} onChange={value => update({ year: value })}>
        <Link to={`/loans/browse?year=${year}`} className="btn btn-primary min-h-11 px-4">
          Browse {year} loans <ArrowRight size={16} aria-hidden="true" />
        </Link>
      </YearBar>
      <main className="page-width flex-1 space-y-6 py-6">
        <Summary items={[
          {
            label: 'Net commitment', icon: Wallet, value: usd(total.net),
            detail: change === undefined ? undefined : `${change > 0 ? '+' : ''}${change.toFixed(1)}% from ${year - 1}`,
          },
          {
            label: 'Active loans', icon: FileText, value: total.count,
            detail: hasStatus ? `${rows.filter(loan => loan.status === 'New').length} new, ${rows.filter(loan => loan.status === 'Closed').length} closed in the year`
              : program && `${program.loans.length} program loans`,
          },
          { label: 'Lenders', icon: Handshake, value: partners.length, detail: `Largest: ${partners[0].name}` },
          { label: 'Agencies', icon: Building2, value: agencies.length, detail: 'Implementing the loans' },
        ]} />
        <YearNote year={year} />
        <Trend totals={data.totals} year={year} onSelect={value => update({ year: String(value) })} />
        <div className="grid gap-5 lg:grid-cols-2">
          <Ranking title="Lenders" icon={Handshake} groups={partners} href={browse('partner')} byCount={byCount} />
          <Ranking title="Implementing agencies" icon={Landmark} groups={agencies} href={browse('agency')} byCount={byCount} />
        </div>
        {!byCount && (
          <ReportPanel icon={ChartBar} title={`Largest loans in ${year}`} description="Select a loan to see its project and yearly history.">
            <ol className="divide-y divide-ed-rule text-sm">
              {largest.map(loan => (
                <li key={loan.key} className="flex items-center justify-between gap-4 px-4 py-3 lg:px-5">
                  <div className="min-w-0">
                    <Link to={`/loans/projects/${loan.project}`} className="font-medium text-ed-navy hover:underline">{loan.title}</Link>
                    <p className="mt-0.5 text-xs text-ed-ink-2">{loan.partner} · {loan.agency}</p>
                  </div>
                  <strong className="shrink-0 tabular-nums">{usd(loan.net)}</strong>
                </li>
              ))}
            </ol>
          </ReportPanel>
        )}
        <Note>
          Source: ODA Portfolio Reviews by the Department of Economy, Planning, and Development (formerly NEDA), 2001 to 2025.
          These reviews cover official development assistance only, not all government debt.
        </Note>
      </main>
    </LoansLayout>
  )
}
