import { useCallback, useEffect, useMemo, useState } from 'react'
import { useFocusEffect, useNavigation } from '@react-navigation/native'
import { Ionicons, MaterialCommunityIcons } from '@expo/vector-icons'
import { StatusBar } from 'expo-status-bar'
import { SafeAreaView } from 'react-native-safe-area-context'
import { ActivityIndicator, Alert, KeyboardAvoidingView, Linking, Modal, Platform, Pressable, ScrollView, StyleSheet, Switch, Text, TextInput, View } from 'react-native'
import { getPrivacyPolicyUrl } from '../config/publicLinks'
import EmptyState from '../components/EmptyState'
import FuelDataStatusBanner from '../components/FuelDataStatusBanner'
import NotificationSettingsRow from '../components/NotificationSettingsRow'
import ScreenHeader from '../components/ScreenHeader'
import { useToast } from '../components/ToastProvider'
import { fuelSelectorChipStyles } from '../styles/fuelSelectorChipStyles'
import { colors, fuelAlertIconStyle, layout, shadows, switchThumbColor, switchTrackColors } from '../theme'
import { useFuelData } from '../hooks/useFuelData'
import { fuelTabs } from '../services/fuelData'
import {
  cancelWeeklySummaryNotification,
  defaultNotificationSettings,
  getNotificationPermissionStatus,
  loadNotificationSettings,
  requestNotificationAccess,
  saveAndSyncNotificationSettings,
  scheduleWeeklySummaryNotification,
} from '../services/notifications'
import {
  addCustomAlert,
  alertConditions,
  defaultAlerts,
  deleteCustomAlert,
  loadCustomAlerts,
  toggleCustomAlert,
} from '../services/customAlerts'
import { loadFavoriteCities } from '../services/favoriteCities'
import { loadShowMarketNote, saveShowMarketNote } from '../services/uiPreferences'
import { logError } from '../utils/logger'

const fuelChips = ['Benzin', 'Motorin', 'LPG']

function getPermissionCopy(permission) {
  if (permission.granted) {
    if (permission.tokenError) {
      return {
        badge: 'Yerel Aktif',
        icon: 'bell-check-outline',
        title: 'Cihaz Bildirimleri Aktif',
        desc: 'Özel fiyat alarmlarınız ve haftalık özetler cihazınızda anlık çalışır.',
        tone: 'active',
      }
    }

    return {
      badge: 'Aktif',
      icon: 'bell-check-outline',
      title: 'Bildirim izni açık',
      desc: 'Bildirimler açık.',
      tone: 'active',
    }
  }

  if (permission.tokenError) {
    return {
      badge: 'Kontrol gerekli',
      icon: 'alert-circle-outline',
      title: 'Bildirim bağlantısı kurulamadı',
      desc: 'İnternetini kontrol edip tekrar dene.',
      tone: 'blocked',
    }
  }

  if (permission.canAskAgain === false) {
    return {
      badge: 'Kapalı',
      icon: 'bell-off-outline',
      title: 'Telefon izni kapalı',
      desc: 'Bildirimleri açmak için cihaz ayarlarından izin vermek gerekiyor.',
      tone: 'blocked',
    }
  }

  return {
    badge: 'Bekliyor',
    icon: 'bell-plus-outline',
    title: 'Bildirim izni bekliyor',
    desc: 'Açık ayarlardan biri seçildiğinde izin isteyeceğiz.',
    tone: 'pending',
  }
}

function formatToken(token) {
  if (!token) {
    return 'Token yok'
  }

  return `${token.slice(0, 18)}...${token.slice(-6)}`
}

