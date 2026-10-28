import { RayfinClient, resolveRayfinConfig } from "@microsoft/rayfin-client";
import { ensureSignedInWithFabric, initEmbeddedAuth, type FabricAuthOptions } from "@microsoft/rayfin-auth-provider-fabric";
import type { AppFunctionsSchema } from "../rayfin/functions/src/types";

const preview = import.meta.env.MODE === "local-preview";
let client: RayfinClient<Record<string, never>, AppFunctionsSchema> | null = null;
let options: FabricAuthOptions;

export async function initialize() {
  if (preview) return;
  const resolved = await resolveRayfinConfig({
    apiUrl: import.meta.env.VITE_RAYFIN_API_URL,
    publishableKey: import.meta.env.VITE_RAYFIN_PUBLISHABLE_KEY,
    workspaceId: import.meta.env.VITE_FABRIC_WORKSPACE_ID,
    itemId: import.meta.env.VITE_FABRIC_ITEM_ID,
    portalUrl: import.meta.env.VITE_FABRIC_PORTAL_URL,
  });
  const config = resolved.runtimeConfig;
  if (!resolved.baseUrl || !resolved.publishableKey || !config.workspaceId || !config.itemId) {
    throw new Error("Fabric deployment is not configured.");
  }
  options = {
    workspaceId: config.workspaceId,
    projectId: config.itemId,
    fabricPortalUrl: config.portalUrl || "https://app.fabric.microsoft.com/",
    returnOrigin: window.location.origin,
  };
  client = new RayfinClient<Record<string, never>, AppFunctionsSchema>({
    baseUrl: resolved.baseUrl, publishableKey: resolved.publishableKey, runtimeConfig: config,
  });
  await initEmbeddedAuth(client.auth, options);
}

export function signIn() {
  if (!client) return Promise.reject(new Error("Fabric deployment is not configured."));
  return ensureSignedInWithFabric(client.auth, options);
}

export async function invoke<T>(action: string, input = ""): Promise<T> {
  let envelope: { ok: boolean; data: T; error?: string };
  if (preview) {
    const response = await fetch("/api/workshop", {
      method: "POST", cache: "no-store",
      headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action, input }),
    });
    envelope = await response.json();
  } else {
    if (!client) throw new Error("Fabric deployment is not configured.");
    const raw: unknown = await client.functions.workshop.invoke({ action, input });
    // The platform may hand back the JSON string or an already-parsed object.
    envelope = typeof raw === "string" ? JSON.parse(raw) : raw as typeof envelope;
  }
  if (!envelope.ok) throw new Error(envelope.error || "Access unavailable.");
  return envelope.data;
}
