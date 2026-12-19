import React, { useEffect, useState } from 'react';
import { CloudRain, Droplets, MapPin, Navigation, Thermometer, Wind } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useAuth } from '../context/AuthContext';
import { weatherApi } from '../services/api';
import { AlertBanner, LoadingSpinner, PageHeader, StatCard } from '../components/CommonUI';

export default function WeatherPage() {
  const { profile, language } = useAuth();
  const [locationInput, setLocationInput] = useState(profile?.district || 'Bengaluru');
  const [weather, setWeather] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const fetchByLocation = async (loc) => {
    setLoading(true);
    setError('');
    try {
      const { data } = await weatherApi.current({ location: loc, language });
      setWeather(data);
    } catch (err) {
      setError(err.response?.data?.error || 'Could not retrieve live weather data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchByLocation(locationInput);
  }, [language]);

  const handleUseGPS = () => {
    if (!navigator.geolocation) {
      setError('Browser geolocation is not supported.');
      return;
    }
    setLoading(true);
    setError('');
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const { data } = await weatherApi.current({
            lat: pos.coords.latitude,
            lon: pos.coords.longitude,
            language,
          });
          setWeather(data);
        } catch (err) {
          setError(err.response?.data?.error || 'Weather lookup failed for GPS coordinates.');
        } finally {
          setLoading(false);
        }
      },
      () => {
        setLoading(false);
        setError('GPS permission denied. Please enter your village, city, or district manually.');
      }
    );
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Weather Intelligence"
        subtitle="Live weather conditions, 7-day rainfall forecast, irrigation guidance, and cautious spraying advisories."
      />

      <form
        onSubmit={(e) => {
          e.preventDefault();
          fetchByLocation(locationInput);
        }}
        className="krishi-card flex flex-wrap items-center gap-3 p-4"
      >
        <div className="flex flex-1 min-w-[220px] items-center gap-2 rounded-xl border border-forest-200 px-3.5 py-2.5">
          <MapPin className="h-4 w-4 text-forest-700" />
          <input
            type="text"
            value={locationInput}
            onChange={(e) => setLocationInput(e.target.value)}
            placeholder="Enter village, city, or district (e.g., Mandya)"
            className="w-full text-sm focus:outline-none"
          />
        </div>
        <button type="submit" disabled={loading} className="krishi-btn-primary">
          Fetch Weather
        </button>
        <button type="button" onClick={handleUseGPS} disabled={loading} className="krishi-btn-secondary">
          <Navigation className="h-4 w-4" /> Use GPS
        </button>
      </form>

      {error && <AlertBanner type="error">{error}</AlertBanner>}
      {loading && <LoadingSpinner label="Fetching real-time weather data..." />}

      {weather && !loading && (
        <>
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600">
            <span>
              Location: <strong className="text-forest-900">{weather.location}</strong>
            </span>
            <span>
              Retrieved at: <strong>{new Date(weather.retrieved_at).toLocaleString()}</strong> ({weather.source})
            </span>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard label="Temperature" value={`${weather.current.temperature_c} °C`} hint={weather.current.condition} icon={Thermometer} accent="amber" />
            <StatCard label="Humidity" value={`${weather.current.humidity_pct}%`} icon={Droplets} accent="sky" />
            <StatCard label="Rainfall (Now)" value={`${weather.current.rainfall_mm} mm`} icon={CloudRain} accent="forest" />
            <StatCard label="Wind Speed" value={`${weather.current.wind_speed_kmh} km/h`} icon={Wind} accent="leaf" />
          </div>

          {/* Alerts */}
          {weather.advisories?.alerts?.map((alert, idx) => (
            <AlertBanner key={idx} type="warning" title="Weather Risk Alert">
              {alert}
            </AlertBanner>
          ))}

          {/* Advisories */}
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="krishi-card p-5 space-y-3">
              <h2 className="text-base font-bold text-forest-950">Farming Advisories</h2>
              <div className="rounded-xl bg-forest-50 p-3.5 text-sm">
                <p className="font-semibold text-forest-900">Irrigation Guidance</p>
                <p className="mt-1 text-slate-700">{weather.advisories?.irrigation_guidance}</p>
              </div>
              <div className="rounded-xl bg-cream-100 p-3.5 text-sm">
                <p className="font-semibold text-forest-900">
                  Spraying Guidance ({weather.advisories?.spraying_suitable ? 'Low Risk Window' : 'Caution'})
                </p>
                <p className="mt-1 text-slate-700">{weather.advisories?.spraying_guidance}</p>
              </div>
              {weather.explanation && (
                <div className="rounded-xl border border-forest-100 p-3.5 text-sm text-slate-700 whitespace-pre-wrap">
                  {weather.explanation}
                </div>
              )}
            </div>

            <div className="krishi-card p-5">
              <h2 className="mb-3 text-base font-bold text-forest-950">7-Day Rainfall &amp; Max Temp Forecast</h2>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={weather.forecast}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="precipitation_mm" name="Rainfall (mm)" fill="#256c46" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="temp_max_c" name="Max Temp (°C)" fill="#8bc34a" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Daily Forecast Cards */}
          {weather.forecast?.length > 0 && (
            <div className="krishi-card p-5">
              <h2 className="mb-3 text-base font-bold text-forest-950">Daily Weather Outlook</h2>
              <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-4 lg:grid-cols-7">
                {weather.forecast.map((day) => (
                  <div key={day.date} className="rounded-xl border border-forest-100 bg-cream-50 p-3 text-xs space-y-1">
                    <p className="font-bold text-forest-900">{day.date}</p>
                    <p className="text-slate-600">{day.condition}</p>
                    <p className="font-semibold text-forest-800">
                      {day.temp_min_c}° / {day.temp_max_c}°C
                    </p>
                    <p className="text-slate-500">
                      Rain: {day.precipitation_mm} mm ({day.precipitation_probability_pct ?? 0}%)
                    </p>
                    <p className="text-slate-500">Wind: {day.wind_max_kmh} km/h</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
