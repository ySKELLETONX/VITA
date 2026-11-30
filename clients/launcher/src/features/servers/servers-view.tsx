import { Check, Download, Lock, LogOut, Play, Plus, RefreshCw, Trash2, Users, Wrench } from "lucide-react"
import { useEffect, useMemo, useState } from "react"
import { ProjectAvatar } from "@/components/art/project-avatar"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Spinner } from "@/components/ui/spinner"
import { useT } from "@/i18n"
import { gpuText, shortStage } from "@/lib/format"
import { allProjects, run, useAlias, useStore } from "@/lib/store"
import type { Project, Snapshot } from "@/lib/types"
import { cn } from "@/lib/utils"
import { useVita, vita, vitaError, type VitaServer, type VitaState } from "@/lib/vita"
import { actionState, startPlay } from "@/features/library/primary-action"

/** The projects VITA's bridge was seen working with in the game (docs/validation.md). */
const TESTED = ["kyles98/victory-neo"]
const tested = (p: Project) => TESTED.includes(p.repo.toLowerCase())

/** Nickname, server, project, enter. */
export function ServersView() {
  const t = useT()
  const state = useVita((s) => s.state)
  const snap = useStore((s) => s.snap)
  const [url, setUrl] = useState<string | null>(null)
  useEffect(() => {
    void vita.refresh()
    const timer = setInterval(() => void vita.refresh(), 30_000)
    return () => clearInterval(timer)
  }, [])
  if (!state || !snap) return <div className="grid h-full place-items-center"><Spinner /></div>
  const server = state.servers.find((s) => s.url === url) ?? null
  return (
    <div className="flex h-full flex-col gap-6 overflow-y-auto px-10 pt-14 pb-10">
      <header className="flex items-center gap-6">
        <img src="/vita-logo.webp" alt="VITA" draggable={false} className="h-36 w-auto shrink-0" />
        <div className="min-w-0 flex-1">
          <h1 className="font-display text-page font-bold text-fg">{t("servers.title")}</h1>
          <p className="mt-1 text-body text-fg-2">{t("servers.intro")}</p>
          <Nickname value={state.nickname} locked={!!state.session && state.session.stage !== "ended"} />
        </div>
      </header>
      {!state.supported && <p className="text-body text-warn">{t("servers.error.platform")}</p>}
      {state.session && <SessionBar session={state.session} />}
      <div className="grid min-h-[320px] flex-1 grid-cols-[minmax(0,1fr)_340px] gap-6">
        <ServerList state={state} selected={url} onSelect={setUrl} />
        <EnterPanel state={state} snap={snap} server={server} />
      </div>
    </div>
  )
}

function Nickname({ value, locked }: { value: string; locked: boolean }) {
  const t = useT()
  const [text, setText] = useState(value)
  useEffect(() => setText(value), [value])
  const commit = () => {
    if (text.trim() !== value) void vita.setNickname(text.trim()).then((ok) => !ok && setText(value))
  }
  return (
    <label className="mt-4 flex items-center gap-3">
      <span className="text-secondary font-semibold text-fg-2">{t("servers.nickname")}</span>
      <Input
        value={text}
        maxLength={24}
        disabled={locked}
        placeholder={t("servers.nicknameHint")}
        onChange={(e) => setText(e.target.value)}
        onBlur={commit}
        onKeyDown={(e) => e.key === "Enter" && e.currentTarget.blur()}
        className="w-64"
      />
      {value && text.trim() === value && <Check aria-hidden className="size-4 text-ok" />}
    </label>
  )
}

function ServerList({ state, selected, onSelect }: { state: VitaState; selected: string | null; onSelect(url: string): void }) {
  const t = useT()
  const [adding, setAdding] = useState(false)
  const [address, setAddress] = useState("")
  const add = async () => {
    if (address.trim() && (await vita.addServer(address.trim()))) {
      setAddress("")
      setAdding(false)
    }
  }
  return (
    <section aria-label={t("servers.list")} className="flex min-w-0 flex-col gap-3">
      <div className="flex items-center gap-2">
        <h2 className="flex-1 text-section font-semibold text-fg">{t("servers.list")}</h2>
        <Button size="sm" variant="ghost" onClick={() => setAdding(!adding)}><Plus /> {t("servers.add")}</Button>
        <Button size="sm" onClick={() => void vita.refresh()} disabled={state.refreshing}>
          {state.refreshing ? <Spinner /> : <RefreshCw />} {t("servers.refresh")}
        </Button>
      </div>
      {adding && (
        <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); void add() }}>
          <Input autoFocus value={address} onChange={(e) => setAddress(e.target.value)} placeholder={t("servers.addressHint")} aria-label={t("servers.addressHint")} />
          <Button type="submit" variant="primary">{t("servers.add")}</Button>
        </form>
      )}
      {state.unreachable && !state.refreshing && <p className="text-secondary text-warn">{t("servers.unreachable")}</p>}
      <ul className="min-h-0 flex-1 space-y-1.5">
        {state.servers.map((s) => (
          <li key={s.url} className="flex items-center gap-1">
            <ServerRow server={s} selected={s.url === selected} onSelect={() => onSelect(s.url)} />
            {s.manual && (
              <Button size="icon-sm" variant="ghost" aria-label={t("servers.remove")} title={t("servers.remove")} onClick={() => void vita.removeServer(s.url)}>
                <Trash2 />
              </Button>
            )}
          </li>
        ))}
        {state.servers.length === 0 && (
          <li className="rounded-lg border border-line bg-fill-1 p-6 text-center text-body text-fg-3">
            {state.refreshing ? t("servers.searching") : t("servers.none")}
          </li>
        )}
      </ul>
      <Directory value={state.directory} standard={state.default_directory} />
    </section>
  )
}

