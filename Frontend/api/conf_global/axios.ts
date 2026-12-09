import axios from "axios";

import { API_BASE_URL } from "../config";

/**
 * Shared Axios instance for the WellnessVision FastAPI service.
 *
 * The base URL is configurable through `NEXT_PUBLIC_API_BASE_URL` and defaults
 * to `http://localhost:8000` (the documented FastAPI address). There is no
 * authentication: the API is a public, educational demo and exposes no login
 * or token endpoints.
 */
const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120_000,
  headers: {
    Accept: "application/json",
  },
});

export default api;
