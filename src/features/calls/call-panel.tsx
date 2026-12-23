/**
 * Video call panel for a conversation (Spec 07 task 11). Hidden unless VITE_CALLS_ENABLED=true.
 * livekit-client loads only when someone joins. Flow: open the room, record the member's consent,
 * ask for a join token, connect. Leaving disconnects and ends the room (the server meters it once).
 * Not run against a real LiveKit server: see docs/calls.md.
 */
import { Mic, MicOff, PhoneOff, Video, VideoOff } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Panel } from "@/design-system/primitives";
import { useI18n } from "@/i18n/provider";
import { callsEnabled, connectionFrom } from "@/lib/calls-config";
import { callsService } from "@/services/calls";

type Phase = "idle" | "consent" | "joining" | "live";
type LiveRoom = import("livekit-client").Room;

/** What the room belongs to. The server opens one room per context and returns the open one again. */
export type CallTarget = { conversationId: string } | { interviewId: string };

export function CallPanel({ conversationId, interviewId }: { conversationId?: string; interviewId?: string }) {
  if (!callsEnabled(import.meta.env as { VITE_CALLS_ENABLED?: string })) return null;
  const target: CallTarget | null = interviewId ? { interviewId } : conversationId ? { conversationId } : null;
  return target ? <CallPanelInner target={target} joinLabel={interviewId ? "Join the interview" : undefined} /> : null;
}

function CallPanelInner({ target, joinLabel }: { target: CallTarget; joinLabel?: string | undefined }) {
  const { tr } = useI18n();
  const [phase, setPhase] = useState<Phase>("idle");
  const [record, setRecord] = useState(false);
  const [micOn, setMicOn] = useState(true);
  const [camOn, setCamOn] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const stage = useRef<HTMLDivElement>(null);
  const room = useRef<LiveRoom | null>(null);
  const roomId = useRef<string | null>(null);

  useEffect(
    () => () => {
      room.current?.disconnect();
      room.current = null;
    },
    [],
  );

  const join = async () => {
    setError(null);
    setPhase("joining");
    try {
      const opened = await callsService.open(target);
      roomId.current = opened.id;
      await callsService.consent(opened.id, record);
      const details = connectionFrom(await callsService.token(opened.id));
      if (!details) throw new Error("no_connection_details");
      const { Room, RoomEvent } = await import("livekit-client");
      const live = new Room();
      live.on(RoomEvent.TrackSubscribed, (track) => {
        stage.current?.appendChild(track.attach());
      });
      live.on(RoomEvent.TrackUnsubscribed, (track) => {
        track.detach().forEach((el) => el.remove());
      });
      live.on(RoomEvent.Disconnected, () => setPhase("idle"));
      await live.connect(details.url, details.token);
      await live.localParticipant.setMicrophoneEnabled(true);
      await live.localParticipant.setCameraEnabled(true);
      room.current = live;
      setMicOn(true);
      setCamOn(true);
      setPhase("live");
    } catch {
      room.current?.disconnect();
      room.current = null;
      setPhase("idle");
      setError(tr("Could not start the call. Try again."));
    }
  };

  const leave = async () => {
    room.current?.disconnect();
    room.current = null;
    setPhase("idle");
    if (roomId.current) await callsService.end(roomId.current).catch(() => undefined);
  };

  const toggleMic = async () => {
    await room.current?.localParticipant.setMicrophoneEnabled(!micOn);
    setMicOn(!micOn);
  };
  const toggleCam = async () => {
    await room.current?.localParticipant.setCameraEnabled(!camOn);
    setCamOn(!camOn);
  };

  return (
    <div className="space-y-2">
      {phase === "idle" ? (
        <Button type="button" variant="outline" size="sm" onClick={() => setPhase("consent")}>
          <Video className="size-4" aria-hidden />
          {tr(joinLabel ?? "Start video call")}
        </Button>
      ) : null}

      {phase === "consent" || phase === "joining" ? (
        <Panel className="space-y-3">
          <label className="flex items-center gap-2 text-sm">
            <Checkbox checked={record} onCheckedChange={(v) => setRecord(v === true)} />
            {tr("Allow this call to be recorded")}
          </label>
          <div className="flex gap-2">
            <Button type="button" size="sm" disabled={phase === "joining"} onClick={() => void join()}>
              {tr("Join call")}
            </Button>
            <Button type="button" size="sm" variant="ghost" disabled={phase === "joining"} onClick={() => setPhase("idle")}>
              {tr("Cancel")}
            </Button>
          </div>
        </Panel>
      ) : null}

      {phase === "live" ? (
        <Panel className="space-y-3">
          <div ref={stage} className="grid gap-2 md:grid-cols-2" aria-label={tr("Video call")} />
          <div className="flex gap-2">
            <Button type="button" size="sm" variant="outline" aria-pressed={!micOn} onClick={() => void toggleMic()}>
              {micOn ? <Mic className="size-4" aria-hidden /> : <MicOff className="size-4" aria-hidden />}
              {micOn ? tr("Mute") : tr("Unmute")}
            </Button>
            <Button type="button" size="sm" variant="outline" aria-pressed={!camOn} onClick={() => void toggleCam()}>
              {camOn ? <Video className="size-4" aria-hidden /> : <VideoOff className="size-4" aria-hidden />}
              {camOn ? tr("Camera off") : tr("Camera on")}
            </Button>
            <Button type="button" size="sm" variant="destructive" onClick={() => void leave()}>
              <PhoneOff className="size-4" aria-hidden />
              {tr("Leave call")}
            </Button>
          </div>
        </Panel>
      ) : null}

      {error ? (
        <p role="alert" className="text-xs text-destructive">
          {error}
        </p>
      ) : null}
    </div>
  );
}
