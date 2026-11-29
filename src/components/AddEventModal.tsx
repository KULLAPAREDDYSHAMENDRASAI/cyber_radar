import React, { useState } from 'react';
import { Plus, X } from 'lucide-react';
import { radarApi } from '../services/api';
import type { CyberEvent } from '../types/radar';
import { CYBER_CATEGORIES } from '../utils/formatters';

interface AddEventModalProps {
  open: boolean;
  onClose: () => void;
  onCreated: (ev: CyberEvent) => void;
}

export const AddEventModal: React.FC<AddEventModalProps> = ({ open, onClose, onCreated }) => {
  const [title, setTitle] = useState('');
  const [organizer, setOrganizer] = useState('');
  const [officialUrl, setOfficialUrl] = useState('');
  const [registrationUrl, setRegistrationUrl] = useState('');
  const [category, setCategory] = useState('Capture The Flag competitions');
  const [eventFormat, setEventFormat] = useState('Online');
  const [difficulty, setDifficulty] = useState('Intermediate');
  const [city, setCity] = useState('');
  const [venue, setVenue] = useState('');
  const [startDatetime, setStartDatetime] = useState('');
  const [fee, setFee] = useState('Free');
  const [description, setDescription] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const created = await radarApi.createEvent({
        event_title: title.trim(),
        organizer: organizer.trim() || 'Not specified',
        official_url: officialUrl.trim(),
        registration_url: registrationUrl.trim() || officialUrl.trim(),
        category,
        event_format: eventFormat,
        difficulty,
        city: city.trim() || null,
        country: city.trim() ? 'India' : null,
        venue: venue.trim() || (eventFormat === 'Online' ? 'Online Event' : 'Not specified'),
        online_details: eventFormat === 'Online' || eventFormat === 'Hybrid' ? 'Online participation supported' : 'Not specified',
        start_datetime: startDatetime ? new Date(startDatetime).toISOString() : null,
        timezone: 'Asia/Kolkata',
        fee: fee.trim() || 'Not specified',
        is_free: fee.trim().toLowerCase() === 'free',
        description: description.trim(),
      });
      onCreated(created);
      setTitle('');
      setOfficialUrl('');
      setRegistrationUrl('');
      setDescription('');
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create event');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4" role="dialog" aria-modal="true">
      <div className="max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-lg border border-[#262B38] bg-[#111318] p-6 shadow-2xl">
        <div className="flex items-center justify-between border-b border-[#20242E] pb-4">
          <div className="flex items-center gap-2">
            <Plus className="h-5 w-5 text-[#00BFFF]" />
            <h3 className="text-lg font-semibold text-[#F5F5F5]">Add Cybersecurity Event</h3>
          </div>
          <button type="button" onClick={onClose} className="rounded p-1 text-[#888888] hover:text-[#F5F5F5]">
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="block text-xs font-medium text-[#A3ACB9]">Event Title</label>
              <input
                type="text"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. OWASP Chennai AppSec Meetup"
                className="mt-1 w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#A3ACB9]">Organizer</label>
              <input
                type="text"
                value={organizer}
                onChange={(e) => setOrganizer(e.target.value)}
                placeholder="OWASP Chennai"
                className="mt-1 w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#A3ACB9]">Start Date &amp; Time</label>
              <input
                type="datetime-local"
                value={startDatetime}
                onChange={(e) => setStartDatetime(e.target.value)}
                className="mt-1 w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#A3ACB9]">Category</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="mt-1 w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
              >
                {CYBER_CATEGORIES.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-[#A3ACB9]">Format</label>
              <select
                value={eventFormat}
                onChange={(e) => setEventFormat(e.target.value)}
                className="mt-1 w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
              >
                <option value="Online">Online</option>
                <option value="Physical">Physical</option>
                <option value="Hybrid">Hybrid</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-[#A3ACB9]">Difficulty</label>
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
                className="mt-1 w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
              >
                <option value="Beginner">Beginner</option>
                <option value="Intermediate">Intermediate</option>
                <option value="Advanced">Advanced</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-[#A3ACB9]">Fee</label>
              <input
                type="text"
                value={fee}
                onChange={(e) => setFee(e.target.value)}
                placeholder="Free or INR 500"
                className="mt-1 w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#A3ACB9]">City (for Physical/Hybrid)</label>
              <input
                type="text"
                value={city}
                onChange={(e) => setCity(e.target.value)}
                placeholder="Chennai or Bengaluru"
                className="mt-1 w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#A3ACB9]">Venue</label>
              <input
                type="text"
                value={venue}
                onChange={(e) => setVenue(e.target.value)}
                placeholder="Venue or platform"
                className="mt-1 w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="block text-xs font-medium text-[#A3ACB9]">Official Event URL</label>
              <input
                type="url"
                required
                value={officialUrl}
                onChange={(e) => setOfficialUrl(e.target.value)}
                placeholder="https://owasp.org/events/"
                className="mt-1 w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="block text-xs font-medium text-[#A3ACB9]">Registration URL (optional)</label>
              <input
                type="url"
                value={registrationUrl}
                onChange={(e) => setRegistrationUrl(e.target.value)}
                placeholder="https://..."
                className="mt-1 w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="block text-xs font-medium text-[#A3ACB9]">Description</label>
              <textarea
                rows={3}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Topics covered, speakers, hands-on requirements..."
                className="mt-1 w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
              />
            </div>
          </div>

          {error && (
            <div className="rounded-md border border-[#FF1744]/40 bg-[#FF1744]/10 px-3 py-2 text-xs text-[#FF8A9E]">
              {error}
            </div>
          )}

          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-md border border-[#2A303E] px-4 py-2 text-sm font-medium text-[#F5F5F5] hover:bg-[#1B1F28]"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-md bg-[#007BA7] px-4 py-2 text-sm font-semibold text-white hover:bg-[#0094C8] disabled:opacity-60"
            >
              {submitting ? 'Verifying & Saving...' : 'Verify & Save Event'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
