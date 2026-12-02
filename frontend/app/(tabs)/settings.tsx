import { Image } from "expo-image";
import * as ImagePicker from "expo-image-picker";
import * as Notifications from "expo-notifications";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { ActivityIndicator, Linking, Platform, Switch, Text, View } from "react-native";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, fileUrl, Settings as S, uploadImage } from "@/src/api";
import { useAuth } from "@/src/auth";
import { useToast } from "@/src/components/toast";
import { Button, Field, haptic } from "@/src/components/ui";
import { usesNativeTabs } from "@/src/navigation";
import { makeStyles, useTheme } from "@/src/theme";
import { playWebAlarm, requestWebNotificationPermission, showWebNotification } from "@/src/webNotify";
import { ensureWebPush } from "@/src/webPush";

export default function Settings() {
  const insets = useSafeAreaInsets();
  const styles = useStyles();
  const { colors } = useTheme();
  const { admin, signOut } = useAuth();
  const toast = useToast();
  const qc = useQueryClient();
  const bottomChrome = usesNativeTabs ? insets.bottom : 0;
  const q = useQuery({ queryKey: ["settings"], queryFn: () => api<S>("/admin/settings") });
  const [f, setF] = useState<S | null>(null);
  const [minOrder, setMinOrder] = useState("");
  const [fee, setFee] = useState("");
  const [saving, setSaving] = useState(false);
  const [sending, setSending] = useState(false);
  const [testingMail, setTestingMail] = useState(false);
  const [bannerBusy, setBannerBusy] = useState(false);
  const [bannerBlocked, setBannerBlocked] = useState(false);

  const pickBanner = async () => {
    setBannerBlocked(false);
    let perm = await ImagePicker.getMediaLibraryPermissionsAsync();
    if (!perm.granted && perm.canAskAgain) perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) {
      if (!perm.canAskAgain) setBannerBlocked(true);
      else toast("Banner seçmek için galeri izni gerekli", "error");
      return;
    }
    const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ["images"], quality: 0.7, allowsEditing: true, aspect: [16, 7] });
    if (res.canceled || !res.assets?.[0] || !f) return;
    setBannerBusy(true);
    try {
      const up = await uploadImage(res.assets[0]);
      const next = { ...f, banner_path: up.path, banner_url: up.url };
      setF(next);
      await save({ banner_path: up.path });
    } catch (e: any) {
      toast(e.message, "error");
    } finally {
      setBannerBusy(false);
    }
  };

  const testNotification = async () => {
    if (Platform.OS === "web") {
      const perm = await requestWebNotificationPermission();
      if (perm === "unsupported") return toast("Bu tarayıcı bildirimleri desteklemiyor", "error");
      if (perm !== "granted") {
        toast("Tarayıcı bildirimleri engelli: adres çubuğundaki kilit simgesinden Bildirimler → İzin ver", "error");
        playWebAlarm();
        return;
      }
      playWebAlarm();
      showWebNotification("🛎 Test Siparişi #0000", "Bildirimler çalışıyor! Yeni siparişler böyle gelecek.");
      const pushOk = await ensureWebPush();
      if (pushOk) {
        try {
          await api("/admin/webpush/test", { method: "POST" });
        } catch {}
        toast("Test gönderildi. Kapalıyken bildirim de açık ✔");
      } else {
        toast("Test bildirimi gönderildi (kapalıyken bildirim bu tarayıcıda desteklenmiyor)");
      }
      return;
    }
    let perm = await Notifications.getPermissionsAsync();
    if (perm.status !== "granted" && perm.canAskAgain) perm = await Notifications.requestPermissionsAsync();
    if (perm.status !== "granted") {
      toast("Bildirim izni kapalı, ayarlardan açın", "error");
      Linking.openSettings();
      return;
    }
    await Notifications.scheduleNotificationAsync({
      content: { title: "🛎 Test Siparişi #0000", body: "Bildirimler çalışıyor! Yeni siparişler böyle gelecek.", sound: "siparis_alarm.wav" },
      trigger: { type: Notifications.SchedulableTriggerInputTypes.TIME_INTERVAL, seconds: 3, ...(Platform.OS === "android" ? { channelId: "siparis-v2" } : {}) } as any,
    });
    toast("3 saniye içinde test bildirimi gelecek");
  };

  const sendReport = async () => {
    setSending(true);
    try {
      const r = await api<{ count: number; to: string }>("/admin/report/send", { method: "POST" });
      haptic("success");
      toast(`Rapor gönderildi (${r.count} sipariş) → ${r.to}`);
    } catch (e: any) {
      toast(e.message, "error");
    } finally {
      setSending(false);
    }
  };

  const sendTestEmail = async () => {
    setTestingMail(true);
    try {
      await save(); // make sure the address on screen is the one saved
      const r = await api<{ to: string }>("/admin/settings/test-email", { method: "POST" });
      toast(`Test e-postası gönderildi → ${r.to}`);
    } catch (e: any) {
      toast(e.message, "error");
    } finally {
      setTestingMail(false);
    }
  };

  const validTime = (t?: string) => !!t && /^([01]\d|2[0-3]):[0-5]\d$/.test(t);
  const normTime = (t: string) => {
    const d = t.replace(/\D/g, "").slice(0, 4);
    return d.length > 2 ? `${d.slice(0, 2)}:${d.slice(2)}` : d;
  };

  useEffect(() => {
    if (q.data) {
      setF(q.data);
      setMinOrder(String(q.data.min_order));
      setFee(String(q.data.delivery_fee));
    }
  }, [q.data]);

  const save = async (override?: Partial<S>) => {
    if (!f) return;
    setSaving(true);
    try {
      const body = { ...f, ...override, min_order: parseFloat(minOrder.replace(",", ".")) || 0, delivery_fee: parseFloat(fee.replace(",", ".")) || 0 };
      delete (body as any).banner_url;
      if (body.auto_hours && (!validTime(body.open_time) || !validTime(body.close_time))) {
        throw new Error("Saatleri SS:DD biçiminde girin (örn. 09:00)");
      }
      const r = await api<S>("/admin/settings", { method: "PUT", body });
      qc.setQueryData(["settings"], r);
      setF(r);
      haptic("success");
      toast("Ayarlar kaydedildi");
    } catch (e: any) {
      toast(e.message, "error");
    } finally {
      setSaving(false);
    }
  };

  if (!f) {
    return <View style={[styles.root, { alignItems: "center", justifyContent: "center" }]}><ActivityIndicator color={colors.brandPrimary} /></View>;
  }

  return (
    <View style={styles.root}>
      <KeyboardAwareScrollView bottomOffset={24} keyboardShouldPersistTaps="handled" contentContainerStyle={{ paddingTop: insets.top + 12, paddingHorizontal: 16, paddingBottom: bottomChrome + 24 }}>
        <Text style={styles.h1}>Ayarlar</Text>

        <View style={[styles.openCard, !f.is_open && styles.closedCard]}>
          <View style={{ flex: 1 }}>
            <Text style={styles.openTitle}>{f.is_open ? "Dükkan Açık" : "Dükkan Kapalı"}</Text>
            <Text style={styles.openSub}>{f.is_open ? "Müşteriler sipariş verebilir" : "Sipariş alınmıyor"}</Text>
          </View>
          <Switch
            testID="shop-open-switch"
            value={f.is_open}
            disabled={!!f.auto_hours}
            onValueChange={(v) => { setF({ ...f, is_open: v }); save({ is_open: v }); }}
            trackColor={{ true: colors.brandPrimary, false: colors.surfaceTertiary }}
            thumbColor={colors.surface}
          />
        </View>

        <Text style={styles.section}>ÇALIŞMA SAATLERİ</Text>
        <View style={styles.card}>
          <View style={[styles.switchRow, { borderTopWidth: 0, paddingTop: 0 }]}>
            <View style={{ flex: 1 }}>
              <Text style={styles.switchTitle}>Otomatik Aç / Kapat</Text>
              <Text style={styles.switchSub}>Menü bu saatlerde kendiliğinden açılır ve kapanır (Türkiye saati)</Text>
            </View>
            <Switch
              testID="auto-hours-switch"
              value={!!f.auto_hours}
              onValueChange={(v) => { const n = { ...f, auto_hours: v }; setF(n); save({ auto_hours: v, open_time: n.open_time || "09:00", close_time: n.close_time || "23:00" }); }}
              trackColor={{ true: colors.brandPrimary, false: colors.surfaceTertiary }}
              thumbColor={colors.surface}
            />
          </View>
          <View style={{ flexDirection: "row", gap: 12 }}>
            <View style={{ flex: 1 }}>
              <Field label="Açılış Saati" testID="settings-open-time-input" value={f.open_time ?? "09:00"} onChangeText={(t) => setF({ ...f, open_time: normTime(t) })} placeholder="09:00" keyboardType="number-pad" maxLength={5} />
            </View>
            <View style={{ flex: 1 }}>
              <Field label="Kapanış Saati" testID="settings-close-time-input" value={f.close_time ?? "23:00"} onChangeText={(t) => setF({ ...f, close_time: normTime(t) })} placeholder="23:00" keyboardType="number-pad" maxLength={5} />
            </View>
          </View>
          <Text style={styles.hint}>Gece yarısını geçebilir (örn. 18:00 – 02:00). Otomatik açıkken yukarıdaki elle aç/kapat devre dışıdır. Saatleri değiştirince Kaydet&apos;e basın.</Text>
        </View>

        <Text style={styles.section}>MENÜ BANNER</Text>
        <View style={styles.card}>
          <View style={styles.banner} testID="banner-preview">
            {bannerBusy ? (
              <ActivityIndicator color={colors.onSurfaceInverse} />
            ) : (
              <Image
                source={{ uri: f.banner_url ? fileUrl(f.banner_url)! : "https://images.pexels.com/photos/18529603/pexels-photo-18529603.jpeg?auto=compress&cs=tinysrgb&w=940" }}
                style={{ width: "100%", height: "100%" }}
                contentFit="cover"
              />
            )}
            <View style={styles.bannerOverlay}>
              <Text style={styles.bannerTitle} numberOfLines={1}>{f.hero_title || "Marina'ya özel servis"}</Text>
              <Text style={styles.bannerSub} numberOfLines={1}>{f.announcement}</Text>
            </View>
          </View>
          <View style={{ flexDirection: "row", gap: 8, marginVertical: 12 }}>
            <Button title="Fotoğrafı Değiştir" icon="image-outline" variant="secondary" style={{ flex: 1 }} onPress={pickBanner} loading={bannerBusy} testID="change-banner-button" />
            {!!f.banner_path && (
              <Button title="Varsayılan" variant="ghost" onPress={() => { setF({ ...f, banner_path: null, banner_url: null }); save({ banner_path: null }); }} testID="reset-banner-button" />
            )}
          </View>
          {bannerBlocked && (
            <View style={{ marginBottom: 12 }} testID="banner-permission-blocked">
              <Text style={styles.hint}>Galeri izni kapalı. Ayarlardan izin verin.</Text>
              <Button title="Ayarları Aç" variant="ghost" onPress={() => Linking.openSettings()} testID="banner-open-settings" />
            </View>
          )}
          <Field label="Banner Başlığı" testID="settings-hero-title-input" value={f.hero_title} onChangeText={(t) => setF({ ...f, hero_title: t })} placeholder="Marina'ya özel servis" />
        </View>

        <Text style={styles.section}>DÜKKAN</Text>
        <View style={styles.card}>
          <Field label="Dükkan Adı" testID="settings-shop-name-input" value={f.shop_name} onChangeText={(t) => setF({ ...f, shop_name: t })} />
          <Field label="Duyuru (menüde görünür)" testID="settings-announcement-input" value={f.announcement} onChangeText={(t) => setF({ ...f, announcement: t })} placeholder="Örn: Marina içine 20 dk'da teslim" />
          <Field label="WhatsApp Numarası" testID="settings-whatsapp-input" value={f.whatsapp} onChangeText={(t) => setF({ ...f, whatsapp: t })} placeholder="905xxxxxxxxx" keyboardType="phone-pad" />
          <Text style={styles.hint}>Ülke koduyla girin (örn: 905321234567). Boş bırakılırsa WhatsApp butonu görünmez.</Text>
        </View>

        <Text style={styles.section}>SİPARİŞ</Text>
        <View style={styles.card}>
          <Field label="Minimum Sipariş Tutarı (₺)" testID="settings-min-order-input" value={minOrder} onChangeText={setMinOrder} keyboardType="decimal-pad" />
          <Field label="Teslimat Ücreti (₺)" testID="settings-delivery-fee-input" value={fee} onChangeText={setFee} keyboardType="decimal-pad" />
        </View>

        <Text style={styles.section}>BİLDİRİMLER</Text>
        <View style={styles.card}>
          <Field label="Sipariş Bildirim E-postası" testID="settings-email-input" value={f.notification_email} onChangeText={(t) => setF({ ...f, notification_email: t })} autoCapitalize="none" keyboardType="email-address" />
          <Text style={styles.hint} testID="settings-email-current">Şu an kayıtlı adres: {q.data?.notification_email ?? "-"}. Değiştirince Kaydet&apos;e basın; her yeni siparişte bu adrese e-posta gelir.</Text>
          <Button title="Test E-postası Gönder" icon="mail-unread-outline" variant="secondary" onPress={sendTestEmail} loading={testingMail} testID="send-test-email-button" style={{ marginBottom: 12 }} />
          <View style={styles.switchRow}>
            <View style={{ flex: 1 }}>
              <Text style={styles.switchTitle}>Günlük Rapor Maili</Text>
              <Text style={styles.switchSub}>Her gece 23:45&apos;te sipariş sayısı, ciro ve en çok satanlar</Text>
            </View>
            <Switch
              testID="daily-report-switch"
              value={f.daily_report ?? true}
              onValueChange={(v) => { setF({ ...f, daily_report: v }); save({ daily_report: v }); }}
              trackColor={{ true: colors.brandPrimary, false: colors.surfaceTertiary }}
              thumbColor={colors.surface}
            />
          </View>
        <Button title="Bugünün Raporunu Şimdi Gönder" icon="mail-outline" variant="secondary" onPress={sendReport} loading={sending} testID="send-report-now-button" style={{ marginBottom: 12 }} />
          <Button title="Bildirimi Test Et" icon="notifications-outline" variant="secondary" onPress={testNotification} testID="test-notification-button" style={{ marginBottom: 12 }} />
        </View>

        <Button title="Kaydet" onPress={() => save()} loading={saving} testID="settings-save-button" style={{ marginTop: 16 }} />

        <Text style={styles.account} testID="settings-admin-email">Giriş: {admin?.username ? `${admin.username} • ` : ""}{admin?.email}</Text>
        <Button title="Çıkış Yap" variant="danger" icon="log-out-outline" onPress={signOut} testID="logout-button" />
      </KeyboardAwareScrollView>
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  root: { flex: 1, backgroundColor: c.surfaceSecondary },
  h1: { fontSize: 32, fontWeight: "800", color: c.onSurface, letterSpacing: -0.5, marginBottom: 16 },
  openCard: { flexDirection: "row", alignItems: "center", backgroundColor: c.brandTertiary, borderRadius: 20, padding: 16 },
  closedCard: { backgroundColor: c.surfaceTertiary },
  openTitle: { fontSize: 18, fontWeight: "800", color: c.onSurface },
  openSub: { fontSize: 13, color: c.onSurfaceSecondary, marginTop: 2 },
  section: { fontSize: 13, fontWeight: "700", color: c.muted, marginTop: 24, marginBottom: 8, letterSpacing: 0.5 },
  card: { backgroundColor: c.surface, borderRadius: 12, padding: 16, paddingBottom: 4, borderWidth: 1, borderColor: c.border },
  hint: { fontSize: 12, color: c.muted, marginTop: -8, marginBottom: 12 },
  switchRow: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12, borderTopWidth: 1, borderTopColor: c.divider, marginBottom: 8 },
  switchTitle: { fontSize: 15, fontWeight: "700", color: c.onSurface },
  switchSub: { fontSize: 12, color: c.muted, marginTop: 2 },
  account: { fontSize: 13, color: c.muted, textAlign: "center", marginTop: 32, marginBottom: 8 },
  banner: { height: 150, borderRadius: 12, overflow: "hidden", backgroundColor: c.surfaceInverse, alignItems: "center", justifyContent: "center" },
  bannerOverlay: { position: "absolute", left: 0, right: 0, bottom: 0, padding: 12, backgroundColor: c.overlay },
  bannerTitle: { color: c.onSurfaceInverse, fontSize: 18, fontWeight: "800" },
  bannerSub: { color: c.onSurfaceInverse, fontSize: 12, marginTop: 2 },
}));
