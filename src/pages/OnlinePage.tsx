import React, { useEffect, useState } from 'react';
import { radarApi } from '../services/api';
import type { CyberEvent } from '../types/radar';
import { EventListRow } from '../components/EventListRow';

interface OnlinePageProps {
  timezone: string;
  refreshSignal: number;
  onSelectEvent: (ev: CyberEvent) => void;
}

export const OnlinePage: React.FC<OnlinePageProps> = ({
  timezone,
  refreshSignal,
  onSelectEvent,
}) => {
  const [events, setEvents] = useState<CyberEvent[]>([]);
  const [typeFilter, setTypeFilter] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      try {
        const res = await radarApi.listEvents({
          location: 'online',
          sort_by: 'relevance_score',
          sort_dir: 'desc',
          page_size: 80,
        });
        if (active) setEvents(res.items);
      } finally {
        if (active) setLoading(false);
      }
    };
    load();
    return () => {
      active = false;
    };
  }, [refreshSignal]);

  const filtered = typeFilter
    ? events.filter((e) => e.event_type.toLowerCase().includes(typeFilter.toLowerCase()))
    : events;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-lg border border-[#20242E] bg-[#111318] p-4">
        <div>
          <h2 className="text-base font-semibold text-[#F5F5F5]">Global Online Opportunities</h2>
          <p className="text-xs text-[#888888]">
            Verified remote CTFs, webinars, virtual hackathons, and hybrid conferences displayed in {timezone}
          </p>
        </div>

        <div className="flex items-center gap-1 rounded-md border border-[#20242E] bg-[#050505] p-1">
          {[
            { label: 'All', val: '' },
            { label: 'CTFs', val: 'CTF' },
            { label: 'Hackathons', val: 'Hackathon' },
            { label: 'Webinars', val: 'Webinar' },
            { label: 'Conferences', val: 'Conference' },
          ].map((tab) => (
            <button
              key={tab.label}
              type="button"
              onClick={() => setTypeFilter(tab.val)}
              className={`rounded px-3 py-1 text-xs font-medium transition-colors whitespace-nowrap shrink-0 ${
                typeFilter === tab.val
                  ? 'bg-[#007BA7] text-white'
                  : 'text-[#A3ACB9] hover:text-[#F5F5F5]'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-24 animate-pulse rounded-lg border border-[#20242E] bg-[#111318]" />
          ))}
        </div>
      ) : filtered.length === 0 ? (
        <div className="rounded-lg border border-[#20242E] bg-[#111318] p-8 text-center text-sm text-[#888888]">
          No global online cybersecurity events match this filter yet.
        </div>
      ) : (
        <div className="space-y-3">
          {filtered.map((ev) => (
            <EventListRow key={ev.id} event={ev} timezone={timezone} onSelect={onSelectEvent} />
          ))}
        </div>
      )}
    </div>
  );
};
