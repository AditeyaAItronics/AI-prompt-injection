import { useAuth } from "@clerk/react";
import { useCallback } from "react";
import { apiFetch, visitorId } from "./api";

type CallOpts = { method?: string; body?: unknown };

// Returns a function that calls our API with the right headers for the current user.
export function useApi() {
  const { getToken, isSignedIn } = useAuth();
  return useCallback(
    async <T,>(path: string, opts: CallOpts = {}) => {
      const token = isSignedIn ? await getToken() : null;
      return apiFetch<T>(path, { ...opts, token, headers: { "X-Demo-Visitor": visitorId() } });
    },
    [getToken, isSignedIn],
  );
}
