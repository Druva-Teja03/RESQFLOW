import React from "react";
import { AlertCircle, RefreshCw } from "lucide-react";
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function Card({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "rounded-lg border border-[#E2E8F0] bg-white shadow-[0_1px_2px_rgba(16,24,40,0.04)]",
        className
      )}
    >
      {children}
    </div>
  );
}

const BADGE_VARIANTS: Record<string, string> = {
  CRITICAL: "bg-red-50 text-[#DC2626] border-red-200",
  BLOCKED: "bg-red-50 text-[#DC2626] border-red-200",
  FAILED: "bg-red-50 text-[#DC2626] border-red-200",
  REJECTED: "bg-red-50 text-[#DC2626] border-red-200",
  HIGH: "bg-amber-50 text-[#D97706] border-amber-200",
  CAUTION: "bg-amber-50 text-[#D97706] border-amber-200",
  WARNING: "bg-amber-50 text-[#D97706] border-amber-200",
  DELAYED: "bg-amber-50 text-[#D97706] border-amber-200",
  PENDING: "bg-amber-50 text-[#D97706] border-amber-200",
  WAITING_FOR_APPROVAL: "bg-amber-50 text-[#D97706] border-amber-200",
  MODERATE: "bg-blue-50 text-[#2563EB] border-blue-200",
  MEDIUM: "bg-blue-50 text-[#2563EB] border-blue-200",
  IN_TRANSIT: "bg-blue-50 text-[#2563EB] border-blue-200",
  RUNNING: "bg-blue-50 text-[#2563EB] border-blue-200",
  ACTIVE: "bg-teal-50 text-[#0D9488] border-teal-200",
  AVAILABLE: "bg-emerald-50 text-[#16A34A] border-emerald-200",
  APPROVED: "bg-emerald-50 text-[#16A34A] border-emerald-200",
  COMPLETED: "bg-emerald-50 text-[#16A34A] border-emerald-200",
  DELIVERED: "bg-emerald-50 text-[#16A34A] border-emerald-200",
  SAFE_AS_REPORTED: "bg-emerald-50 text-[#16A34A] border-emerald-200",
  REAL: "bg-slate-100 text-[#172B4D] border-slate-300",
  SIMULATED: "bg-purple-50 text-purple-700 border-purple-200",
  EXTERNAL_LIVE: "bg-teal-50 text-[#0D9488] border-teal-200",
  EXTERNAL_CACHED: "bg-amber-50 text-[#D97706] border-amber-200",
  RULE_BASED: "bg-slate-100 text-slate-700 border-slate-300",
  GEMINI: "bg-indigo-50 text-indigo-700 border-indigo-200",
};

export function StatusBadge({
  value,
  className,
}: {
  value: string;
  className?: string;
}) {
  const key = value?.toUpperCase() || "UNKNOWN";
  const style = BADGE_VARIANTS[key] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium tracking-tight",
        style,
        className
      )}
    >
      {key.replaceAll("_", " ")}
    </span>
  );
}

export function SourceBadge({ source }: { source?: string }) {
  const s = (source || "REAL").toUpperCase();
  return <StatusBadge value={s} />;
}

export function Button({
  children,
  variant = "primary",
  size = "md",
  className,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "danger" | "ghost" | "success";
  size?: "sm" | "md";
}) {
  const variants = {
    primary: "bg-[#2563EB] text-white hover:bg-blue-700 border-transparent",
    secondary: "bg-white text-[#1E293B] border-[#E2E8F0] hover:bg-slate-50",
    danger: "bg-[#DC2626] text-white hover:bg-red-700 border-transparent",
    success: "bg-[#16A34A] text-white hover:bg-green-700 border-transparent",
    ghost: "bg-transparent text-[#64748B] hover:bg-slate-100 border-transparent",
  };
  const sizes = {
    sm: "px-2.5 py-1.5 text-xs",
    md: "px-3.5 py-2 text-sm",
  };
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-1.5 rounded-md border font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer",
        variants[variant],
        sizes[size],
        className
      )}
      {...props}
    >
      {children}
    </button>
  );
}

export function KpiCard({
  label,
  value,
  subtext,
  icon: Icon,
  tone = "default",
}: {
  label: string;
  value: string | number;
  subtext?: string;
  icon: React.ElementType;
  tone?: "default" | "critical" | "warning" | "success" | "teal";
}) {
  const toneColors = {
    default: "text-[#2563EB] bg-blue-50",
    critical: "text-[#DC2626] bg-red-50",
    warning: "text-[#D97706] bg-amber-50",
    success: "text-[#16A34A] bg-emerald-50",
    teal: "text-[#0D9488] bg-teal-50",
  };
  return (
    <Card className="p-4">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-[#64748B]">{label}</p>
          <p className="mt-1.5 text-2xl font-semibold text-[#172B4D]">{value}</p>
          {subtext && <p className="mt-1 text-xs text-[#64748B]">{subtext}</p>}
        </div>
        <div className={cn("rounded-md p-2", toneColors[tone])}>
          <Icon className="h-4 w-4" />
        </div>
      </div>
    </Card>
  );
}

export function LoadingSkeleton({ rows = 4 }: { rows?: number }) {
  return (
    <div className="space-y-3 animate-pulse">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="h-12 w-full rounded-md bg-slate-200/70" />
      ))}
    </div>
  );
}

export function ErrorState({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <Card className="p-6 text-center">
      <AlertCircle className="mx-auto h-8 w-8 text-[#DC2626]" />
      <p className="mt-2 text-sm font-medium text-[#1E293B]">Unable to load data</p>
      <p className="mt-1 text-xs text-[#64748B]">{message}</p>
      {onRetry && (
        <Button variant="secondary" size="sm" onClick={onRetry} className="mt-4">
          <RefreshCw className="h-3.5 w-3.5" /> Retry
        </Button>
      )}
    </Card>
  );
}

export function EmptyState({
  title,
  description,
}: {
  title: string;
  description: string;
}) {
  return (
    <Card className="p-8 text-center">
      <p className="text-sm font-semibold text-[#172B4D]">{title}</p>
      <p className="mt-1 text-xs text-[#64748B]">{description}</p>
    </Card>
  );
}
