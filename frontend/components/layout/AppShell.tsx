"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bell,
  Bot,
  Boxes,
  Building2,
  ChevronLeft,
  ChevronRight,
  ClipboardList,
  FlaskConical,
  LayoutDashboard,
  LogOut,
  Map,
  Menu,
  Route as RouteIcon,
  Search,
  Settings,
  ShieldCheck,
  Truck,
  User as UserIcon,
  Users,
  X,
} from "lucide-react";
import { API_BASE_URL, apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { cn, StatusBadge } from "@/components/ui/primitives";

const NAV_ITEMS = [
  { label: "Overview", href: "/dashboard", icon: LayoutDashboard },
  { label: "Disaster Monitoring", href: "/disaster-monitoring", icon: AlertTriangle },
  { label: "Live Operations Map", href: "/operations", icon: Map },
  { label: "Emergency Requests", href: "/emergency-requests", icon: ClipboardList },
  { label: "Resource Inventory", href: "/inventory", icon: Boxes },
  { label: "Warehouses", href: "/warehouses", icon: Building2 },
  { label: "Suppliers", href: "/suppliers", icon: Users },
  { label: "Fleet Management", href: "/fleet", icon: Truck },
  { label: "Logistics & Deliveries", href: "/logistics", icon: RouteIcon },
  { label: "AI Agent Centre", href: "/ai-agents", icon: Bot },
  { label: "Simulations", href: "/simulations", icon: FlaskConical },
  { label: "Analytics & Reports", href: "/analytics", icon: BarChart3 },
  { label: "Settings", href: "/settings", icon: Settings },
];

interface NotificationItem {
  id: string;
  title: string;
  message: string;
  severity: string;
  source_type: string;
  is_read: boolean;
  link?: string;
  created_at: string;
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, logout } = useAuth();
  const queryClient = useQueryClient();

  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [sseConnected, setSseConnected] = useState(false);

  const { data: notifications = [] } = useQuery<NotificationItem[]>({
    queryKey: ["notifications"],
    queryFn: () => apiFetch<NotificationItem[]>("/notifications"),
    enabled: !!user,
    refetchInterval: 20_000,
  });

  // Subscribe to FastAPI SSE real-time stream
  useEffect(() => {
    if (!user) return;
    let source: EventSource | null = null;
    try {
      source = new EventSource(`${API_BASE_URL}/api/v1/events`);
      source.addEventListener("connected", () => setSseConnected(true));
      source.onmessage = () => {
        queryClient.invalidateQueries({ queryKey: ["notifications"] });
        queryClient.invalidateQueries({ queryKey: ["dashboard-overview"] });
      };
      source.onerror = () => {
        setSseConnected(false);
      };
    } catch {
      setSseConnected(false);
    }
    return () => {
      source?.close();
    };
  }, [user, queryClient]);

  const unreadCount = notifications.filter((n) => !n.is_read).length;
  const activeNav = NAV_ITEMS.find((n) => pathname.startsWith(n.href));

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const q = searchQuery.trim().toLowerCase();
    if (!q) return;
    const match = NAV_ITEMS.find((n) => n.label.toLowerCase().includes(q));
    if (match) {
      router.push(match.href);
      setSearchQuery("");
    } else {
      router.push(`/emergency-requests?search=${encodeURIComponent(q)}`);
      setSearchQuery("");
    }
  };

  return (
    <div className="flex min-h-screen bg-[#F7F9FC]">
      {/* Desktop Sidebar */}
      <aside
        className={cn(
          "hidden md:flex flex-col border-r border-[#E2E8F0] bg-white transition-all duration-200 shrink-0",
          collapsed ? "w-16" : "w-60"
        )}
      >
        <div className="flex h-14 items-center justify-between border-b border-[#E2E8F0] px-3">
          {!collapsed && (
            <Link href="/dashboard" className="flex items-center gap-2">
              <div className="flex h-7 w-7 items-center justify-center rounded-md bg-[#172B4D] text-white">
                <ShieldCheck className="h-4 w-4" />
              </div>
              <span className="text-sm font-bold tracking-tight text-[#172B4D]">
                RESQFLOW
              </span>
            </Link>
          )}
          <button
            onClick={() => setCollapsed((c) => !c)}
            aria-label="Toggle sidebar"
            className="rounded p-1 text-[#64748B] hover:bg-slate-100 cursor-pointer"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        <nav className="flex-1 space-y-0.5 overflow-y-auto p-2">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(item.href + "/");
            return (
              <Link
                key={item.href}
                href={item.href}
                title={item.label}
                className={cn(
                  "flex items-center gap-2.5 rounded-md px-2.5 py-2 text-sm font-medium transition-colors",
                  active
                    ? "bg-blue-50 text-[#2563EB]"
                    : "text-[#64748B] hover:bg-slate-100 hover:text-[#1E293B]"
                )}
              >
                <Icon className="h-4 w-4 shrink-0" />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </Link>
            );
          })}
        </nav>

        {!collapsed && (
          <div className="border-t border-[#E2E8F0] p-3">
            <div className="flex items-center gap-2 text-xs text-[#64748B]">
              <Activity
                className={cn(
                  "h-3.5 w-3.5",
                  sseConnected ? "text-[#16A34A]" : "text-[#D97706]"
                )}
              />
              <span>{sseConnected ? "Live Event Stream" : "Polling Sync Active"}</span>
            </div>
          </div>
        )}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div
            className="fixed inset-0 bg-slate-900/40"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 flex w-64 flex-col bg-white border-r border-[#E2E8F0]">
            <div className="flex h-14 items-center justify-between border-b border-[#E2E8F0] px-4">
              <span className="text-sm font-bold text-[#172B4D]">RESQFLOW</span>
              <button onClick={() => setMobileOpen(false)} className="p-1 text-[#64748B]">
                <X className="h-4 w-4" />
              </button>
            </div>
            <nav className="flex-1 space-y-0.5 overflow-y-auto p-2">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active = pathname === item.href;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    className={cn(
                      "flex items-center gap-2.5 rounded-md px-3 py-2 text-sm font-medium",
                      active
                        ? "bg-blue-50 text-[#2563EB]"
                        : "text-[#64748B] hover:bg-slate-100"
                    )}
                  >
                    <Icon className="h-4 w-4" />
                    <span>{item.label}</span>
                  </Link>
                );
              })}
            </nav>
          </aside>
        </div>
      )}

      {/* Main Content Wrapper */}
      <div className="flex flex-1 flex-col min-w-0">
        {/* Top Navigation Bar */}
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-[#E2E8F0] bg-white px-4 md:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="rounded p-1.5 text-[#64748B] hover:bg-slate-100 md:hidden"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center gap-2 text-xs text-[#64748B]">
              <Link href="/dashboard" className="hover:text-[#172B4D] font-medium">
                Command
              </Link>
              <span>/</span>
              <span className="font-semibold text-[#172B4D]">
                {activeNav?.label || "Workspace"}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <form onSubmit={handleSearchSubmit} className="hidden sm:block relative">
              <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-[#64748B]" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search modules or requests..."
                className="h-8 w-56 rounded-md border border-[#E2E8F0] bg-[#F7F9FC] pl-8 pr-3 text-xs text-[#1E293B] placeholder-[#64748B] focus:border-[#2563EB] focus:bg-white focus:outline-none"
              />
            </form>

            {/* Notifications */}
            <div className="relative">
              <button
                onClick={() => {
                  setNotifOpen((o) => !o);
                  setProfileOpen(false);
                }}
                className="relative rounded-md border border-[#E2E8F0] p-1.5 text-[#64748B] hover:bg-slate-50 cursor-pointer"
                aria-label="Notifications"
              >
                <Bell className="h-4 w-4" />
                {unreadCount > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-[#DC2626] text-[10px] font-bold text-white">
                    {unreadCount > 9 ? "9+" : unreadCount}
                  </span>
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-lg border border-[#E2E8F0] bg-white shadow-lg z-40">
                  <div className="flex items-center justify-between border-b border-[#E2E8F0] px-3 py-2">
                    <span className="text-xs font-semibold text-[#172B4D]">
                      Operational Alerts
                    </span>
                    <span className="text-[11px] text-[#64748B]">{unreadCount} unread</span>
                  </div>
                  <div className="max-h-72 overflow-y-auto divide-y divide-[#E2E8F0]">
                    {notifications.length === 0 ? (
                      <p className="p-4 text-center text-xs text-[#64748B]">
                        No notifications yet.
                      </p>
                    ) : (
                      notifications.slice(0, 8).map((n) => (
                        <div
                          key={n.id}
                          onClick={async () => {
                            await apiFetch(`/notifications/${n.id}/read`, { method: "POST" });
                            queryClient.invalidateQueries({ queryKey: ["notifications"] });
                            setNotifOpen(false);
                            if (n.link) router.push(n.link);
                          }}
                          className={cn(
                            "p-3 text-xs cursor-pointer hover:bg-slate-50",
                            !n.is_read && "bg-blue-50/40"
                          )}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold text-[#1E293B] truncate">
                              {n.title}
                            </span>
                            <StatusBadge value={n.source_type} />
                          </div>
                          <p className="mt-1 text-[#64748B] line-clamp-2">{n.message}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* User Profile */}
            <div className="relative">
              <button
                onClick={() => {
                  setProfileOpen((o) => !o);
                  setNotifOpen(false);
                }}
                className="flex items-center gap-2 rounded-md border border-[#E2E8F0] px-2.5 py-1 text-left hover:bg-slate-50 cursor-pointer"
              >
                <div className="flex h-6 w-6 items-center justify-center rounded-full bg-[#172B4D] text-[11px] font-semibold text-white">
                  {user?.full_name?.charAt(0) || "U"}
                </div>
                <div className="hidden md:block">
                  <p className="text-xs font-medium text-[#1E293B] leading-none">
                    {user?.full_name}
                  </p>
                  <p className="text-[10px] text-[#64748B] mt-0.5">
                    {user?.role?.replaceAll("_", " ")}
                  </p>
                </div>
              </button>
              {profileOpen && (
                <div className="absolute right-0 mt-2 w-52 rounded-lg border border-[#E2E8F0] bg-white py-1 shadow-lg z-40">
                  <Link
                    href="/profile"
                    onClick={() => setProfileOpen(false)}
                    className="flex items-center gap-2 px-3 py-2 text-xs text-[#1E293B] hover:bg-slate-50"
                  >
                    <UserIcon className="h-3.5 w-3.5 text-[#64748B]" />
                    Profile & Permissions
                  </Link>
                  <button
                    onClick={logout}
                    className="flex w-full items-center gap-2 px-3 py-2 text-xs text-[#DC2626] hover:bg-red-50 cursor-pointer"
                  >
                    <LogOut className="h-3.5 w-3.5" />
                    Sign Out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 md:p-6">{children}</main>
      </div>
    </div>
  );
}
