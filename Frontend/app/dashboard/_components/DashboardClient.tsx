"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowUpRight,
  Loader2,
  ScanLine,
  Server,
  WifiOff,
} from "lucide-react";

import {
  analyzeImage,
  apiLinks,
  getHealth,
  getPipelineConfig,
  getSessionRecords,
  getSessionSummary,
  resetSession,
  type AnalysisRecord,
  type AnalysisResponse,
  type AnalysisType,
  type CannyPreset,
  type PipelineConfig,
  type SessionSummary,
} from "@/api/wellnessvision";
import { API_BASE_URL } from "@/api/config";
import ResultsPanel from "./ResultsPanel";
import SessionAnalytics from "./SessionAnalytics";
import WebcamPanel from "./WebcamPanel";
import UploadPanel from "./UploadPanel";
import { describeError } from "../_lib/format";

type ServiceStatus = "checking" | "online" | "offline";

const ACCEPTED_EXTENSIONS = [".jpg", ".jpeg", ".png", ".bmp"];
const MAX_FILE_SIZE = 20 * 1024 * 1024;
const HISTORY_LIMIT = 25;

const SERVICE_STATUS: Record<
  ServiceStatus,
  { label: string; className: string; dot: string }
> = {
  checking: {
    label: "Checking API",
    className: "border-border bg-muted/30 text-muted-foreground",
    dot: "bg-amber-500",
  },
  online: {
    label: "API online",
    className:
      "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
    dot: "bg-emerald-500",
  },
  offline: {
    label: "API offline",
    className:
      "border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300",
    dot: "bg-rose-500",
  },
};

