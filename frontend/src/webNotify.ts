import { Asset } from "expo-asset";

// Web panel helpers: browser alarm sound + system notification (tab may be in background).
export function playWebAlarm() {
  try {
    const uri = Asset.fromModule(require("@/assets/siparis_alarm.wav")).uri;
    const AudioCtor = (globalThis as any).Audio;
    if (!AudioCtor || !uri) return;
    new AudioCtor(uri).play().catch(() => {});
  } catch {
    // sound is optional
  }
}

export type WebPermission = "granted" | "denied" | "default" | "unsupported";

export function webNotificationPermission(): WebPermission {
  const N = (globalThis as any).Notification;
  return N ? N.permission : "unsupported";
}

export async function requestWebNotificationPermission(): Promise<WebPermission> {
  const N = (globalThis as any).Notification;
  if (!N) return "unsupported";
  if (N.permission !== "default") return N.permission;
  try {
    return await N.requestPermission();
  } catch {
    return N.permission;
  }
}

export function showWebNotification(title: string, body: string) {
  try {
    const N = (globalThis as any).Notification;
    if (!N || N.permission !== "granted") return;
    const n = new N(title, { body, icon: Asset.fromModule(require("@/assets/images/logo.png")).uri, tag: title });
    n.onclick = () => {
      (globalThis as any).focus?.();
      n.close();
    };
  } catch {
    // optional
  }
}
