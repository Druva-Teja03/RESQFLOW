"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";

export default function HomePage() {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading) {
      router.replace(user ? "/dashboard" : "/login");
    }
  }, [user, loading, router]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F7F9FC]">
      <div className="text-center">
        <p className="text-lg font-semibold text-[#172B4D]">RESQFLOW</p>
        <p className="mt-1 text-xs text-[#64748B]">Loading command environment...</p>
      </div>
    </div>
  );
}
