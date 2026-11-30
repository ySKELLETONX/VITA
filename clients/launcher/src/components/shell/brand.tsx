import { PawPrint } from "lucide-react"
import { useRef } from "react"
import { toast } from "sonner"
import { t } from "@/i18n"
import { pawsUnlocked, unlockPaws, useTheme } from "@/lib/theme"

/** The VITA logo, then "Launcher" in pink script. */
export function Brand() {
  const theme = useTheme()
  const clicks = useRef(0)
  // Seven clicks on the logo unlock a hidden look. Nothing else happens.
  const onLogo = () => {
    clicks.current += 1
    if (clicks.current < 7 || pawsUnlocked()) return
    unlockPaws()
    toast.success(t("shell.unlocked"))
  }
  return (
    <div className="flex items-center gap-2">
      <img
        src="/vita-logo.webp"
        alt="VITA"
        onClick={onLogo}
        data-tauri-drag-region="false"
        className="h-9 w-auto [-webkit-app-region:no-drag]"
        draggable={false}
      />
      <span className="flex items-baseline leading-none">
        {/* i18n-ignore: the name "VITA Launcher": the logo says VITA */}
        <span className="font-script text-[21px] text-accent-fg">Launcher</span>
      </span>
      {theme === "paws" && <PawPrint aria-hidden className="ml-1 size-3.5 text-accent-fg" />}
    </div>
  )
}
