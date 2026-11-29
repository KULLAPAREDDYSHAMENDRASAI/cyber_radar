import React, { useEffect, useState } from 'react';
import { Save } from 'lucide-react';
import { radarApi } from '../services/api';
import type { UserSettings } from '../types/radar';
import { CYBER_CATEGORIES } from '../utils/formatters';

interface PreferencesPageProps {
  settings: UserSettings | null;
  googleEmail: string | null;
  canMutate: boolean;
  onRequireAuth: () => void;
  onUpdated: (next: UserSettings) => void;
}

export const PreferencesPage: React.FC<PreferencesPageProps> = ({
  settings,
  googleEmail,
  canMutate,
  onRequireAuth,
  onUpdated,
}) => {
  const [form, setForm] = useState<UserSettings | null>(settings);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setForm(settings);
  }, [settings]);

  if (!form) {
    return <div className="h-48 animate-pulse rounded-lg border border-[#20242E] bg-[#111318]" />;
  }

  const toggleCategory = (cat: string) => {
    const current = new Set(form.preferred_categories);
    if (current.has(cat)) current.delete(cat);
    else current.add(cat);
    setForm({ ...form, preferred_categories: Array.from(current) });
  };

  const toggleDifficulty = (diff: string) => {
    const current = new Set(form.preferred_difficulty);
    if (current.has(diff)) current.delete(diff);
    else current.add(diff);
    setForm({ ...form, preferred_difficulty: Array.from(current) });
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!canMutate) {
      onRequireAuth();
      return;
    }
    setSaving(true);
    setMessage(null);
    setError(null);
    try {
      const updated = await radarApi.updateSettings({
        notification_email: form.notification_email,
        notification_frequency: form.notification_frequency,
        notification_time: form.notification_time,
        timezone: form.timezone,
        online_events_enabled: form.online_events_enabled,
        email_notifications_enabled: form.email_notifications_enabled,
        empty_digest_enabled: form.empty_digest_enabled,
        free_events_only: form.free_events_only,
        unattended_sending_approved: form.unattended_sending_approved,
        preferred_categories: form.preferred_categories,
        preferred_difficulty: form.preferred_difficulty,
      });
      onUpdated(updated);
      setMessage('Preferences saved and scheduler updated.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save preferences');
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={handleSave} className="space-y-6">
      {message && (
        <div className="rounded-md border border-[#00BFFF]/40 bg-[#00BFFF]/10 px-4 py-3 text-sm text-[#7DD3FC]">
          {message}
        </div>
      )}
      {error && (
        <div className="rounded-md border border-[#FF1744]/40 bg-[#FF1744]/10 px-4 py-3 text-sm text-[#FF8A9E]">
          {error}
        </div>
      )}

      {/* Email & Schedule */}
      <div className="rounded-lg border border-[#20242E] bg-[#111318] p-5">
        <h2 className="text-base font-semibold text-[#F5F5F5]">Digest Schedule &amp; Delivery</h2>
        <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="sm:col-span-2">
            <label className="block text-xs font-medium text-[#A3ACB9]">Recipient Email</label>
            <div className="mt-1.5 flex gap-2">
              <input
                type="email"
                value={form.notification_email}
                onChange={(e) => setForm({ ...form, notification_email: e.target.value })}
                placeholder="you@example.com"
                className="w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
              />
              {googleEmail && form.notification_email !== googleEmail && (
                <button
                  type="button"
                  onClick={() => setForm({ ...form, notification_email: googleEmail })}
                  className="rounded-md border border-[#2C3344] px-3 py-2 text-xs text-[#00BFFF] hover:bg-[#1A1E27] whitespace-nowrap shrink-0"
                >
                  Use {googleEmail.split('@')[0]}
                </button>
              )}
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-[#A3ACB9]">Daily Execution Time</label>
            <input
              type="time"
              value={form.notification_time}
              onChange={(e) => setForm({ ...form, notification_time: e.target.value })}
              className="mt-1.5 w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 font-mono text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-[#A3ACB9]">Timezone</label>
            <select
              value={form.timezone}
              onChange={(e) => setForm({ ...form, timezone: e.target.value })}
              className="mt-1.5 w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
            >
              <option value="Asia/Kolkata">Asia/Kolkata (IST)</option>
              <option value="UTC">UTC</option>
              <option value="America/Los_Angeles">America/Los_Angeles</option>
              <option value="Europe/London">Europe/London</option>
              <option value="Asia/Singapore">Asia/Singapore</option>
            </select>
          </div>
        </div>

        <div className="mt-5 grid grid-cols-1 gap-3 border-t border-[#20242E] pt-4 sm:grid-cols-2">
          {[
            {
              key: 'online_events_enabled' as const,
              label: 'Discover global online & hybrid events',
            },
            {
              key: 'free_events_only' as const,
              label: 'Include free events only',
            },
            {
              key: 'email_notifications_enabled' as const,
              label: 'Enable automated email digest generation',
            },
            {
              key: 'empty_digest_enabled' as const,
              label: 'Send concise status email when no new events are found',
            },
            {
              key: 'unattended_sending_approved' as const,
              label: 'Approve unattended daily email sending',
            },
          ].map((item) => (
            <label key={item.key} className="flex cursor-pointer items-center gap-3 text-sm text-[#D1D5DB]">
              <input
                type="checkbox"
                checked={Boolean(form[item.key])}
                onChange={(e) => setForm({ ...form, [item.key]: e.target.checked })}
                className="h-4 w-4 accent-[#00BFFF]"
              />
              <span>{item.label}</span>
            </label>
          ))}
        </div>
      </div>

      {/* Difficulty & Categories */}
      <div className="rounded-lg border border-[#20242E] bg-[#111318] p-5">
        <h2 className="text-base font-semibold text-[#F5F5F5]">Difficulty Levels</h2>
        <div className="mt-3 flex flex-wrap gap-4">
          {['Beginner', 'Intermediate', 'Advanced'].map((diff) => (
            <label key={diff} className="flex cursor-pointer items-center gap-2 text-sm text-[#D1D5DB]">
              <input
                type="checkbox"
                checked={form.preferred_difficulty.includes(diff)}
                onChange={() => toggleDifficulty(diff)}
                className="h-4 w-4 accent-[#00BFFF]"
              />
              <span>{diff}</span>
            </label>
          ))}
        </div>

        <h2 className="mt-6 text-base font-semibold text-[#F5F5F5]">Preferred Cybersecurity Categories</h2>
        <div className="mt-3 grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
          {CYBER_CATEGORIES.map((cat) => (
            <label key={cat} className="flex cursor-pointer items-center gap-2.5 text-xs text-[#CBD5E1]">
              <input
                type="checkbox"
                checked={form.preferred_categories.includes(cat)}
                onChange={() => toggleCategory(cat)}
                className="h-3.5 w-3.5 accent-[#00BFFF]"
              />
              <span>{cat}</span>
            </label>
          ))}
        </div>
      </div>

      <div className="flex justify-end">
        <button
          type="submit"
          disabled={saving}
          className="inline-flex items-center gap-2 rounded-md bg-[#007BA7] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#0094C8] disabled:opacity-60"
        >
          <Save className="h-4 w-4" />
          {saving ? 'Saving...' : 'Save Preferences'}
        </button>
      </div>
    </form>
  );
};
