import React, { useEffect, useState } from 'react';
import { radarApi } from '../services/api';
import type { CyberEvent, RadarLocation } from '../types/radar';
import { RadarMap } from '../components/RadarMap';
import { EventListRow } from '../components/EventListRow';

interface NearbyPageProps {
  locations: RadarLocation[];
  timezone: string;
  refreshSignal: number;
  onSelectEvent: (ev: CyberEvent) => void;
}

export const NearbyPage: React.FC<NearbyPageProps> = ({
  locations,
  timezone,
  refreshSignal,
  onSelectEvent,
}) => {
  const [chennaiEvents, setChennaiEvents] = useState<CyberEvent[]>([]);
  const [bengaluruEvents, setBengaluruEvents] = useState<CyberEvent[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      try {
        const [ch, blr] = await Promise.all([
          radarApi.listEvents({ location: 'chennai', sort_by: 'distance', sort_dir: 'asc', page_size: 50 }),
          radarApi.listEvents({ location: 'bengaluru', sort_by: 'distance', sort_dir: 'asc', page_size: 50 }),
        ]);
        if (active) {
          setChennaiEvents(ch.items);
          setBengaluruEvents(blr.items);
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    load();
    return () => {
      active = false;
    };
  }, [refreshSignal]);

  const combined = Array.from(
    new Map([...chennaiEvents, ...bengaluruEvents].map((e) => [e.id, e])).values()
  );

  const chennaiLoc = locations.find((l) => l.city.toLowerCase() === 'chennai');
  const blrLoc = locations.find((l) => l.city.toLowerCase().includes('bengaluru'));

  return (
    <div className="space-y-8">
      <RadarMap locations={locations} events={combined} onSelectEvent={onSelectEvent} />

      {/* Section A: Chennai */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#20242E] pb-2">
          <h2 className="text-lg font-semibold text-[#F5F5F5]">
            Chennai Region ({chennaiLoc?.search_radius_km ?? 200} km Radius)
          </h2>
          <span className="font-mono text-xs tabular-nums text-[#888888]">
            {chennaiEvents.length} events &middot; Center 13.0827&deg; N, 80.2707&deg; E
          </span>
        </div>
        {loading ? (
          <div className="h-24 animate-pulse rounded-lg border border-[#20242E] bg-[#111318]" />
        ) : chennaiEvents.length === 0 ? (
          <div className="rounded-lg border border-[#20242E] bg-[#111318] p-6 text-sm text-[#888888]">
            No verified physical events discovered within {chennaiLoc?.search_radius_km ?? 200} km of Chennai yet.
          </div>
        ) : (
          <div className="space-y-3">
            {chennaiEvents.map((ev) => (
              <EventListRow key={ev.id} event={ev} timezone={timezone} onSelect={onSelectEvent} />
            ))}
          </div>
        )}
      </section>

      {/* Section B: Bengaluru */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#20242E] pb-2">
          <h2 className="text-lg font-semibold text-[#F5F5F5]">
            Bengaluru Region ({blrLoc?.search_radius_km ?? 200} km Radius)
          </h2>
          <span className="font-mono text-xs tabular-nums text-[#888888]">
            {bengaluruEvents.length} events &middot; Center 12.9716&deg; N, 77.5946&deg; E
          </span>
        </div>
        {loading ? (
          <div className="h-24 animate-pulse rounded-lg border border-[#20242E] bg-[#111318]" />
        ) : bengaluruEvents.length === 0 ? (
          <div className="rounded-lg border border-[#20242E] bg-[#111318] p-6 text-sm text-[#888888]">
            No verified physical events discovered within {blrLoc?.search_radius_km ?? 200} km of Bengaluru yet.
          </div>
        ) : (
          <div className="space-y-3">
            {bengaluruEvents.map((ev) => (
              <EventListRow key={ev.id} event={ev} timezone={timezone} onSelect={onSelectEvent} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
};
