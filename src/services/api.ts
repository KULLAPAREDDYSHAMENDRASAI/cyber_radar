import type {
  AuthState,
  CyberEvent,
  DashboardStats,
  DigestPreview,
  EventListResponse,
  NotificationRecord,
  RadarLocation,
  SchedulerStatus,
  SearchLogRecord,
  UserSettings,
} from '../types/radar';
import { getCachedGmailToken } from './firebaseAuth';

// Admin session token held strictly in JS memory
let inMemoryAdminToken: string | null = null;

export function setAdminSessionToken(token: string | null) {
  inMemoryAdminToken = token;
}

export function getAdminSessionToken(): string | null {
  return inMemoryAdminToken;
}

async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (!headers.has('Content-Type') && init.body) {
    headers.set('Content-Type', 'application/json');
  }
  const gmailToken = getCachedGmailToken();
  if (inMemoryAdminToken) {
    headers.set('Authorization', `Bearer ${inMemoryAdminToken}`);
  } else if (gmailToken) {
    headers.set('Authorization', `Bearer ${gmailToken}`);
  }
  if (gmailToken) {
    headers.set('X-Gmail-Access-Token', gmailToken);
  }

  const resp = await fetch(path, { ...init, headers });
  if (!resp.ok) {
    let detail = `Request failed (${resp.status})`;
    const rawText = await resp.text().catch(() => '');
    if (rawText) {
      try {
        const errBody = JSON.parse(rawText);
        if (errBody?.detail) {
          detail = typeof errBody.detail === 'string' ? errBody.detail : JSON.stringify(errBody.detail);
        } else if (errBody?.error) {
          detail = typeof errBody.error === 'string' ? errBody.error : JSON.stringify(errBody.error);
        }
      } catch {
        const cleaned = rawText.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
        if (cleaned) {
          detail = `Request failed (${resp.status}): ${cleaned.slice(0, 180)}`;
        }
      }
    }
    throw new Error(detail);
  }
  if (resp.status === 204) {
    return undefined as T;
  }
  const bodyText = await resp.text();
  if (!bodyText) {
    return undefined as T;
  }
  const trimmed = bodyText.trim();
  const contentType = (resp.headers.get('content-type') || '').toLowerCase();
  if (contentType.includes('text/html') || trimmed.startsWith('<')) {
    throw new Error(
      'Received an HTML response instead of API JSON (the backend may still be starting or an upstream gateway interrupted the request). Please retry in a few seconds.'
    );
  }
  try {
    return JSON.parse(bodyText) as T;
  } catch {
    throw new Error(`Invalid JSON response from ${path}. Please retry in a moment.`);
  }
}

export const radarApi = {
  getHealth: () =>
    apiRequest<{
      status: string;
      service: string;
      version: string;
      groq_configured: boolean;
      groq_model: string;
      scheduler: SchedulerStatus;
    }>('/health'),

  getAuthStatus: () => apiRequest<AuthState>('/api/auth/status'),

  claimAdmin: async (passcode: string, email?: string) => {
    const res = await apiRequest<{ authenticated: boolean; token: string; subject: string }>(
      '/api/auth/claim-admin',
      {
        method: 'POST',
        body: JSON.stringify({ passcode, email }),
      }
    );
    setAdminSessionToken(res.token);
    return res;
  },

  loginAdmin: async (passcode: string, email?: string) => {
    const res = await apiRequest<{ authenticated: boolean; token: string; subject: string }>(
      '/api/auth/login',
      {
        method: 'POST',
        body: JSON.stringify({ passcode, email }),
      }
    );
    setAdminSessionToken(res.token);
    return res;
  },

  getDashboardStats: () => apiRequest<DashboardStats>('/api/dashboard/stats'),
  getUpcomingEvents: (limit = 12) => apiRequest<CyberEvent[]>(`/api/dashboard/upcoming?limit=${limit}`),

  listEvents: (params: Record<string, string | number | boolean | undefined>) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '' && v !== null) {
        sp.set(k, String(v));
      }
    });
    return apiRequest<EventListResponse>(`/api/events?${sp.toString()}`);
  },

  getEvent: (id: number) => apiRequest<CyberEvent>(`/api/events/${id}`),

  createEvent: (payload: Record<string, unknown>) =>
    apiRequest<CyberEvent>('/api/events', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  deleteEvent: (id: number) =>
    apiRequest<void>(`/api/events/${id}`, { method: 'DELETE' }),

  runDiscoverySearch: () =>
    apiRequest<{
      run_id: string;
      status?: string;
      reason?: string;
      sources_searched: number;
      events_found: number;
      events_added: number;
      events_updated: number;
      events_verified: number;
      events_rejected: number;
      source_results: Array<{
        source_name: string;
        status: string;
        events_found: number;
        events_added: number;
        events_updated: number;
        events_rejected: number;
        error: string | null;
        duration_ms: number;
      }>;
    }>('/api/search/run', { method: 'POST' }),

  getSearchHistory: (limit = 60) =>
    apiRequest<{ scheduler: SchedulerStatus; logs: SearchLogRecord[] }>(
      `/api/search/history?limit=${limit}`
    ),

  listLocations: () => apiRequest<RadarLocation[]>('/api/locations'),

  createLocation: (payload: {
    city: string;
    state?: string;
    country: string;
    search_radius_km: number;
    is_enabled: boolean;
  }) =>
    apiRequest<RadarLocation>('/api/locations', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  updateLocation: (id: number, payload: { search_radius_km?: number; is_enabled?: boolean }) =>
    apiRequest<RadarLocation>(`/api/locations/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  deleteLocation: (id: number) =>
    apiRequest<void>(`/api/locations/${id}`, { method: 'DELETE' }),

  getSettings: () => apiRequest<UserSettings>('/api/settings'),

  updateSettings: (payload: Partial<UserSettings>) =>
    apiRequest<UserSettings>('/api/settings', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  listNotifications: () => apiRequest<NotificationRecord[]>('/api/notifications'),

  previewDigest: (includeAlreadySent = true) =>
    apiRequest<DigestPreview>(`/api/notifications/preview?include_already_sent=${includeAlreadySent}`),

  sendTestEmail: (recipientEmail: string) =>
    apiRequest<{ status: string; notification: NotificationRecord }>('/api/notifications/test', {
      method: 'POST',
      body: JSON.stringify({ recipient_email: recipientEmail, confirmed_by_user: true }),
    }),

  sendDigestEmail: (recipientEmail?: string) =>
    apiRequest<{ status: string; events_reported?: number; recipient?: string; reason?: string }>(
      '/api/notifications/send-digest',
      {
        method: 'POST',
        body: JSON.stringify({
          recipient_email: recipientEmail,
          confirmed_by_user: true,
          preview_only: false,
        }),
      }
    ),
};
