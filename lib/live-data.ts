import type { Campaign } from "@/types/content";
import type { Branch } from "@/types/content";
import { liveCampaigns, publicBackendUrl } from "./static-runtime";
import { locationsEndpoint, parseLocations } from "./locations";

/** Campaigns refresh while the tab is visible, and never more often than this. */
export const CAMPAIGN_REFRESH_MS = 5 * 60 * 1000;
/** Locations refresh only when the visitor returns to the tab after this long. */
export const LOCATION_REFRESH_MS = 10 * 60 * 1000;
const LOCATION_TIMEOUT_MS = 10_000;

export type CampaignPayload = { campaigns: Campaign[]; serverNow: string };

type Listener = (data: CampaignPayload) => void;

let configPromise: Promise<unknown> | null = null;
let listeners = new Set<Listener>();
let latest: CampaignPayload | null = null;
let lastCampaignAttempt: number | null = null;
let campaignBusy = false;
let staticMode = false;
let watching = false;
let campaignTimer: ReturnType<typeof setInterval> | null = null;

function backendUrlOf(config: unknown): unknown {
  if (!config || typeof config !== "object") return undefined;
  return (config as { backendUrl?: unknown }).backendUrl;
}

function isCampaignPayload(value: unknown): value is CampaignPayload {
  if (!value || typeof value !== "object") return false;
  const payload = value as { campaigns?: unknown; serverNow?: unknown };
  return Array.isArray(payload.campaigns) && typeof payload.serverNow === "string";
}

function isVisible() {
  return typeof document === "undefined" || document.visibilityState !== "hidden";
}

/** One read of /morgillo-config.json for the whole page, including a failed read. */
export function loadMorgilloConfig(): Promise<unknown> {
  if (!configPromise) {
    configPromise = fetch("/morgillo-config.json", { cache: "no-store", credentials: "omit" })
      .then(async (response) => (response.ok ? response.json() : null))
      .catch(() => null);
  }
  return configPromise;
}

function clearCampaignTimer() {
  if (campaignTimer !== null) {
    clearInterval(campaignTimer);
    campaignTimer = null;
  }
}

function armCampaignTimer() {
  if (campaignTimer !== null || listeners.size === 0 || !isVisible()) return;
  campaignTimer = setInterval(() => {
    void pullCampaigns();
  }, CAMPAIGN_REFRESH_MS);
}

function onCampaignVisibility() {
  if (!isVisible()) {
    clearCampaignTimer();
    return;
  }
  armCampaignTimer();
  void pullCampaigns();
}

function ensureWatching() {
  if (watching) return;
  watching = true;
  document.addEventListener("visibilitychange", onCampaignVisibility);
  armCampaignTimer();
}

function stopWatching() {
  watching = false;
  clearCampaignTimer();
  document.removeEventListener("visibilitychange", onCampaignVisibility);
}

async function pullCampaigns() {
  if (campaignBusy) return;
  const now = Date.now();
  const previousAttempt = lastCampaignAttempt;
  if (previousAttempt !== null) {
    if (!isVisible()) return;
    if (now - previousAttempt < CAMPAIGN_REFRESH_MS) return;
  }
  campaignBusy = true;
  lastCampaignAttempt = now;
  try {
    let backend = "";
    if (staticMode) {
      // En la vista previa local (npm run preview) se permite un backend en localhost.
      backend = publicBackendUrl(backendUrlOf(await loadMorgilloConfig()), ["localhost", "127.0.0.1"].includes(globalThis.location?.hostname ?? ""));
      if (!backend) return;
    }
    const response = await fetch(staticMode ? `${backend}/api/campaigns/` : "/api/campaigns/", {
      cache: "no-store",
      credentials: "omit",
    });
    if (!response.ok) return;
    const payload: unknown = await response.json();
    if (!isCampaignPayload(payload)) return;
    const data: CampaignPayload = {
      campaigns: staticMode ? liveCampaigns(payload.campaigns, backend) : payload.campaigns,
      serverNow: payload.serverNow,
    };
    latest = data;
    for (const listener of [...listeners]) listener(data);
  } catch {
    /* The exported campaign copy remains usable during a network outage. */
  } finally {
    campaignBusy = false;
  }
}

/** Both placements share one request and one refresh clock. */
export function subscribeCampaigns(staticExport: boolean, onData: Listener) {
  staticMode = staticExport;
  listeners.add(onData);
  if (latest) onData(latest);
  ensureWatching();
  void pullCampaigns();
  return () => {
    listeners.delete(onData);
    if (listeners.size === 0) stopWatching();
  };
}

export function watchLocations(options: {
  staticExport: boolean;
  origin: string;
  onLocations: (branches: Branch[]) => void;
}) {
  let stopped = false;
  let lastAttempt: number | null = null;
  let current: AbortController | null = null;

  async function refresh(reason: "mount" | "return") {
    if (stopped) return;
    const now = Date.now();
    if (reason === "return" && lastAttempt !== null && now - lastAttempt < LOCATION_REFRESH_MS) return;
    if (current) return;
    lastAttempt = now;
    const controller = new AbortController();
    current = controller;
    const timeout = setTimeout(() => controller.abort(), LOCATION_TIMEOUT_MS);
    try {
      let endpoint = "/api/locations/";
      if (options.staticExport) {
        endpoint = locationsEndpoint(backendUrlOf(await loadMorgilloConfig()), options.origin);
        if (stopped || controller.signal.aborted || !endpoint) return;
      }
      const response = await fetch(endpoint, {
        cache: "no-store",
        credentials: "omit",
        signal: controller.signal,
      });
      if (!response.ok) return;
      const payload: unknown = await response.json();
      const locations = payload && typeof payload === "object"
        ? (payload as { locations?: unknown }).locations
        : undefined;
      const next = parseLocations(locations);
      if (next !== null && !stopped && !controller.signal.aborted) options.onLocations(next);
    } catch {
      /* Keep the last public copy if Django is temporarily unavailable. */
    } finally {
      clearTimeout(timeout);
      if (current === controller) current = null;
    }
  }

  function onVisibility() {
    if (document.visibilityState === "visible") void refresh("return");
  }

  void refresh("mount");
  document.addEventListener("visibilitychange", onVisibility);
  return () => {
    stopped = true;
    current?.abort();
    document.removeEventListener("visibilitychange", onVisibility);
  };
}

export function resetLiveDataForTests() {
  configPromise = null;
  listeners = new Set();
  latest = null;
  lastCampaignAttempt = null;
  campaignBusy = false;
  staticMode = false;
  if (watching) stopWatching();
}
