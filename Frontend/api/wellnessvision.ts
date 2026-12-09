import axios, { type AxiosRequestConfig } from "axios";

import api from "./conf_global/axios";
import {
  API_BASE_URL,
  API_PREFIX,
  buildApiEndpoint,
  buildApiUrl,
} from "./config";

/* ---------------------------------------------------------------------------
   Response types — mirror the FastAPI Pydantic models in
   Backend/src/api/schemas/*.py
   --------------------------------------------------------------------------- */

export type CannyPreset = "low" | "medium" | "high";
export type AnalysisType = "skin" | "posture";
export type ExportFormat = "json" | "csv";

export interface AnalysisMetrics {
  foreground_ratio: number;
  edge_density: number;
  asymmetry: number;
  border_irregularity: number;
}

export interface ClassificationResult {
  label: 0 | 1;
  label_name: string;
  probability: number;
  recapture: boolean;
}

export interface ProcessingInfo {
  threshold_used: number;
  inverted: boolean;
  canny_pair: number[];
  output_files: string[];
}

export interface AnalysisRecord {
  id: number;
  timestamp: string;
  image: string;
  dimensions: number[];
  threshold_pair: number[];
  metrics: AnalysisMetrics;
  result: ClassificationResult;
  tags: string[];
  batch_id: number | null;
}

export interface AnalysisResponse extends AnalysisRecord {
  processing: ProcessingInfo;
  disclaimer: string;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
}

export interface PipelineConfig {
  feature_names: string[];
  feature_scales: Record<string, number>;
  labels: Record<string, string>;
  recapture_label: string;
  canny_presets: Record<CannyPreset, number[]>;
  threshold_test_values: number[];
  image_extensions: string[];
  disclaimer: string;
}

export interface SessionSummary {
  total: number;
  clear: number;
  flagged: number;
  recapture: number;
  mean_probability: number;
  tag_counts: Record<string, number>;
  unique_images: number;
  batches: number;
}

export interface SessionRecordsResponse {
  total: number;
  records: AnalysisRecord[];
}

export interface SessionResetResponse {
  message: string;
  started_at: string;
}

/* ---------------------------------------------------------------------------
   Webcam
   --------------------------------------------------------------------------- */

export interface WebcamMetrics {
  width: number;
  height: number;
  edge_density: number;
}

export interface WebcamStatus {
  running: boolean;
  source: number | string | null;
  started_at: number | null;
  has_frame: boolean;
  metrics: WebcamMetrics | Record<string, never>;
  error: string | null;
}

export interface WebcamStartOptions {
  source?: number | string;
  low?: number;
  high?: number;
  blur_kernel?: number;
}

export interface WebcamCaptureResponse {
  success: boolean;
  message: string;
  path: string;
}

/* ---------------------------------------------------------------------------
   Errors
   --------------------------------------------------------------------------- */

export class ApiError extends Error {
  readonly status?: number;
  readonly code?: string;
  readonly details?: unknown;

  constructor(
    message: string,
    options: { status?: number; code?: string; details?: unknown } = {}
  ) {
    super(message);
    this.name = "ApiError";
    this.status = options.status;
    this.code = options.code;
    this.details = options.details;
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function describeValidationDetail(detail: unknown): string | null {
  if (typeof detail === "string") {
    return detail;
  }

  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        if (typeof item === "string") {
          return item;
        }

        if (!isRecord(item)) {
          return null;
        }

        const message = typeof item.msg === "string" ? item.msg : null;
        const location = Array.isArray(item.loc)
          ? item.loc
              .filter((part) => typeof part === "string" || typeof part === "number")
              .join(".")
          : "";

        if (!message) {
          return null;
        }

        return location ? `${location}: ${message}` : message;
      })
      .filter((item): item is string => Boolean(item));

    return messages.length > 0 ? messages.join(" ") : null;
  }

  return null;
}

