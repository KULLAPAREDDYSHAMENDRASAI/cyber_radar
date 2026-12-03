import React, { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  Bell,
  Compass,
  Globe,
  LayoutDashboard,
  Lock,
  MapPin,
  Menu,
  Play,
  Search,
  Shield,
  Sliders,
  X,
} from 'lucide-react';
import { AddEventModal } from './components/AddEventModal';
import { AdminAuthModal } from './components/AdminAuthModal';
import { EventDetailsDrawer } from './components/EventDetailsDrawer';
import { ActivityPage } from './pages/ActivityPage';
import { ExplorerPage } from './pages/ExplorerPage';
import { LocationsPage } from './pages/LocationsPage';
import { NearbyPage } from './pages/NearbyPage';
import { NotificationsPage } from './pages/NotificationsPage';
import { OnlinePage } from './pages/OnlinePage';
import { OverviewPage, type ExplorerFilterPreset } from './pages/OverviewPage';
import { PreferencesPage } from './pages/PreferencesPage';
import { getAdminSessionToken, radarApi } from './services/api';
import {
  getCachedGmailToken,
  initGoogleAuth,
  signInWithGoogleForGmail,
  signOutGoogle,
} from './services/firebaseAuth';
import type {
  AuthState,
  CyberEvent,
  DashboardStats,
  RadarLocation,
  UserSettings,
} from './types/radar';

type NavTab =
  | 'overview'
  | 'explorer'
  | 'nearby'
  | 'online'
  | 'locations'
  | 'preferences'
  | 'notifications'
  | 'activity';

