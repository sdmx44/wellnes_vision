
"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Camera,
  CameraOff,
  CircleDot,
  RefreshCw,
  ScanLine,
  Video,
  VideoOff,
} from "lucide-react";

import {
  captureWebcam,
  getWebcamStatus,
  getWebcamStreamUrl,
  startWebcam,
  stopWebcam,
  type WebcamStatus,
} from "@/api/wellnessvision";
import { describeError } from "../_lib/format";

interface WebcamPanelProps {
  onSessionRefresh?: () => void;
}

export default function WebcamPanel({
  onSessionRefresh,
}: WebcamPanelProps) {
  const [status, setStatus] = useState<WebcamStatus | null>(null);
  const [loading, setLoading] = useState(false);
  const [capturing, setCapturing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const [streamEnabled, setStreamEnabled] = useState(false);
  const [streamKey, setStreamKey] = useState(0);

  const refreshStatus = useCallback(async () => {
    try {
      const nextStatus = await getWebcamStatus();
      setStatus(nextStatus);
      setError(null);
      return nextStatus;
    } catch (err) {
      setError(describeError(err));
      return null;
    }
  }, []);

  // Poll webcam status.
  useEffect(() => {
    let active = true;

    const poll = async () => {
      try {
        const nextStatus = await getWebcamStatus();

        if (active) {
          setStatus(nextStatus);
          setError(null);
        }
      } catch (err) {
        if (active) {
          setError(describeError(err));
        }
      }
    };

    void poll();

    const interval = window.setInterval(() => {
      void poll();
    }, 2000);

    return () => {
      active = false;
      window.clearInterval(interval);
    };
  }, []);

  // Start camera and wait for the first frame.
  const handleStart = async () => {
    setLoading(true);
    setError(null);
    setMessage(null);

    // Remove the previous stream before reconnecting.
    setStreamEnabled(false);

    try {
      await startWebcam({
        source: 0,
        low: 100,
        high: 200,
        blur_kernel: 5,
      });

      let nextStatus: WebcamStatus | null = null;

      // Wait up to 10 seconds for the first frame.
      for (let attempt = 0; attempt < 40; attempt++) {
        await new Promise((resolve) =>
          window.setTimeout(resolve, 250)
        );

        nextStatus = await getWebcamStatus();
        setStatus(nextStatus);

        if (nextStatus.has_frame) {
          break;
        }

        if (!nextStatus.running) {
          throw new Error(
            "Camera stopped before receiving a frame."
          );
        }
      }

      if (!nextStatus?.has_frame) {
        throw new Error(
          "Camera started, but no frame was received."
        );
      }

      // Create a completely new image element and stream URL.
      setStreamKey((previous) => previous + 1);
      setStreamEnabled(true);

      setMessage("Camera started successfully.");
    } catch (err) {
      setStreamEnabled(false);
      setError(describeError(err));
      await refreshStatus();
    } finally {
      setLoading(false);
    }
  };

  // Stop camera and remove the current stream image.
  const handleStop = async () => {
    setLoading(true);
    setError(null);
    setMessage(null);

    setStreamEnabled(false);

    try {
      await stopWebcam();
      await refreshStatus();

      setMessage("Camera stopped successfully.");
    } catch (err) {
      setError(describeError(err));
      await refreshStatus();
    } finally {
      setLoading(false);
    }
  };

  // Capture snapshot.
  const handleCapture = async () => {
    setCapturing(true);
    setError(null);
    setMessage(null);

    try {
      const result = await captureWebcam();

      setMessage(result.message);
      onSessionRefresh?.();
    } catch (err) {
      setError(describeError(err));
    } finally {
      setCapturing(false);
    }
  };

  const isRunning = status?.running ?? false;
  const hasFrame = status?.has_frame ?? false;
  const metrics = status?.metrics;

  const showLiveStream =
    streamEnabled && isRunning && hasFrame;

  const streamUrl =
    `${getWebcamStreamUrl()}?session=${streamKey}`;

  return (
    <section className="mt-6 overflow-hidden border border-border bg-card">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 border-b border-border p-5 sm:flex-row sm:items-center">
        <div>
          <div className="mb-2 flex items-center gap-2">
            <ScanLine className="h-4 w-4 text-muted-foreground" />

            <span className="font-mono text-[10px] uppercase tracking-[0.15em] text-muted-foreground">
              Live Vision System
            </span>
          </div>

          <h2 className="text-xl font-semibold tracking-tight text-foreground">
            Webcam Analysis
          </h2>

          <p className="mt-1 text-xs text-muted-foreground">
            Real-time camera capture and Canny edge processing.
          </p>
        </div>

        <div
          className={`inline-flex w-fit items-center gap-2 border px-3 py-2 font-mono text-[10px] uppercase tracking-wider ${
            isRunning
              ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400"
              : "border-border bg-muted/30 text-muted-foreground"
          }`}
        >
          <span
            className={`h-1.5 w-1.5 rounded-full ${
              isRunning
                ? "animate-pulse bg-emerald-500"
                : "bg-muted-foreground"
            }`}
          />

          {isRunning ? "Camera Online" : "Camera Offline"}
        </div>
      </div>

      {/* Stream */}
      <div className="grid gap-5 p-5 lg:grid-cols-[minmax(0,1.5fr)_minmax(220px,0.5fr)]">
        <div className="relative flex aspect-video items-center justify-center overflow-hidden border border-border bg-black">
          {showLiveStream ? (
            <>
              <img
                key={streamKey}
                src={streamUrl}
                alt="Live webcam with Canny edge processing"
                className="h-full w-full object-contain"
              />

              <div className="absolute left-3 top-3 inline-flex items-center gap-2 border border-white/15 bg-black/70 px-2.5 py-1.5 font-mono text-[9px] uppercase tracking-wider text-white">
                <CircleDot className="h-3 w-3 animate-pulse text-red-500" />
                Live
              </div>
            </>
          ) : (
            <div className="flex flex-col items-center gap-3 px-5 text-center text-white">
              {isRunning || loading ? (
                <RefreshCw className="h-8 w-8 animate-spin text-white/50" />
              ) : (
                <CameraOff className="h-10 w-10 text-white/30" />
              )}

              <p className="text-sm font-medium">
                {loading
                  ? "Processing camera..."
                  : isRunning
                    ? "Waiting for camera frame..."
                    : "Camera is currently offline"}
              </p>

              <p className="max-w-xs text-xs text-white/40">
                {isRunning
                  ? "The camera is starting. The live stream will appear shortly."
                  : "Start the camera to view the live processing stream."}
              </p>
            </div>
          )}
        </div>

        {/* Controls + Metrics */}
        <div className="flex flex-col gap-4">
          <div className="space-y-2">
            <p className="font-mono text-[10px] uppercase tracking-widest text-muted-foreground">
              Camera Controls
            </p>

            <button
              type="button"
              onClick={handleStart}
              disabled={loading || isRunning}
              className="flex w-full items-center justify-center gap-2 bg-foreground px-4 py-3 text-xs font-semibold text-background transition-opacity hover:opacity-80 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <Video className="h-4 w-4" />
              {loading ? "Processing..." : "Start Camera"}
            </button>

            <button
              type="button"
              onClick={handleCapture}
              disabled={!isRunning || !hasFrame || capturing}
              className="flex w-full items-center justify-center gap-2 border border-border bg-background px-4 py-3 text-xs font-semibold text-foreground transition-colors hover:bg-muted disabled:cursor-not-allowed disabled:opacity-40"
            >
              <Camera className="h-4 w-4" />
              {capturing ? "Capturing..." : "Capture Snapshot"}
            </button>

            <button
              type="button"
              onClick={handleStop}
              disabled={loading || !isRunning}
              className="flex w-full items-center justify-center gap-2 border border-rose-500/30 bg-rose-500/[0.06] px-4 py-3 text-xs font-semibold text-rose-600 transition-colors hover:bg-rose-500/10 disabled:cursor-not-allowed disabled:opacity-40 dark:text-rose-400"
            >
              <VideoOff className="h-4 w-4" />
              Stop Camera
            </button>
          </div>

          {/* Metrics */}
          <div className="border-t border-border pt-4">
            <p className="mb-3 font-mono text-[10px] uppercase tracking-widest text-muted-foreground">
              Live Metrics
            </p>

            <div className="space-y-3">
              <Metric
                label="Resolution"
                value={
                  metrics && "width" in metrics
                    ? `${metrics.width} × ${metrics.height}`
                    : "—"
                }
              />

              <Metric
                label="Edge Density"
                value={
                  metrics && "edge_density" in metrics
                    ? `${(metrics.edge_density * 100).toFixed(2)}%`
                    : "—"
                }
              />

              <Metric
                label="Source"
                value={
                  status?.source != null
                    ? String(status.source)
                    : "—"
                }
              />
            </div>
          </div>
        </div>
      </div>

      {/* Feedback */}
      {(error || message) && (
        <div className="border-t border-border px-5 py-3">
          {error && (
            <p
              role="alert"
              className="text-xs leading-5 text-rose-600 dark:text-rose-400"
            >
              {error}
            </p>
          )}

          {message && (
            <p
              role="status"
              className="text-xs leading-5 text-emerald-600 dark:text-emerald-400"
            >
              {message}
            </p>
          )}
        </div>
      )}

      {/* Footer */}
      <div className="flex items-center justify-between gap-3 border-t border-border bg-muted/20 px-5 py-3">
        <span className="font-mono text-[9px] uppercase tracking-wider text-muted-foreground">
          WellnessVision / Camera Module
        </span>

        <span className="font-mono text-[9px] text-muted-foreground">
          {hasFrame ? "Frame received" : "No frame"}
        </span>
      </div>
    </section>
  );
}

function Metric({
  label,
  value,
}: {
  label: string;
  value: string;
}) {
  return (
    <div className="flex items-center justify-between gap-3">
      <span className="text-xs text-muted-foreground">
        {label}
      </span>

      <span className="font-mono text-xs font-medium tabular-nums text-foreground">
        {value}
      </span>
    </div>
  );
}
