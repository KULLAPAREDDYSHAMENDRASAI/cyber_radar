import React, { useMemo } from 'react';
import type { CyberEvent, RadarLocation } from '../types/radar';

interface RadarMapProps {
  locations: RadarLocation[];
  events: CyberEvent[];
  onSelectEvent: (ev: CyberEvent) => void;
}

export const RadarMap: React.FC<RadarMapProps> = ({ locations, events, onSelectEvent }) => {
  const width = 760;
  const height = 360;

  const { project, kmToPx } = useMemo(() => {
    const allLats = [
      ...locations.map((l) => l.latitude),
      ...events.filter((e) => e.latitude !== null).map((e) => e.latitude as number),
      11.2,
      14.8,
    ];
    const allLons = [
      ...locations.map((l) => l.longitude),
      ...events.filter((e) => e.longitude !== null).map((e) => e.longitude as number),
      75.5,
      82.2,
    ];

    const minLat = Math.min(...allLats) - 0.8;
    const maxLat = Math.max(...allLats) + 0.8;
    const minLon = Math.min(...allLons) - 1.2;
    const maxLon = Math.max(...allLons) + 1.2;

    const proj = (lat: number, lon: number) => {
      const x = ((lon - minLon) / Math.max(0.1, maxLon - minLon)) * (width - 80) + 40;
      const y = height - (((lat - minLat) / Math.max(0.1, maxLat - minLat)) * (height - 60) + 30);
      return { x, y };
    };

    const pxPerDegLat = (height - 60) / Math.max(0.1, maxLat - minLat);
    const kmToPixel = (km: number) => (km / 111.32) * pxPerDegLat;

    return { project: proj, kmToPx: kmToPixel };
  }, [locations, events]);

  const geoEvents = events.filter((e) => e.latitude !== null && e.longitude !== null);

  return (
    <div className="rounded-lg border border-[#20242E] bg-[#111318] p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-[#F5F5F5]">Geospatial Radius Map</h3>
          <p className="text-xs text-[#888888]">
            Straight-line Haversine search coverage around configured city hubs
          </p>
        </div>
        <div className="flex items-center gap-4 text-xs text-[#A3ACB9]">
          <span>Hub Center: Cyan Ring</span>
          <span>&middot;</span>
          <span>Event Pin: Red/Blue Marker</span>
        </div>
      </div>

      <div className="overflow-hidden rounded-md border border-[#1B1F28] bg-[#07090D]">
        <svg viewBox={`0 0 ${width} ${height}`} className="h-[300px] w-full">
          {/* Subtle coordinate grid */}
          {[0.2, 0.4, 0.6, 0.8].map((f) => (
            <React.Fragment key={f}>
              <line
                x1={0}
                y1={height * f}
                x2={width}
                y2={height * f}
                stroke="#161A23"
                strokeWidth="1"
              />
              <line
                x1={width * f}
                y1={0}
                x2={width * f}
                y2={height}
                stroke="#161A23"
                strokeWidth="1"
              />
            </React.Fragment>
          ))}

          {/* Configured Location Radius Circles */}
          {locations.map((loc) => {
            const pt = project(loc.latitude, loc.longitude);
            const r = Math.min(kmToPx(loc.search_radius_km), 240);
            return (
              <g key={loc.id}>
                <circle
                  cx={pt.x}
                  cy={pt.y}
                  r={r}
                  fill={loc.is_enabled ? 'rgba(0, 191, 255, 0.06)' : 'rgba(136, 136, 136, 0.03)'}
                  stroke={loc.is_enabled ? '#007BA7' : '#374151'}
                  strokeDasharray="4 4"
                  strokeWidth="1.25"
                />
                <circle
                  cx={pt.x}
                  cy={pt.y}
                  r={5}
                  fill={loc.is_enabled ? '#00BFFF' : '#6B7280'}
                />
                <text
                  x={pt.x + 10}
                  y={pt.y + 4}
                  fill="#F5F5F5"
                  fontSize="12"
                  fontWeight="600"
                >
                  {loc.city} ({loc.search_radius_km} km)
                </text>
              </g>
            );
          })}

          {/* Discovered Physical / Hybrid Event Pins */}
          {geoEvents.map((ev) => {
            const pt = project(ev.latitude as number, ev.longitude as number);
            const isVerified = ev.verification_status === 'Verified';
            return (
              <g
                key={ev.id}
                className="cursor-pointer"
                onClick={() => onSelectEvent(ev)}
              >
                <circle
                  cx={pt.x}
                  cy={pt.y}
                  r={6.5}
                  fill={isVerified ? '#00BFFF' : '#FF1744'}
                  stroke="#050505"
                  strokeWidth="1.5"
                />
                <title>{`${ev.event_title} (${ev.venue})`}</title>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
};
