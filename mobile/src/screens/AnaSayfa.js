import { useCallback, useEffect, useMemo, useState } from 'react'
import { useFocusEffect, useNavigation } from '@react-navigation/native'
import { StatusBar } from 'expo-status-bar'
import { Ionicons } from '@expo/vector-icons'
import { SafeAreaView } from 'react-native-safe-area-context'
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native'
import CityPickerModal from '../components/CityPickerModal'
import BannerAdSlot from '../components/BannerAdSlot'
import ExpectedChangeEmptyNote from '../components/ExpectedChangeEmptyNote'
import ExpectedChangeSection from '../components/ExpectedChangeSection'
import EmptyState from '../components/EmptyState'
import FuelDataStatusBanner from '../components/FuelDataStatusBanner'
import FuelPriceLegalNote from '../components/FuelPriceLegalNote'
import ScreenHeader from '../components/ScreenHeader'
import {
  SkeletonFuelChips,
  SkeletonGroup,
  SkeletonHero,
  SkeletonRows,
} from '../components/SkeletonLoader'
import { fuelSelectorChipStyles } from '../styles/fuelSelectorChipStyles'
import { colors, layout, radii, spacing, typography } from '../theme'
import { useFuelData } from '../hooks/useFuelData'
import { computeNationalAverages, getRealPriceRows } from '../services/fuelData'
import { useNetworkStatus } from '../context/NetworkContext'
import { useDeferredSkeleton } from '../hooks/useDeferredSkeleton'
import { resolveFuelEmptyState, shouldShowFuelDataSkeleton } from '../services/fuelDataViewState'
import {
  addComparisonCity,
  defaultFavoriteCities,
  loadFavoriteCities,
  loadLocationCityMeta,
  maxComparisonCities,
  moveComparisonCity,
  removeComparisonCity,
  setPrimaryCityManual,
} from '../services/favoriteCities'
import {
  enrichExpectedChanges,
  filterVisibleExpectedFuelSignals,
  shouldShowExpectedChangeEmptyNote,
} from '../services/expectedChange'
import { loadShowMarketNote } from '../services/uiPreferences'
import { attachTankSavingsToBoxes } from '../services/expectedChangeSavings'
import { loadVehicleProfile } from '../services/vehicleProfile'
import { formatDecimalTr, formatPerLiterTr } from '../utils/priceFormat'

const FUEL_OPTIONS = [
  { key: 'benzin95', label: 'Benzin', icon: 'car-sport-outline' },
  { key: 'motorin', label: 'Motorin', icon: 'bus-outline' },
  { key: 'lpg', label: 'LPG', icon: 'flame-outline' },
]