export default function Bildirimler() {
  const navigation = useNavigation()
  const toast = useToast()
  const { data } = useFuelData()
  const [settings, setSettings] = useState(defaultNotificationSettings)
  const [customAlerts, setCustomAlerts] = useState(defaultAlerts)
  const [newAlertModalOpen, setNewAlertModalOpen] = useState(false)

  // New Custom Alert Form State
  const [alertCity, setAlertCity] = useState('İstanbul')
  const [alertFuelKey, setAlertFuelKey] = useState('benzin95')
  const [alertCondition, setAlertCondition] = useState('below_price')
  const [alertTargetValue, setAlertTargetValue] = useState('70')

  const [permission, setPermission] = useState({
    canAskAgain: true,
    expoPushToken: null,
    granted: false,
    status: 'undetermined',
    tokenError: null,
  })
  const [favoriteCities, setFavoriteCities] = useState([])
  const [favoritesLoaded, setFavoritesLoaded] = useState(false)
  const [loading, setLoading] = useState(true)
  const [permissionBusy, setPermissionBusy] = useState(false)
  const [showMarketNote, setShowMarketNote] = useState(true)
  const privacyPolicyUrl = getPrivacyPolicyUrl()
  const registrationMeta = useMemo(
    () => ({
      trackedCities: favoriteCities,
      trackedFuels: fuelChips,
    }),
    [favoriteCities.join('|')],
  )
  const permissionCopy = getPermissionCopy(permission)

  useFocusEffect(
    useCallback(() => {
      let active = true
      loadFavoriteCities()
        .then((cities) => {
          if (active) {
            setFavoriteCities(cities)
            setFavoritesLoaded(true)
          }
        })
        .catch((error) => {
          logError('notifications.loadFavorites', error)
          if (active) {
            setFavoritesLoaded(true)
          }
        })
      loadShowMarketNote()
        .then((enabled) => {
          if (active) {
            setShowMarketNote(enabled)
          }
        })
        .catch((error) => logError('notifications.loadMarketNote', error))
      return () => {
        active = false
      }
    }, []),
  )

  useEffect(() => {
    loadCustomAlerts()
      .then((alerts) => setCustomAlerts(alerts))
      .catch((error) => logError('notifications.loadCustomAlerts', error))
  }, [])

  useEffect(() => {
    if (!favoritesLoaded) {
      return undefined
    }

    let isMounted = true

    loadNotificationSettings()
      .then(async (storedSettings) => {
        const currentPermission = await getNotificationPermissionStatus(storedSettings, registrationMeta)

        if (!isMounted) {
          return
        }

        setSettings(storedSettings)
        setPermission(currentPermission)
        setLoading(false)
      })
      .catch((error) => {
        logError('notifications.loadSettings', error)
        if (isMounted) {
          setLoading(false)
        }
      })

    return () => {
      isMounted = false
    }
  }, [favoritesLoaded, registrationMeta])

  const notificationRows = useMemo(
    () => [
      {
        desc: 'Zam veya indirim gerçekleştiğinde anında haber verir.',
        icon: 'swap-vertical',
        key: 'priceChangeAlerts',
        title: 'Zam / indirim bildirimleri',
        value: settings.priceChangeAlerts !== false,
      },
      {
        desc: 'Önemli fiyat hareketlerinde anlık uyarı.',
        icon: 'bell-ring-outline',
        key: 'dailyAlerts',
        title: 'Günlük fiyat uyarıları',
        value: settings.dailyAlerts,
      },
      {
        desc: 'Takip edilen iller için ayrı bildirim.',
        icon: 'map-marker-radius-outline',
        key: 'cityAlerts',
        title: 'İl bazlı uyarılar',
        value: settings.cityAlerts,
      },
      {
        desc: 'Haftalık kısa fiyat özeti.',
        icon: 'email-newsletter',
        key: 'weeklySummary',
        title: 'Haftalık özet',
        value: settings.weeklySummary,
      },
    ],
    [settings],
  )

  async function retryNotificationConnection() {
    setPermissionBusy(true)

    try {
      const currentPermission = await getNotificationPermissionStatus(settings, registrationMeta)
      setPermission(currentPermission)

      if (currentPermission.tokenError) {
        const registration = await saveAndSyncNotificationSettings(
          settings,
          currentPermission.expoPushToken,
          registrationMeta,
        )

        if (registration.error) {
          setPermission((current) => ({
            ...current,
            tokenError: registration.error,
          }))
        } else {
          setPermission((current) => ({
            ...current,
            tokenError: null,
          }))
        }
      }
    } catch (error) {
      logError('notifications.retryConnection', error)
    } finally {
      setPermissionBusy(false)
    }
  }

  async function ensureNotificationAccess() {
    setPermissionBusy(true)

    const nextPermission = await requestNotificationAccess(settings, registrationMeta)

    setPermission(nextPermission)
    setPermissionBusy(false)

    if (!nextPermission.granted) {
      if (nextPermission.canAskAgain === false) {
        Alert.alert(
          'Bildirim izni kapalı',
          'Telefon ayarlarından Yakıt Radar bildirimlerine izin vermen gerekiyor.',
          [
            { text: 'Vazgeç', style: 'cancel' },
            { text: 'Ayarları aç', onPress: () => Linking.openSettings().catch(() => {}) },
          ],
        )
      } else {
        Alert.alert('Bildirim izni kapalı', 'İzin verilmedi. Dilersen Bildirimler ekranından tekrar deneyebilirsin.')
      }
      return false
    }

    return true
  }

  async function updateSetting(key, value) {
    if (value && key !== 'quietHours') {
      const allowed = await ensureNotificationAccess()

      if (!allowed) {
        return
      }
    }

    const nextSettings = {
      ...settings,
      [key]: value,
    }

    setSettings(nextSettings)
    const registration = await saveAndSyncNotificationSettings(nextSettings, permission.expoPushToken, registrationMeta)

    if (key === 'weeklySummary') {
      if (value) {
        scheduleWeeklySummaryNotification(data.prices).catch((error) => logError('notifications.weeklySummary', error))
      } else {
        cancelWeeklySummaryNotification().catch((error) => logError('notifications.cancelWeeklySummary', error))
      }
    }

    if (registration.error) {
      setPermission((current) => ({
        ...current,
        tokenError: registration.error,
      }))
    }
  }

  async function handleCreateCustomAlert() {
    if (alertCondition !== 'news_hike') {
      const parsedTarget = Number.parseFloat(String(alertTargetValue ?? '').trim().replace(',', '.'))
      if (!Number.isFinite(parsedTarget) || parsedTarget <= 0) {
        Alert.alert('Geçersiz eşik', 'Lütfen 0’dan büyük geçerli bir TL tutarı girin.')
        return
      }
    }

    const allowed = await ensureNotificationAccess()
    if (!allowed) {
      return
    }

    const selectedFuelMeta = fuelTabs.find((f) => f.key === alertFuelKey) ?? fuelTabs[0]

    const updatedAlerts = await addCustomAlert({
      city: alertCity,
      condition: alertCondition,
      fuelKey: alertFuelKey,
      fuelTitle: selectedFuelMeta.title,
      targetValue: alertTargetValue.trim(),
    })

    setCustomAlerts(updatedAlerts)
    setNewAlertModalOpen(false)
    toast.success(`${alertCity} ${selectedFuelMeta.title} alarmı eklendi.`)
  }

  async function handleToggleAlert(id) {
    const target = customAlerts.find((item) => item.id === id)
    if (target && !target.isEnabled) {
      const allowed = await ensureNotificationAccess()
      if (!allowed) {
        return
      }
    }
    const updated = await toggleCustomAlert(id)
    setCustomAlerts(updated)
  }

  async function handleDeleteAlert(id) {
    Alert.alert('Alarmı Sil', 'Bu özel bildirim alarmını silmek istediğinize emin misiniz?', [
      { text: 'Vazgeç', style: 'cancel' },
      {
        text: 'Sil',
        style: 'destructive',
        onPress: async () => {
          const updated = await deleteCustomAlert(id)
          setCustomAlerts(updated)
          toast.success('Alarm silindi.')
        },
      },
    ])
  }

  return (
    <SafeAreaView style={styles.safeArea} edges={['top', 'bottom']}>
      <StatusBar style="light" />
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <ScreenHeader showRefresh title="Bildirimler" />

        <FuelDataStatusBanner />

        <Text style={styles.sectionHeading}>Durum</Text>
        <View style={styles.summaryCard}>
          <View style={styles.summaryIcon}>
            <Ionicons name={permission.granted ? 'notifications-outline' : 'notifications-off-outline'} size={22} color={colors.muted} />
          </View>
          <View style={styles.summaryText}>
            <Text style={styles.summaryTitle}>{permissionCopy.title}</Text>
            <Text style={styles.summaryDesc}>{loading ? 'Durum kontrol ediliyor.' : permissionCopy.desc}</Text>
            {__DEV__ && permission.granted && !permission.tokenError ? (
              <Text style={styles.tokenText}>Expo token: {formatToken(permission.expoPushToken)}</Text>
            ) : null}
          </View>
        </View>

        {permission.tokenError ? (
          <View style={styles.errorCard}>
            <MaterialCommunityIcons name="information-outline" size={18} color={colors.danger} />
            <View style={styles.errorCardCopy}>
              <Text style={styles.errorTitle}>Bildirim bağlantısı kurulamadı</Text>
              <Text style={styles.errorText}>İnternetini kontrol edip tekrar dene.</Text>
              <Pressable
                accessibilityRole="button"
                disabled={permissionBusy}
                onPress={retryNotificationConnection}
                style={({ pressed }) => [styles.errorRetry, pressed && styles.pressed]}
              >
                <Text style={styles.errorRetryText}>{permissionBusy ? '…' : 'Tekrar dene'}</Text>
              </Pressable>
            </View>
          </View>
        ) : null}

        <Text style={styles.sectionHeading}>Fiyat alarmları</Text>
        <View style={styles.panel}>
          <Text style={styles.panelIntro}>Hedef eşiklere ulaşıldığında anında bildirim alırsınız.</Text>

          {customAlerts.length === 0 ? (
            <EmptyState
              compact
              icon="bell-plus-outline"
              message="Şehir ve yakıt seçerek hedef fiyat alarmı oluştur."
              title="Henüz fiyat alarmın yok"
              variant="empty"
            />
          ) : null}

          {customAlerts.map((alertItem) => {
            const condMeta = alertConditions.find((c) => c.id === alertItem.condition) ?? alertConditions[0]
            const isMotorin = alertItem.fuelKey === 'motorin'
            const isLpg = alertItem.fuelKey === 'lpg'
            const fuelIcon = isMotorin ? 'truck-outline' : isLpg ? 'fire' : 'gas-station'
            const fuelIconStyle = fuelAlertIconStyle(alertItem.fuelKey)

            return (
              <View key={alertItem.id} style={styles.customAlertRow}>
                <View style={[styles.customAlertIconBox, { backgroundColor: fuelIconStyle.backgroundColor }]}>
                  <MaterialCommunityIcons name={fuelIcon} size={18} color={fuelIconStyle.color} />
                </View>
                <View style={styles.customAlertInfo}>
                  <Text style={styles.customAlertTitle}>{alertItem.city} · {alertItem.fuelTitle}</Text>
                  <View style={styles.customAlertDescRow}>
                    <MaterialCommunityIcons name={condMeta.icon} size={13} color={fuelIconStyle.color} />
                    <Text style={styles.customAlertDesc}>
                      {alertItem.condition === 'news_hike'
                        ? 'Zam haberi tespit edince uyar'
                        : alertItem.condition === 'below_price'
                          ? `Fiyat ${alertItem.targetValue} TL altına düşünce uyar`
                          : `Fiyat ${alertItem.targetValue} TL aşınca uyar`}
                    </Text>
                  </View>
                </View>
                <View style={styles.customAlertActions}>
                  <Switch
                    ios_backgroundColor={colors.switchTrackOff}
                    onValueChange={() => handleToggleAlert(alertItem.id)}
                    thumbColor={Platform.OS === 'android' ? switchThumbColor(alertItem.isEnabled) : undefined}
                    trackColor={switchTrackColors}
                    value={alertItem.isEnabled}
                  />
                  <Pressable
                    accessibilityLabel={`${alertItem.city} ${alertItem.fuelTitle} alarmını sil`}
                    accessibilityRole="button"
                    hitSlop={8}
                    onPress={() => handleDeleteAlert(alertItem.id)}
                    style={styles.deleteAlertBtn}
                  >
                    <MaterialCommunityIcons name="trash-can-outline" size={18} color={colors.danger} />
                  </Pressable>
                </View>
              </View>
            )
          })}

          <Pressable onPress={() => setNewAlertModalOpen(true)} style={({ pressed }) => [styles.fullWidthAddAlertBtn, pressed && styles.pressed]}>
            <MaterialCommunityIcons name="bell-plus-outline" size={18} color={colors.bg} />
            <Text style={styles.fullWidthAddAlertBtnText}>+ Yeni Fiyat Alarmı Oluştur</Text>
          </Pressable>
        </View>

        <Text style={styles.sectionHeading}>Görünüm ve uyarılar</Text>
        <View style={styles.panel}>
          <Pressable
            accessibilityRole="button"
            onPress={() => navigation.navigate('Ana Sayfa')}
            style={({ pressed }) => [styles.row, styles.rowFirst, styles.linkRow, pressed && styles.pressed]}
          >
            <View style={styles.rowIcon}>
              <Ionicons name="location-outline" size={18} color={colors.accent} />
            </View>
            <View style={styles.rowCopy}>
              <Text style={styles.rowTitle}>Takip edilen iller</Text>
              <Text style={styles.rowDesc}>
                {favoriteCities.length ? favoriteCities.join(', ') : 'Ana sayfadan şehir ekleyebilirsin'}
              </Text>
            </View>
            <Ionicons name="chevron-forward" size={20} color={colors.mutedSoft} />
          </Pressable>

          <NotificationSettingsRow
            description="Ana sayfada beklenen pompa değişim kutularını gösterir."
            icon={<Ionicons name="pulse-outline" size={18} color={colors.muted} />}
            onValueChange={async (value) => {
              setShowMarketNote(value)
              await saveShowMarketNote(value)
            }}
            title="Beklenen değişimi göster"
            value={showMarketNote}
          />

          {notificationRows.map((row) => (
            <NotificationSettingsRow
              key={row.key}
              description={row.desc}
              disabled={permissionBusy}
              icon={<MaterialCommunityIcons name={row.icon} size={18} color={colors.accent} />}
              onValueChange={(value) => updateSetting(row.key, value)}
              title={row.title}
              value={row.value}
            />
          ))}

          <NotificationSettingsRow
            description="Kritik olmayan bildirimleri 22:00–08:00 arasında duraklatır."
            icon={<MaterialCommunityIcons name="weather-night" size={18} color={colors.muted} />}
            onValueChange={(value) => updateSetting('quietHours', value)}
            title="Sessiz saatler"
            value={settings.quietHours}
          />

          {settings.quietHours ? (
            <View style={styles.timeRow}>
              <View style={styles.timeChip}>
                <MaterialCommunityIcons name="weather-night" size={15} color={colors.accent} />
                <Text style={styles.timeText}>22:00</Text>
              </View>
              <View style={styles.timeLine} />
              <View style={styles.timeChip}>
                <MaterialCommunityIcons name="white-balance-sunny" size={15} color={colors.accent} />
                <Text style={styles.timeText}>08:00</Text>
              </View>
            </View>
          ) : null}
        </View>

        <Pressable
          accessibilityRole="button"
          onPress={() => navigation.navigate('Hakkında')}
          style={({ pressed }) => [styles.aboutLink, pressed && styles.pressedLink]}
        >
          <Ionicons color={colors.muted} name="information-circle-outline" size={18} />
          <Text style={styles.aboutLinkText}>Hakkında ve feragat</Text>
          <Ionicons color={colors.muted} name="chevron-forward" size={18} />
        </Pressable>

        {privacyPolicyUrl ? (
          <View style={styles.panel}>
            <Pressable
              accessibilityRole="link"
              onPress={() => Linking.openURL(privacyPolicyUrl).catch(() => {})}
              style={({ pressed }) => [styles.row, styles.rowFirst, styles.linkRow, pressed && styles.pressed]}
            >
              <View style={styles.rowIcon}>
                <Ionicons name="document-text-outline" size={18} color={colors.muted} />
              </View>
              <View style={styles.rowCopy}>
                <Text style={styles.rowTitle}>Gizlilik Politikası</Text>
                <Text style={styles.rowDesc}>Veri işleme ve haklarınız hakkında bilgi.</Text>
              </View>
              <Ionicons name="chevron-forward" size={20} color={colors.mutedSoft} />
            </Pressable>
          </View>
        ) : null}

      </ScrollView>

      {/* Yeni Fiyat Alarmı Ekle Modalı */}
      <Modal animationType="slide" visible={newAlertModalOpen} transparent onRequestClose={() => setNewAlertModalOpen(false)}>
        <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={styles.modalBackdrop}>
          <Pressable style={StyleSheet.absoluteFill} onPress={() => setNewAlertModalOpen(false)} />
          <View style={styles.modalSheet}>
            <View style={styles.modalHeader}>
              <View style={styles.modalTitleGroup}>
                <MaterialCommunityIcons name="bell-plus" size={22} color={colors.accent} />
                <Text style={styles.modalTitle}>Yeni Fiyat Alarmı Ekle</Text>
              </View>
              <Pressable accessibilityLabel="Kapat" onPress={() => setNewAlertModalOpen(false)} style={styles.closeButton}>
                <MaterialCommunityIcons name="close" size={20} color={colors.text} />
              </Pressable>
            </View>

            <ScrollView keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
              <Text style={styles.fieldLabel}>Şehir</Text>
              <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipRowContainer}>
                {['Tüm Şehirler', ...data.prices.map((p) => p.city)].map((cityName) => {
                  const isSelected = alertCity === cityName
                  return (
                    <Pressable key={cityName} onPress={() => setAlertCity(cityName)} style={[styles.selectChip, isSelected && styles.selectChipActive]}>
                      <Text style={[styles.selectChipText, isSelected && styles.selectChipTextActive]}>{cityName}</Text>
                    </Pressable>
                  )
                })}
              </ScrollView>

              <Text style={styles.fieldLabel}>Yakıt Türü</Text>
              <View style={[fuelSelectorChipStyles.fuelRow, styles.fuelSelectorRow]}>
                {fuelTabs.map((fuel) => {
                  const selected = fuel.key === alertFuelKey
                  return (
                    <Pressable
                      key={fuel.key}
                      accessibilityRole="button"
                      accessibilityState={{ selected }}
                      onPress={() => setAlertFuelKey(fuel.key)}
                      style={({ pressed }) => [
                        fuelSelectorChipStyles.fuelChip,
                        selected && fuelSelectorChipStyles.fuelChipActive,
                        selected && pressed && fuelSelectorChipStyles.fuelChipPressed,
                        pressed && styles.pressed,
                      ]}
                    >
                      <MaterialCommunityIcons
                        name={fuel.icon}
                        size={15}
                        color={selected ? colors.onAccent : colors.muted}
                      />
                      <Text
                        style={[
                          fuelSelectorChipStyles.fuelChipText,
                          selected && fuelSelectorChipStyles.fuelChipTextActive,
                        ]}
                      >
                        {fuel.label}
                      </Text>
                    </Pressable>
                  )
                })}
              </View>

              <Text style={styles.fieldLabel}>Alarm Koşulu</Text>
              {alertConditions.map((cond) => {
                const isSelected = alertCondition === cond.id
                return (
                  <Pressable key={cond.id} onPress={() => setAlertCondition(cond.id)} style={[styles.condCard, isSelected && styles.condCardActive]}>
                    <MaterialCommunityIcons name={cond.icon} size={18} color={isSelected ? colors.accent : colors.mutedSoft} />
                    <View style={styles.condCardCopy}>
                      <Text style={[styles.condCardTitle, isSelected && styles.condCardTitleActive]}>{cond.label}</Text>
                      <Text style={styles.condCardDesc}>{cond.desc}</Text>
                    </View>
                  </Pressable>
                )
              })}

              {alertCondition !== 'news_hike' ? (
                <View style={{ marginTop: 14 }}>
                  <Text style={styles.fieldLabel}>Hedef Fiyat Eşiği (TL)</Text>
                  <View style={styles.inputShell}>
                    <TextInput value={alertTargetValue} onChangeText={setAlertTargetValue} keyboardType="decimal-pad" placeholder="70.00" placeholderTextColor={colors.muted} style={styles.input} />
                    <Text style={styles.unit}>TL</Text>
                  </View>
                </View>
              ) : null}

              <Pressable onPress={handleCreateCustomAlert} style={({ pressed }) => [styles.saveAlertButton, pressed && styles.pressed]}>
                <MaterialCommunityIcons name="check-circle-outline" size={19} color={colors.bg} />
                <Text style={styles.saveAlertButtonText}>Alarmı Kur</Text>
              </Pressable>
            </ScrollView>
          </View>
        </KeyboardAvoidingView>
      </Modal>
    </SafeAreaView>
  )
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: colors.bg,
  },
  content: {
    alignSelf: 'center',
    backgroundColor: colors.bg,
    maxWidth: layout.contentMaxWidth,
    paddingHorizontal: 16,
    paddingTop: 8,
    paddingBottom: 96,
    width: '100%',
  },
  header: {
    alignItems: 'center',
    backgroundColor: colors.bg,
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginHorizontal: -16,
    marginTop: -8,
    marginBottom: 14,
    paddingHorizontal: 16,
    paddingVertical: 12,
  },
  headerMark: {
    alignItems: 'center',
    backgroundColor: colors.bgSoft,
    borderColor: colors.border,
    borderRadius: 8,
    borderWidth: 1,
    height: 34,
    justifyContent: 'center',
    width: 34,
  },
  brandRow: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  brandMain: {
    color: colors.white,
    fontSize: 18,
    fontWeight: '900',
    letterSpacing: 0.5,
  },
  brandAccent: {
    color: colors.accent,
    fontSize: 18,
    fontWeight: '900',
    letterSpacing: 0.5,
  },
  titleRow: {
    alignItems: 'flex-start',
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 16,
  },
  titleCopy: {
    flex: 1,
    paddingRight: 12,
  },
  title: {
    color: colors.text,
    fontSize: 24,
    fontWeight: '900',
  },
  subtitle: {
    color: colors.muted,
    fontSize: 13,
    fontWeight: '700',
    marginTop: 5,
  },
  statusBadge: {
    alignItems: 'center',
    borderRadius: 8,
    borderWidth: 1,
    flexDirection: 'row',
    paddingHorizontal: 10,
    paddingVertical: 7,
  },
  activeBadge: {
    backgroundColor: colors.accentDark,
    borderColor: colors.accent,
  },
  pendingBadge: {
    backgroundColor: colors.bgSoft,
    borderColor: colors.border,
  },
  blockedBadge: {
    backgroundColor: colors.dangerDark,
    borderColor: colors.danger,
  },
  statusDot: {
    borderRadius: 999,
    height: 7,
    marginRight: 6,
    width: 7,
  },
  activeDot: {
    backgroundColor: colors.accent,
  },
  pendingDot: {
    backgroundColor: colors.warning,
  },
  blockedDot: {
    backgroundColor: colors.danger,
  },
  statusBadgeText: {
    fontSize: 11,
    fontWeight: '900',
  },
  activeText: {
    color: colors.accent,
  },
  pendingText: {
    color: colors.warning,
  },
  blockedText: {
    color: colors.danger,
  },
  summaryCard: {
    alignItems: 'center',
    backgroundColor: colors.surface,
    borderColor: colors.border,
    borderRadius: 8,
    borderWidth: 1,
    flexDirection: 'row',
    marginBottom: 12,
    padding: 14,
    ...shadows.card,
  },
  summaryIcon: {
    alignItems: 'center',
    backgroundColor: colors.bgSoft,
    borderRadius: 8,
    height: 42,
    justifyContent: 'center',
    marginRight: 12,
    width: 42,
  },
  summaryText: {
    flex: 1,
  },
  summaryTitle: {
    color: colors.text,
    fontSize: 15,
    fontWeight: '900',
  },
  summaryDesc: {
    color: colors.mutedSoft,
    fontSize: 12,
    fontWeight: '700',
    marginTop: 4,
  },
  tokenText: {
    color: colors.info,
    fontSize: 11,
    fontWeight: '800',
    marginTop: 5,
  },
  errorCard: {
    alignItems: 'flex-start',
    backgroundColor: colors.dangerDark,
    borderColor: colors.danger,
    borderRadius: 8,
    borderWidth: 1,
    flexDirection: 'row',
    marginBottom: 12,
    padding: 12,
  },
  errorCardCopy: {
    flex: 1,
    gap: 4,
    marginLeft: 8,
  },
  errorTitle: {
    color: colors.text,
    fontSize: 14,
    fontWeight: '600',
  },
  errorText: {
    color: colors.muted,
    fontSize: 13,
    lineHeight: 18,
  },
  errorRetry: {
    alignSelf: 'flex-start',
    marginTop: 4,
    minHeight: 44,
    justifyContent: 'center',
    paddingVertical: 4,
  },
  errorRetryText: {
    color: colors.accent,
    fontSize: 13,
    fontWeight: '600',
  },
  sectionHeading: {
    color: colors.mutedSoft,
    fontSize: 11,
    fontWeight: '700',
    letterSpacing: 0.6,
    marginBottom: 8,
    marginTop: 8,
    textTransform: 'uppercase',
  },
  panelIntro: {
    color: colors.mutedSoft,
    fontSize: 12,
    fontWeight: '600',
    lineHeight: 17,
    marginBottom: 4,
  },
  aboutLink: {
    alignItems: 'center',
    borderColor: colors.border,
    borderRadius: 10,
    borderWidth: 1,
    flexDirection: 'row',
    gap: 8,
    marginTop: 16,
    minHeight: 48,
    paddingHorizontal: 14,
  },
  aboutLinkText: {
    color: colors.text,
    flex: 1,
    fontSize: 14,
    fontWeight: '700',
  },
  pressedLink: {
    opacity: 0.85,
  },
  actionRow: {
    flexDirection: 'row',
    gap: 10,
    marginBottom: 2,
  },
  actionButton: {
    alignItems: 'center',
    backgroundColor: colors.accent,
    borderRadius: 8,
    flex: 1,
    flexDirection: 'row',
    justifyContent: 'center',
    minHeight: 44,
    paddingHorizontal: 12,
  },
  actionButtonText: {
    color: colors.bg,
    fontSize: 12,
    fontWeight: '900',
    marginLeft: 7,
  },
  ghostButton: {
    alignItems: 'center',
    backgroundColor: colors.bgSoft,
    borderColor: colors.border,
    borderRadius: 8,
    borderWidth: 1,
    flex: 1,
    flexDirection: 'row',
    justifyContent: 'center',
    minHeight: 44,
    paddingHorizontal: 12,
  },
  ghostButtonText: {
    color: colors.accent,
    fontSize: 12,
    fontWeight: '900',
    marginLeft: 7,
  },
  disabled: {
    opacity: 0.55,
  },
  pressed: {
    opacity: 0.74,
  },
  panel: {
    backgroundColor: colors.surface,
    borderColor: colors.border,
    borderRadius: 8,
    borderWidth: 1,
    marginTop: 12,
    padding: 14,
    ...shadows.soft,
  },
  panelTop: {
    alignItems: 'center',
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  panelTitle: {
    color: colors.white,
    fontSize: 14,
    fontWeight: '900',
  },
  panelSubtitle: {
    color: colors.muted,
    fontSize: 11,
    fontWeight: '700',
    marginTop: 4,
  },
  row: {
    alignItems: 'center',
    borderTopColor: colors.border,
    borderTopWidth: 1,
    flexDirection: 'row',
    paddingTop: 13,
    paddingBottom: 13,
  },
  rowFirst: {
    marginTop: 8,
  },
  linkRow: {
    paddingRight: 2,
  },
  rowIcon: {
    alignItems: 'center',
    backgroundColor: colors.bgSoft,
    borderRadius: 8,
    height: 36,
    justifyContent: 'center',
    marginRight: 10,
    width: 36,
  },
  rowCopy: {
    flex: 1,
    paddingRight: 12,
  },
  rowTitle: {
    color: colors.text,
    fontSize: 14,
    fontWeight: '900',
  },
  rowDesc: {
    color: colors.mutedSoft,
    fontSize: 11,
    fontWeight: '700',
    marginTop: 4,
  },
  timeRow: {
    alignItems: 'center',
    flexDirection: 'row',
    marginTop: 16,
  },
  timeChip: {
    alignItems: 'center',
    backgroundColor: colors.bgSoft,
    borderColor: colors.border,
    borderRadius: 8,
    borderWidth: 1,
    flexDirection: 'row',
    paddingHorizontal: 12,
    paddingVertical: 10,
  },
  timeText: {
    color: colors.text,
    fontSize: 13,
    fontWeight: '900',
    marginLeft: 6,
  },
  timeLine: {
    backgroundColor: colors.border,
    flex: 1,
    height: 1,
    marginHorizontal: 10,
  },
  groupLabel: {
    color: colors.muted,
    fontSize: 11,
    fontWeight: '900',
    marginTop: 14,
    textTransform: 'uppercase',
  },
  chipRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    marginTop: 8,
  },
  chip: {
    backgroundColor: colors.accentDark,
    borderColor: colors.accent,
    borderRadius: 8,
    borderWidth: 1,
    marginRight: 8,
    marginBottom: 8,
    paddingHorizontal: 10,
    paddingVertical: 7,
  },
  chipText: {
    color: colors.accent,
    fontSize: 12,
    fontWeight: '900',
  },
  chipMuted: {
    alignItems: 'center',
    backgroundColor: colors.bgSoft,
    borderColor: colors.border,
    borderRadius: 8,
    borderWidth: 1,
    flexDirection: 'row',
    marginRight: 8,
    marginBottom: 8,
    paddingHorizontal: 10,
    paddingVertical: 7,
  },
  chipMutedText: {
    color: colors.mutedSoft,
    fontSize: 12,
    fontWeight: '900',
    marginLeft: 5,
  },
  infoCard: {
    alignItems: 'flex-start',
    backgroundColor: colors.bgSoft,
    borderColor: colors.border,
    borderRadius: 8,
    borderWidth: 1,
    flexDirection: 'row',
    marginTop: 12,
    padding: 12,
  },
  infoText: {
    color: colors.mutedSoft,
    flex: 1,
    fontSize: 11,
    fontWeight: '700',
    lineHeight: 16,
    marginLeft: 8,
  },
  panelHeaderRow: {
    marginBottom: 12,
  },
  panelHeaderCopy: {
    flex: 1,
  },
  fullWidthAddAlertBtn: {
    backgroundColor: colors.accent,
    borderRadius: 8,
    minHeight: 44,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    marginTop: 14,
    ...shadows.soft,
  },
  fullWidthAddAlertBtnText: {
    color: colors.bg,
    fontSize: 13,
    fontWeight: '900',
  },
  customAlertRow: {
    alignItems: 'center',
    borderTopColor: colors.border,
    borderTopWidth: 1,
    flexDirection: 'row',
    minHeight: 56,
    paddingVertical: 10,
  },
  customAlertIconBox: {
    width: 36,
    height: 36,
    borderRadius: 8,
    backgroundColor: colors.bgSoft,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: 10,
  },
  customAlertInfo: {
    flex: 1,
    paddingRight: 6,
  },
  customAlertTitle: {
    color: colors.text,
    fontSize: 13,
    fontWeight: '800',
  },
  customAlertDesc: {
    color: colors.mutedSoft,
    flex: 1,
    fontSize: 10,
    fontWeight: '700',
  },
  customAlertDescRow: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 4,
    marginTop: 2,
  },
  customAlertActions: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 4,
    justifyContent: 'flex-end',
    width: 88,
  },
  deleteAlertBtn: {
    padding: 4,
  },
  modalBackdrop: { flex: 1, justifyContent: 'flex-end', backgroundColor: colors.overlay },
  modalSheet: { maxHeight: '88%', backgroundColor: colors.bg, borderTopLeftRadius: 16, borderTopRightRadius: 16, paddingHorizontal: 18, paddingTop: 16, paddingBottom: 24 },
  modalHeader: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 },
  modalTitleGroup: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  modalTitle: { color: colors.text, fontSize: 18, fontWeight: '900' },
  closeButton: { width: 36, height: 36, borderRadius: 8, borderWidth: 1, borderColor: colors.border, alignItems: 'center', justifyContent: 'center' },
  fieldLabel: { color: colors.mutedSoft, fontSize: 12, fontWeight: '700', marginTop: 12, marginBottom: 6 },
  chipRowContainer: { flexDirection: 'row', gap: 8, paddingBottom: 6 },
  selectChip: { paddingHorizontal: 12, paddingVertical: 7, borderRadius: 16, backgroundColor: colors.bgSoft, borderWidth: 1, borderColor: colors.border },
  selectChipActive: { backgroundColor: colors.accent, borderColor: colors.accent },
  selectChipText: { color: colors.text, fontSize: 12, fontWeight: '700' },
  selectChipTextActive: { color: colors.bg },
  fuelSelectorRow: { flexDirection: 'row', gap: 7 },
  condCard: { flexDirection: 'row', alignItems: 'center', padding: 10, borderRadius: 8, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.bgSoft, marginBottom: 8, gap: 10 },
  condCardActive: { borderColor: colors.accent, backgroundColor: colors.surfaceAlt },
  condCardCopy: { flex: 1 },
  condCardTitle: { color: colors.text, fontSize: 13, fontWeight: '800' },
  condCardTitleActive: { color: colors.accent },
  condCardDesc: { color: colors.muted, fontSize: 10, fontWeight: '700', marginTop: 2 },
  inputShell: { height: 44, borderRadius: 7, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.bgSoft, paddingHorizontal: 10, flexDirection: 'row', alignItems: 'center' },
  input: { flex: 1, color: colors.text, fontSize: 14, fontWeight: '700' },
  unit: { color: colors.muted, fontSize: 11, fontWeight: '700' },
  saveAlertButton: { height: 46, borderRadius: 8, backgroundColor: colors.accent, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8, marginTop: 18 },
  saveAlertButtonText: { color: colors.bg, fontSize: 14, fontWeight: '900' },
})
