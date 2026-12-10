"use client";

import React from "react";
import { User as UserIcon } from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { Card, StatusBadge } from "@/components/ui/primitives";

export default function ProfilePage() {
  const { user } = useAuth();
  if (!user) return null;

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-xl font-bold text-[#172B4D]">Operator Profile & Permissions</h1>
        <p className="text-xs text-[#64748B]">
          Role-based access control enforced on both frontend and backend APIs
        </p>
      </div>

      <Card className="p-5 space-y-4">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-full bg-[#172B4D] text-white">
            <UserIcon className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-base font-bold text-[#172B4D]">{user.full_name}</h2>
            <p className="text-xs text-[#64748B]">{user.email}</p>
          </div>
          <div className="ml-auto">
            <StatusBadge value={user.role} />
          </div>
        </div>

        <div>
          <p className="text-xs font-semibold text-[#172B4D] mb-2">
            Granted Backend Permissions ({user.permissions.length})
          </p>
          <div className="flex flex-wrap gap-1.5">
            {user.permissions.map((p) => (
              <span
                key={p}
                className="rounded border border-[#E2E8F0] bg-[#F7F9FC] px-2 py-0.5 text-[11px] font-mono text-[#1E293B]"
              >
                {p}
              </span>
            ))}
          </div>
        </div>
      </Card>
    </div>
  );
}