const NAV_ITEMS: Array<{ id: NavTab; label: string; icon: React.ComponentType<{ className?: string }> }> = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'explorer', label: 'Event Explorer', icon: Search },
  { id: 'nearby', label: 'Nearby Events', icon: Compass },
  { id: 'online', label: 'Global Online', icon: Globe },
  { id: 'locations', label: 'Location Settings', icon: MapPin },
  { id: 'preferences', label: 'Preferences', icon: Sliders },
  { id: 'notifications', label: 'Notification Centre', icon: Bell },
  { id: 'activity', label: 'Agent Activity', icon: Activity },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<NavTab>('overview');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [upcoming, setUpcoming] = useState<CyberEvent[]>([]);
  const [locations, setLocations] = useState<RadarLocation[]>([]);
  const [settings, setSettings] = useState<UserSettings | null>(null);
  const [authState, setAuthState] = useState<AuthState | null>(null);

  const [googleEmail, setGoogleEmail] = useState<string | null>(null);
  const [hasGmailToken, setHasGmailToken] = useState(false);

  const [selectedEvent, setSelectedEvent] = useState<CyberEvent | null>(null);
  const [addModalOpen, setAddModalOpen] = useState(false);
  const [authModalOpen, setAuthModalOpen] = useState(false);

  const [runningSearch, setRunningSearch] = useState(false);
  const [bannerMessage, setBannerMessage] = useState<string | null>(null);
  const [bannerError, setBannerError] = useState<string | null>(null);
  const [refreshSignal, setRefreshSignal] = useState(0);
  const [explorerPreset, setExplorerPreset] = useState<
    (ExplorerFilterPreset & { nonce: number }) | null
  >(null);

  const loadCoreData = useCallback(async () => {
    try {
      const [st, up, locs, cfg, auth] = await Promise.all([
        radarApi.getDashboardStats(),
        radarApi.getUpcomingEvents(10),
        radarApi.listLocations(),
        radarApi.getSettings(),
        radarApi.getAuthStatus(),
      ]);
      setStats(st);
      setUpcoming(up);
      setLocations(locs);
      setSettings(cfg);
      setAuthState(auth);
    } catch (err) {
      setBannerError(err instanceof Error ? err.message : 'Unable to reach Cyber Event Radar backend');
    }
  }, []);

  useEffect(() => {
    loadCoreData();
  }, [loadCoreData, refreshSignal]);

  useEffect(() => {
    const unsub = initGoogleAuth(
      (user, token) => {
        setGoogleEmail(user.email || null);
        setHasGmailToken(Boolean(token));
      },
      () => {
        setGoogleEmail(null);
        setHasGmailToken(false);
      }
    );
    return () => unsub();
  }, []);

  const canMutate = Boolean(
    authState?.authenticated || getAdminSessionToken() || hasGmailToken || getCachedGmailToken()
  );

  const handleRunDiscovery = async () => {
    setBannerError(null);
    setBannerMessage(null);
    if (!canMutate) {
      setAuthModalOpen(true);
      return;
    }
    setRunningSearch(true);
    try {
      const res = await radarApi.runDiscoverySearch();
      if (res.status === 'skipped') {
        setBannerMessage(res.reason || 'Discovery run already in progress.');
      } else {
        setBannerMessage(
          `Discovery run ${res.run_id} completed across ${res.sources_searched} sources: ${res.events_found} found, ${res.events_added} added, ${res.events_updated} updated.`
        );
      }
      setRefreshSignal((s) => s + 1);
    } catch (err) {
      setBannerError(err instanceof Error ? err.message : 'Discovery run failed');
    } finally {
      setRunningSearch(false);
    }
  };

  const handleDeleteEvent = async (ev: CyberEvent) => {
    try {
      await radarApi.deleteEvent(ev.id);
      setSelectedEvent(null);
      setRefreshSignal((s) => s + 1);
    } catch (err) {
      setBannerError(err instanceof Error ? err.message : 'Could not delete event');
    }
  };

  const handleGoogleSignIn = async () => {
    setBannerError(null);
    try {
      const res = await signInWithGoogleForGmail();
      setGoogleEmail(res.user.email || null);
      setHasGmailToken(Boolean(res.accessToken));
      setRefreshSignal((s) => s + 1);
    } catch (err) {
      setBannerError(err instanceof Error ? err.message : 'Google sign-in failed');
    }
  };

  const handleGoogleSignOut = async () => {
    await signOutGoogle();
    setGoogleEmail(null);
    setHasGmailToken(false);
    setRefreshSignal((s) => s + 1);
  };

  const timezone = settings?.timezone || 'Asia/Kolkata';
  const activeNavMeta = NAV_ITEMS.find((n) => n.id === activeTab)!;

  return (
    <div className="flex min-h-screen bg-[#050505] text-[#F5F5F5]">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-[#1B1F28] bg-[#0B0D11] lg:flex">
        <div className="border-b border-[#1B1F28] px-5 py-5">
          <div className="flex items-center gap-2.5">
            <Shield className="h-5 w-5 text-[#00BFFF] shrink-0" />
            <span className="font-display text-base font-bold tracking-tight text-[#F5F5F5] whitespace-nowrap">
              Cyber Event Radar
            </span>
          </div>
          <p className="mt-1 text-xs text-[#888888]">Discover. Verify. Participate.</p>
        </div>

        <nav className="flex-1 space-y-1 px-3 py-4">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setActiveTab(item.id)}
                className={`flex w-full items-center gap-3 rounded-md px-3 py-2.5 text-left text-sm font-medium transition-colors whitespace-nowrap ${
                  isActive
                    ? 'bg-[#111318] text-[#00BFFF] border border-[#222836]'
                    : 'text-[#A3ACB9] hover:bg-[#111318]/60 hover:text-[#F5F5F5] border border-transparent'
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="border-t border-[#1B1F28] p-4">
          <button
            type="button"
            onClick={() => setAuthModalOpen(true)}
            className="flex w-full items-center justify-between rounded-md border border-[#20242E] bg-[#111318] px-3 py-2 text-xs text-[#CBD5E1] hover:border-[#007BA7]"
          >
            <span className="flex items-center gap-2 truncate">
              <Lock className="h-3.5 w-3.5 text-[#00BFFF] shrink-0" />
              <span className="truncate">
                {canMutate ? 'Admin Session Active' : authState?.requires_claim ? 'Set Admin Passcode' : 'Admin Sign In'}
              </span>
            </span>
          </button>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/75 lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
        >
          <aside
            className="flex h-full w-64 flex-col border-r border-[#1B1F28] bg-[#0B0D11]"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-[#1B1F28] px-5 py-4">
              <span className="font-display text-base font-bold text-[#F5F5F5]">Cyber Event Radar</span>
              <button
                type="button"
                onClick={() => setMobileMenuOpen(false)}
                className="p-1 text-[#888888]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <nav className="flex-1 space-y-1 px-3 py-4">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const isActive = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => {
                      setActiveTab(item.id);
                      setMobileMenuOpen(false);
                    }}
                    className={`flex w-full items-center gap-3 rounded-md px-3 py-2.5 text-left text-sm font-medium ${
                      isActive ? 'bg-[#111318] text-[#00BFFF]' : 'text-[#A3ACB9]'
                    }`}
                  >
                    <Icon className="h-4 w-4 shrink-0" />
                    <span>{item.label}</span>
                  </button>
                );
              })}
            </nav>
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-16 items-center justify-between gap-6 border-b border-[#1B1F28] bg-[#050505] px-4 sm:px-8">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              className="rounded-md p-2 text-[#A3ACB9] hover:bg-[#111318] lg:hidden"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <h1 className="truncate text-lg font-semibold text-[#F5F5F5]">
                {activeNavMeta.label}
              </h1>
            </div>
          </div>

          <div className="flex items-center gap-3 shrink-0">
            <button
              type="button"
              onClick={handleRunDiscovery}
              disabled={runningSearch}
              className="inline-flex items-center gap-2 rounded-md bg-[#007BA7] px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#0094C8] disabled:opacity-60 whitespace-nowrap shrink-0"
            >
              <Play className="h-3.5 w-3.5" />
              {runningSearch ? 'Scanning Sources...' : 'Run Live Discovery'}
            </button>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-8">
          {bannerMessage && (
            <div className="mb-5 flex items-center justify-between gap-3 rounded-md border border-[#00BFFF]/40 bg-[#00BFFF]/10 px-4 py-3 text-sm text-[#7DD3FC]">
              <span>{bannerMessage}</span>
              <button
                type="button"
                onClick={() => setBannerMessage(null)}
                className="text-xs underline"
              >
                Dismiss
              </button>
            </div>
          )}

          {bannerError && (
            <div className="mb-5 flex items-center justify-between gap-3 rounded-md border border-[#FF1744]/40 bg-[#FF1744]/10 px-4 py-3 text-sm text-[#FF8A9E]">
              <span>{bannerError}</span>
              <button
                type="button"
                onClick={() => setBannerError(null)}
                className="text-xs underline"
              >
                Dismiss
              </button>
            </div>
          )}

          {activeTab === 'overview' && (
            <OverviewPage
              stats={stats}
              upcoming={upcoming}
              timezone={timezone}
              runningSearch={runningSearch}
              onRunSearch={handleRunDiscovery}
              onSelectEvent={setSelectedEvent}
              onNavigate={(tab) => setActiveTab(tab as NavTab)}
              onExploreWithFilters={(filters) => {
                setExplorerPreset({ ...filters, nonce: Date.now() });
                setActiveTab('explorer');
              }}
            />
          )}

          {activeTab === 'explorer' && (
            <ExplorerPage
              timezone={timezone}
              canMutate={canMutate}
              refreshSignal={refreshSignal}
              initialPreset={explorerPreset}
              onSelectEvent={setSelectedEvent}
              onOpenAddEvent={() => setAddModalOpen(true)}
            />
          )}

          {activeTab === 'nearby' && (
            <NearbyPage
              locations={locations}
              timezone={timezone}
              refreshSignal={refreshSignal}
              onSelectEvent={setSelectedEvent}
            />
          )}

          {activeTab === 'online' && (
            <OnlinePage
              timezone={timezone}
              refreshSignal={refreshSignal}
              onSelectEvent={setSelectedEvent}
            />
          )}

          {activeTab === 'locations' && (
            <LocationsPage
              locations={locations}
              canMutate={canMutate}
              onRequireAuth={() => setAuthModalOpen(true)}
              onRefresh={async () => {
                setRefreshSignal((s) => s + 1);
              }}
            />
          )}

          {activeTab === 'preferences' && (
            <PreferencesPage
              settings={settings}
              googleEmail={googleEmail}
              canMutate={canMutate}
              onRequireAuth={() => setAuthModalOpen(true)}
              onUpdated={(next) => {
                setSettings(next);
                setRefreshSignal((s) => s + 1);
              }}
            />
          )}

          {activeTab === 'notifications' && (
            <NotificationsPage
              settings={settings}
              googleEmail={googleEmail}
              hasGmailToken={hasGmailToken}
              canMutate={canMutate}
              onGoogleSignIn={handleGoogleSignIn}
              onGoogleSignOut={handleGoogleSignOut}
              onRequireAuth={() => setAuthModalOpen(true)}
            />
          )}

          {activeTab === 'activity' && (
            <ActivityPage
              timezone={timezone}
              runningSearch={runningSearch}
              refreshSignal={refreshSignal}
              onRunSearch={handleRunDiscovery}
            />
          )}
        </main>
      </div>

      <EventDetailsDrawer
        event={selectedEvent}
        timezone={timezone}
        canMutate={canMutate}
        onClose={() => setSelectedEvent(null)}
        onDelete={handleDeleteEvent}
      />

      <AddEventModal
        open={addModalOpen}
        onClose={() => setAddModalOpen(false)}
        onCreated={() => setRefreshSignal((s) => s + 1)}
      />

      <AdminAuthModal
        open={authModalOpen}
        authState={authState}
        onClose={() => setAuthModalOpen(false)}
        onAuthenticated={() => setRefreshSignal((s) => s + 1)}
      />
    </div>
  );
}
