"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, Loader2 } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { apiClient, ApiError } from "@/lib/api";
import { BrandSettingsSchema } from "@/lib/types";

export default function SettingsPage() {
  const [settings, setSettings] = useState<BrandSettingsSchema>({
    brand_name: "Skydive ContentPilot AI",
    primary_color: "#2563EB",
    secondary_color: "#172033",
    background_color: "#FFFFFF",
    font_family: "Inter",
    default_dimensions: "1080x1080",
    default_platform: "LinkedIn",
    preferred_language: "English",
    default_tone: "Professional",
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiClient
      .getSettings()
      .then((res) => setSettings(res))
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load settings."))
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSaved(false);
    setError(null);
    try {
      const updated = await apiClient.updateSettings(settings);
      setSettings(updated);
      setSaved(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save settings.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell title="Brand Settings" subtitle="Configure default colors, typography, and export dimensions">
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <form
          onSubmit={handleSave}
          className="lg:col-span-2 rounded-2xl border border-borderLight bg-surface p-6 space-y-4"
        >
          <h2 className="text-base font-semibold text-ink">Brand Defaults</h2>

          {error && (
            <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </div>
          )}

          {loading ? (
            <div className="flex items-center gap-2 text-sm text-slate py-4">
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              <span>Loading settings...</span>
            </div>
          ) : (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label htmlFor="brand-name" className="block text-xs font-medium text-ink mb-1">
                    Brand Name
                  </label>
                  <input
                    id="brand-name"
                    type="text"
                    value={settings.brand_name}
                    onChange={(e) => setSettings({ ...settings, brand_name: e.target.value })}
                    className="w-full rounded-lg border border-borderLight px-3 py-2 text-sm text-ink focus:border-brandBlue focus:outline-none"
                  />
                </div>
                <div>
                  <label htmlFor="font-family" className="block text-xs font-medium text-ink mb-1">
                    Font Preference
                  </label>
                  <input
                    id="font-family"
                    type="text"
                    value={settings.font_family}
                    onChange={(e) => setSettings({ ...settings, font_family: e.target.value })}
                    className="w-full rounded-lg border border-borderLight px-3 py-2 text-sm text-ink focus:border-brandBlue focus:outline-none"
                  />
                </div>
                <div>
                  <label htmlFor="primary-color" className="block text-xs font-medium text-ink mb-1">
                    Primary Color
                  </label>
                  <input
                    id="primary-color"
                    type="text"
                    value={settings.primary_color}
                    onChange={(e) => setSettings({ ...settings, primary_color: e.target.value })}
                    className="w-full rounded-lg border border-borderLight px-3 py-2 text-sm text-ink focus:border-brandBlue focus:outline-none"
                  />
                </div>
                <div>
                  <label htmlFor="secondary-color" className="block text-xs font-medium text-ink mb-1">
                    Secondary Color
                  </label>
                  <input
                    id="secondary-color"
                    type="text"
                    value={settings.secondary_color}
                    onChange={(e) => setSettings({ ...settings, secondary_color: e.target.value })}
                    className="w-full rounded-lg border border-borderLight px-3 py-2 text-sm text-ink focus:border-brandBlue focus:outline-none"
                  />
                </div>
                <div>
                  <label htmlFor="default-dimensions" className="block text-xs font-medium text-ink mb-1">
                    Default Graphic Dimensions
                  </label>
                  <select
                    id="default-dimensions"
                    value={settings.default_dimensions}
                    onChange={(e) => setSettings({ ...settings, default_dimensions: e.target.value })}
                    className="w-full rounded-lg border border-borderLight px-3 py-2 text-sm text-ink focus:border-brandBlue focus:outline-none"
                  >
                    <option value="1080x1080">1080 × 1080 (Square)</option>
                    <option value="1200x1200">1200 × 1200 (LinkedIn Square)</option>
                  </select>
                </div>
                <div>
                  <label htmlFor="default-tone" className="block text-xs font-medium text-ink mb-1">
                    Default Tone
                  </label>
                  <input
                    id="default-tone"
                    type="text"
                    value={settings.default_tone}
                    onChange={(e) => setSettings({ ...settings, default_tone: e.target.value })}
                    className="w-full rounded-lg border border-borderLight px-3 py-2 text-sm text-ink focus:border-brandBlue focus:outline-none"
                  />
                </div>
              </div>

              <div className="flex items-center justify-between pt-3 border-t border-borderLight">
                {saved ? (
                  <span className="inline-flex items-center gap-1.5 text-xs font-medium text-green-700">
                    <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                    Settings saved to SQLite
                  </span>
                ) : (
                  <span className="text-xs text-slate">Sensible defaults are pre-configured.</span>
                )}
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-xl bg-brandBlue px-4 py-2 text-sm font-medium text-white hover:bg-brandBlueHover disabled:opacity-50"
                >
                  {saving ? "Saving..." : "Save Settings"}
                </button>
              </div>
            </>
          )}
        </form>

        <aside className="rounded-2xl border border-borderLight bg-surface p-6 space-y-4">
          <h2 className="text-base font-semibold text-ink">Live Brand Preview</h2>
          <div
            className="rounded-xl border border-borderLight p-5 space-y-3"
            style={{ backgroundColor: settings.background_color, fontFamily: settings.font_family }}
          >
            <div className="text-xs font-semibold uppercase tracking-wider" style={{ color: settings.primary_color }}>
              {settings.brand_name}
            </div>
            <div className="text-lg font-semibold leading-snug" style={{ color: settings.secondary_color }}>
              Sample Editorial Headline
            </div>
            <p className="text-xs text-slate">
              Dimensions: {settings.default_dimensions} • Tone: {settings.default_tone}
            </p>
            <div
              className="inline-block rounded-lg px-3 py-1.5 text-xs font-medium text-white"
              style={{ backgroundColor: settings.primary_color }}
            >
              Primary Accent
            </div>
          </div>
        </aside>
      </div>
    </AppShell>
  );
}
