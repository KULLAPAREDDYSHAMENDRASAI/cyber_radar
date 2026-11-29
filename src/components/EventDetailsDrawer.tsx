import React from 'react';
import { ExternalLink, X, Trash2 } from 'lucide-react';
import type { CyberEvent } from '../types/radar';
import { formatDateInTz, safeExternalHref, verificationTextColor } from '../utils/formatters';

interface EventDetailsDrawerProps {
  event: CyberEvent | null;
  timezone: string;
  canMutate: boolean;
  onClose: () => void;
  onDelete?: (event: CyberEvent) => void;
}

export const EventDetailsDrawer: React.FC<EventDetailsDrawerProps> = ({
  event,
  timezone,
  canMutate,
  onClose,
  onDelete,
}) => {
  if (!event) return null;

  const officialHref = safeExternalHref(event.official_url);
  const regHref = safeExternalHref(event.registration_url || event.official_url);

  return (
    <div
      className="fixed inset-0 z-40 flex justify-end bg-black/70"
      role="dialog"
      aria-modal="true"
      onClick={onClose}
    >
      <div
        className="flex h-full w-full max-w-2xl flex-col overflow-y-auto border-l border-[#222734] bg-[#111318] p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-4 border-b border-[#20242E] pb-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2 text-xs text-[#888888]">
              <span className="font-medium text-[#00BFFF]">{event.category}</span>
              <span aria-hidden="true">&middot;</span>
              <span>{event.event_type}</span>
              <span aria-hidden="true">&middot;</span>
              <span>{event.difficulty}</span>
              <span aria-hidden="true">&middot;</span>
              <span className={verificationTextColor(event.verification_status)}>
                {event.verification_status}
              </span>
            </div>
            <h2 className="mt-2 text-xl font-semibold text-[#F5F5F5]">{event.event_title}</h2>
            <p className="mt-1 text-sm text-[#A3ACB9]">
              Organized by <span className="text-[#F5F5F5]">{event.organizer}</span> &middot; Discovered via {event.source_name}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-md p-2 text-[#888888] hover:bg-[#1A1E27] hover:text-[#F5F5F5]"
            aria-label="Close details"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Action Links Bar */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-b border-[#20242E] pb-4">
          <div className="flex flex-wrap items-center gap-3">
            {regHref && (
              <a
                href={regHref}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-2 rounded-md bg-[#007BA7] px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-[#0094C8] whitespace-nowrap shrink-0"
              >
                Official Registration
                <ExternalLink className="h-4 w-4" />
              </a>
            )}
            {officialHref && (
              <a
                href={officialHref}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-2 rounded-md border border-[#2C3344] px-4 py-2 text-sm font-medium text-[#F5F5F5] transition-colors hover:bg-[#1A1E27] whitespace-nowrap shrink-0"
              >
                Official Event Page
                <ExternalLink className="h-4 w-4" />
              </a>
            )}
          </div>
          {canMutate && onDelete && (
            <button
              type="button"
              onClick={() => onDelete(event)}
              className="inline-flex items-center gap-1.5 rounded-md border border-[#FF1744]/40 px-3 py-2 text-xs font-medium text-[#FF6B81] hover:bg-[#FF1744]/10"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Remove
            </button>
          )}
        </div>

        {/* Key Metadata Grid */}
        <div className="mt-5 grid grid-cols-1 gap-4 border-b border-[#20242E] pb-5 sm:grid-cols-2">
          <div>
            <div className="text-xs text-[#888888]">Start ({timezone})</div>
            <div className="mt-1 font-mono text-sm tabular-nums text-[#F5F5F5]">
              {formatDateInTz(event.start_datetime, timezone)}
            </div>
            <div className="mt-0.5 font-mono text-xs text-[#888888]">
              Event TZ: {event.timezone}
            </div>
          </div>
          <div>
            <div className="text-xs text-[#888888]">Registration Deadline</div>
            <div className="mt-1 font-mono text-sm tabular-nums text-[#F5F5F5]">
              {event.registration_deadline
                ? formatDateInTz(event.registration_deadline, timezone)
                : 'Not specified'}
            </div>
            <div className="mt-0.5 text-xs text-[#A3ACB9]">{event.registration_status}</div>
          </div>
          <div>
            <div className="text-xs text-[#888888]">Format &amp; Venue</div>
            <div className="mt-1 text-sm text-[#F5F5F5]">
              {event.event_format} &middot; {event.venue}
            </div>
            {event.online_details && event.online_details !== 'Not specified' && (
              <div className="mt-0.5 text-xs text-[#A3ACB9]">{event.online_details}</div>
            )}
          </div>
          <div>
            <div className="text-xs text-[#888888]">Fee, Relevance &amp; Distance</div>
            <div className="mt-1 font-mono text-sm tabular-nums text-[#F5F5F5]">
              {event.fee} &middot; Score {event.relevance_score}/100
            </div>
            <div className="mt-0.5 font-mono text-xs tabular-nums text-[#A3ACB9]">
              {event.distance_from_chennai !== null
                ? `Chennai: ${event.distance_from_chennai} km`
                : 'Chennai: N/A'}{' '}
              &middot;{' '}
              {event.distance_from_bengaluru !== null
                ? `Bengaluru: ${event.distance_from_bengaluru} km`
                : 'Bengaluru: N/A'}
            </div>
          </div>
        </div>

        {/* AI Summary & Student Relevance */}
        <div className="mt-5 space-y-4 border-b border-[#20242E] pb-5">
          <div>
            <h3 className="text-sm font-semibold text-[#F5F5F5]">Overview &amp; Description</h3>
            <p className="mt-1.5 text-sm leading-relaxed text-[#CBD5E1]">
              {event.ai_explanation || event.ai_summary || event.description || 'Not specified'}
            </p>
          </div>
          {event.why_attend && (
            <div>
              <h3 className="text-sm font-semibold text-[#F5F5F5]">Why It Matters for Students</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-[#CBD5E1]">{event.why_attend}</p>
            </div>
          )}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <h4 className="text-xs font-medium text-[#888888]">Prerequisites</h4>
              <p className="mt-1 text-sm text-[#E2E8F0]">{event.prerequisites}</p>
            </div>
            <div>
              <h4 className="text-xs font-medium text-[#888888]">Certificates / Prizes / Networking</h4>
              <p className="mt-1 text-sm text-[#E2E8F0]">
                Cert: {event.certificate_available} &middot; Prizes: {event.prize_info}
              </p>
            </div>
          </div>
          {event.preparation_topics && event.preparation_topics.length > 0 && (
            <div>
              <h4 className="text-xs font-medium text-[#888888]">Recommended Preparation Topics</h4>
              <p className="mt-1 text-sm text-[#00BFFF]">
                {event.preparation_topics.join(' · ')}
              </p>
            </div>
          )}
        </div>

        {/* Learning Resources */}
        <div className="mt-5 border-b border-[#20242E] pb-5">
          <h3 className="text-sm font-semibold text-[#F5F5F5]">Verified Learning Resources</h3>
          {event.resources.length === 0 ? (
            <p className="mt-2 text-xs text-[#888888]">No specific resources linked.</p>
          ) : (
            <ul className="mt-3 space-y-3">
              {event.resources.map((res) => {
                const resHref = safeExternalHref(res.resource_url);
                return (
                  <li key={res.id} className="rounded-md border border-[#20242E] bg-[#0B0D11] p-3">
                    <div className="flex items-center justify-between gap-3">
                      {resHref ? (
                        <a
                          href={resHref}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#00BFFF] hover:underline"
                        >
                          {res.resource_name}
                          <ExternalLink className="h-3.5 w-3.5" />
                        </a>
                      ) : (
                        <span className="text-sm font-semibold text-[#F5F5F5]">{res.resource_name}</span>
                      )}
                      <span className="text-xs text-[#888888]">{res.preparation_topic}</span>
                    </div>
                    <p className="mt-1 text-xs leading-relaxed text-[#A3ACB9]">
                      {res.resource_description}
                    </p>
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        {/* Verification & Audit Metadata */}
        <div className="mt-5 space-y-2 text-xs text-[#888888]">
          <div>
            Verification Notes: <span className="text-[#CBD5E1]">{event.verification_notes || 'Pending verification'}</span>
          </div>
          <div>
            AI Engine: <span className="text-[#CBD5E1]">{event.ai_engine}</span> &middot; Last Verified:{' '}
            <span className="font-mono">{formatDateInTz(event.last_verified_at, timezone)}</span>
          </div>
          {event.sources.length > 0 && (
            <div>
              Sources: {event.sources.map((s) => s.source_name).join(' · ')}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
