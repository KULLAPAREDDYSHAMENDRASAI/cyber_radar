import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Play, Calendar, Compass, Globe, ShieldCheck, Clock, Sparkles, X } from 'lucide-react';
import { radarApi } from '../services/api';
import type { CyberEvent, DashboardStats } from '../types/radar';
import { EventListRow } from '../components/EventListRow';

export interface ExplorerFilterPreset {
  category?: string;
  eventFormat?: string;
  verificationStatus?: string;
  sortBy?: string;
  sortDir?: string;
}

interface OverviewPageProps {
  stats: DashboardStats | null;
  upcoming: CyberEvent[];
  timezone: string;
  runningSearch: boolean;
  onRunSearch: () => void;
  onSelectEvent: (ev: CyberEvent) => void;
  onNavigate: (tab: string) => void;
  onExploreWithFilters: (filters: ExplorerFilterPreset) => void;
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
  onExploreWithFilters,
}) => {
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [selectedFormat, setSelectedFormat] = useState<string | null>(null);
  const [filteredEvents, setFilteredEvents] = useState<CyberEvent[]>([]);
  const [filteredTotal, setFilteredTotal] = useState(0);
  const [loadingFiltered, setLoadingFiltered] = useState(false);
  const [filteredError, setFilteredError] = useState<string | null>(null);

  const hasActiveFilter = Boolean(selectedCategory || selectedFormat);

  useEffect(() => {
    if (!selectedCategory && !selectedFormat) {
      setFilteredEvents([]);
      setFilteredTotal(0);
      setFilteredError(null);
      return;
    }

    let active = true;
    const loadFiltered = async () => {
      setLoadingFiltered(true);
      setFilteredError(null);
      try {
        const res = await radarApi.listEvents({
          category: selectedCategory || undefined,
          event_format: selectedFormat || undefined,
          sort_by: 'relevance_score',
          sort_dir: 'desc',
          page: 1,
          page_size: 25,
        });
        if (active) {
          setFilteredEvents(res.items);
          setFilteredTotal(res.total);
        }
      } catch (err) {
        if (active) {
          setFilteredEvents([]);
          setFilteredError(err instanceof Error ? err.message : 'Unable to load filtered events');
        }
      } finally {
        if (active) {
          setLoadingFiltered(false);
        }
      }
    };

    loadFiltered();
    return () => {
      active = false;
    };
  }, [selectedCategory, selectedFormat]);

  const toggleCategory = (cat: string) => {
    setSelectedCategory((prev) => (prev === cat ? null : cat));
  };

  const toggleFormat = (fmt: string) => {
    setSelectedFormat((prev) => (prev === fmt ? null : fmt));
  };

  const kpis: Array<{
    label: string;
    value: number;
    icon: React.ComponentType<{ className?: string }>;
    alert?: boolean;
    onClick?: () => void;
  }> = [
    {
      label: 'Total Discovered',
      value: stats?.total_events ?? 0,
      icon: Sparkles,
      onClick: () => onExploreWithFilters({}),
    },
    {
      label: 'Upcoming Events',
      value: stats?.upcoming_events ?? 0,
      icon: Calendar,
      onClick: () => onExploreWithFilters({ sortBy: 'start_datetime', sortDir: 'asc' }),
    },
    {
      label: 'Nearby (Chennai & BLR)',
      value: stats?.nearby_events ?? 0,
      icon: Compass,
      onClick: () => onNavigate('nearby'),
    },
    {
      label: 'Global Online',
      value: stats?.online_events ?? 0,
      icon: Globe,
      onClick: () => onNavigate('online'),
    },
    {
      label: 'Verified Events',
      value: stats?.verified_events ?? 0,
      icon: ShieldCheck,
      onClick: () => onExploreWithFilters({ verificationStatus: 'Verified' }),
    },
    { label: 'New (24h)', value: stats?.new_events ?? 0, icon: Sparkles },
    {
      label: 'Urgent Deadlines',
      value: stats?.upcoming_deadlines ?? 0,
      icon: Clock,
      alert: (stats?.upcoming_deadlines ?? 0) > 0,
      onClick: () => onExploreWithFilters({ sortBy: 'registration_deadline', sortDir: 'asc' }),
    },
  ];

  const categories = stats?.categories ?? [];
  const formats = stats?.formats ?? [];

  const filterTitleParts: string[] = [];
  if (selectedCategory) filterTitleParts.push(selectedCategory);
  if (selectedFormat) filterTitleParts.push(selectedFormat);

  return (
    <div className="space-y-6">
      {/* KPI Strip */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4 xl:grid-cols-7">
        {kpis.map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.label}
              type="button"
              onClick={item.onClick}
              disabled={!item.onClick}
              className={`rounded-lg border border-[#20242E] bg-[#111318] p-4 text-left transition-colors ${
                item.onClick ? 'hover:border-[#007BA7] cursor-pointer' : 'cursor-default'
              }`}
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
            </button>
          );
        })}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rounded-lg border border-[#20242E] bg-[#111318] p-5 lg:col-span-2">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold text-[#F5F5F5]">Event Categories</h2>
              <p className="text-xs text-[#888888]">
                Click any category below or chart bar to list matching events
              </p>
            </div>
            {selectedCategory && (
              <button
                type="button"
                onClick={() => setSelectedCategory(null)}
                className="inline-flex items-center gap-1 rounded-md border border-[#2A303E] px-2.5 py-1 text-xs text-[#CBD5E1] hover:bg-[#1B1F28]"
              >
                <X className="h-3 w-3" />
                Clear Category
              </button>
            )}
          </div>
          {categories.length > 0 ? (
            <div className="space-y-4">
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={categories.slice(0, 7)}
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
                      cursor={{ fill: 'rgba(0, 191, 255, 0.08)' }}
                      contentStyle={{
                        backgroundColor: '#0B0D11',
                        border: '1px solid #262B38',
                        borderRadius: '6px',
                        color: '#F5F5F5',
                        fontSize: '12px',
                      }}
                    />
                    <Bar
                      dataKey="count"
                      radius={[0, 4, 4, 0]}
                      cursor="pointer"
                      onClick={(barData) => {
                        const catName = (barData as { name?: string })?.name;
                        if (catName) toggleCategory(catName);
                      }}
                    >
                      {categories.slice(0, 7).map((entry, idx) => {
                        const isSelected = selectedCategory === entry.name;
                        const dimmed = Boolean(selectedCategory && !isSelected);
                        return (
                          <Cell
                            key={entry.name}
                            fill={CHART_COLORS[idx % CHART_COLORS.length]}
                            fillOpacity={dimmed ? 0.3 : 1}
                          />
                        );
                      })}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>

              {/* Interactive Category Selector Grid (all discovered categories) */}
              <div className="grid grid-cols-1 gap-2 border-t border-[#1D212B] pt-3 sm:grid-cols-2 md:grid-cols-3">
                {categories.map((cat) => {
                  const active = selectedCategory === cat.name;
                  return (
                    <button
                      key={cat.name}
                      type="button"
                      onClick={() => toggleCategory(cat.name)}
                      className={`flex items-center justify-between gap-2 rounded-md border px-3 py-2 text-left text-xs transition-colors ${
                        active
                          ? 'border-[#00BFFF] bg-[#00BFFF]/15 text-[#7DD3FC]'
                          : 'border-[#242936] bg-[#0B0D11] text-[#CBD5E1] hover:border-[#007BA7] hover:text-[#F5F5F5]'
                      }`}
                    >
                      <span className="truncate font-medium">{cat.name}</span>
                      <span className="font-mono text-[11px] tabular-nums text-[#888888]">
                        {cat.count}
                      </span>
                    </button>
                  );
                })}
              </div>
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
          <div className="mb-4 flex items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold text-[#F5F5F5]">Event Formats</h2>
              <p className="text-xs text-[#888888]">Click a format to filter events</p>
            </div>
            {selectedFormat && (
              <button
                type="button"
                onClick={() => setSelectedFormat(null)}
                className="inline-flex items-center gap-1 rounded-md border border-[#2A303E] px-2 py-1 text-xs text-[#CBD5E1] hover:bg-[#1B1F28]"
              >
                <X className="h-3 w-3" />
                Clear
              </button>
            )}
          </div>
          {formats.length > 0 ? (
            <div className="space-y-4">
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={formats} margin={{ top: 8, right: 8, left: -12, bottom: 4 }}>
                    <XAxis dataKey="name" stroke="#9CA3AF" fontSize={12} />
                    <YAxis stroke="#6B7280" fontSize={11} allowDecimals={false} />
                    <Tooltip
                      cursor={{ fill: 'rgba(0, 191, 255, 0.08)' }}
                      contentStyle={{
                        backgroundColor: '#0B0D11',
                        border: '1px solid #262B38',
                        borderRadius: '6px',
                        color: '#F5F5F5',
                        fontSize: '12px',
                      }}
                    />
                    <Bar
                      dataKey="count"
                      radius={[4, 4, 0, 0]}
                      cursor="pointer"
                      onClick={(barData) => {
                        const fmtName = (barData as { name?: string })?.name;
                        if (fmtName) toggleFormat(fmtName);
                      }}
                    >
                      {formats.map((entry) => {
                        const isSelected = selectedFormat === entry.name;
                        const dimmed = Boolean(selectedFormat && !isSelected);
                        return (
                          <Cell
                            key={entry.name}
                            fill="#00BFFF"
                            fillOpacity={dimmed ? 0.3 : 1}
                          />
                        );
                      })}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div className="grid grid-cols-1 gap-2 border-t border-[#1D212B] pt-3 sm:grid-cols-3 lg:grid-cols-1">
                {formats.map((fmt) => {
                  const active = selectedFormat === fmt.name;
                  return (
                    <button
                      key={fmt.name}
                      type="button"
                      onClick={() => toggleFormat(fmt.name)}
                      className={`flex items-center justify-between rounded-md border px-3 py-2 text-xs transition-colors ${
                        active
                          ? 'border-[#00BFFF] bg-[#00BFFF]/15 text-[#7DD3FC]'
                          : 'border-[#242936] bg-[#0B0D11] text-[#CBD5E1] hover:border-[#007BA7] hover:text-[#F5F5F5]'
                      }`}
                    >
                      <span className="font-medium">{fmt.name}</span>
                      <span className="font-mono text-[11px] tabular-nums text-[#888888]">
                        {fmt.count}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          ) : (
            <div className="flex h-64 items-center justify-center text-center text-sm text-[#888888]">
              Format distribution appears after first discovery cycle.
            </div>
          )}
        </div>
      </div>

      {/* Filtered Category / Format Events OR Top Upcoming Opportunities */}
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold text-[#F5F5F5]">
              {hasActiveFilter
                ? `${filterTitleParts.join(' · ')} Events (${filteredTotal})`
                : 'Top Upcoming Opportunities'}
            </h2>
            <p className="text-xs text-[#888888]">
              {hasActiveFilter
                ? 'Matching events ranked by student relevance score'
                : 'Ranked by student relevance score and upcoming schedule'}
            </p>
          </div>
          <div className="flex items-center gap-3">
            {hasActiveFilter && (
              <button
                type="button"
                onClick={() => {
                  setSelectedCategory(null);
                  setSelectedFormat(null);
                }}
                className="rounded-md border border-[#2A303E] px-3 py-1.5 text-xs font-medium text-[#CBD5E1] hover:bg-[#1B1F28]"
              >
                Show Top Upcoming
              </button>
            )}
            <button
              type="button"
              onClick={() =>
                hasActiveFilter
                  ? onExploreWithFilters({
                      category: selectedCategory || undefined,
                      eventFormat: selectedFormat || undefined,
                    })
                  : onNavigate('explorer')
              }
              className="text-xs font-medium text-[#00BFFF] hover:underline whitespace-nowrap shrink-0"
            >
              {hasActiveFilter ? 'Open in Event Explorer →' : 'View All Events →'}
            </button>
          </div>
        </div>

        {hasActiveFilter ? (
          loadingFiltered ? (
            <div className="space-y-3">
              {[1, 2, 3].map((i) => (
                <div
                  key={i}
                  className="h-24 animate-pulse rounded-lg border border-[#20242E] bg-[#111318]"
                />
              ))}
            </div>
          ) : filteredError ? (
            <div className="rounded-lg border border-[#FF1744]/40 bg-[#FF1744]/10 p-4 text-sm text-[#FF8A9E]">
              {filteredError}
            </div>
          ) : filteredEvents.length === 0 ? (
            <div className="rounded-lg border border-[#20242E] bg-[#111318] p-8 text-center text-sm text-[#888888]">
              No active events match {filterTitleParts.join(' · ')}. Try clearing one of the filters.
            </div>
          ) : (
            <div className="space-y-3">
              {filteredEvents.map((ev) => (
                <EventListRow key={ev.id} event={ev} timezone={timezone} onSelect={onSelectEvent} />
              ))}
            </div>
          )
        ) : upcoming.length === 0 ? (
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
