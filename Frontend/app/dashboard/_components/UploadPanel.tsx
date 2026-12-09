"use client";

import { useRef, useState } from "react";
import Image from "next/image";
import {
  AlertTriangle,
  CircleDot,
  Loader2,
  PersonStanding,
  RotateCw,
  ScanLine,
  Upload,
  X,
} from "lucide-react";

import type {
  AnalysisType,
  CannyPreset,
} from "@/api/wellnessvision";
import { formatFileSize } from "../_lib/format";

const DEFAULT_PRESETS: Record<CannyPreset, number[]> = {
  low: [50, 150],
  medium: [100, 200],
  high: [150, 250],
};

const ANALYSIS_OPTIONS = [
  {
    id: "skin" as const,
    label: "Skin Spot",
    icon: CircleDot,
  },
  {
    id: "posture" as const,
    label: "Posture",
    icon: PersonStanding,
  },
];

const PRESET_OPTIONS: CannyPreset[] = ["low", "medium", "high"];

type UploadPanelProps = {
  analysisType: AnalysisType;
  onAnalysisTypeChange: (type: AnalysisType) => void;
  file: File | null;
  previewUrl: string | null;
  fileError: string | null;
  onFileSelected: (file?: File) => void;
  onClearFile: () => void;
  rotate: number;
  onRotateChange: (value: number) => void;
  cannyPreset: CannyPreset;
  onCannyPresetChange: (preset: CannyPreset) => void;
  cannyPresets: Record<CannyPreset, number[]> | null;
  isAnalyzing: boolean;
  analysisError: string | null;
  onAnalyze: () => void;
};