export default function DashboardClient() {
  const [analysisType, setAnalysisType] = useState<AnalysisType>("skin");
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [rotate, setRotate] = useState(0);
  const [cannyPreset, setCannyPreset] = useState<CannyPreset>("medium");
  const [result, setResult] = useState<AnalysisResponse | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);

  const [config, setConfig] = useState<PipelineConfig | null>(null);
  const [serviceStatus, setServiceStatus] =
    useState<ServiceStatus>("checking");

  const [summary, setSummary] = useState<SessionSummary | null>(null);
  const [records, setRecords] = useState<AnalysisRecord[]>([]);
  const [isHistoryLoading, setIsHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [isResetting, setIsResetting] = useState(false);
  const previewUrlRef = useRef<string | null>(null);

  /* ------------------------------------------------------------------------
     Preview lifecycle
     ------------------------------------------------------------------------ */
  useEffect(() => {
    return () => {
      if (previewUrlRef.current) {
        URL.revokeObjectURL(previewUrlRef.current);
        previewUrlRef.current = null;
      }
    };
  }, []);

  /* ------------------------------------------------------------------------
     Remote state
     ------------------------------------------------------------------------ */
  const refreshHistory = useCallback(async () => {
    try {
      const [nextSummary, nextRecords] = await Promise.all([
        getSessionSummary(),
        getSessionRecords({ limit: HISTORY_LIMIT }),
      ]);

      setSummary(nextSummary);
      setRecords(nextRecords.records);
      setHistoryError(null);
    } catch (error) {
      setHistoryError(describeError(error));
    } finally {
      setIsHistoryLoading(false);
    }
  }, []);

  const loadServiceInfo = useCallback(async () => {
    const [healthResult, configResult] = await Promise.allSettled([
      getHealth(),
      getPipelineConfig(),
    ]);

    if (
      healthResult.status === "fulfilled" &&
      healthResult.value.status === "ok"
    ) {
      setServiceStatus("online");
    } else {
      setServiceStatus("offline");
    }

    if (configResult.status === "fulfilled") {
      setConfig(configResult.value);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadServiceInfo();
      void refreshHistory();
    }, 0);

    return () => window.clearTimeout(timer);
  }, [loadServiceInfo, refreshHistory]);

  /* ------------------------------------------------------------------------
     File handling
     ------------------------------------------------------------------------ */
  const handleFileSelected = useCallback((nextFile?: File) => {
    if (!nextFile) {
      return;
    }

    const extensionIndex = nextFile.name.lastIndexOf(".");
    const extension =
      extensionIndex >= 0
        ? nextFile.name.slice(extensionIndex).toLowerCase()
        : "";

    if (!ACCEPTED_EXTENSIONS.includes(extension)) {
      setFileError("Choose a JPG, PNG or BMP image.");
      return;
    }

    if (nextFile.size === 0) {
      setFileError("That file is empty. Choose another image.");
      return;
    }

    if (nextFile.size > MAX_FILE_SIZE) {
      setFileError("That image is larger than 20 MB. Choose a smaller file.");
      return;
    }

    setFile(nextFile);
    setFileError(null);
    setAnalysisError(null);
    setResult(null);

    if (previewUrlRef.current) {
      URL.revokeObjectURL(previewUrlRef.current);
    }

    const nextPreviewUrl = URL.createObjectURL(nextFile);
    previewUrlRef.current = nextPreviewUrl;
    setPreviewUrl(nextPreviewUrl);
  }, []);

  const handleClearFile = useCallback(() => {
    if (previewUrlRef.current) {
      URL.revokeObjectURL(previewUrlRef.current);
      previewUrlRef.current = null;
    }

    setPreviewUrl(null);
    setFile(null);
    setFileError(null);
    setAnalysisError(null);
    setResult(null);
  }, []);

  const handleRotateChange = useCallback((value: number) => {
    const safeValue = Number.isFinite(value) ? value : 0;
    setRotate(Math.max(-360, Math.min(360, Math.round(safeValue))));
  }, []);

  /* ------------------------------------------------------------------------
     Actions
     ------------------------------------------------------------------------ */
  const handleAnalyze = useCallback(async () => {
    if (!file) {
      setFileError("Choose an image before analyzing.");
      return;
    }

    setIsAnalyzing(true);
    setAnalysisError(null);

    try {
      const analysis = await analyzeImage(file, {
        rotate,
        cannyPreset,
        save: true,
      });

      setResult(analysis);
      setServiceStatus("online");
      await refreshHistory();
    } catch (error) {
      setAnalysisError(describeError(error));
    } finally {
      setIsAnalyzing(false);
    }
  }, [file, rotate, cannyPreset, refreshHistory]);

  const handleResetSession = useCallback(async () => {
    setIsResetting(true);
    setHistoryError(null);
    setIsHistoryLoading(true);

    try {
      await resetSession();
      setResult(null);
      setAnalysisError(null);
      await refreshHistory();
    } catch (error) {
      setHistoryError(describeError(error));
    } finally {
      setIsResetting(false);
      setIsHistoryLoading(false);
    }
  }, [refreshHistory]);

  const status = SERVICE_STATUS[serviceStatus];
  const isOnline = serviceStatus === "online";

  const cannyPresets = useMemo(
    () => config?.canny_presets ?? null,
    [config]
  );

  return (
    <main className="relative w-full flex-1 overflow-hidden border-b border-border bg-background">
      {/* Background Grid */}
      <div
        className="pointer-events-none absolute inset-0 bg-grid-pattern opacity-30"
        aria-hidden="true"
      />

      <div className="relative z-10 mx-auto w-full max-w-7xl px-4 py-10 sm:px-6 sm:py-12 lg:px-8">
        {/* Page Header */}
        <div className="mb-8 flex flex-col justify-between gap-5 border-b border-border pb-8 lg:flex-row lg:items-end">
          <div>
            <div className="mb-3 inline-flex items-center gap-2 border border-border bg-muted/30 px-3 py-1.5">
              <ScanLine className="h-3.5 w-3.5 text-muted-foreground" />
              <span className="font-mono text-[10px] font-medium uppercase tracking-[0.12em] text-muted-foreground">
                Analysis Workspace
              </span>
            </div>

            <h1 className="text-3xl font-bold tracking-[-0.035em] text-foreground sm:text-4xl">
              Visual analysis dashboard
            </h1>

            <p className="mt-3 max-w-2xl text-sm leading-6 text-muted-foreground sm:text-base">
              Upload a skin-spot or posture photo, correct its rotation, choose a
              Canny preset, and run the OpenCV + neural-network pipeline. Results
              and session analytics update as you go.
            </p>
          </div>

          <div className="flex flex-col items-start gap-2 lg:items-end">
            <div className="flex flex-wrap items-center gap-2">
              <span
                className={`inline-flex items-center gap-2 border px-3 py-1.5 font-mono text-[10px] uppercase tracking-wider ${status.className}`}
                title={`FastAPI origin: ${API_BASE_URL}`}
              >
                {serviceStatus === "checking" ? (
                  <Loader2 className="h-3 w-3 animate-spin" />
                ) : (
                  <span
                    className={`h-1.5 w-1.5 rounded-full ${status.dot}`}
                    aria-hidden="true"
                  />
                )}
                {status.label}
              </span>

              <a
                href={apiLinks.docs}
                target="_blank"
                rel="noopener noreferrer"
                className="group inline-flex items-center gap-2 border border-border bg-background px-3 py-1.5 font-mono text-[10px] font-medium uppercase tracking-wider text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
              >
                API docs
                <ArrowUpRight className="h-3 w-3 transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5" />
              </a>
            </div>

            {serviceStatus === "offline" && (
              <p className="flex max-w-sm items-start gap-1.5 text-[10px] leading-4 text-muted-foreground lg:text-right">
                <WifiOff className="mt-0.5 h-3 w-3 shrink-0" />
                <span>
                  Start FastAPI at{" "}
                  <span className="font-mono text-foreground">
                    {API_BASE_URL}
                  </span>{" "}
                  to enable analysis and session history.
                </span>
              </p>
            )}
          </div>
        </div>

        {/* Offline notice */}
        {!isOnline && serviceStatus === "offline" && (
          <div className="mb-5 flex items-start gap-2.5 border border-amber-500/30 bg-amber-500/[0.06] px-4 py-3 text-xs leading-5 text-amber-700 dark:text-amber-300">
            <Server className="mt-0.5 h-4 w-4 shrink-0" />
            <div>
              <p className="font-semibold">
                The dashboard is ready, but the API is not reachable.
              </p>
              <p className="mt-0.5">
                Run{" "}
                <span className="font-mono">
                  uvicorn main:app --reload
                </span>{" "}
                from the Backend folder, then refresh this page. Uploads will
                fail until the service responds.
              </p>
            </div>
          </div>
        )}

        {/* Analyzer */}
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-[minmax(0,0.95fr)_minmax(0,1.05fr)]">
          <UploadPanel
            analysisType={analysisType}
            onAnalysisTypeChange={setAnalysisType}
            file={file}
            previewUrl={previewUrl}
            fileError={fileError}
            onFileSelected={handleFileSelected}
            onClearFile={handleClearFile}
            rotate={rotate}
            onRotateChange={handleRotateChange}
            cannyPreset={cannyPreset}
            onCannyPresetChange={setCannyPreset}
            cannyPresets={cannyPresets}
            isAnalyzing={isAnalyzing}
            analysisError={analysisError}
            onAnalyze={handleAnalyze}
          />

          <ResultsPanel
            result={result}
            previewUrl={previewUrl}
            analysisType={analysisType}
          />
        </div>

        {/* Terminal Webcam (separate terminal via local launcher) */}
        <WebcamPanel
          onSessionRefresh={() => {
            setIsHistoryLoading(true);
            void refreshHistory();
          }}
        />

        {/* Session History + Analytics */}
        <SessionAnalytics
          summary={summary}
          records={records}
          isLoading={isHistoryLoading}
          error={historyError}
          isResetting={isResetting}
          onRefresh={() => {
            setIsHistoryLoading(true);
            void refreshHistory();
          }}
          onReset={() => void handleResetSession()}
        />
      </div>
    </main>
  );
}
