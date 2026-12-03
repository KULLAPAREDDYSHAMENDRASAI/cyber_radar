import React, { useEffect, useState } from 'react';
import { Plus, Search } from 'lucide-react';
import { radarApi } from '../services/api';
import type { CyberEvent } from '../types/radar';
import { CYBER_CATEGORIES } from '../utils/formatters';
import { EventListRow } from '../components/EventListRow';

import type { ExplorerFilterPreset } from './OverviewPage';

interface ExplorerPageProps {
  timezone: string;
  canMutate: boolean;
  refreshSignal: number;
  initialPreset?: (ExplorerFilterPreset & { nonce: number }) | null;
  onSelectEvent: (ev: CyberEvent) => void;
  onOpenAddEvent: () => void;
}

export const ExplorerPage: React.FC<ExplorerPageProps> = ({
  timezone,
  canMutate,
  refreshSignal,
  initialPreset,
  onSelectEvent,
  onOpenAddEvent,
}) => {
  const [events, setEvents] = useState<CyberEvent[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [q, setQ] = useState('');
  const [locationFilter, setLocationFilter] = useState('');
  const [category, setCategory] = useState(initialPreset?.category || '');
  const [difficulty, setDifficulty] = useState('');
  const [eventFormat, setEventFormat] = useState(initialPreset?.eventFormat || '');
  const [freeFilter, setFreeFilter] = useState('');
  const [verificationStatus, setVerificationStatus] = useState(
    initialPreset?.verificationStatus || ''
  );
  const [sortBy, setSortBy] = useState(initialPreset?.sortBy || 'start_datetime');
  const [sortDir, setSortDir] = useState(initialPreset?.sortDir || 'asc');
  const [page, setPage] = useState(1);

  useEffect(() => {
    if (!initialPreset) return;
    setQ('');
    setLocationFilter('');
    setCategory(initialPreset.category || '');
    setDifficulty('');
    setEventFormat(initialPreset.eventFormat || '');
    setFreeFilter('');
    setVerificationStatus(initialPreset.verificationStatus || '');
    setSortBy(initialPreset.sortBy || 'start_datetime');
    setSortDir(initialPreset.sortDir || 'asc');
    setPage(1);
  }, [initialPreset]);

  const hasFilters = Boolean(
    q ||
      locationFilter ||
      category ||
      difficulty ||
      eventFormat ||
      freeFilter ||
      verificationStatus
  );

  const resetFilters = () => {
    setQ('');
    setLocationFilter('');
    setCategory('');
    setDifficulty('');
    setEventFormat('');
    setFreeFilter('');
    setVerificationStatus('');
    setSortBy('start_datetime');
    setSortDir('asc');
    setPage(1);
  };

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      try {
        const res = await radarApi.listEvents({
          q: q || undefined,
          location: locationFilter || undefined,
          category: category || undefined,
          difficulty: difficulty || undefined,
          event_format: eventFormat || undefined,
          is_free: freeFilter === 'free' ? true : freeFilter === 'paid' ? false : undefined,
          verification_status: verificationStatus || undefined,
          sort_by: sortBy,
          sort_dir: sortDir,
          page,
          page_size: 20,
        });
        if (active) {
          setEvents(res.items);
          setTotal(res.total);
        }
      } catch {
        if (active) setEvents([]);
      } finally {
        if (active) setLoading(false);
      }
    };
    load();
    return () => {
      active = false;
    };
  }, [q, locationFilter, category, difficulty, eventFormat, freeFilter, verificationStatus, sortBy, sortDir, page, refreshSignal]);

  return (
    <div className="space-y-5">
      {/* Search & Controls */}
      <div className="rounded-lg border border-[#20242E] bg-[#111318] p-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#888888]" />
            <input
              type="text"
              value={q}
              onChange={(e) => {
                setPage(1);
                setQ(e.target.value);
              }}
              placeholder="Search event titles, organizers, venues, or topics..."
              className="w-full rounded-md border border-[#262B38] bg-[#050505] py-2 pl-9 pr-3 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
            />
          </div>

          <div className="flex items-center gap-3">
            <select
              value={`${sortBy}:${sortDir}`}
              onChange={(e) => {
                const [sb, sd] = e.target.value.split(':');
                setSortBy(sb);
                setSortDir(sd);
              }}
              className="rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-xs text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
            >
              <option value="start_datetime:asc">Sort: Upcoming Date</option>
              <option value="relevance_score:desc">Sort: Relevance Score</option>
              <option value="distance:asc">Sort: Nearest Distance</option>
              <option value="registration_deadline:asc">Sort: Registration Deadline</option>
            </select>

            {canMutate && (
              <button
                type="button"
                onClick={onOpenAddEvent}
                className="inline-flex items-center gap-1.5 rounded-md bg-[#007BA7] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[#0094C8] whitespace-nowrap shrink-0"
              >
                <Plus className="h-4 w-4" />
                Add Event
              </button>
            )}
          </div>
        </div>

        {/* Filter Row */}
        <div className="mt-3 grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
          <select
            value={locationFilter}
            onChange={(e) => {
              setPage(1);
              setLocationFilter(e.target.value);
            }}
            className="rounded-md border border-[#262B38] bg-[#050505] px-2.5 py-1.5 text-xs text-[#E5E7EB]"
          >
            <option value="">All Locations</option>
            <option value="chennai">Near Chennai</option>
            <option value="bengaluru">Near Bengaluru</option>
            <option value="online">Global Online</option>
          </select>

          <select
            value={category}
            onChange={(e) => {
              setPage(1);
              setCategory(e.target.value);
            }}
            className="rounded-md border border-[#262B38] bg-[#050505] px-2.5 py-1.5 text-xs text-[#E5E7EB]"
          >
            <option value="">All Categories</option>
            {CYBER_CATEGORIES.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>

          <select
            value={difficulty}
            onChange={(e) => {
              setPage(1);
              setDifficulty(e.target.value);
            }}
            className="rounded-md border border-[#262B38] bg-[#050505] px-2.5 py-1.5 text-xs text-[#E5E7EB]"
          >
            <option value="">All Difficulties</option>
            <option value="Beginner">Beginner</option>
            <option value="Intermediate">Intermediate</option>
            <option value="Advanced">Advanced</option>
          </select>

          <select
            value={eventFormat}
            onChange={(e) => {
              setPage(1);
              setEventFormat(e.target.value);
            }}
            className="rounded-md border border-[#262B38] bg-[#050505] px-2.5 py-1.5 text-xs text-[#E5E7EB]"
          >
            <option value="">All Formats</option>
            <option value="Physical">Physical</option>
            <option value="Online">Online</option>
            <option value="Hybrid">Hybrid</option>
          </select>

          <select
            value={freeFilter}
            onChange={(e) => {
              setPage(1);
              setFreeFilter(e.target.value);
            }}
            className="rounded-md border border-[#262B38] bg-[#050505] px-2.5 py-1.5 text-xs text-[#E5E7EB]"
          >
            <option value="">Free &amp; Paid</option>
            <option value="free">Free Only</option>
            <option value="paid">Paid</option>
          </select>

          <select
            value={verificationStatus}
            onChange={(e) => {
              setPage(1);
              setVerificationStatus(e.target.value);
            }}
            className="rounded-md border border-[#262B38] bg-[#050505] px-2.5 py-1.5 text-xs text-[#E5E7EB]"
          >
            <option value="">All Verification</option>
            <option value="Verified">Verified</option>
            <option value="Partially Verified">Partially Verified</option>
            <option value="Unverified">Unverified</option>
            <option value="Cancelled">Cancelled</option>
            <option value="Postponed">Postponed</option>
          </select>
        </div>
      </div>

      {/* Results Header */}
      <div className="flex items-center justify-between text-xs text-[#888888]">
        <div className="flex items-center gap-3">
          <span className="font-mono tabular-nums">{total} matching events</span>
          {hasFilters && (
            <button
              type="button"
              onClick={resetFilters}
              className="text-[#00BFFF] hover:underline"
            >
              Reset filters
            </button>
          )}
        </div>
        <span className="font-mono tabular-nums">Page {page}</span>
      </div>

      {/* List */}
      {loading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-24 animate-pulse rounded-lg border border-[#20242E] bg-[#111318]" />
          ))}
        </div>
      ) : events.length === 0 ? (
        <div className="rounded-lg border border-[#20242E] bg-[#111318] p-8 text-center text-sm text-[#888888]">
          No events match your active filters.
        </div>
      ) : (
        <div className="space-y-3">
          {events.map((ev) => (
            <EventListRow key={ev.id} event={ev} timezone={timezone} onSelect={onSelectEvent} />
          ))}
        </div>
      )}

      {total > 20 && (
        <div className="flex items-center justify-end gap-3 pt-2">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            className="rounded-md border border-[#262B38] px-3 py-1.5 text-xs text-[#F5F5F5] disabled:opacity-40"
          >
            Previous
          </button>
          <button
            type="button"
            disabled={page * 20 >= total}
            onClick={() => setPage((p) => p + 1)}
            className="rounded-md border border-[#262B38] px-3 py-1.5 text-xs text-[#F5F5F5] disabled:opacity-40"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
};
