import React, { useState } from 'react';
import { Lock, X } from 'lucide-react';
import type { AuthState } from '../types/radar';
import { radarApi } from '../services/api';

interface AdminAuthModalProps {
  open: boolean;
  authState: AuthState | null;
  onClose: () => void;
  onAuthenticated: () => void;
}

export const AdminAuthModal: React.FC<AdminAuthModalProps> = ({
  open,
  authState,
  onClose,
  onAuthenticated,
}) => {
  const [passcode, setPasscode] = useState('');
  const [email, setEmail] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (!open) return null;

  const isFirstRunClaim = authState?.requires_claim ?? false;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (passcode.trim().length < 6) {
      setError('Passcode must be at least 6 characters.');
      return;
    }
    setSubmitting(true);
    try {
      if (isFirstRunClaim) {
        await radarApi.claimAdmin(passcode.trim(), email.trim() || undefined);
      } else {
        await radarApi.loginAdmin(passcode.trim(), email.trim() || undefined);
      }
      setPasscode('');
      onAuthenticated();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4" role="dialog" aria-modal="true">
      <div className="w-full max-w-md rounded-lg border border-[#262B38] bg-[#111318] p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-center gap-3">
            <Lock className="h-5 w-5 text-[#00BFFF]" />
            <h3 className="text-lg font-semibold text-[#F5F5F5]">
              {isFirstRunClaim ? 'Set Initial Admin Passcode' : 'Admin Sign In'}
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded p-1 text-[#888888] hover:bg-[#1B1F28] hover:text-[#F5F5F5]"
            aria-label="Close"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <p className="mt-3 text-sm leading-relaxed text-[#A3ACB9]">
          {isFirstRunClaim
            ? 'No admin passcode is configured yet. Choose an initial passcode to protect discovery triggers, location changes, and email dispatches. You can also set ADMIN_PASSCODE in server environment secrets before deploying.'
            : 'Enter your admin passcode to unlock discovery runs, location edits, settings updates, and email dispatches.'}
        </p>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          {isFirstRunClaim && (
            <div>
              <label className="block text-xs font-medium text-[#A3ACB9]">
                Admin Email (optional)
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="student@example.edu"
                className="mt-1.5 w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
              />
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-[#A3ACB9]">
              Passcode (min 6 characters)
            </label>
            <input
              type="password"
              required
              minLength={6}
              value={passcode}
              onChange={(e) => setPasscode(e.target.value)}
              placeholder="Enter admin passcode"
              className="mt-1.5 w-full rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
            />
          </div>

          {error && (
            <div className="rounded-md border border-[#FF1744]/40 bg-[#FF1744]/10 px-3 py-2 text-xs text-[#FF8A9E]">
              {error}
            </div>
          )}

          <div className="flex items-center justify-end gap-3 pt-2">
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
              {submitting ? 'Verifying...' : isFirstRunClaim ? 'Save Passcode' : 'Sign In'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