function ServerRow({ server: s, selected, onSelect }: { server: VitaServer; selected: boolean; onSelect(): void }) {
  const t = useT()
  return (
    <button
      type="button"
      onClick={onSelect}
      aria-pressed={selected}
      className={cn(
        "flex min-w-0 flex-1 cursor-pointer items-center gap-4 rounded-lg border px-4 py-3 text-left transition-colors",
        selected ? "border-accent/60 bg-accent-soft" : "border-line bg-fill-1 hover:border-line-2 hover:bg-fill-2",
      )}
    >
      <span aria-hidden className={cn("size-2 shrink-0 rounded-full", !s.online ? "bg-fg-4" : s.open && s.entry_point ? "bg-ok" : "bg-warn")} />
      <span className="min-w-0 flex-1">
        <span className="block truncate text-body font-semibold text-fg">{s.name}</span>
        <span className="block truncate text-caption text-fg-3">
          {!s.online ? t("servers.offline") : !s.open ? t("servers.closed") : !s.entry_point ? t("servers.noEntry") : s.description || s.url}
        </span>
      </span>
      {s.online && !s.open && <Lock aria-hidden className="size-4 shrink-0 text-warn" />}
      {s.online && (
        <>
          <span className="flex shrink-0 items-center gap-1.5 text-secondary tabular-nums text-fg-2">
            <Users aria-hidden className="size-4 text-fg-3" />
            {s.max_players ? `${s.players}/${s.max_players}` : s.players}
          </span>
          <span className="w-16 shrink-0 text-right text-secondary tabular-nums text-fg-3">{/* i18n-ignore: a unit */ `${s.ping_ms} ms`}</span>
        </>
      )}
    </button>
  )
}

/** Where the list comes from; empty goes back to the launcher's own directory. */
function Directory({ value, standard }: { value: string; standard: string }) {
  const t = useT()
  const [text, setText] = useState(value)
  useEffect(() => setText(value), [value])
  return (
    <label className="flex items-center gap-3 text-caption text-fg-3">
      <span className="shrink-0">{t("servers.directory")}</span>
      <Input
        value={text}
        placeholder={standard}
        onChange={(e) => setText(e.target.value)}
        onBlur={() => text.trim() !== value && void vita.setDirectory(text).then((ok) => !ok && setText(value))}
        onKeyDown={(e) => e.key === "Enter" && e.currentTarget.blur()}
        className="h-8 text-caption"
      />
    </label>
  )
}

/** What can host a VITA game: every project that plays the player's own game files; installed ones first. */
function choices(snap: Snapshot): Project[] {
  const usable = allProjects(snap).filter((p) => !p.standalone && (p.installed ? p.runnable : p.kind === "git" && !p.listing.nuked))
  const rank = (p: Project) => (p.installed ? 0 : 2) + (tested(p) ? 0 : 1)
  return usable.sort((a, b) => rank(a) - rank(b))
}

