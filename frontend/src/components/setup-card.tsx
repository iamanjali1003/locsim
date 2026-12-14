// "Setup" card: the selected device's checklist (Trust, Developer Mode, USB debugging, ...).
// Steps come from the server, so this component works the same for every platform.

import { useState } from "react"
import {
  ChevronDown,
  Circle,
  CircleCheck,
  CircleX,
  Info,
  ListChecks,
  TriangleAlert,
} from "lucide-react"

import { RichText } from "@/components/rich-text"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { cn } from "@/lib/utils"
import type { Device, SetupStep, StepStatus } from "@/lib/types"

interface SetupCardProps {
  device: Device
  busy: boolean
  onAction: (actionId: string) => void
}

export function SetupCard({ device, busy, onAction }: SetupCardProps) {
  const [expanded, setExpanded] = useState(false)
  const showSteps = !device.ready || expanded
  const done = device.setup.filter(
    (s) => s.status === "done" || s.status === "info"
  ).length

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <ListChecks className="size-4 text-muted-foreground" /> Setup
        </CardTitle>
        <CardDescription>
          {device.ready
            ? `${device.name} is ready to simulate.`
            : `A few steps before ${device.name} can simulate.`}
        </CardDescription>
        <CardAction>
          {device.ready ? (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setExpanded(!expanded)}
              aria-expanded={expanded}
            >
              Details{" "}
              <ChevronDown
                className={cn("transition-transform", expanded && "rotate-180")}
              />
            </Button>
          ) : (
            <Badge variant="secondary">
              {done}/{device.setup.length}
            </Badge>
          )}
        </CardAction>
      </CardHeader>

      {showSteps && (
        <CardContent className="flex flex-col gap-4">
          {device.support_note && <SupportNote device={device} />}
          <ol className="flex flex-col gap-4">
            {device.setup.map((step) => (
              <StepItem
                key={step.id}
                step={step}
                busy={busy}
                onAction={onAction}
              />
            ))}
          </ol>
        </CardContent>
      )}
    </Card>
  )
}

function SupportNote({ device }: { device: Device }) {
  if (device.support === "ok") {
    return (
      <p className="flex gap-2 text-xs text-muted-foreground">
        <Info className="mt-0.5 size-3.5 shrink-0" />
        <span>
          <RichText text={device.support_note} />
        </span>
      </p>
    )
  }
  return (
    <Alert variant={device.support === "error" ? "destructive" : "default"}>
      {device.support === "error" ? <CircleX /> : <TriangleAlert />}
      <AlertDescription>
        <span>
          <RichText text={device.support_note} />
        </span>
      </AlertDescription>
    </Alert>
  )
}

const STEP_ICONS: Record<
  StepStatus,
  { icon: typeof Circle; className: string }
> = {
  done: {
    icon: CircleCheck,
    className: "text-emerald-600 dark:text-emerald-400",
  },
  todo: { icon: Circle, className: "text-amber-600 dark:text-amber-400" },
  info: { icon: Info, className: "text-muted-foreground" },
  error: { icon: CircleX, className: "text-destructive" },
}

function StepItem({
  step,
  busy,
  onAction,
}: {
  step: SetupStep
  busy: boolean
  onAction: (id: string) => void
}) {
  const { icon: Icon, className } = STEP_ICONS[step.status]
  const open = step.status === "todo" || step.status === "error"
  return (
    <li className="flex gap-3">
      <Icon className={cn("mt-0.5 size-4 shrink-0", className)} />
      <div className="flex min-w-0 flex-1 flex-col gap-1">
        <p className="leading-tight font-medium">{step.title}</p>
        {step.detail && (
          <p className="text-muted-foreground">
            <RichText text={step.detail} />
          </p>
        )}
        {open && step.instructions.length > 0 && (
          <ol className="mt-1 list-decimal space-y-1 pl-4 text-muted-foreground marker:text-muted-foreground/70">
            {step.instructions.map((line) => (
              <li key={line}>
                <RichText text={line} />
              </li>
            ))}
          </ol>
        )}
        {open && step.actions.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-2">
            {step.actions.map((action, index) => (
              <Button
                key={action.id}
                size="sm"
                variant={index === 0 ? "default" : "outline"}
                disabled={busy}
                onClick={() => onAction(action.id)}
              >
                {action.label}
              </Button>
            ))}
          </div>
        )}
      </div>
    </li>
  )
}
