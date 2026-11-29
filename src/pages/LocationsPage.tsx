import React, { useState } from 'react';
import { MapPin, Plus, Trash2 } from 'lucide-react';
import { radarApi } from '../services/api';
import type { RadarLocation } from '../types/radar';

interface LocationsPageProps {
  locations: RadarLocation[];
  canMutate: boolean;
  onRequireAuth: () => void;
  onRefresh: () => Promise<void>;
}

export const LocationsPage: React.FC<LocationsPageProps> = ({
  locations,
  canMutate,
  onRequireAuth,
  onRefresh,
}) => {
  const [city, setCity] = useState('');
  const [stateName, setStateName] = useState('');
  const [country, setCountry] = useState('India');
  const [radiusKm, setRadiusKm] = useState(200);
  const [savingId, setSavingId] = useState<number | null>(null);
  const [adding, setAdding] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleToggle = async (loc: RadarLocation) => {
    if (!canMutate) {
      onRequireAuth();
      return;
    }
    setSavingId(loc.id);
    setError(null);
    try {
      await radarApi.updateLocation(loc.id, { is_enabled: !loc.is_enabled });
      await onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update location');
    } finally {
      setSavingId(null);
    }
  };

  const handleRadiusChange = async (loc: RadarLocation, nextRadius: number) => {
    if (!canMutate) {
      onRequireAuth();
      return;
    }
    setSavingId(loc.id);
    setError(null);
    try {
      await radarApi.updateLocation(loc.id, { search_radius_km: nextRadius });
      await onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update radius');
    } finally {
      setSavingId(null);
    }
  };

  const handleAddCity = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!canMutate) {
      onRequireAuth();
      return;
    }
    setAdding(true);
    setError(null);
    try {
      await radarApi.createLocation({
        city: city.trim(),
        state: stateName.trim() || undefined,
        country: country.trim() || 'India',
        search_radius_km: radiusKm,
        is_enabled: true,
      });
      setCity('');
      setStateName('');
      await onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not add location');
    } finally {
      setAdding(false);
    }
  };

  const handleDelete = async (loc: RadarLocation) => {
    if (!canMutate) {
      onRequireAuth();
      return;
    }
    setSavingId(loc.id);
    setError(null);
    try {
      await radarApi.deleteLocation(loc.id);
      await onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete location');
    } finally {
      setSavingId(null);
    }
  };

  return (
    <div className="space-y-6">
      {error && (
        <div className="rounded-md border border-[#FF1744]/40 bg-[#FF1744]/10 px-4 py-3 text-sm text-[#FF8A9E]">
          {error}
        </div>
      )}

      {/* Existing Configured Locations */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {locations.map((loc) => (
          <div key={loc.id} className="rounded-lg border border-[#20242E] bg-[#111318] p-5">
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <MapPin className="h-4 w-4 text-[#00BFFF]" />
                  <h3 className="text-base font-semibold text-[#F5F5F5]">
                    {loc.city}
                    {loc.state ? `, ${loc.state}` : ''}
                  </h3>
                </div>
                <p className="mt-1 font-mono text-xs tabular-nums text-[#888888]">
                  {loc.country} &middot; {loc.latitude.toFixed(4)}&deg; N, {loc.longitude.toFixed(4)}&deg; E
                </p>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={savingId === loc.id}
                  onClick={() => handleToggle(loc)}
                  className={`rounded-md px-3 py-1.5 text-xs font-semibold transition-colors whitespace-nowrap shrink-0 ${
                    loc.is_enabled
                      ? 'bg-[#007BA7] text-white hover:bg-[#0094C8]'
                      : 'border border-[#2C3344] text-[#888888] hover:text-[#F5F5F5]'
                  }`}
                >
                  {loc.is_enabled ? 'Enabled' : 'Disabled'}
                </button>
                {!loc.is_default && (
                  <button
                    type="button"
                    disabled={savingId === loc.id}
                    onClick={() => handleDelete(loc)}
                    className="rounded-md border border-[#FF1744]/40 p-1.5 text-[#FF6B81] hover:bg-[#FF1744]/10"
                    aria-label={`Remove ${loc.city}`}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                )}
              </div>
            </div>

            <div className="mt-5 border-t border-[#20242E] pt-4">
              <div className="flex items-center justify-between text-xs">
                <span className="text-[#A3ACB9]">Straight-line Haversine Search Radius</span>
                <span className="font-mono font-semibold tabular-nums text-[#00BFFF]">
                  {loc.search_radius_km} km
                </span>
              </div>
              <div className="mt-2 flex items-center gap-3">
                <input
                  type="range"
                  min={25}
                  max={500}
                  step={25}
                  value={loc.search_radius_km}
                  onChange={(e) => handleRadiusChange(loc, Number(e.target.value))}
                  className="w-full accent-[#00BFFF]"
                />
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Add New City */}
      <form onSubmit={handleAddCity} className="rounded-lg border border-[#20242E] bg-[#111318] p-5">
        <h3 className="text-base font-semibold text-[#F5F5F5]">Add Search City</h3>
        <p className="mt-1 text-xs text-[#888888]">
          New cities are geocoded via Nominatim and automatically included in Haversine radius calculations.
        </p>
        <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-4">
          <input
            type="text"
            required
            value={city}
            onChange={(e) => setCity(e.target.value)}
            placeholder="City (e.g. Hyderabad)"
            className="rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
          />
          <input
            type="text"
            value={stateName}
            onChange={(e) => setStateName(e.target.value)}
            placeholder="State (optional)"
            className="rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
          />
          <input
            type="text"
            value={country}
            onChange={(e) => setCountry(e.target.value)}
            placeholder="Country"
            className="rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
          />
          <div className="flex items-center gap-2">
            <input
              type="number"
              min={10}
              max={1000}
              value={radiusKm}
              onChange={(e) => setRadiusKm(Number(e.target.value))}
              className="w-24 rounded-md border border-[#262B38] bg-[#050505] px-3 py-2 font-mono text-sm text-[#F5F5F5] focus:border-[#00BFFF] focus:outline-none"
            />
            <button
              type="submit"
              disabled={adding}
              className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-md bg-[#007BA7] px-4 py-2 text-sm font-semibold text-white hover:bg-[#0094C8] disabled:opacity-60 whitespace-nowrap"
            >
              <Plus className="h-4 w-4" />
              {adding ? 'Geocoding...' : 'Add City'}
            </button>
          </div>
        </div>
      </form>
    </div>
  );
};
