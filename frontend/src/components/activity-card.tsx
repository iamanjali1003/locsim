// "Activity" card: the server's recent log, newest first.

import {
  Activity,
  CircleCheck,
  CircleX,
  Info,
  TriangleAlert,
} from "lucide-react"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { ScrollArea } from "@/components/ui/scroll-area"
import { cn } from "@/lib/utils"
import type { LogEntry, LogLevel } from "@/lib/types"

const LEVELS: Record<LogLevel, { icon: typeof Info; className: string }> = {
  info: { icon: Info, className: "text-muted-foreground" },
  ok: {
    icon: CircleCheck,
    className: "text-emerald-600 dark:text-emerald-400",
  },
  warn: {
    icon: TriangleAlert,
    className: "text-amber-600 dark:text-amber-400",
  },
  error: { icon: CircleX, className: "text-destructive" },
}

export function ActivityCard({ log }: { log: LogEntry[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Activity className="size-4 text-muted-foreground" /> Activity
        </CardTitle>
      </CardHeader>
      <CardContent>
        <ScrollArea className="h-48 pr-3">
          {log.length === 0 ? (
            <p className="text-muted-foreground">Nothing yet.</p>
          ) : (
            <ul className="flex flex-col gap-2.5">
              {log.map((entry, index) => {
                const { icon: Icon, className } =
                  LEVELS[entry.level] ?? LEVELS.info
                return (
                  <li
                    key={`${entry.time}-${index}`}
                    className="flex gap-2 text-xs"
                  >
                    <Icon
                      className={cn("mt-px size-3.5 shrink-0", className)}
                    />
                    <span className="min-w-0 flex-1 break-words">
                      {entry.message}
                    </span>
                    <time className="shrink-0 text-muted-foreground tabular-nums">
                      {new Date(entry.time * 1000).toLocaleTimeString([], {
                        hour: "2-digit",
                        minute: "2-digit",
                        second: "2-digit",
                      })}
                    </time>
                  </li>
                )
              })}
            </ul>
          )}
        </ScrollArea>
      </CardContent>
    </Card>
  )
}
