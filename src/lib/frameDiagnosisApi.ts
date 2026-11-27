import { ApiError, requestRoadDamageJson } from "./roadDamageApi";

export async function getFrameDiagnosis(frameId: string) {
  try {
    return await requestRoadDamageJson(`/api/frames/${frameId}/diagnosis`);
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    throw error instanceof Error ? error : new Error("Failed to load frame diagnosis");
  }
}

export async function createFrameDiagnosis(frameId: string, forceRefresh = false, currency?: string, regionHint?: string) {
  const url = new URL(`/api/frames/${frameId}/diagnosis`, "http://localhost");
  if (forceRefresh) {
    url.searchParams.set("force_refresh", "true");
  }
  if (currency) {
    url.searchParams.set("currency", currency);
  }
  if (regionHint) {
    url.searchParams.set("region_hint", regionHint);
  }

  return requestRoadDamageJson(url.pathname + url.search, {
    method: "POST",
  });
}
