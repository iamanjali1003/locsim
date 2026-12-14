// "Devices" card: connected phones to pick from, plus notices for platforms that are unavailable.

import {
  CircleCheck,
  CircleX,
  MonitorSmartphone,
  RefreshCw,
  Smartphone,
  TriangleAlert,
  Usb,
  Wifi,
} from "lucide-react"

import { RichText } from "@/components/rich-text"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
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
import { Label } from "@/components/ui/label"
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group"
import { Skeleton } from "@/components/ui/skeleton"
import type { Device, Status } from "@/lib/types"

interface DeviceCardProps {
  status: Status | null
  busy: boolean
  onRefresh: () => void
  onSelect: (id: string) => void
}

export function DeviceCard({
  status,
  busy,
  onRefresh,
  onSelect,
}: DeviceCardProps) {
  const devices = status?.devices ?? []
  const unavailable = status?.platforms.filter((p) => p.unavailable) ?? []
  const locked = busy || Boolean(status?.current) // can't switch devices mid-simulation

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Smartphone className="size-4 text-muted-foreground" /> Devices
        </CardTitle>
        <CardDescription>Phones connected to this computer</CardDescription>
        <CardAction>
          <Button
            variant="ghost"
            size="icon-sm"
            onClick={onRefresh}
            disabled={busy}
            aria-label="Refresh devices"
          >
            <RefreshCw className={busy ? "animate-spin" : undefined} />
          </Button>
        </CardAction>
      </CardHeader>

      <CardContent className="flex flex-col gap-3">
        {status === null ? (
          <Skeleton className="h-16 w-full" />
        ) : devices.length === 0 ? (
          <EmptyState />
        ) : (
          <RadioGroup
            value={status.selected ?? ""}
            onValueChange={onSelect}
            disabled={locked}
            className="gap-2"
          >
            {devices.map((device) => (
              <DeviceOption key={device.id} device={device} />
            ))}
          </RadioGroup>
        )}

        {unavailable.map((platform) => (
          <Alert key={platform.name}>
            <TriangleAlert />
            <AlertTitle>{platform.label} support is off</AlertTitle>
            <AlertDescription>
              <span>
                <RichText text={platform.unavailable ?? ""} />
              </span>
            </AlertDescription>
          </Alert>
        ))}
      </CardContent>
    </Card>
  )
}

function DeviceOption({ device }: { device: Device }) {
  const inputId = `device-${device.id}`
  const ConnectionIcon =
    device.connection === "USB"
      ? Usb
      : device.connection === "Wi-Fi"
        ? Wifi
        : MonitorSmartphone
  return (
    <Label
      htmlFor={inputId}
      className="flex cursor-pointer items-center gap-3 rounded-lg border p-3 font-normal transition-colors hover:bg-muted/50 has-data-[state=checked]:border-primary/60 has-data-[state=checked]:bg-primary/5"
    >
      <div className="flex size-9 shrink-0 items-center justify-center rounded-md bg-muted">
        <Smartphone className="size-4.5" />
      </div>
      <div className="flex min-w-0 flex-1 flex-col gap-1">
        <span className="truncate font-medium">
          {device.name || device.serial}
        </span>
        <span className="truncate text-xs text-muted-foreground">
          {[
            device.model,
            device.os_version ? `${device.os} ${device.os_version}` : device.os,
          ]
            .filter(Boolean)
            .join(" · ")}
        </span>
        <div className="flex flex-wrap gap-1.5">
          <Badge variant="outline">
            <ConnectionIcon /> {device.connection}
          </Badge>
          <ReadinessBadge device={device} />
        </div>
      </div>
      <RadioGroupItem value={device.id} id={inputId} />
    </Label>
  )
}

function ReadinessBadge({ device }: { device: Device }) {
  if (device.support === "error") {
    return (
      <Badge variant="destructive">
        <CircleX /> Unsupported
      </Badge>
    )
  }
  if (device.ready) {
    return (
      <Badge
        variant="secondary"
        className="text-emerald-700 dark:text-emerald-400"
      >
        <CircleCheck /> Ready
      </Badge>
    )
  }
  return (
    <Badge variant="secondary" className="text-amber-700 dark:text-amber-400">
      <TriangleAlert /> Setup needed
    </Badge>
  )
}

function EmptyState() {
  return (
    <div className="flex flex-col items-center gap-3 rounded-lg border border-dashed px-4 py-6 text-center">
      <div className="flex size-10 items-center justify-center rounded-full bg-muted">
        <Smartphone className="size-5 text-muted-foreground" />
      </div>
      <div className="space-y-1">
        <p className="font-medium">No devices found</p>
        <p className="text-xs text-muted-foreground">
          <strong>iPhone:</strong> connect it with a cable, unlock it and tap
          “Trust”.
          <br />
          <strong>Android:</strong> turn on USB debugging, connect it and tap
          “Allow”.
        </p>
      </div>
      <p className="text-xs text-muted-foreground">
        This list refreshes automatically.
      </p>
    </div>
  )
}