export default function AnaSayfa() {
  const navigation = useNavigation()
  const { data, loading, refresh, refreshMarketSignal, refreshing, marketSignalRefreshing } = useFuelData()
  const { isOffline } = useNetworkStatus()
  const [favCities, setFavCities] = useState(defaultFavoriteCities)
  const [fuelKey, setFuelKey] = useState('benzin95')
  const [cityPickerOpen, setCityPickerOpen] = useState(false)
  const [addCityPickerOpen, setAddCityPickerOpen] = useState(false)
  const [comparisonEditMode, setComparisonEditMode] = useState(false)
  const [showMarketNote, setShowMarketNote] = useState(true)
  const [locationMeta, setLocationMeta] = useState(null)
  const [vehicleTankCapacityL, setVehicleTankCapacityL] = useState('')

  const reloadFavorites = useCallback(() => {
    loadFavoriteCities().then(setFavCities)
    loadLocationCityMeta().then(setLocationMeta)
    loadShowMarketNote().then(setShowMarketNote)
    loadVehicleProfile().then((profile) => {
      setVehicleTankCapacityL(profile.tankCapacityL ?? '')
    })
  }, [])

  useEffect(() => {
    reloadFavorites()
  }, [reloadFavorites])

  useFocusEffect(
    useCallback(() => {
      reloadFavorites()
      loadShowMarketNote().then(setShowMarketNote)
    }, [reloadFavorites]),
  )

  async function handleSelectCity(cityName) {
    const next = await setPrimaryCityManual(cityName)
    setFavCities(next)
    setLocationMeta(null)
  }

  async function handleAddComparisonCity(cityName) {
    const next = await addComparisonCity(cityName)
    setFavCities(next)
    setAddCityPickerOpen(false)
  }

  async function handleRemoveComparisonCity(cityName) {
    const next = await removeComparisonCity(cityName)
    setFavCities(next)
  }

  async function handleMoveComparisonCity(cityName, direction) {
    const next = await moveComparisonCity(cityName, direction)
    setFavCities(next)
  }

  const comparisonCityNames = favCities
  const canAddMoreCities = comparisonCityNames.length < maxComparisonCities
  const primaryCityName = comparisonCityNames[0]

  const realPrices = useMemo(() => getRealPriceRows(data.prices), [data.prices])
  const hasRealData = data.hasRealPrices && realPrices.length > 0
  const showSkeleton = useDeferredSkeleton(shouldShowFuelDataSkeleton(loading, hasRealData))
  const emptyState = resolveFuelEmptyState({ loading, fuelData: data, isOffline })
  const heroCityName = favCities[0] ?? 'İstanbul'

  const heroCity = useMemo(() => {
    if (!hasRealData) return null
    return (
      realPrices.find((row) => row.city === heroCityName)
      ?? realPrices.find((row) => row.city === 'İstanbul')
      ?? realPrices[0]
    )
  }, [hasRealData, realPrices, heroCityName])

  const heroPrice = heroCity?.[fuelKey] ?? 0

  const nationalAverage = useMemo(() => {
    const averages = computeNationalAverages(realPrices)
    return averages[fuelKey] ?? 0
  }, [realPrices, fuelKey])

  const favoriteRows = useMemo(() => {
    return favCities.map((cityName) => {
      const row = realPrices.find((item) => item.city === cityName)
      return {
        city: cityName,
        price: row?.[fuelKey] ?? 0,
        isHero: cityName === heroCity?.city,
      }
    })
  }, [realPrices, favCities, fuelKey, heroCity?.city])

  const fuelLabel = FUEL_OPTIONS.find((fuel) => fuel.key === fuelKey)?.label ?? 'Yakıt'

  const expectedChangeBoxes = useMemo(() => {
    const raw = data.marketSignal?.signals ?? data.marketSignal?.expectedFuelSignals
    const visible = filterVisibleExpectedFuelSignals(raw, heroCity)
    if (!visible.length) {
      return []
    }
    const enriched = enrichExpectedChanges(visible, heroCity)
    return attachTankSavingsToBoxes(enriched, vehicleTankCapacityL)
  }, [data.marketSignal?.signals, data.marketSignal?.expectedFuelSignals, heroCity, vehicleTankCapacityL])

  const showExpectedChangeEmptyNote = shouldShowExpectedChangeEmptyNote({
    showMarketNote,
    hasRealData,
    marketSignalLoaded: data.marketSignal != null,
    visibleBoxCount: expectedChangeBoxes.length,
  })

  return (
    <SafeAreaView style={styles.safeArea} edges={['top', 'bottom']}>
      <StatusBar style="light" />
      <ScrollView
        contentContainerStyle={styles.content}
        refreshControl={
          <RefreshControl
            colors={[colors.accent]}
            onRefresh={refresh}
            progressBackgroundColor={colors.surface}
            refreshing={refreshing}
            tintColor={colors.accent}
          />
        }
        showsVerticalScrollIndicator={false}
      >
        <ScreenHeader showRefresh title="Ana Sayfa" />

        <FuelDataStatusBanner />

        {hasRealData ? <FuelPriceLegalNote compact /> : null}

        {showMarketNote && expectedChangeBoxes.length > 0 ? (
          <ExpectedChangeSection
            analysisTime={data.marketSignal?.updatedAt}
            boxes={expectedChangeBoxes}
            onNavigateToVehicle={() => navigation.navigate('Aracım')}
            onRefresh={refreshMarketSignal}
            refreshing={marketSignalRefreshing}
            stale={data.sourceStale}
          />
        ) : null}
        {showExpectedChangeEmptyNote ? <ExpectedChangeEmptyNote /> : null}

        {showSkeleton ? (
          <SkeletonGroup label="Fiyatlar yükleniyor">
            <SkeletonHero />
            <SkeletonFuelChips />
            <SkeletonRows count={5} />
          </SkeletonGroup>
        ) : null}

        {emptyState ? (
          <EmptyState
            actionLabel={emptyState.actionLabel}
            busy={refreshing}
            message={emptyState.message}
            onAction={refresh}
            title={emptyState.title}
            variant={emptyState.variant}
          />
        ) : null}

        {hasRealData ? (
          <>
        <View style={styles.heroBlock}>
          <Text allowFontScaling style={styles.heroEyebrow}>Senin şehrin</Text>
          <Pressable
            accessibilityHint="Şehir listesini aç"
            accessibilityRole="button"
            onPress={() => setCityPickerOpen(true)}
            style={({ pressed }) => [styles.heroCityButton, pressed && styles.pressed]}
          >
            <Text allowFontScaling style={styles.heroCity}>{heroCity?.city ?? 'İstanbul'}</Text>
            <Ionicons color={colors.muted} name="chevron-down" size={22} style={styles.heroCityChevron} />
          </Pressable>
          <View style={styles.heroPriceRow}>
            <Text allowFontScaling style={styles.heroPrice}>{formatDecimalTr(heroPrice)}</Text>
            <Text allowFontScaling style={styles.heroUnit}>₺/L</Text>
          </View>
          <Text allowFontScaling style={styles.heroFuelHint}>{fuelLabel}</Text>
          <Text
            allowFontScaling
            style={[styles.sourceUpdatedText, data.sourceStale && styles.sourceUpdatedStale]}
          >
            {data.sourceUpdatedLabel
              ? `Kaynak güncelleme: ${data.sourceUpdatedLabel}${data.sourceStale ? ' · Bayat veri' : ''}`
              : 'Kaynak güncelleme: —'}
          </Text>
          {locationMeta?.source === 'location' && locationMeta.city === heroCity?.city ? (
            <Pressable
              accessibilityRole="button"
              onPress={() => setCityPickerOpen(true)}
              style={({ pressed }) => [styles.locationNoteRow, pressed && styles.pressed]}
            >
              <Ionicons color={colors.mutedSoft} name="navigate-outline" size={14} />
              <Text allowFontScaling style={styles.locationNoteText}>
                Konumuna göre {locationMeta.city} seçildi ·{' '}
                <Text style={styles.locationNoteAction}>Değiştir</Text>
              </Text>
            </Pressable>
          ) : null}
        </View>

        <View style={[fuelSelectorChipStyles.fuelRow, styles.fuelSelector]}>
          {FUEL_OPTIONS.map((fuel) => {
            const active = fuel.key === fuelKey
            return (
              <Pressable
                key={fuel.key}
                accessibilityRole="button"
                accessibilityState={{ selected: active }}
                onPress={() => setFuelKey(fuel.key)}
                style={({ pressed }) => [
                  fuelSelectorChipStyles.fuelChip,
                  active && fuelSelectorChipStyles.fuelChipActive,
                  active && pressed && fuelSelectorChipStyles.fuelChipPressed,
                  pressed && styles.pressed,
                ]}
              >
                <Ionicons
                  name={fuel.icon}
                  size={18}
                  color={active ? colors.onAccent : colors.muted}
                />
                <Text
                  allowFontScaling
                  style={[fuelSelectorChipStyles.fuelChipText, active && fuelSelectorChipStyles.fuelChipTextActive]}
                >
                  {fuel.label}
                </Text>
              </Pressable>
            )
          })}
        </View>

        <BannerAdSlot style={styles.bannerSlot} />

        <View style={styles.section}>
          <View style={styles.sectionHeaderRow}>
            <View style={styles.sectionLabelRow}>
              <Text style={styles.sectionLabel}>Karşılaştırma</Text>
              {data.sourceStale ? (
                <View style={styles.staleBadge}>
                  <Text style={styles.staleBadgeText}>Bayat veri</Text>
                </View>
              ) : null}
            </View>
            <Pressable
              accessibilityRole="button"
              onPress={() => setComparisonEditMode((value) => !value)}
              style={({ pressed }) => [styles.editButton, pressed && styles.pressed]}
            >
              <Text style={styles.editButtonText}>{comparisonEditMode ? 'Bitti' : 'Düzenle'}</Text>
            </Pressable>
          </View>
          <View style={styles.listBlock}>
            <View style={styles.listRow}>
              <Text style={styles.listTitle}>81 il ortalaması</Text>
              <Text style={styles.listPrice}>
                {hasRealData ? formatPerLiterTr(nationalAverage) : 'Veri yok'}
              </Text>
            </View>
            {favoriteRows.map((row, index) => {
              const isPrimary = row.city === primaryCityName
              const canMoveUp = comparisonEditMode && !isPrimary && index > 1
              const canMoveDown = comparisonEditMode && !isPrimary && index < favoriteRows.length - 1

              return (
                <View key={row.city} style={[styles.listRow, styles.listRowBorder]}>
                  {comparisonEditMode ? (
                    <View style={styles.editControls}>
                      {!isPrimary ? (
                        <Pressable
                          accessibilityLabel={`${row.city} kaldır`}
                          accessibilityRole="button"
                          hitSlop={8}
                          onPress={() => handleRemoveComparisonCity(row.city)}
                          style={({ pressed }) => [styles.editIconBtn, pressed && styles.pressed]}
                        >
                          <Ionicons color={colors.muted} name="remove-circle-outline" size={22} />
                        </Pressable>
                      ) : (
                        <View style={styles.editIconSpacer} />
                      )}
                      <View style={styles.reorderCol}>
                        <Pressable
                          accessibilityLabel={`${row.city} yukarı`}
                          accessibilityRole="button"
                          accessibilityState={{ disabled: !canMoveUp }}
                          disabled={!canMoveUp}
                          hitSlop={6}
                          onPress={() => handleMoveComparisonCity(row.city, 'up')}
                          style={({ pressed }) => [styles.reorderBtn, pressed && styles.pressed]}
                        >
                          <Ionicons
                            color={canMoveUp ? colors.muted : colors.border}
                            name="chevron-up"
                            size={16}
                          />
                        </Pressable>
                        <Pressable
                          accessibilityLabel={`${row.city} aşağı`}
                          accessibilityRole="button"
                          accessibilityState={{ disabled: !canMoveDown }}
                          disabled={!canMoveDown}
                          hitSlop={6}
                          onPress={() => handleMoveComparisonCity(row.city, 'down')}
                          style={({ pressed }) => [styles.reorderBtn, pressed && styles.pressed]}
                        >
                          <Ionicons
                            color={canMoveDown ? colors.muted : colors.border}
                            name="chevron-down"
                            size={16}
                          />
                        </Pressable>
                      </View>
                    </View>
                  ) : null}
                  <View style={[styles.listTitleWrap, comparisonEditMode && styles.listTitleWrapEdit]}>
                    {row.isHero ? (
                      <Ionicons name="location" size={14} color={colors.accent} style={styles.listIcon} />
                    ) : null}
                    <Text style={styles.listTitle}>{row.city}</Text>
                  </View>
                  <Text style={styles.listPrice}>
                    {row.price > 0 ? formatPerLiterTr(row.price) : 'Veri yok'}
                  </Text>
                </View>
              )
            })}
            {comparisonEditMode && canAddMoreCities ? (
              <Pressable
                accessibilityRole="button"
                onPress={() => setAddCityPickerOpen(true)}
                style={({ pressed }) => [styles.addCityRow, pressed && styles.pressed]}
              >
                <Ionicons color={colors.muted} name="add-circle-outline" size={20} />
                <Text style={styles.addCityText}>Şehir ekle</Text>
              </Pressable>
            ) : null}
          </View>
        </View>

          </>
        ) : null}
      </ScrollView>

      <CityPickerModal
        onClose={() => setCityPickerOpen(false)}
        onSelect={handleSelectCity}
        prices={data.prices}
        selectedCity={heroCity?.city}
        visible={cityPickerOpen}
      />
      <CityPickerModal
        excludeCities={comparisonCityNames}
        onClose={() => setAddCityPickerOpen(false)}
        onSelect={handleAddComparisonCity}
        prices={data.prices}
        visible={addCityPickerOpen}
      />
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
    maxWidth: layout.contentMaxWidth,
    paddingHorizontal: spacing.screen,
    paddingTop: spacing.sm,
    paddingBottom: 96,
    width: '100%',
  },
  emptyDataBlock: {
    alignItems: 'flex-start',
    paddingVertical: spacing.xxl,
    gap: spacing.sm,
  },
  emptyDataTitle: {
    color: colors.muted,
    fontSize: typography.heading,
    fontWeight: '600',
  },
  emptyDataText: {
    color: colors.mutedSoft,
    fontSize: typography.body,
    lineHeight: 22,
  },
  heroBlock: {
    marginBottom: spacing.xl,
    paddingVertical: spacing.xl,
  },
  heroEyebrow: {
    color: colors.muted,
    fontSize: typography.caption,
    fontWeight: '500',
    textTransform: 'uppercase',
    letterSpacing: 0.6,
  },
  heroCityButton: {
    flexDirection: 'row',
    alignItems: 'center',
    alignSelf: 'flex-start',
    marginTop: spacing.sm,
    gap: spacing.xs,
  },
  heroCity: {
    color: colors.text,
    fontSize: typography.display,
    fontWeight: '700',
  },
  heroCityChevron: {
    marginTop: spacing.sm,
  },
  heroPriceRow: {
    flexDirection: 'row',
    alignItems: 'flex-end',
    marginTop: spacing.lg,
    gap: spacing.sm,
  },
  heroPrice: {
    color: colors.text,
    fontSize: 48,
    fontWeight: '700',
    fontVariant: ['tabular-nums'],
  },
  heroUnit: {
    color: colors.muted,
    fontSize: typography.heading,
    fontWeight: '500',
    marginBottom: spacing.sm,
  },
  heroFuelHint: {
    color: colors.mutedSoft,
    fontSize: typography.body,
    marginTop: spacing.xs,
  },
  sourceUpdatedText: {
    color: colors.mutedSoft,
    fontSize: typography.caption,
    marginTop: spacing.xs,
  },
  sourceUpdatedStale: {
    color: colors.toastWarning,
    fontWeight: '600',
  },
  locationNoteRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xs,
    marginTop: spacing.md,
    alignSelf: 'flex-start',
  },
  locationNoteText: {
    color: colors.mutedSoft,
    fontSize: typography.caption,
    flexShrink: 1,
  },
  locationNoteAction: {
    color: colors.muted,
    fontWeight: '600',
  },
  fuelSelector: {
    marginBottom: spacing.section,
  },
  bannerSlot: {
    marginBottom: spacing.section,
  },
  section: {
    marginBottom: spacing.section,
  },
  sectionHeaderRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: spacing.md,
  },
  sectionLabelRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xs,
    flexShrink: 1,
  },
  staleBadge: {
    borderColor: colors.toastWarning,
    borderRadius: radii.pill,
    borderWidth: 1,
    paddingHorizontal: spacing.xs,
    paddingVertical: 1,
  },
  staleBadgeText: {
    color: colors.toastWarning,
    fontSize: typography.micro,
    fontWeight: '700',
  },
  sectionLabel: {
    color: colors.mutedSoft,
    fontSize: typography.micro,
    fontWeight: '600',
    textTransform: 'uppercase',
    letterSpacing: 0.5,
    marginBottom: 0,
  },
  editButton: {
    paddingVertical: spacing.xs,
    paddingHorizontal: spacing.sm,
  },
  editButtonText: {
    color: colors.muted,
    fontSize: typography.caption,
    fontWeight: '600',
  },
  listBlock: {
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  listRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: spacing.lg,
    gap: spacing.sm,
  },
  editControls: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xs,
  },
  editIconBtn: {
    width: 28,
    alignItems: 'center',
  },
  editIconSpacer: {
    width: 28,
  },
  reorderCol: {
    alignItems: 'center',
    marginRight: spacing.xs,
  },
  reorderBtn: {
    paddingVertical: 2,
  },
  listTitleWrapEdit: {
    flex: 1,
  },
  listRowBorder: {
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  listTitleWrap: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
  },
  listIcon: {
    marginRight: spacing.xs,
  },
  listTitle: {
    color: colors.text,
    fontSize: typography.body,
    fontWeight: '500',
  },
  listPrice: {
    color: colors.text,
    fontSize: typography.body,
    fontWeight: '600',
    fontVariant: ['tabular-nums'],
  },
  addCityRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    paddingVertical: spacing.lg,
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  addCityText: {
    color: colors.muted,
    fontSize: typography.body,
    fontWeight: '500',
  },
  pressed: {
    opacity: 0.88,
  },
})