/** Convert Axios/FastAPI failures into one predictable error type. */
export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) {
    return error;
  }

  if (!axios.isAxiosError(error)) {
    return new ApiError(
      error instanceof Error ? error.message : "An unexpected error occurred."
    );
  }

  const response = error.response;
  const payload = response?.data;
  const errorCode =
    isRecord(payload) && typeof payload.error === "string"
      ? payload.error
      : undefined;

  if (!response) {
    const timedOut =
      error.code === "ECONNABORTED" || error.code === "ETIMEDOUT";

    return new ApiError(
      timedOut
        ? "The WellnessVision API took too long to respond. Try again with a smaller image."
        : `Could not reach the WellnessVision API at ${API_BASE_URL}. Make sure the FastAPI server is running.`,
      { code: error.code }
    );
  }

  const detail =
    isRecord(payload) && "detail" in payload
      ? describeValidationDetail(payload.detail)
      : null;

  const message =
    detail ||
    (isRecord(payload) && typeof payload.message === "string"
      ? payload.message
      : null) ||
    (response.status === 404
      ? "The requested analysis resource was not found."
      : response.status === 422
        ? "The API rejected the submitted values. Check the file, rotation and Canny preset."
        : response.status >= 500
          ? "The WellnessVision API encountered an internal error. Try again."
          : `The request failed with status ${response.status}.`);

  return new ApiError(message, {
    status: response.status,
    code: errorCode,
    details: payload,
  });
}

async function request<T>(config: AxiosRequestConfig): Promise<T> {
  try {
    const response = await api.request<T>(config);
    return response.data;
  } catch (error) {
    throw toApiError(error);
  }
}

/* ---------------------------------------------------------------------------
   Response guards
   --------------------------------------------------------------------------- */

function isAnalysisRecord(value: unknown): value is AnalysisRecord {
  return (
    isRecord(value) &&
    typeof value.id === "number" &&
    typeof value.timestamp === "string" &&
    typeof value.image === "string" &&
    Array.isArray(value.dimensions) &&
    Array.isArray(value.threshold_pair) &&
    isRecord(value.metrics) &&
    isRecord(value.result) &&
    Array.isArray(value.tags)
  );
}

function isAnalysisResponse(value: unknown): value is AnalysisResponse {
  if (!isAnalysisRecord(value)) {
    return false;
  }

  const candidate = value as AnalysisRecord & {
    processing?: unknown;
    disclaimer?: unknown;
  };

  return (
    isRecord(candidate.processing) &&
    typeof candidate.disclaimer === "string"
  );
}

function isSessionSummary(value: unknown): value is SessionSummary {
  return (
    isRecord(value) &&
    typeof value.total === "number" &&
    typeof value.clear === "number" &&
    typeof value.flagged === "number" &&
    typeof value.recapture === "number"
  );
}

function isRecordsResponse(value: unknown): value is SessionRecordsResponse {
  return (
    isRecord(value) &&
    typeof value.total === "number" &&
    Array.isArray(value.records) &&
    value.records.every(isAnalysisRecord)
  );
}

function isPipelineConfig(value: unknown): value is PipelineConfig {
  return (
    isRecord(value) &&
    Array.isArray(value.feature_names) &&
    isRecord(value.canny_presets) &&
    Array.isArray(value.image_extensions) &&
    typeof value.disclaimer === "string"
  );
}

function unexpectedResponse(endpoint: string): ApiError {
  return new ApiError(
    `The WellnessVision API returned an unexpected response for ${endpoint}.`
  );
}

/* ---------------------------------------------------------------------------
   Analysis
   --------------------------------------------------------------------------- */

export interface AnalyzeImageOptions {
  rotate?: number;
  cannyPreset?: CannyPreset;
  save?: boolean;
  outDir?: string;
}

/**
 * Upload an image and run the full OpenCV + neural-network pipeline.
 *
 * Matches `POST /api/v1/analysis/image/upload` (multipart/form-data). The
 * analysis type is a dashboard presentation choice: the FastAPI service uses
 * one shared pipeline and quality gate for both skin-spot and posture photos.
 */
