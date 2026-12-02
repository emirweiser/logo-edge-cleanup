import { QueryClientProvider } from "@tanstack/react-query";
import * as Notifications from "expo-notifications";
import { Stack, useRouter } from "expo-router";
import { useEffect, useState } from "react";
import { Linking, LogBox, Modal, Platform, StyleSheet, Text, View } from "react-native";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { KeyboardProvider } from "react-native-keyboard-controller";

import { ErrorBoundary } from "@/src/components/error-boundary";
import { ToastProvider } from "@/src/components/toast";
import { Button } from "@/src/components/ui";
import { AuthProvider } from "@/src/auth";
import { queryClient } from "@/src/query-client";
import { colors } from "@/src/theme";
import { storage } from "@/src/utils/storage";

LogBox.ignoreAllLogs(true);

// Foreground display: always show + play the order sound
if (Platform.OS !== "web") {
  Notifications.setNotificationHandler({
    handleNotification: async () => ({
      shouldShowAlert: true,
      shouldShowBanner: true,
      shouldShowList: true,
      shouldPlaySound: true,
      shouldSetBadge: true,
    }),
  });
}

// Android channels (iOS uses aps.sound from the payload)
if (Platform.OS === "android") {
  Notifications.setNotificationChannelAsync("default", {
    name: "Default",
    importance: Notifications.AndroidImportance.MAX,
    sound: "default",
  });
  Notifications.setNotificationChannelAsync("siparis", {
    name: "Yeni Siparişler (eski)",
    importance: Notifications.AndroidImportance.MAX,
    sound: "siparis_alarm.wav",
    vibrationPattern: [0, 400, 200, 400],
  });
  // v2: Android freezes a channel's sound at first creation; a fresh channel id guarantees the custom alarm
  Notifications.setNotificationChannelAsync("siparis-v2", {
    name: "Yeni Siparişler",
    importance: Notifications.AndroidImportance.MAX,
    sound: "siparis_alarm.wav",
    vibrationPattern: [0, 400, 200, 400],
    enableVibrate: true,
    lockscreenVisibility: Notifications.AndroidNotificationVisibility.PUBLIC,
  });
}

function openFromData(router: ReturnType<typeof useRouter>, data: any) {
  const url = data?.deeplink || data?.action_url;
  if (!url) return;
  if (String(url).startsWith("http")) Linking.openURL(url);
  else router.push(url);
}

export default function RootLayout() {
  const router = useRouter();
  const [nudge, setNudge] = useState(false);

  useEffect(() => {
    if (Platform.OS === "web") return;
    const tapSub = Notifications.addNotificationResponseReceivedListener((response) => {
      openFromData(router, response.notification.request.content.data);
    });
    Notifications.getLastNotificationResponseAsync().then((response) => {
      if (response) openFromData(router, response.notification.request.content.data);
    });
    (async () => {
      const { status, canAskAgain } = await Notifications.getPermissionsAsync();
      if (status !== "denied" || canAskAgain) return;
      const last = await storage.getItem<number>("pushNudgeAt", 0);
      if (last && Date.now() - Number(last) <= 7 * 24 * 3600 * 1000) return;
      setNudge(true);
    })();
    return () => tapSub.remove();
  }, [router]);

  const closeNudge = async (open: boolean) => {
    await storage.setItem("pushNudgeAt", Date.now());
    setNudge(false);
    if (open) Linking.openSettings();
  };

  return (
    <GestureHandlerRootView style={styles.root}>
      <View style={styles.frame}>
      <ErrorBoundary>
        <QueryClientProvider client={queryClient}>
          <KeyboardProvider>
            <AuthProvider>
              <ToastProvider>
                <Stack screenOptions={{ headerShown: false }} />
                <Modal visible={nudge} transparent animationType="fade" onRequestClose={() => closeNudge(false)}>
                  <View style={styles.backdrop}>
                    <View style={styles.card} testID="push-nudge-dialog">
                      <Text style={styles.title}>Sipariş bildirimleri kapalı</Text>
                      <Text style={styles.body}>Yeni siparişleri anında duymak için bildirimlere izin verin.</Text>
                      <Button title="Ayarları Aç" onPress={() => closeNudge(true)} testID="push-nudge-open-settings" />
                      <Button title="Daha Sonra" variant="ghost" onPress={() => closeNudge(false)} testID="push-nudge-later" />
                    </View>
                  </View>
                </Modal>
              </ToastProvider>
            </AuthProvider>
          </KeyboardProvider>
        </QueryClientProvider>
      </ErrorBoundary>
      </View>
    </GestureHandlerRootView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, ...(Platform.OS === "web" ? { backgroundColor: "#08142A" } : {}) },
  // Web panel on wide screens: keep the phone-style layout readable, centered.
  frame: { flex: 1, width: "100%", ...(Platform.OS === "web" ? { maxWidth: 820, alignSelf: "center" as const, backgroundColor: colors.surface } : {}) },
  backdrop: { flex: 1, backgroundColor: colors.overlay, justifyContent: "center", padding: 24 },
  card: { backgroundColor: colors.surface, borderRadius: 20, padding: 24, gap: 8 },
  title: { fontSize: 20, fontWeight: "800", color: colors.onSurface },
  body: { fontSize: 14, color: colors.onSurfaceSecondary, marginBottom: 8 },
});
