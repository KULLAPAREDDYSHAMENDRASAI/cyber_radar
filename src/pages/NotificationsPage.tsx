import React, { useEffect, useState } from 'react';
import { Mail, Send, RefreshCw } from 'lucide-react';
import { radarApi } from '../services/api';
import type { DigestPreview, NotificationRecord, UserSettings } from '../types/radar';
import { formatDateInTz } from '../utils/formatters';
import { GoogleSignInButton } from '../components/GoogleSignInButton';
import { ConfirmDialog } from '../components/ConfirmDialog';

interface NotificationsPageProps {
  settings: UserSettings | null;
  googleEmail: string | null;
  hasGmailToken: boolean;
  canMutate: boolean;
  onGoogleSignIn: () => Promise<void>;
  onGoogleSignOut: () => Promise<void>;
  onRequireAuth: () => void;
}

export const NotificationsPage: React.FC<NotificationsPageProps> = ({
  settings,
  googleEmail,
  hasGmailToken,
  canMutate,
  onGoogleSignIn,
  onGoogleSignOut,
  onRequireAuth,
}) => {
  const [history, setHistory] = useState<NotificationRecord[]>([]);
  const [preview, setPreview] = useState<DigestPreview | null>(null);
  const [recipient, setRecipient] = useState('');
  const [confirmMode, setConfirmMode] = useState<'test' | 'digest' | null>(null);
  const [sending, setSending] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadData = async () => {
    try {
      const [hist, prev] = await Promise.all([
        radarApi.listNotifications(),
        radarApi.previewDigest(true),
      ]);
      setHistory(hist);
      setPreview(prev);
    } catch {
      // ignore initial empty load error
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (!recipient) {
      setRecipient(settings?.notification_email || googleEmail || '');
    }
  }, [settings?.notification_email, googleEmail, recipient]);

  const handleRequestSend = (mode: 'test' | 'digest') => {
    setErrorMsg(null);
    setStatusMsg(null);
    if (!canMutate) {
      onRequireAuth();
      return;
    }
    if (!hasGmailToken) {
      setErrorMsg('Please sign in with Google above to authorize Gmail delivery.');
      return;
    }
    if (!recipient.trim()) {
      setErrorMsg('Please enter a recipient email address.');
      return;
    }
    setConfirmMode(mode);
  };

  const executeConfirmedSend = async () => {
    if (!confirmMode) return;
    setSending(true);
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      if (confirmMode === 'test') {
        await radarApi.sendTestEmail(recipient.trim());
        setStatusMsg(`Test email sent to ${recipient.trim()} via Gmail.`);
      } else {
        const res = await radarApi.sendDigestEmail(recipient.trim());
        if (res.status === 'skipped') {
          setStatusMsg(res.reason || 'Digest skipped (no new events).');
        } else {
          setStatusMsg(`Digest sent to ${res.recipient} (${res.events_reported} events reported).`);
        }
      }
      await loadData();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Email delivery failed');
    } finally {
      setSending(false);
      setConfirmMode(null);
    }
  };

  const tz = settings?.timezone || 'Asia/Kolkata';

  return (
    <div className="space-y-6">
      {/* Gmail Connection & Dispatch Controls */}
      <div className="rounded-lg border border-[#20242E] bg-[#111318] p-5">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
          <div>
            <h2 className="text-base font-semibold text-[#F5F5F5]">Gmail Delivery Authorization</h2>
            <p className="mt-1 text-xs text-[#888888]">
              {hasGmailToken && googleEmail
                ? `Connected to Gmail as ${googleEmail}. Emails require your confirmation before sending.`
                : 'Sign in with Google to authorize Cyber Event Radar to send digests and test emails on your behalf.'}
            </p>
          </div>
          <div className="shrink-0">
            {hasGmailToken && googleEmail ? (
              <button
                type="button"
                onClick={onGoogleSignOut}
                className="rounded-md border border-[#2C3344] px-4 py-2 text-xs font-medium text-[#F5F5F5] hover:bg-[#1B1F28]"
              >
                Disconnect {googleEmail}
              </button>
            ) : (
              <GoogleSignInButton onClick={onGoogleSignIn} />
            )}
          </div>
        </div>

        <div className="mt-5 flex flex-col gap-3 border-t border-[#20242E] pt-4 sm:flex-row sm:items-center">
          <input
            type="email"
            value={recipient}
            onChange={(e) => setRecipient(e.target.value)}
            placeholder="Recipient email address"
            className="flex-1 rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
          />
          <button
            type="button"
            onClick={() => handleRequestSend('test')}
            className="inline-flex items-center justify-center gap-2 rounded-md border border-[#2C3344] px-4 py-2 text-xs font-semibold text-[#F5F5F5] hover:bg-[#1B1F28] whitespace-nowrap shrink-0"
          >
            <Mail className="h-4 w-4 text-[#00BFFF]" />
            Send Test Email
          </button>
          <button
            type="button"
            onClick={() => handleRequestSend('digest')}
            className="inline-flex items-center justify-center gap-2 rounded-md bg-[#007BA7] px-4 py-2 text-xs font-semibold text-white hover:bg-[#0094C8] whitespace-nowrap shrink-0"
          >
            <Send className="h-4 w-4" />
            Send Digest Now
          </button>
        </div>

        {statusMsg && (
          <div className="mt-4 rounded-md border border-[#00BFFF]/40 bg-[#00BFFF]/10 px-3 py-2 text-xs text-[#7DD3FC]">
            {statusMsg}
          </div>
        )}
        {errorMsg && (
          <div className="mt-4 rounded-md border border-[#FF1744]/40 bg-[#FF1744]/10 px-3 py-2 text-xs text-[#FF8A9E]">
            {errorMsg}
          </div>
        )}
      </div>

      {/* Sandboxed HTML Digest Preview */}
      <div className="rounded-lg border border-[#20242E] bg-[#111318] p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-[#F5F5F5]">HTML Digest Preview</h2>
            <p className="text-xs text-[#888888]">
              {preview
                ? `Subject: ${preview.subject} · Chennai (${preview.counts.chennai}) · Bengaluru (${preview.counts.bengaluru}) · Online (${preview.counts.online}) · Deadlines (${preview.counts.deadlines})`
                : 'Loading digest preview...'}
            </p>
          </div>
          <button
            type="button"
            onClick={loadData}
            className="inline-flex items-center gap-1.5 rounded-md border border-[#2C3344] px-3 py-1.5 text-xs text-[#E5E7EB] hover:bg-[#1B1F28]"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh Preview
          </button>
        </div>
        {preview && (
          <iframe
            title="Cyber Event Radar Email Digest Preview"
            sandbox=""
            srcDoc={preview.html}
            className="h-[460px] w-full rounded-md border border-[#20242E] bg-[#050505]"
          />
        )}
      </div>

      {/* Notification History */}
      <div className="rounded-lg border border-[#20242E] bg-[#111318] p-5">
        <h2 className="text-base font-semibold text-[#F5F5F5]">Notification History</h2>
        {history.length === 0 ? (
          <p className="mt-3 text-sm text-[#888888]">No emails have been dispatched yet.</p>
        ) : (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#20242E] text-[#888888]">
                <tr>
                  <th className="py-2 pr-4 font-medium">Timestamp</th>
                  <th className="py-2 pr-4 font-medium">Type</th>
                  <th className="py-2 pr-4 font-medium">Recipient</th>
                  <th className="py-2 pr-4 font-medium">Subject</th>
                  <th className="py-2 font-medium">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1A1E27]">
                {history.map((item) => (
                  <tr key={item.id}>
                    <td className="py-2.5 pr-4 font-mono tabular-nums text-[#A3ACB9]">
                      {formatDateInTz(item.email_sent_at, tz)}
                    </td>
                    <td className="py-2.5 pr-4 text-[#E5E7EB]">{item.notification_type}</td>
                    <td className="py-2.5 pr-4 text-[#E5E7EB]">{item.recipient}</td>
                    <td className="py-2.5 pr-4 text-[#CBD5E1]">{item.subject}</td>
                    <td
                      className={`py-2.5 font-medium ${
                        item.notification_status === 'sent' ? 'text-[#00BFFF]' : 'text-[#FF1744]'
                      }`}
                    >
                      {item.notification_status}
                      {item.error_message ? ` — ${item.error_message}` : ''}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <ConfirmDialog
        open={confirmMode !== null}
        title={confirmMode === 'test' ? 'Send Test Email?' : 'Send Cybersecurity Event Digest?'}
        description={
          confirmMode === 'test'
            ? `This will send a verification test email to ${recipient.trim()} using your authorized Gmail account.`
            : `This will send the HTML cybersecurity digest (${preview ? preview.counts.chennai + preview.counts.bengaluru + preview.counts.online : 0} events) to ${recipient.trim()} via your authorized Gmail account.`
        }
        confirmLabel={confirmMode === 'test' ? 'Send Test Email' : 'Send Digest'}
        loading={sending}
        onConfirm={executeConfirmedSend}
        onCancel={() => setConfirmMode(null)}
      />
    </div>
  );
};
