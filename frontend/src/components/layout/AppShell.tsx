"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  FolderKanban,
  History,
  Image as ImageIcon,
  LayoutDashboard,
  Menu,
  Mic,
  Palette,
  PenSquare,
  Search,
  Settings,
  X,
} from "lucide-react";
import { apiClient } from "@/lib/api";
import { HealthResponse } from "@/lib/types";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/voice", label: "Create with Voice", icon: Mic },
  { href: "/research", label: "Research", icon: Search },
  { href: "/content-studio", label: "Content Studio", icon: PenSquare },
  { href: "/design-studio", label: "Design Studio", icon: Palette },
  { href: "/assets", label: "Asset Manager", icon: ImageIcon },
  { href: "/history", label: "Project History", icon: History },
  { href: "/settings", label: "Brand Settings", icon: Settings },
];

interface AppShellProps {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}

export function AppShell({ title, subtitle, children }: AppShellProps) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState(false);

  useEffect(() => {
    let active = true;
    apiClient
      .getHealth()
      .then((res) => {
        if (active) {
          setHealth(res);
          setHealthError(false);
        }
      })
      .catch(() => {
        if (active) setHealthError(true);
      });
    return () => {
      active = false;
    };
  }, []);

  const SidebarContent = (
    <div className="flex h-full flex-col justify-between bg-surface border-r border-borderLight">
      <div>
        <div className="flex items-center gap-3 px-5 py-5 border-b border-borderLight">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brandBlue text-white">
            <FolderKanban className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <div className="text-sm font-semibold text-ink leading-tight">ContentPilot AI</div>
            <div className="text-[11px] font-medium tracking-wider text-slate uppercase">
              AI Content Workspace
            </div>
          </div>
        </div>

        <nav aria-label="Main Navigation" className="px-3 py-4 space-y-1">
          {NAV_ITEMS.map((item) => {
            const isActive = pathname === item.href || (item.href === "/dashboard" && pathname === "/");
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-brandBlueSoft text-brandBlue"
                    : "text-slate hover:bg-canvas hover:text-ink"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </div>

      <div className="border-t border-borderLight p-4 space-y-2 text-xs">
        <div className="flex items-center justify-between text-slate">
          <span className="font-medium text-ink">Local System</span>
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 font-medium ${
              healthError
                ? "bg-red-50 text-red-700"
                : health
                ? "bg-green-50 text-green-700"
                : "bg-slate/10 text-slate"
            }`}
          >
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                healthError ? "bg-red-600" : health ? "bg-green-600" : "bg-slate"
              }`}
            />
            {healthError ? "Offline" : health ? "Ready" : "Checking"}
          </span>
        </div>
        {health && (
          <div className="space-y-1 text-[11px] text-slate">
            <div>STT: {health.stt_provider}</div>
            <div>
              LLM: {health.ollama_model} ({health.ollama_available ? "online" : "offline"})
            </div>
            <div>Paid APIs: {health.paid_apis_enabled ? "enabled" : "disabled (₹0)"}</div>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-canvas text-ink flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-[248px] shrink-0 fixed inset-y-0 left-0 z-30">
        {SidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-ink/30" onClick={() => setMobileOpen(false)} />
          <aside className="relative w-[248px] max-w-[80vw] h-full z-10">
            <button
              type="button"
              aria-label="Close navigation menu"
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-4 rounded-lg p-1.5 text-slate hover:bg-canvas"
            >
              <X className="h-5 w-5" />
            </button>
            {SidebarContent}
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 lg:pl-[248px] flex flex-col min-w-0">
        <header className="h-16 bg-surface border-b border-borderLight px-4 sm:px-6 flex items-center justify-between sticky top-0 z-20">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              aria-label="Open navigation menu"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden rounded-lg border border-borderLight p-2 text-ink hover:bg-canvas"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="min-w-0">
              <h1 className="text-base sm:text-lg font-semibold text-ink truncate">{title}</h1>
              {subtitle && <p className="text-xs text-slate truncate hidden sm:block">{subtitle}</p>}
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden sm:flex items-center gap-1.5 rounded-full border border-borderLight bg-canvas px-3 py-1 text-xs text-slate">
              <Activity className="h-3.5 w-3.5 text-brandBlue" aria-hidden="true" />
              <span>
                {healthError
                  ? "Backend Offline"
                  : health
                  ? `Local AI: ${health.ollama_available ? "Ollama Ready" : "STT Ready (Ollama Offline)"}`
                  : "Connecting..."}
              </span>
            </div>
            <Link
              href="/settings"
              className="rounded-lg border border-borderLight bg-surface px-3 py-1.5 text-xs font-medium text-ink hover:bg-canvas"
            >
              Settings
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
