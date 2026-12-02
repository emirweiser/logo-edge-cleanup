import Ionicons from "@react-native-vector-icons/ionicons";
import { useQuery } from "@tanstack/react-query";
import { useRouter } from "expo-router";
import { useState } from "react";
import { ActivityIndicator, FlatList, Pressable, RefreshControl, Text, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, Order, tl } from "@/src/api";
import { OrderCard, OrderGroup } from "@/src/components/order-card";
import { Button, Chips, EmptyState } from "@/src/components/ui";
import { usesNativeTabs } from "@/src/navigation";
import { makeStyles, useTheme } from "@/src/theme";

const GROUPS: { id: OrderGroup; label: string }[] = [
  { id: "pending", label: "Bekleyen" },
  { id: "delivered", label: "Teslim Edildi" },
  { id: "cancelled", label: "İptal" },
];

const EMPTY: Record<OrderGroup, { title: string; subtitle: string }> = {
  pending: { title: "Bekleyen sipariş yok.", subtitle: "Yeni, hazırlanan ve yoldaki siparişler burada sırayla görünür." },
  delivered: { title: "Bugün teslim edilen sipariş yok.", subtitle: "Önceki günler Raporlar ekranında görünür." },
  cancelled: { title: "Bugün iptal edilen sipariş yok.", subtitle: "Önceki günler Raporlar ekranında görünür." },
};

export default function Orders() {
  const insets = useSafeAreaInsets();
  const styles = useStyles();
  const { colors } = useTheme();
  const router = useRouter();
  const [group, setGroup] = useState<OrderGroup>("pending");
  const bottomChrome = usesNativeTabs ? insets.bottom : 0;

  const orders = useQuery({
    queryKey: ["orders", group],
    queryFn: () => api<Order[]>(`/admin/orders?group=${group}`),
    refetchInterval: 15000,
  });
  const stats = useQuery({
    queryKey: ["stats"],
    queryFn: () => api<{ new: number; pending?: number; delivered_today?: number; cancelled_today?: number; today_count: number; today_total: number; today_profit: number; today_margin: number | null }>("/admin/orders/stats"),
    refetchInterval: 15000,
  });

  return (
    <View style={styles.root}>
      <View style={[styles.header, { paddingTop: insets.top + 12 }]}>
        <View style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between" }}>
          <Text style={styles.h1}>Siparişler</Text>
          <Pressable onPress={() => router.push("/reports")} style={styles.reportBtn} testID="open-reports-button">
            <Ionicons name="stats-chart" size={18} color={colors.onBrandPrimary} />
            <Text style={styles.reportBtnText}>Raporlar</Text>
          </Pressable>
        </View>
        <View style={styles.statsRow}>
          <View style={styles.stat} testID="stat-new-orders">
            <Text style={styles.statVal}>{stats.data?.new ?? "–"}</Text>
            <Text style={styles.statLbl}>Yeni</Text>
          </View>
          <View style={styles.stat} testID="stat-today-count">
            <Text style={styles.statVal}>{stats.data?.today_count ?? "–"}</Text>
            <Text style={styles.statLbl}>Bugün</Text>
          </View>
          <View style={[styles.stat, { flex: 1.6 }]} testID="stat-today-total">
            <Text style={styles.statVal} numberOfLines={1}>{stats.data ? tl(stats.data.today_total) : "–"}</Text>
            <Text style={styles.statLbl}>Bugünkü ciro</Text>
          </View>
        </View>
        <View style={styles.profitRow} testID="stat-today-profit">
          <Text style={styles.statLbl}>Bugünkü kâr</Text>
          <Text style={styles.profitVal}>{stats.data ? tl(stats.data.today_profit) : "–"}{stats.data?.today_margin != null ? `  (%${stats.data.today_margin} marj)` : ""}</Text>
        </View>
      </View>
      <Chips
        items={GROUPS.map((g) => {
          const n = g.id === "pending" ? stats.data?.pending : g.id === "delivered" ? stats.data?.delivered_today : stats.data?.cancelled_today;
          return { id: g.id, label: n != null ? `${g.label} (${n})` : g.label };
        })}
        value={group}
        onChange={setGroup}
        testIDPrefix="order-filter"
      />
      {orders.isLoading ? (
        <ActivityIndicator style={{ marginTop: 48 }} color={colors.brandPrimary} />
      ) : orders.isError ? (
        <EmptyState icon="cloud-offline-outline" title="Siparişler yüklenemedi" action={<Button title="Tekrar Dene" onPress={() => orders.refetch()} testID="orders-retry-button" />} />
      ) : (
        <FlatList
          data={orders.data}
          keyExtractor={(o) => o.id}
          contentContainerStyle={{ padding: 16, paddingBottom: bottomChrome + 24, gap: 12 }}
          refreshControl={<RefreshControl refreshing={orders.isRefetching} onRefresh={() => { orders.refetch(); stats.refetch(); }} tintColor={colors.brandPrimary} />}
          ListEmptyComponent={<EmptyState icon="file-tray-outline" title={EMPTY[group].title} subtitle={EMPTY[group].subtitle} />}
          renderItem={({ item, index }) => (
            <Animated.View entering={FadeInDown.delay(Math.min(index, 8) * 40)}>
              <OrderCard item={item} withDate={group === "pending"} />
            </Animated.View>
          )}
        />
      )}
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  root: { flex: 1, backgroundColor: c.surfaceSecondary },
  header: { backgroundColor: c.surface, paddingHorizontal: 16, paddingBottom: 12 },
  h1: { fontSize: 32, fontWeight: "800", color: c.onSurface, letterSpacing: -0.5 },
  statsRow: { flexDirection: "row", gap: 8, marginTop: 12 },
  stat: { flex: 1, backgroundColor: c.surfaceSecondary, borderRadius: 12, padding: 12 },
  statVal: { fontSize: 20, fontWeight: "800", color: c.brandPrimary },
  statLbl: { fontSize: 12, color: c.muted, marginTop: 2 },
  reportBtn: { flexDirection: "row", alignItems: "center", gap: 6, height: 44, paddingHorizontal: 14, borderRadius: 999, backgroundColor: c.brandPrimary },
  reportBtnText: { color: c.onBrandPrimary, fontWeight: "700", fontSize: 14 },
  profitRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", marginTop: 8, backgroundColor: c.brandTertiary, borderRadius: 12, paddingHorizontal: 12, paddingVertical: 8 },
  profitVal: { fontSize: 15, fontWeight: "800", color: c.success },
  card: { backgroundColor: c.surface, borderRadius: 12, padding: 16, borderWidth: 1, borderColor: c.border, gap: 4 },
  cardNew: { borderColor: c.brandPrimary, borderWidth: 1.5 },
  cardTop: { flexDirection: "row", alignItems: "center", gap: 8, marginBottom: 4 },
  orderNo: { fontSize: 16, fontWeight: "800", color: c.onSurface },
  dot: { width: 8, height: 8, borderRadius: 4, backgroundColor: c.error },
  name: { fontSize: 16, fontWeight: "600", color: c.onSurface },
  addr: { fontSize: 14, color: c.onSurfaceSecondary },
  cardBottom: { flexDirection: "row", alignItems: "center", gap: 4, marginTop: 8 },
  meta: { fontSize: 12, color: c.muted },
  total: { fontSize: 16, fontWeight: "800", color: c.brandPrimary },
}));
