import { useState } from "react";
import { api } from "../services/api";

// The role is read synchronously from localStorage, so a plain lazy useState
// initializer is enough - no effect/fetch needed.
export function useCurrentUserRole(): string {
  const [role] = useState(() => api.getCurrentUserRole());
  return role;
}
