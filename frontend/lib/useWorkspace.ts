"use client";

// Loads the workspace to work in. There is no login until Stage 8, so this is the
// first (demo) workspace. undefined = loading, null = none found.

import { useEffect, useState } from "react";
import { ApiError, listWorkspaces, type Workspace } from "@/lib/api";

export function errorText(err: unknown): string {
  if (err instanceof ApiError) return err.message;
  return err instanceof Error ? err.message : String(err);
}

export function useWorkspace(): { workspace: Workspace | null | undefined; error: string | null } {
  const [workspace, setWorkspace] = useState<Workspace | null | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listWorkspaces()
      .then((list) => setWorkspace(list[0] ?? null))
      .catch((err) => {
        setWorkspace(null);
        setError(errorText(err));
      });
  }, []);

  return { workspace, error };
}