export async function analyzeImage(
  file: File,
  options: AnalyzeImageOptions = {}
): Promise<AnalysisResponse> {
  const formData = new FormData();
  formData.append("file", file, file.name);
  formData.append("rotate", String(options.rotate ?? 0));
  formData.append("canny_preset", options.cannyPreset ?? "medium");
  formData.append("save", String(options.save ?? true));

  if (options.outDir) {
    formData.append("out_dir", options.outDir);
  }

  const data = await request<unknown>({
    url: buildApiEndpoint("/analysis/image/upload"),
    method: "POST",
    data: formData,
  });

  if (!isAnalysisResponse(data)) {
    throw unexpectedResponse("/analysis/image/upload");
  }

  return data;
}

/* ---------------------------------------------------------------------------
   System + pipeline configuration
   --------------------------------------------------------------------------- */

export async function getHealth(): Promise<HealthResponse> {
  return request<HealthResponse>({
    url: buildApiEndpoint("/health"),
    method: "GET",
  });
}

export async function getPipelineConfig(): Promise<PipelineConfig> {
  const data = await request<unknown>({
    url: buildApiEndpoint("/config"),
    method: "GET",
  });

  if (!isPipelineConfig(data)) {
    throw unexpectedResponse("/config");
  }

  return data;
}

/* ---------------------------------------------------------------------------
   Session history + analytics
   --------------------------------------------------------------------------- */

export async function getSessionSummary(): Promise<SessionSummary> {
  const data = await request<unknown>({
    url: buildApiEndpoint("/session/summary"),
    method: "GET",
  });

  if (!isSessionSummary(data)) {
    throw unexpectedResponse("/session/summary");
  }

  return data;
}

export interface SessionRecordFilters {
  tag?: string;
  flagged?: boolean;
  recapture?: boolean;
  limit?: number;
}

export async function getSessionRecords(
  filters: SessionRecordFilters = {}
): Promise<SessionRecordsResponse> {
  const data = await request<unknown>({
    url: buildApiEndpoint("/session/records"),
    method: "GET",
    params: filters,
  });

  if (!isRecordsResponse(data)) {
    throw unexpectedResponse("/session/records");
  }

  return data;
}

/** `DELETE /api/v1/session/` — clears the in-memory backend history. */
export async function resetSession(): Promise<SessionResetResponse> {
  return request<SessionResetResponse>({
    url: buildApiEndpoint("/session/"),
    method: "DELETE",
  });
}

/** Absolute download URL for the backend-generated JSON/CSV session export. */
export function getSessionExportUrl(format: ExportFormat): string {
  return buildApiUrl(`${API_PREFIX}/session/export/${format}`);
}

/** Absolute links used by the footer and dashboard help panel. */
export const apiLinks = {
  docs: buildApiUrl("/docs"),
  redoc: buildApiUrl("/redoc"),
  openapi: buildApiUrl("/openapi.json"),
  health: buildApiUrl(`${API_PREFIX}/health`),
} as const;

/* ---------------------------------------------------------------------------
   Webcam
   --------------------------------------------------------------------------- */

export async function getWebcamStatus(): Promise<WebcamStatus> {
  return request<WebcamStatus>({
    url: buildApiEndpoint("/webcam/status"),
    method: "GET",
  });
}

export async function startWebcam(
  options: WebcamStartOptions = {}
): Promise<WebcamStatus> {
  return request<WebcamStatus>({
    url: buildApiEndpoint("/webcam/start"),
    method: "POST",
    data: {
      source: options.source ?? 0,
      low: options.low ?? 100,
      high: options.high ?? 200,
      blur_kernel: options.blur_kernel ?? 5,
    },
  });
}

export async function stopWebcam(): Promise<WebcamStatus> {
  return request<WebcamStatus>({
    url: buildApiEndpoint("/webcam/stop"),
    method: "POST",
  });
}

export async function captureWebcam(): Promise<WebcamCaptureResponse> {
  return request<WebcamCaptureResponse>({
    url: buildApiEndpoint("/webcam/capture"),
    method: "POST",
  });
}

/** Absolute MJPEG stream URL for the webcam viewer. */
export function getWebcamStreamUrl(): string {
  return buildApiUrl(`${API_PREFIX}/webcam/stream`);
}