export default function UploadPanel({
  analysisType,
  onAnalysisTypeChange,
  file,
  previewUrl,
  fileError,
  onFileSelected,
  onClearFile,
  rotate,
  onRotateChange,
  cannyPreset,
  onCannyPresetChange,
  cannyPresets,
  isAnalyzing,
  analysisError,
  onAnalyze,
}: UploadPanelProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);

  const openPicker = () => inputRef.current?.click();

  return (
    <section
      aria-labelledby="upload-heading"
      className="border border-border bg-background"
    >
      {/* Panel Header */}
      <div className="flex items-center justify-between gap-4 border-b border-border px-5 py-4 sm:px-6">
        <div className="flex items-center gap-2">
          <span className="h-1.5 w-1.5 bg-primary" aria-hidden="true" />
          <h2
            id="upload-heading"
            className="text-sm font-semibold text-foreground"
          >
            Upload &amp; settings
          </h2>
        </div>

        <span className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
          Step 01
        </span>
      </div>

      <div className="space-y-6 p-5 sm:p-6">
        {/* Analysis Type */}
        <div>
          <div className="mb-2 flex items-center justify-between gap-3">
            <span className="text-xs font-medium text-foreground">
              Analysis type
            </span>

            <span className="font-mono text-[10px] text-muted-foreground">
              shared pipeline
            </span>
          </div>

          <div className="grid grid-cols-2 border border-border">
            {ANALYSIS_OPTIONS.map((option, index) => {
              const Icon = option.icon;
              const isActive = analysisType === option.id;

              return (
                <button
                  key={option.id}
                  type="button"
                  onClick={() => onAnalysisTypeChange(option.id)}
                  aria-pressed={isActive}
                  className={`flex items-center justify-center gap-2 px-3 py-3 text-xs font-medium transition-colors ${
                    index === 0 ? "border-r border-border" : ""
                  } ${
                    isActive
                      ? "bg-foreground text-background"
                      : "text-muted-foreground hover:bg-muted hover:text-foreground"
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {option.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* Image Dropzone */}
        <div>
          <div className="mb-2 flex items-center justify-between gap-3">
            <span className="text-xs font-medium text-foreground">Image</span>

            <span className="font-mono text-[10px] text-muted-foreground">
              JPG / PNG / BMP · max 20 MB
            </span>
          </div>

          <div
            onDragOver={(event) => {
              event.preventDefault();
              setIsDragging(true);
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={(event) => {
              event.preventDefault();
              setIsDragging(false);
              onFileSelected(event.dataTransfer.files?.[0]);
            }}
            className={`overflow-hidden border transition-colors ${
              isDragging
                ? "border-primary bg-primary/5"
                : "border-dashed border-input bg-muted/20"
            }`}
          >
            {previewUrl && file ? (
              <>
                <div className="relative aspect-[4/3] w-full bg-muted/30">
                  <Image
                    src={previewUrl}
                    alt={`Preview of ${file.name}`}
                    fill
                    unoptimized
                    sizes="(max-width: 1024px) 100vw, 45vw"
                    className="object-contain"
                  />
                </div>

                <div className="flex items-center justify-between gap-3 border-t border-border bg-background px-3 py-2.5">
                  <div className="min-w-0">
                    <p className="truncate text-xs font-medium text-foreground">
                      {file.name}
                    </p>
                    <p className="font-mono text-[10px] text-muted-foreground">
                      {formatFileSize(file.size)}
                    </p>
                  </div>

                  <div className="flex shrink-0 items-center gap-2">
                    <button
                      type="button"
                      onClick={openPicker}
                      className="border border-border px-2.5 py-1.5 text-[10px] font-semibold uppercase tracking-wider text-foreground transition-colors hover:bg-muted"
                    >
                      Replace
                    </button>

                    <button
                      type="button"
                      onClick={onClearFile}
                      aria-label="Remove selected image"
                      className="flex h-7 w-7 items-center justify-center border border-border text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              </>
            ) : (
              <button
                type="button"
                onClick={openPicker}
                className="flex w-full flex-col items-center justify-center gap-3 px-6 py-12 text-center transition-colors hover:bg-muted/40"
              >
                <span className="flex h-12 w-12 items-center justify-center border border-border bg-background">
                  <Upload className="h-5 w-5 text-muted-foreground" />
                </span>

                <span className="text-sm font-medium text-foreground">
                  Drop an image here
                </span>

                <span className="max-w-xs text-xs leading-5 text-muted-foreground">
                  or click to browse. A close-up skin spot or a straight-on
                  upper-body photo works best.
                </span>

                <span className="mt-1 border border-border bg-background px-4 py-2 text-[10px] font-semibold uppercase tracking-wider text-foreground">
                  Choose file
                </span>
              </button>
            )}
          </div>

          <input
            ref={inputRef}
            type="file"
            accept=".jpg,.jpeg,.png,.bmp,image/jpeg,image/png,image/bmp"
            className="sr-only"
            onChange={(event) => {
              onFileSelected(event.target.files?.[0]);
              // Allow selecting the same file again after clearing or replacing.
              event.target.value = "";
            }}
          />

          {fileError && (
            <p
              role="alert"
              className="mt-2 flex items-start gap-2 border border-destructive/30 bg-destructive/5 px-3 py-2 text-xs leading-5 text-destructive"
            >
              <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              {fileError}
            </p>
          )}
        </div>

        {/* Rotation Correction */}
        <div>
          <div className="mb-2 flex items-center justify-between gap-3">
            <label
              htmlFor="rotation-degrees"
              className="text-xs font-medium text-foreground"
            >
              Rotation correction
            </label>

            <span className="font-mono text-[10px] text-muted-foreground">
              {rotate > 0 ? `+${rotate}` : rotate}°
            </span>
          </div>

          <div className="flex items-center gap-2">
            <div className="relative min-w-0 flex-1">
              <RotateCw className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground" />

              <input
                id="rotation-degrees"
                type="number"
                min={-360}
                max={360}
                step={1}
                value={rotate}
                onChange={(event) => {
                  const next = Number(event.target.value);
                  onRotateChange(Number.isFinite(next) ? next : 0);
                }}
                className="h-10 w-full rounded-sm border border-input bg-background pl-9 pr-3 font-mono text-sm text-foreground outline-none transition-colors placeholder:text-muted-foreground focus:border-foreground"
              />
            </div>

            {[-90, 0, 90].map((value) => (
              <button
                key={value}
                type="button"
                onClick={() => onRotateChange(value)}
                className="h-10 shrink-0 border border-border px-2.5 font-mono text-[10px] text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
              >
                {value > 0 ? `+${value}°` : `${value}°`}
              </button>
            ))}
          </div>

          <p className="mt-2 text-[10px] leading-4 text-muted-foreground">
            Optional. Positive values rotate counter-clockwise before analysis.
          </p>
        </div>

        {/* Canny Preset */}
        <div>
          <div className="mb-2 flex items-center justify-between gap-3">
            <span className="text-xs font-medium text-foreground">
              Canny preset
            </span>

            <span className="font-mono text-[10px] text-muted-foreground">
              low / high thresholds
            </span>
          </div>

          <div className="grid grid-cols-3 border border-border">
            {PRESET_OPTIONS.map((preset, index) => {
              const isActive = cannyPreset === preset;
              const pair =
                cannyPresets?.[preset] ?? DEFAULT_PRESETS[preset];

              return (
                <button
                  key={preset}
                  type="button"
                  onClick={() => onCannyPresetChange(preset)}
                  aria-pressed={isActive}
                  className={`px-2 py-2.5 text-center transition-colors ${
                    index < PRESET_OPTIONS.length - 1
                      ? "border-r border-border"
                      : ""
                  } ${
                    isActive
                      ? "bg-foreground text-background"
                      : "text-muted-foreground hover:bg-muted hover:text-foreground"
                  }`}
                >
                  <span className="block text-xs font-medium capitalize">
                    {preset}
                  </span>

                  <span
                    className={`mt-0.5 block font-mono text-[10px] ${
                      isActive
                        ? "text-background/70"
                        : "text-muted-foreground"
                    }`}
                  >
                    {pair.join(" / ")}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Analyze */}
        <div>
          <button
            type="button"
            onClick={onAnalyze}
            disabled={!file || isAnalyzing}
            className="group inline-flex h-12 w-full items-center justify-center gap-2 rounded-sm bg-foreground px-6 text-sm font-semibold text-background transition-all duration-200 hover:opacity-90 active:opacity-80 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {isAnalyzing ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <ScanLine className="h-4 w-4 transition-transform duration-200 group-hover:scale-110" />
            )}

            <span>{isAnalyzing ? "Analyzing image…" : "Analyze image"}</span>
          </button>

          <p className="mt-2 text-center text-[10px] leading-4 text-muted-foreground">
            Sends the image to your local FastAPI service. No account or token
            is used.
          </p>
        </div>

        {/* Analysis Error */}
        {analysisError && (
          <div
            role="alert"
            className="flex items-start gap-2.5 border border-destructive/30 bg-destructive/5 px-3 py-3 text-xs leading-5 text-destructive"
          >
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <div>
              <p className="font-semibold">Analysis failed</p>
              <p className="mt-0.5">{analysisError}</p>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
