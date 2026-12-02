import { Platform } from "react-native";

import { api } from "@/src/api";

// Web Push for the web panel (incl. "Add to Home Screen"): notifications arrive while the browser is closed.
const SW_URL = "/api/panel/sw.js";

function b64ToUint8(b64: string) {
  const pad = "=".repeat((4 - (b64.length % 4)) % 4);
  const raw = atob((b64 + pad).replace(/-/g, "+").replace(/_/g, "/"));
  const out = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
  return out;
}

export function webPushSupported() {
  if (Platform.OS !== "web" || typeof window === "undefined") return false;
  const nav: any = (globalThis as any).navigator;
  return !!nav?.serviceWorker && "PushManager" in window && window.location.pathname.startsWith("/api/panel");
}

/** Registers the service worker and (if permission granted) saves the push subscription on the server. */
export async function ensureWebPush(): Promise<boolean> {
  try {
    if (!webPushSupported()) return false;
    const N = (globalThis as any).Notification;
    if (!N || N.permission !== "granted") return false;
    const nav: any = (globalThis as any).navigator;
    const reg = await nav.serviceWorker.register(SW_URL, { scope: "/api/panel/" });
    // Don't await serviceWorker.ready: it never resolves when the page URL is outside the scope (e.g. "/api/panel").
    const worker = reg.installing || reg.waiting || reg.active;
    if (worker && worker.state !== "activated") {
      await new Promise<void>((resolve) => {
        const t = setTimeout(resolve, 8000);
        worker.addEventListener("statechange", () => {
          if (worker.state === "activated") {
            clearTimeout(t);
            resolve();
          }
        });
      });
    }
    let sub = await reg.pushManager.getSubscription();
    if (!sub) {
      const { key } = await api<{ key: string }>("/webpush/public-key");
      if (!key) return false;
      sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64ToUint8(key) });
    }
    const json = sub.toJSON();
    await api("/admin/webpush/subscribe", { method: "POST", body: { endpoint: json.endpoint, keys: json.keys } });
    return true;
  } catch (e) {
    console.log("web push setup failed", e);
    return false;
  }
}
