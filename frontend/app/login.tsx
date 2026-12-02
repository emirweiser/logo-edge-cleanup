import Ionicons from "@react-native-vector-icons/ionicons";
import { Image } from "expo-image";
import { Redirect } from "expo-router";
import { useEffect, useState } from "react";
import { Pressable, Text, View } from "react-native";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";
import Animated, { FadeInDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { useAuth } from "@/src/auth";
import { Button, Field } from "@/src/components/ui";
import { makeStyles, useTheme } from "@/src/theme";
import { storage } from "@/src/utils/storage";

const REMEMBER_FLAG = "remember_me";
const REMEMBER_LOGIN = "remember_login";
const REMEMBER_PASSWORD = "remember_password";

export default function Login() {
  const { admin, signIn } = useAuth();
  const insets = useSafeAreaInsets();
  const styles = useStyles();
  const { colors } = useTheme();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    (async () => {
      const flag = await storage.secureGet<boolean | null>(REMEMBER_FLAG, null);
      if (flag === false) {
        setRemember(false);
        return;
      }
      if (flag) {
        const l = await storage.secureGet<string>(REMEMBER_LOGIN, "");
        const p = await storage.secureGet<string>(REMEMBER_PASSWORD, "");
        if (l) setEmail(l);
        if (p) setPassword(p);
      }
    })();
  }, []);

  if (admin) return <Redirect href="/(tabs)/orders" />;

  const submit = async () => {
    setError("");
    if (!email.trim() || !password) return setError("Kullanıcı adı/e-posta ve şifre girin");
    setBusy(true);
    try {
      await signIn(email.trim(), password);
      if (remember) {
        await storage.secureSet(REMEMBER_FLAG, true);
        await storage.secureSet(REMEMBER_LOGIN, email.trim());
        await storage.secureSet(REMEMBER_PASSWORD, password);
      } else {
        await storage.secureSet(REMEMBER_FLAG, false);
        await storage.secureRemove(REMEMBER_LOGIN);
        await storage.secureRemove(REMEMBER_PASSWORD);
      }
    } catch (e: any) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <View style={styles.root}>
      <KeyboardAwareScrollView
        bottomOffset={24}
        contentContainerStyle={[styles.content, { paddingTop: insets.top + 40, paddingBottom: insets.bottom + 24 }]}
        keyboardShouldPersistTaps="handled"
      >
        <Animated.View entering={FadeInDown.duration(400)} style={styles.header}>
          <Image source={require("@/assets/images/logo.png")} style={styles.logo} contentFit="contain" testID="login-logo" />
          <Text style={styles.sub}>Yönetici paneline giriş yapın</Text>
        </Animated.View>
        <Animated.View entering={FadeInDown.delay(120).duration(400)} style={styles.form}>
          <Field label="Kullanıcı Adı veya E-posta" testID="login-email-input" value={email} onChangeText={setEmail} autoCapitalize="none" autoCorrect={false} autoComplete="username" placeholder="Kullanıcı adı veya e-posta" />
          <Field label="Şifre" testID="login-password-input" value={password} onChangeText={setPassword} secureTextEntry placeholder="••••••••" onSubmitEditing={submit} />
          <Pressable
            onPress={() => setRemember((v) => !v)}
            style={styles.rememberRow}
            hitSlop={8}
            accessibilityRole="checkbox"
            accessibilityState={{ checked: remember }}
            testID="login-remember-checkbox"
          >
            <Ionicons name={remember ? "checkbox" : "square-outline"} size={24} color={remember ? colors.brandPrimary : colors.muted} />
            <Text style={styles.rememberText}>Beni hatırla</Text>
          </Pressable>
          {!!error && <Text style={styles.error} testID="login-error">{error}</Text>}
          <Button title="Giriş Yap" onPress={submit} loading={busy} testID="login-submit-button" />
        </Animated.View>
      </KeyboardAwareScrollView>
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  root: { flex: 1, backgroundColor: c.surface },
  content: { paddingHorizontal: 24, flexGrow: 1, width: "100%", maxWidth: 480, alignSelf: "center" },
  header: { alignItems: "center" },
  logo: { width: 180, height: 180 },
  sub: { fontSize: 16, color: c.muted, marginTop: 16, textAlign: "center" },
  form: { marginTop: 32 },
  rememberRow: { flexDirection: "row", alignItems: "center", gap: 10, minHeight: 44, marginBottom: 12, alignSelf: "flex-start" },
  rememberText: { fontSize: 15, color: c.onSurface, fontWeight: "600" },
  error: { color: c.error, marginBottom: 12, fontSize: 14, fontWeight: "600" },
}));
