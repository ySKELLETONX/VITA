// A stand-in for src-tauri/src/vita.rs in a plain browser (pnpm dev). Never part of the app.
import type { VitaServer, VitaStage, VitaState } from "@/lib/vita"

const server = (url: string, name: string, more: Partial<VitaServer>): VitaServer => ({
  url, name, description: "", open: true, lobby: "amigos", players: 0, max_players: 32, entry_point: true, online: true, ping_ms: 24, manual: false, ...more,
})

const state: VitaState = {
  nickname: "",
  directory: "",
  default_directory: "http://127.0.0.1:7799",
  project: null,
  servers: [
    server("ws://127.0.0.1:7788/v1/ws", "VITA Local", { players: 2, description: "Servidor local de desenvolvimento", ping_ms: 1 }),
    server("ws://10.0.0.2:7788/v1/ws", "Praia Norte", { players: 11, ping_ms: 48 }),
    server("ws://10.0.0.3:7788/v1/ws", "Privado", { open: false, ping_ms: 90 }),
    server("ws://10.0.0.4:7788/v1/ws", "10.0.0.4:7788", { online: false, manual: true, ping_ms: null, entry_point: false }),
  ],
  refreshing: false,
  unreachable: false,
  session: null,
  supported: true,
}

export async function mockVita(command: string, args: Record<string, unknown> = {}): Promise<unknown> {
  switch (command) {
    case "vita_state":
      return structuredClone(state)
    case "vita_set_nickname":
      state.nickname = String(args.name)
      return
    case "vita_set_directory":
      state.directory = String(args.url)
      return
    case "vita_add_server":
      state.servers.push(server(`ws://${args.address}/v1/ws`, String(args.address), { manual: true, online: false, ping_ms: null }))
      return
    case "vita_remove_server":
      state.servers = state.servers.filter((s) => s.url !== args.url)
      return
    case "vita_join": {
      if (!state.nickname) throw "nickname"
      const target = state.servers.find((s) => s.url === args.url)!
      state.session = { server: target.name, url: target.url, repo: String(args.repo), stage: "starting", error: null }
      const stages: VitaStage[] = ["waiting_image", "waiting_world", "waiting_move", "connecting", "online"]
      stages.forEach((stage, i) => setTimeout(() => state.session && (state.session.stage = stage), 1500 * (i + 1)))
      return true
    }
    case "vita_leave":
      state.session = null
      return
  }
}
