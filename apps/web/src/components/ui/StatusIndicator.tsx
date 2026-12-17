import * as React from "react"
import { cn } from "../../lib/utils"

export interface StatusIndicatorProps extends React.HTMLAttributes<HTMLDivElement> {
  status?: "live" | "offline" | "stale" | "paused" | "unknown"
  pulse?: boolean
}

function StatusIndicator({ className, status = "unknown", pulse = false, ...props }: StatusIndicatorProps) {
  return (
    <div
      className={cn(
        "h-2.5 w-2.5 rounded-full shrink-0",
        {
          "bg-emerald-500": status === "live",
          "bg-slate-600": status === "offline",
          "bg-amber-500": status === "stale",
          "bg-blue-500": status === "paused",
          "bg-slate-400": status === "unknown",
          "animate-pulse": pulse
        },
        className
      )}
      title={status}
      {...props}
    />
  )
}

export { StatusIndicator }