function EnterPanel({ state, snap, server }: { state: VitaState; snap: Snapshot; server: VitaServer | null }) {
  const t = useT()
  const alias = useAlias()
  const [repo, setRepo] = useState<string | null>(null)
  const list = useMemo(() => choices(snap), [snap.list, snap.custom])
  const project = list.find((p) => p.repo === (repo ?? state.project)) ?? list.find((p) => p.installed) ?? null
  return (
    <section aria-label={t("servers.project")} className="flex min-h-0 flex-col gap-3">
      <h2 className="text-section font-semibold text-fg">{t("servers.project")}</h2>
      <p className="text-caption text-fg-3">{t("servers.projectHint")}</p>
      <ul className="max-h-[420px] min-h-40 flex-1 space-y-1 overflow-y-auto rounded-lg border border-line bg-fill-1 p-1.5">
        {list.map((p) => (
          <li key={p.repo}>
            <button
              type="button"
              aria-pressed={p.repo === project?.repo}
              onClick={() => setRepo(p.repo)}
              className={cn(
                "flex w-full cursor-pointer items-center gap-3 rounded-md px-2 py-2 text-left transition-colors",
                p.repo === project?.repo ? "bg-fill-3" : "hover:bg-fill-2",
              )}
            >
              <ProjectAvatar project={p} owner={alias(p).owner} size={28} />
              <span className="min-w-0 flex-1">
                <span className="block truncate text-secondary font-medium text-fg">{alias(p).name}</span>
                <span className="block truncate text-caption text-fg-3">
                  {[p.installed ? t("servers.installed") : t("servers.notInstalled"), tested(p) ? t("servers.tested") : t("servers.untested"), p.gpu.length ? gpuText(p.gpu) : null]
                    .filter(Boolean)
                    .join(" · ")}
                </span>
              </span>
            </button>
          </li>
        ))}
        {list.length === 0 && <li className="p-4 text-center text-secondary text-fg-3">{t("servers.noProjects")}</li>}
      </ul>
      <EnterButton state={state} snap={snap} server={server} project={project} />
    </section>
  )
}

function EnterButton({ state, snap, server, project }: { state: VitaState; snap: Snapshot; server: VitaServer | null; project: Project | null }) {
  const t = useT()
  const alias = useAlias()
  const open = useStore((s) => s.open)
  if (project) {
    const action = actionState(project, snap, (p) => alias(p).name)
    if (action.kind === "install") {
      return (
        <Button variant="primary" size="lg" onClick={() => void run({ type: "install", repo: project.repo })}>
          <Download /> {t("servers.install", { name: alias(project).name })}
        </Button>
      )
    }
    if (action.kind === "setup") {
      return (
        <>
          <Button variant="primary" size="lg" onClick={() => open({ kind: "setup", repo: project.repo })}>
            <Wrench /> {t("library.action.setUp")}
          </Button>
          <p className="text-caption text-fg-3">{action.reason}</p>
        </>
      )
    }
    if (action.kind === "busy" || action.kind === "waiting") {
      return (
        <Button variant="primary" size="lg" disabled>
          <Spinner className="text-white" /> {action.kind === "busy" ? shortStage(snap.job.stage_kind, action.label) : t("library.action.waiting")}
        </Button>
      )
    }
  }
  const active = !!state.session && state.session.stage !== "ended"
  const why = !state.supported
    ? t("servers.error.platform")
    : !state.nickname
      ? t("servers.error.nickname")
      : !server
        ? t("servers.pickServer")
        : !server.online
          ? t("servers.error.offline")
          : !server.open
            ? t("servers.error.closed")
            : !server.entry_point
              ? t("servers.error.entry_point")
              : !project
                ? t("servers.pickProject")
                : active
                  ? t("servers.error.in_session")
                  : null
  const enter = async () => {
    const joined = await vita.join(server!.url, project!.repo)
    // The game already runs: the bridge takes it as it is.
    if (!joined || joined.value) return
    if (!(await startPlay(project!.repo))) await vita.leave()
  }
  return (
    <>
      <Button variant="primary" size="lg" disabled={why !== null} onClick={() => void enter()}>
        <Play className="fill-current" /> {t("servers.enter")}
      </Button>
      {why && <p className="text-caption text-fg-3">{why}</p>}
    </>
  )
}

function SessionBar({ session: s }: { session: NonNullable<VitaState["session"]> }) {
  const t = useT()
  const ended = s.stage === "ended"
  // Before the game opens, a build may prepare shaders or pipelines for minutes: the job's own stage says so.
  const preparing = useStore((st) => {
    const job = st.snap?.job
    return s.stage === "starting" && job?.running && job.repo === s.repo ? job.stage : null
  })
  return (
    <div
      role="status"
      className={cn("flex items-center gap-4 rounded-lg border px-4 py-3", ended ? "border-bad/40 bg-bad/10" : s.stage === "online" ? "border-ok/40 bg-ok/10" : "border-accent/40 bg-accent-soft")}
    >
      {!ended && s.stage !== "online" && <Spinner className="text-accent-fg" />}
      <span className="min-w-0 flex-1">
        <span className="block truncate text-body font-semibold text-fg">{s.server}</span>
        <span className="block text-secondary text-fg-2">{ended ? vitaError(s.error ?? "bridge_failed") : preparing || t(`servers.stage.${s.stage as Exclude<typeof s.stage, "ended">}`)}</span>
      </span>
      <Button size="sm" variant={ended ? "secondary" : "danger"} disabled={s.stage === "leaving"} onClick={() => void vita.leave()}>
        {!ended && <LogOut />} {ended ? t("common.close") : t("servers.leave")}
      </Button>
    </div>
  )
}
