import React from 'react';
import { ExternalLink, MapPin, Globe } from 'lucide-react';
import type { CyberEvent } from '../types/radar';
import {
  formatDateInTz,
  isUrgentDeadline,
  safeExternalHref,
  verificationTextColor,
} from '../utils/formatters';

interface EventListRowProps {
  event: CyberEvent;
  timezone: string;
  onSelect: (ev: CyberEvent) => void;
}

export const EventListRow: React.FC<EventListRowProps> = ({ event, timezone, onSelect }) => {
  const urgent = isUrgentDeadline(event.registration_deadline);
  const regHref = safeExternalHref(event.registration_url || event.official_url);

  const locationSummary =
    event.event_format === 'Online'
      ? 'Global Online'
      : [
          event.venue !== 'Not specified' ? event.venue : event.city || 'Physical',
          event.near_chennai && event.distance_from_chennai !== null
            ? `${event.distance_from_chennai} km from Chennai`
            : null,
          event.near_bengaluru && event.distance_from_bengaluru !== null
            ? `${event.distance_from_bengaluru} km from Bengaluru`
            : null,
        ]
          .filter(Boolean)
          .join(' · ');

  return (
    <div
      onClick={() => onSelect(event)}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          onSelect(event);
        }
      }}
      className="group cursor-pointer rounded-lg border border-[#20242E] bg-[#111318] p-4 transition-colors hover:border-[#007BA7]"
    >
      <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2 text-xs text-[#888888]">
            <span className="font-medium text-[#00BFFF]">{event.category}</span>
            <span aria-hidden="true">&middot;</span>
            <span>{event.event_type}</span>
            <span aria-hidden="true">&middot;</span>
            <span>{event.difficulty}</span>
            <span aria-hidden="true">&middot;</span>
            <span>{event.fee}</span>
            <span aria-hidden="true">&middot;</span>
            <span className={verificationTextColor(event.verification_status)}>
              {event.verification_status}
            </span>
          </div>

          <h3 className="mt-1.5 text-base font-semibold text-[#F5F5F5] group-hover:text-[#00BFFF]">
            {event.event_title}
          </h3>

          <div className="mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-[#A3ACB9]">
            <span>{event.organizer}</span>
            <span className="inline-flex items-center gap-1">
              {event.event_format === 'Online' ? (
                <Globe className="h-3.5 w-3.5 text-[#00BFFF]" />
              ) : (
                <MapPin className="h-3.5 w-3.5 text-[#00BFFF]" />
              )}
              {locationSummary}
            </span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-5 shrink-0">
          <div className="text-left lg:text-right">
            <div className="font-mono text-xs tabular-nums text-[#F5F5F5]">
              {formatDateInTz(event.start_datetime, timezone)}
            </div>
            <div
              className={`mt-0.5 font-mono text-xs tabular-nums ${
                urgent ? 'font-semibold text-[#FF1744]' : 'text-[#888888]'
              }`}
            >
              {event.registration_deadline
                ? `${urgent ? 'Urgent Deadline: ' : 'Deadline: '}${formatDateInTz(
                    event.registration_deadline,
                    timezone
                  )}`
                : event.registration_status}
            </div>
          </div>

          <div className="text-right">
            <div className="font-mono text-sm font-semibold tabular-nums text-[#00BFFF]">
              {event.relevance_score}/100
            </div>
            <div className="text-[11px] text-[#888888]">Relevance</div>
          </div>

          {regHref && (
            <a
              href={regHref}
              target="_blank"
              rel="noopener noreferrer"
              onClick={(e) => e.stopPropagation()}
              className="inline-flex items-center gap-1.5 rounded-md border border-[#2C3444] bg-[#0B0D11] px-3 py-1.5 text-xs font-medium text-[#F5F5F5] transition-colors hover:border-[#00BFFF] hover:text-[#00BFFF] whitespace-nowrap shrink-0"
            >
              Register
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
          )}
        </div>
      </div>
    </div>
  );
};
