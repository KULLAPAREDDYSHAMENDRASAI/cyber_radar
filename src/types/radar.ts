export interface ResourceItem {
  id: number;
  resource_name: string;
  resource_description: string;
  resource_url: string;
  relevance_to_event: string;
  preparation_topic: string;
}

export interface EventSourceItem {
  id: number;
  source_name: string;
  source_url: string;
  discovered_at: string;
}

export interface EventChangeItem {
  id: number;
  field_changed: string;
  old_value: string | null;
  new_value: string | null;
  is_significant: boolean;
  detected_at: string;
}

export interface MatchedLocation {
  city: string;
  distance_km: number;
  radius_km: number;
}

export interface CyberEvent {
  id: number;
  source_event_id: string;
  source_name: string;
  event_title: string;
  organizer: string;
  description: string;
  ai_summary: string;
  ai_explanation: string;
  why_attend: string;
  prerequisites: string;
  preparation_topics: string[];
  ai_engine: string;
  category: string;
  event_type: string;
  difficulty: 'Beginner' | 'Intermediate' | 'Advanced' | string;
  start_datetime: string | null;
  end_datetime: string | null;
  timezone: string;
  event_format: 'Physical' | 'Online' | 'Hybrid' | string;
  venue: string;
  online_details: string;
  city: string | null;
  state: string | null;
  country: string | null;
  latitude: number | null;
  longitude: number | null;
  distance_from_chennai: number | null;
  distance_from_bengaluru: number | null;
  near_chennai: boolean;
  near_bengaluru: boolean;
  matched_locations: MatchedLocation[];
  official_url: string;
  registration_url: string | null;
  registration_deadline: string | null;
  fee: string;
  is_free: boolean | null;
  certificate_available: string;
  prize_info: string;
  networking_opportunities: string;
  registration_status: string;
  relevance_score: number;
  verification_status: 'Verified' | 'Partially Verified' | 'Unverified' | 'Cancelled' | 'Postponed' | 'Completed' | string;
  verification_notes: string;
  is_active: boolean;
  first_discovered_at: string;
  last_verified_at: string | null;
  created_at: string;
  updated_at: string;
  resources: ResourceItem[];
  sources: EventSourceItem[];
  changes: EventChangeItem[];
}

export interface EventListResponse {
  items: CyberEvent[];
  total: number;
  page: number;
  page_size: number;
}

export interface RadarLocation {
  id: number;
  city: string;
  state: string | null;
  country: string;
  latitude: number;
  longitude: number;
  search_radius_km: number;
  is_enabled: boolean;
  is_default: boolean;
  created_at: string;
  updated_at: string;
}

export interface UserSettings {
  id: number;
  notification_email: string;
  notification_frequency: string;
  notification_time: string;
  timezone: string;
  online_events_enabled: boolean;
  email_notifications_enabled: boolean;
  empty_digest_enabled: boolean;
  free_events_only: boolean;
  unattended_sending_approved: boolean;
  preferred_categories: string[];
  preferred_difficulty: string[];
  updated_at: string;
}

export interface NotificationRecord {
  id: number;
  event_id: number | null;
  notification_type: string;
  recipient: string;
  subject: string;
  email_sent_at: string;
  notification_status: string;
  error_message: string | null;
}

export interface SearchLogRecord {
  id: number;
  run_id: string;
  source_name: string;
  search_started_at: string;
  search_completed_at: string | null;
  events_found: number;
  events_added: number;
  events_updated: number;
  events_verified: number;
  events_rejected: number;
  errors: string | null;
  status: string;
}

export interface SchedulerStatus {
  running: boolean;
  next_run_time: string | null;
  timezone: string;
  checked_at?: string;
}

export interface DashboardStats {
  total_events: number;
  upcoming_events: number;
  nearby_events: number;
  chennai_events: number;
  bengaluru_events: number;
  online_events: number;
  verified_events: number;
  new_events: number;
  upcoming_deadlines: number;
  categories: { name: string; count: number }[];
  formats: { name: string; count: number }[];
  scheduler: SchedulerStatus;
  last_search_at: string | null;
}

export interface AuthState {
  admin_configured: boolean;
  requires_claim: boolean;
  env_passcode_active: boolean;
  authenticated: boolean;
  subject: string | null;
}

export interface DigestPreview {
  subject: string;
  counts: {
    chennai: number;
    bengaluru: number;
    online: number;
    deadlines: number;
    resources: number;
  };
  html: string;
}
