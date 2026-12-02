import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter } from "expo-router";
import { Pressable, Text, View } from "react-native";

import { Order, PAYMENT_LABELS, tl } from "@/src/api";
import { StatusBadge } from "@/src/components/ui";
import { makeStyles, useTheme } from "@/src/theme";

export type OrderGroup = "pending" | "delivered" | "cancelled";

export function timeLabel(iso: string, withDate = false) {
  const d = new Date(iso);
  const mins = Math.floor((Date.now() - d.getTime()) / 60000);
  if (!withDate) {
    if (mins < 1) return "Az önce";
    if (mins < 60) return `${mins} dk önce`;
  }
  return d.toLocaleString("tr-TR", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
}

export function OrderCard({ item, withDate }: { item: Order; withDate?: boolean }) {
  const styles = useStyles();
  const { colors } = useTheme();
  const router = useRouter();
  return (
    <Pressable
      testID={`order-card-${item.order_no}`}
      onPress={() => router.push(`/order/${item.id}`)}
      style={({ pressed }) => [styles.card, item.status === "new" && styles.cardNew, pressed && { opacity: 0.85 }]}
    >
      <View style={styles.cardTop}>
        <Text style={styles.orderNo}>#{item.order_no}</Text>
        {!item.seen && <View style={styles.dot} />}
        <View style={{ flex: 1 }} />
        <StatusBadge status={item.status} />
      </View>
      <Text style={styles.name} numberOfLines={1}>{item.customer_name}</Text>
      <Text style={styles.addr} numberOfLines={1}>{item.address}</Text>
      <View style={styles.cardBottom}>
        <Ionicons name="time-outline" size={14} color={colors.muted} />
        <Text style={styles.meta}>{timeLabel(item.created_at, withDate)}</Text>
        <Ionicons name={item.payment_method === "cash" ? "cash-outline" : "card-outline"} size={14} color={colors.muted} style={{ marginLeft: 8 }} />
        <Text style={styles.meta}>{PAYMENT_LABELS[item.payment_method]}</Text>
        <View style={{ flex: 1 }} />
        <Text style={styles.total}>{tl(item.total)}</Text>
      </View>
    </Pressable>
  );
}

const useStyles = makeStyles((c) => ({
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
