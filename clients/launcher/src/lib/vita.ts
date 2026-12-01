// VITA servers, as src-tauri/src/vita.rs sends them.
import { useEffect } from "react"
import { toast } from "sonner"
import { create } from "zustand"
import { t } from "@/i18n"
import { inTauri } from "./api"

export interface VitaServer {
  url: string
  name: string
  description: string
  open: boolean
  lobby: string
  players: number
  max_players: number
  entry_point: boolean
  online: boolean
  ping_ms: number | null
  manual: boolean
}

export type VitaStage = "starting" | "waiting_image" | "waiting_world" | "waiting_move" | "connecting" | "online" | "reconnecting" | "leaving" | "ended"

export interface VitaState {
  nickname: string
  directory: string
  default_directory: string
  project: string | null
  servers: VitaServer[]
  refreshing: boolean
  unreachable: boolean
  session: { server: string; url: string; repo: string; stage: VitaStage; error: string | null } | null
  supported: boolean
}

const ERRORS = [
  "nickname", "address", "too_many", "platform", "bridge_missing", "bridge_failed", "in_session", "offline", "closed", "entry_point",
  "game_exited", "runtime_unsupported", "unauthorized", "invalid_identity", "join_denied", "protocol_mismatch",
  "name_taken", "name_in_use", "banned", "identity_required", "too_many_names", "replaced", "kicked",
] as const
type VitaError = (typeof ERRORS)[number]

/** The launcher's fixed word for what went wrong, in the player's language. */
export function vitaError(code: string) {
  const known = ERRORS.find((e): e is VitaError => e === code)
  return t(`servers.error.${known ?? "bridge_failed"}`)
}

async function call<T>(command: string, args?: Record<string, unknown>): Promise<T> {
  if (!inTauri) return (await import("@/dev/vita-mock")).mockVita(command, args) as Promise<T>
  const { invoke } = await import("@tauri-apps/api/core")
  return invoke<T>(command, args)
}

/** One command; a refusal shows as a toast and comes back as undefined. */
async function attempt<T>(command: string, args?: Record<string, unknown>): Promise<{ value: T } | undefined> {
  try {
    return { value: await call<T>(command, args) }
  } catch (error) {
    toast.error(vitaError(String(error)))
    return undefined
  } finally {
    await useVita.getState().load()
  }
}

export const useVita = create<{ state: VitaState | null; load(): Promise<void> }>((set) => ({
  state: null,
  load: async () => set({ state: await call<VitaState>("vita_state") }),
}))

export const vita = {
  refresh: () => attempt("vita_refresh"),
  setNickname: (name: string) => attempt("vita_set_nickname", { name }),
  setDirectory: (url: string) => attempt("vita_set_directory", { url }),
  addServer: (address: string) => attempt("vita_add_server", { address }),
  removeServer: (url: string) => attempt("vita_remove_server", { url }),
  /** Whether the project's game already runs; undefined when refused. */
  join: (url: string, repo: string) => attempt<boolean>("vita_join", { url, repo }),
  leave: () => attempt("vita_leave"),
}

/** Follows the launcher's changes. Once, in the window's frame. */
export function useVitaEvents() {
  useEffect(() => {
    void useVita.getState().load()
    if (!inTauri) {
      const timer = setInterval(() => void useVita.getState().load(), 500)
      return () => clearInterval(timer)
    }
    let off: (() => void) | undefined
    let gone = false
    void import("@tauri-apps/api/event").then(async ({ listen }) => {
      const stop = await listen("vita://changed", () => void useVita.getState().load())
      if (gone) stop()
      else off = stop
    })
    return () => {
      gone = true
      off?.()
    }
  }, [])
}
