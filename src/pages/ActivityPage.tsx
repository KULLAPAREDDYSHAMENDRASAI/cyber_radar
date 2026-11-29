import React, { useEffect, useState } from 'react';
import { Play, RefreshCw } from 'lucide-react';
import { radarApi } from '../services/api';
import type { SchedulerStatus, SearchLogRecord } from '../types/radar';
import { formatDateInTz } from '../utils/formatters';

interface ActivityPageProps {
  timezone: string;
  runningSearch: boolean;
  refreshSignal: number;
  onRunSearch: () => void;
}

export const ActivityPage: React.FC<ActivityPageProps> = ({
  timezone,
  runningSearch,
  refreshSignal,
  onRunSearch,
}) => {
  const [scheduler, setScheduler] = useState<SchedulerStatus | null>(null);
  const [logs, setLogs] = useState<SearchLogRecord[]>([]);
  const [loading, setLoading] = useState(true);

  const loadHistory = async () => {
    setLoading(true);
    try {
      const res = await radarApi.getSearchHistory(80);
      setScheduler(res.scheduler);
      setLogs(res.logs);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, [refreshSignal]);

  const totals = logs.slice(0, 9).reduce(
    (acc, row) => ({
      found: acc.found + row.events_found,
      verified: acc.verified + row.events_verified,
      rejected: acc.rejected + row.events_rejected,
      failures: acc.failures + (row.status === 'unavailable' || row.status === 'failed' ? 1 : 0),
    }),
    { found: 0, verified: 0, rejected: 0, failures: 0 }
  );

  return (
    <div className="space-y-6">
      {/* Scheduler Summary */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
        <div className="rounded-lg border border-[#20242E] bg-[#111318] p-4">
          <div className="text-xs text-[#888888]">Daily Scheduler</div>
          <div className="mt-1.5 text-base font-semibold text-[#F5F5F5]">
            {scheduler?.running ? 'Active (08:00 IST)' : 'Paused'}
          </div>
          <div className="mt-0.5 font-mono text-xs text-[#888888]">{scheduler?.timezone || timezone}</div>
        </div>
        <div className="rounded-lg border border-[#20242E] bg-[#111318] p-4">
          <div className="text-xs text-[#888888]">Next Scheduled Search</div>
          <div className="mt-1.5 font-mono text-xs tabular-nums text-[#00BFFF]">
            {scheduler?.next_run_time ? formatDateInTz(scheduler.next_run_time, timezone) : 'Not scheduled'}
          </div>
        </div>
        <div className="rounded-lg border border-[#20242E] bg-[#111318] p-4">
          <div className="text-xs text-[#888888]">Latest Batch Totals</div>
          <div className="mt-1.5 font-mono text-sm tabular-nums text-[#F5F5F5]">
            {totals.found} found &middot; {totals.verified} kept &middot; {totals.rejected} filtered
          </div>
        </div>
        <div className="flex items-center justify-between rounded-lg border border-[#20242E] bg-[#111318] p-4">
          <div>
            <div className="text-xs text-[#888888]">Source Failures</div>
            <div
              className={`mt-1 font-mono text-xl font-semibold tabular-nums ${
                totals.failures > 0 ? 'text-amber-400' : 'text-[#00BFFF]'
              }`}
            >
              {totals.failures}
            </div>
          </div>
          <button
            type="button"
            onClick={onRunSearch}
            disabled={runningSearch}
            className="inline-flex items-center gap-1.5 rounded-md bg-[#007BA7] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[#0094C8] disabled:opacity-60 whitespace-nowrap"
          >
            <Play className="h-3.5 w-3.5" />
            {runningSearch ? 'Running...' : 'Run Now'}
          </button>
        </div>
      </div>

      {/* Connector Health Table */}
      <div className="rounded-lg border border-[#20242E] bg-[#111318] p-5">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-[#F5F5F5]">Source Connector Health &amp; Run Logs</h2>
            <p className="text-xs text-[#888888]">
              Independent connector execution telemetry across CTFtime, Devfolio, OWASP, Luma, Eventbrite, Meetup, BSides, Unstop, and community calendars
            </p>
          </div>
          <button
            type="button"
            onClick={loadHistory}
            className="inline-flex items-center gap-1.5 rounded-md border border-[#2C3344] px-3 py-1.5 text-xs text-[#E5E7EB] hover:bg-[#1B1F28]"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        </div>

        {loading ? (
          <div className="h-32 animate-pulse rounded-md bg-[#0B0D11]" />
        ) : logs.length === 0 ? (
          <p className="py-6 text-center text-sm text-[#888888]">
            No discovery runs recorded yet. Click &ldquo;Run Now&rdquo; to execute the live multi-source agent.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#20242E] text-[#888888]">
                <tr>
                  <th className="py-2 pr-4 font-medium">Started</th>
                  <th className="py-2 pr-4 font-medium">Source</th>
                  <th className="py-2 pr-4 font-medium">Status</th>
                  <th className="py-2 pr-4 font-medium text-right">Found</th>
                  <th className="py-2 pr-4 font-medium text-right">Added</th>
                  <th className="py-2 pr-4 font-medium text-right">Updated</th>
                  <th className="py-2 pr-4 font-medium text-right">Filtered</th>
                  <th className="py-2 font-medium">Notes / Errors</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1A1E27]">
                {logs.map((row) => (
                  <tr key={row.id} className="hover:bg-[#161922]">
                    <td className="py-2.5 pr-4 font-mono tabular-nums text-[#A3ACB9]">
                      {formatDateInTz(row.search_started_at, timezone)}
                    </td>
                    <td className="py-2.5 pr-4 font-medium text-[#F5F5F5]">{row.source_name}</td>
                    <td
                      className={`py-2.5 pr-4 font-medium ${
                        row.status === 'success'
                          ? 'text-[#00BFFF]'
                          : row.status === 'unavailable' || row.status === 'rate_limited'
                            ? 'text-amber-400'
                            : 'text-[#FF1744]'
                      }`}
                    >
                      {row.status}
                    </td>
                    <td className="py-2.5 pr-4 text-right font-mono tabular-nums text-[#E5E7EB]">
                      {row.events_found}
                    </td>
                    <td className="py-2.5 pr-4 text-right font-mono tabular-nums text-[#00BFFF]">
                      {row.events_added}
                    </td>
                    <td className="py-2.5 pr-4 text-right font-mono tabular-nums text-[#E5E7EB]">
                      {row.events_updated}
                    </td>
                    <td className="py-2.5 pr-4 text-right font-mono tabular-nums text-[#888888]">
                      {row.events_rejected}
                    </td>
                    <td className="py-2.5 max-w-xs truncate text-[#888888]" title={row.errors || ''}>
                      {row.errors || 'Healthy'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
