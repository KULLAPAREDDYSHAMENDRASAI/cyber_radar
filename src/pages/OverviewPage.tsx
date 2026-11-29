import React from 'react';
import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Play, Calendar, Compass, Globe, ShieldCheck, Clock, Sparkles } from 'lucide-react';
import type { CyberEvent, DashboardStats } from '../types/radar';
import { EventListRow } from '../components/EventListRow';

interface OverviewPageProps {
  stats: DashboardStats | null;
  upcoming: CyberEvent[];
  timezone: string;
  runningSearch: boolean;
  onRunSearch: () => void;
  onSelectEvent: (ev: CyberEvent) => void;
  onNavigate: (tab: string) => void;
}

const CHART_COLORS = ['#00BFFF', '#007BA7', '#38BDF8', '#0284C7', '#0EA5E9', '#7DD3FC'];

export const OverviewPage: React.FC<OverviewPageProps> = ({
  stats,
  upcoming,
  timezone,
  runningSearch,
  onRunSearch,
  onSelectEvent,
  onNavigate,
}) => {
  const kpis = [
    { label: 'Total Discovered', value: stats?.total_events ?? 0, icon: Sparkles },
    { label: 'Upcoming Events', value: stats?.upcoming_events ?? 0, icon: Calendar },
    { label: 'Nearby (Chennai & BLR)', value: stats?.nearby_events ?? 0, icon: Compass },
    { label: 'Global Online', value: stats?.online_events ?? 0, icon: Globe },
    { label: 'Verified Events', value: stats?.verified_events ?? 0, icon: ShieldCheck },
    { label: 'New (24h)', value: stats?.new_events ?? 0, icon: Sparkles },
    {
      label: 'Urgent Deadlines',
      value: stats?.upcoming_deadlines ?? 0,
      icon: Clock,
      alert: (stats?.upcoming_deadlines ?? 0) > 0,
    },
  ];

  return (
    <div className="space-y-6">
      {/* KPI Strip */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4 xl:grid-cols-7">
        {kpis.map((item) => {
          const Icon = item.icon;
          return (
            <div
              key={item.label}
              className="rounded-lg border border-[#20242E] bg-[#111318] p-4"
            >
              <div className="flex items-center justify-between text-xs text-[#888888]">
                <span className="truncate">{item.label}</span>
                <Icon
                  className={`h-4 w-4 shrink-0 ${
                    item.alert ? 'text-[#FF1744]' : 'text-[#00BFFF]'
                  }`}
                />
              </div>
              <div
                className={`mt-2 font-mono text-2xl font-semibold tabular-nums ${
                  item.alert ? 'text-[#FF1744]' : 'text-[#F5F5F5]'
                }`}
              >
                {item.value}
              </div>
            </div>
          );
        })}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rounded-lg border border-[#20242E] bg-[#111318] p-5 lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-[#F5F5F5]">Event Categories</h2>
              <p className="text-xs text-[#888888]">Distribution across cybersecurity domains</p>
            </div>
          </div>
          {stats && stats.categories.length > 0 ? (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={stats.categories.slice(0, 7)}
                  layout="vertical"
                  margin={{ top: 4, right: 20, left: 10, bottom: 4 }}
                >
                  <XAxis type="number" stroke="#6B7280" fontSize={11} allowDecimals={false} />
                  <YAxis
                    type="category"
                    dataKey="name"
                    width={170}
                    stroke="#9CA3AF"
                    fontSize={11}
                    tickFormatter={(v: string) => (v.length > 24 ? `${v.slice(0, 22)}...` : v)}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0B0D11',
                      border: '1px solid #262B38',
                      borderRadius: '6px',
                      color: '#F5F5F5',
                      fontSize: '12px',
                    }}
                  />
                  <Bar dataKey="count" radius={[0, 4, 4, 0]}>
                    {stats.categories.slice(0, 7).map((_entry, idx) => (
                      <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="flex h-64 flex-col items-center justify-center text-center">
              <p className="text-sm text-[#A3ACB9]">
                No events discovered yet. Run live discovery to collect upcoming cybersecurity events.
              </p>
              <button
                type="button"
                onClick={onRunSearch}
                disabled={runningSearch}
                className="mt-4 inline-flex items-center gap-2 rounded-md bg-[#007BA7] px-4 py-2 text-sm font-semibold text-white hover:bg-[#0094C8] disabled:opacity-60"
              >
                <Play className="h-4 w-4" />
                {runningSearch ? 'Running Discovery...' : 'Run Live Discovery'}
              </button>
            </div>
          )}
        </div>

        <div className="rounded-lg border border-[#20242E] bg-[#111318] p-5">
          <div className="mb-4">
            <h2 className="text-base font-semibold text-[#F5F5F5]">Event Formats</h2>
            <p className="text-xs text-[#888888]">Online, Physical, and Hybrid split</p>
          </div>
          {stats && stats.formats.length > 0 ? (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={stats.formats} margin={{ top: 8, right: 8, left: -12, bottom: 4 }}>
                  <XAxis dataKey="name" stroke="#9CA3AF" fontSize={12} />
                  <YAxis stroke="#6B7280" fontSize={11} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0B0D11',
                      border: '1px solid #262B38',
                      borderRadius: '6px',
                      color: '#F5F5F5',
                      fontSize: '12px',
                    }}
                  />
                  <Bar dataKey="count" fill="#00BFFF" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="flex h-64 items-center justify-center text-center text-sm text-[#888888]">
              Format distribution appears after first discovery cycle.
            </div>
          )}
        </div>
      </div>

      {/* Upcoming Priority Events */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-[#F5F5F5]">Top Upcoming Opportunities</h2>
            <p className="text-xs text-[#888888]">
              Ranked by student relevance score and upcoming schedule
            </p>
          </div>
          <button
            type="button"
            onClick={() => onNavigate('explorer')}
            className="text-xs font-medium text-[#00BFFF] hover:underline whitespace-nowrap shrink-0"
          >
            View All Events &rarr;
          </button>
        </div>

        {upcoming.length === 0 ? (
          <div className="rounded-lg border border-[#20242E] bg-[#111318] p-8 text-center">
            <p className="text-sm text-[#A3ACB9]">
              Your local intelligence database currently has 0 events. Trigger live discovery to fetch genuine upcoming events from CTFtime, Devfolio, OWASP, Luma, Meetup, Eventbrite, and community calendars.
            </p>
            <button
              type="button"
              onClick={onRunSearch}
              disabled={runningSearch}
              className="mt-4 inline-flex items-center gap-2 rounded-md bg-[#007BA7] px-4 py-2 text-sm font-semibold text-white hover:bg-[#0094C8] disabled:opacity-60"
            >
              <Play className="h-4 w-4" />
              {runningSearch ? 'Running Discovery...' : 'Run Live Discovery'}
            </button>
          </div>
        ) : (
          <div className="space-y-3">
            {upcoming.map((ev) => (
              <EventListRow key={ev.id} event={ev} timezone={timezone} onSelect={onSelectEvent} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
