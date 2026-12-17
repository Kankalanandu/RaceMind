import * as React from "react"
import { cn } from "../../lib/utils"

export interface BadgeProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: "default" | "secondary" | "destructive" | "outline" | "success" | "warning" | "info" | "simulation" | "prediction"
}

function Badge({ className, variant = "default", ...props }: BadgeProps) {
  return (
    <div
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors focus:outline-none focus:ring-2 focus:ring-slate-300 focus:ring-offset-2",
        {
          "border-transparent bg-slate-100 text-slate-900 hover:bg-slate-100/80": variant === "default",
          "border-transparent bg-slate-800 text-slate-100 hover:bg-slate-800/80": variant === "secondary",
          "border-transparent bg-red-900 text-slate-50 hover:bg-red-900/80": variant === "destructive",
          "border-transparent bg-emerald-900/80 text-emerald-100": variant === "success",
          "border-transparent bg-yellow-900/80 text-yellow-100": variant === "warning",
          "border-transparent bg-blue-900/80 text-blue-100": variant === "info",
          "border-transparent bg-fuchsia-900/80 text-fuchsia-100 border-fuchsia-500/30": variant === "simulation",
          "border-transparent bg-indigo-900/80 text-indigo-100 border-indigo-500/30": variant === "prediction",
          "text-slate-100 border-slate-700": variant === "outline",
        },
        className
      )}
      {...props}
    />
  )
}

export { Badge }
