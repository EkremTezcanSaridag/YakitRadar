import { useCallback, useMemo, useState } from 'react'
import { useFocusEffect } from '@react-navigation/native'
import { StatusBar } from 'expo-status-bar'
import { Ionicons } from '@expo/vector-icons'
import { SafeAreaView } from 'react-native-safe-area-context'
import { Alert, Pressable, RefreshControl, ScrollView, Text, TextInput, View, StyleSheet } from 'react-native'
import EmptyState from '../components/EmptyState'
import FuelDataStatusBanner from '../components/FuelDataStatusBanner'
import FuelPriceLegalNote from '../components/FuelPriceLegalNote'
import ScreenHeader from '../components/ScreenHeader'
import { SkeletonGroup, SkeletonRows } from '../components/SkeletonLoader'
import { useToast } from '../components/ToastProvider'
import { illerFilterChipStyles } from '../styles/illerFilterChipStyles'
import { colors, layout, shadows, spacing, typography } from '../theme'
import { useFuelData } from '../hooks/useFuelData'
import { computeNationalAverages, fuelTabs, getRealPriceRows } from '../services/fuelData'
import { useNetworkStatus } from '../context/NetworkContext'
import { useDeferredSkeleton } from '../hooks/useDeferredSkeleton'
import { resolveFuelEmptyState, shouldShowFuelDataSkeleton } from '../services/fuelDataViewState'
import { formatCurrencyTr, formatSignedCurrencyTr } from '../utils/priceFormat'
import { matchesSearch } from '../utils/turkishSearch'
import { defaultFavoriteCities, loadFavoriteCities, setPrimaryCityManual, toggleFavoriteCity } from '../services/favoriteCities'

const fuelIonicon = {
  'gas-station': 'car-sport-outline',
  'truck-outline': 'bus-outline',
  fire: 'flame-outline',
}

export default function Iller() {
  const toast = useToast()
  const { data, loading, refresh, refreshing } = useFuelData()
  const { isOffline } = useNetworkStatus()
  const hasRealPrices = data.hasRealPrices
  const showListSkeleton = useDeferredSkeleton(shouldShowFuelDataSkeleton(loading, hasRealPrices))
  const fuelEmptyState = resolveFuelEmptyState({ loading, fuelData: data, isOffline })
  const [selectedFuel, setSelectedFuel] = useState(fuelTabs[0])
  const [searchQuery, setSearchQuery] = useState('')
  const [favoriteCities, setFavoriteCities] = useState(defaultFavoriteCities)
  const [showOnlyFavorites, setShowOnlyFavorites] = useState(false)
  const selectedFuelKey = selectedFuel.key
  const selectedFuelTitle = selectedFuel.title

  useFocusEffect(
    useCallback(() => {
      let active = true
      loadFavoriteCities()
        .then((cities) => {
          if (active) {
            setFavoriteCities(cities)
          }
        })
        .catch(() => {})
      return () => {
        active = false
      }
    }, []),
  )

  async function handleToggleFavorite(cityName) {
    const wasFavorite = favoriteCities.includes(cityName)
    const updated = await toggleFavoriteCity(cityName)
    setFavoriteCities(updated)
    if (wasFavorite) {
      toast.info('Favorilerden çıkarıldı')
    } else {
      toast.success('Favorilere eklendi')
    }
  }

  function handleMakePrimaryCity(cityName) {
    Alert.alert(cityName, undefined, [
      { style: 'cancel', text: 'İptal' },
      {
        text: 'Benim şehrim yap',
        onPress: async () => {
          const updated = await setPrimaryCityManual(cityName)
          if (Array.isArray(updated)) {
            setFavoriteCities(updated)
          }
          toast.success(`${cityName} ana şehriniz yapıldı`)
        },
      },
    ])
  }

  const cities = useMemo(() => {
    const realPrices = getRealPriceRows(data.prices)
    const averages = computeNationalAverages(realPrices)
    const nationalAvg = averages[selectedFuelKey]

    return realPrices
      .filter((city) => {
        if (!(Number(city[selectedFuelKey]) > 0)) return false
        if (showOnlyFavorites && !favoriteCities.includes(city.city)) return false
        return matchesSearch(searchQuery, city.city)
      })
      .sort((first, second) => first[selectedFuelKey] - second[selectedFuelKey])
      .map((city) => {
        const price = city[selectedFuelKey]
        const avgDiff = nationalAvg && price ? price - nationalAvg : null

        return {
          name: city.city,
          price: formatCurrencyTr(price),
          avgDiff,
          isFavorite: favoriteCities.includes(city.city),
        }
      })
  }, [data.prices, favoriteCities, searchQuery, selectedFuelKey, showOnlyFavorites])

  const bestCity = cities[0]
  const hasSearchQuery = searchQuery.trim().length > 0

  return (
    <SafeAreaView style={styles.safeArea} edges={['top', 'bottom']}>
      <StatusBar style="light" />
      <ScrollView
        contentContainerStyle={styles.content}
        keyboardDismissMode="on-drag"
        keyboardShouldPersistTaps="handled"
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
        <ScreenHeader showRefresh title="İller" />

        <FuelDataStatusBanner />

        {!fuelEmptyState ? <FuelPriceLegalNote compact /> : null}

        {fuelEmptyState ? (
          <EmptyState
            actionLabel={fuelEmptyState.actionLabel}
            busy={refreshing}
            message={fuelEmptyState.message}
            onAction={refresh}
            title={fuelEmptyState.title}
            variant={fuelEmptyState.variant}
          />
        ) : null}

        {!fuelEmptyState ? (
        <>
        <View style={styles.searchBox}>
          <Ionicons name="search-outline" size={18} color={colors.mutedSoft} />
          <TextInput
            autoCapitalize="words"
            autoCorrect={false}
            onChangeText={setSearchQuery}
            placeholder="İl ara..."
            placeholderTextColor={colors.mutedSoft}
            returnKeyType="search"
            selectionColor={colors.accent}
            style={styles.searchInput}
            value={searchQuery}
          />
          {hasSearchQuery && (
            <Pressable
              accessibilityLabel="Aramayı temizle"
              accessibilityRole="button"
              hitSlop={8}
              onPress={() => setSearchQuery('')}
              style={({ pressed }) => [styles.clearSearchButton, pressed && styles.pressed]}
            >
              <Ionicons name="close" size={18} color={colors.mutedSoft} />
            </Pressable>
          )}
        </View>

        <Text style={styles.leadText}>
          {selectedFuelTitle} · {loading && !hasRealPrices ? 'Yükleniyor…' : hasRealPrices ? `${cities.length} il` : '—'}
        </Text>

        {data.sourceUpdatedLabel ? (
          <Text style={[styles.sourceText, data.sourceStale && styles.sourceTextStale]}>
            Kaynak güncelleme: {data.sourceUpdatedLabel}
            {data.sourceStale ? ' · Bayat veri' : ''}
          </Text>
        ) : null}

        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={illerFilterChipStyles.row}>
          <Pressable
            accessibilityLabel={`Favoriler (${favoriteCities.length})`}
            accessibilityRole="button"
            accessibilityState={{ selected: showOnlyFavorites }}
            onPress={() => setShowOnlyFavorites((prev) => !prev)}
            style={({ pressed }) => [
              illerFilterChipStyles.chip,
              showOnlyFavorites && illerFilterChipStyles.chipFavoriteActive,
              pressed && styles.pressed,
            ]}
          >
            <Ionicons
              name={showOnlyFavorites ? 'heart' : 'heart-outline'}
              size={14}
              color={showOnlyFavorites ? colors.favorite : colors.mutedSoft}
            />
            <Text
              style={[
                illerFilterChipStyles.chipText,
                showOnlyFavorites && illerFilterChipStyles.chipFavoriteTextActive,
              ]}
            >
              Favoriler ({favoriteCities.length})
            </Text>
          </Pressable>

          {fuelTabs.map((item) => {
            const selected = item.key === selectedFuel.key

            return (
              <Pressable
                key={item.key}
                accessibilityRole="button"
                accessibilityState={{ selected }}
                onPress={() => setSelectedFuel(item)}
                style={({ pressed }) => [
                  illerFilterChipStyles.chip,
                  selected && illerFilterChipStyles.chipFuelActive,
                  pressed && styles.pressed,
                ]}
              >
                <Ionicons
                  name={fuelIonicon[item.icon] ?? 'ellipse-outline'}
                  size={14}
                  color={selected ? colors.onAccent : colors.muted}
                />
                <Text
                  style={[
                    illerFilterChipStyles.chipText,
                    selected && illerFilterChipStyles.chipFuelTextActive,
                  ]}
                >
                  {item.label}
                </Text>
              </Pressable>
            )
          })}
        </ScrollView>

        <View style={styles.insightCard}>
          <View style={styles.insightIcon}>
            <Ionicons name="trending-down-outline" size={20} color={colors.muted} />
          </View>
          <View style={styles.insightCopy}>
            <Text style={styles.insightTitle}>
              {bestCity ? `En uygun şehir ${bestCity.name}` : 'Sonuç bulunamadı'}
            </Text>
            <Text style={styles.insightDesc}>
              {bestCity
                ? `Bugünkü listede en düşük ${selectedFuelTitle} fiyatı.`
                : 'Aramayı temizleyip tekrar deneyebilirsiniz.'}
            </Text>
          </View>
          <Text style={styles.insightPrice}>{bestCity?.price ?? '--'}</Text>
        </View>

        <View style={styles.listHeader}>
          <Text style={styles.listTitle}>{showOnlyFavorites ? 'Favori Şehirler' : 'Şehir Listesi'}</Text>
          <Text style={styles.listMeta}>{selectedFuelTitle}</Text>
        </View>

        {showListSkeleton ? (
          <SkeletonGroup label="İl listesi yükleniyor">
            <SkeletonRows count={8} />
          </SkeletonGroup>
        ) : null}

        {!showListSkeleton && cities.length === 0 && hasRealPrices ? (
          showOnlyFavorites ? (
            <EmptyState
              actionLabel="Tüm illeri göster"
              compact
              icon="heart-outline"
              message="Bir ilin yanındaki kalbe dokunarak ekle."
              onAction={() => setShowOnlyFavorites(false)}
              title="Henüz favori ilin yok"
              variant="empty"
            />
          ) : (
            <EmptyState
              compact
              icon="search-outline"
              message="Aramayı kısaltıp tekrar dene."
              title="İl bulunamadı"
              variant="empty"
            />
          )
        ) : null}

        {!showListSkeleton ? (
        <View style={styles.flatListBlock}>
        {cities.map((city, index) => {
          const trendUp = city.avgDiff !== null && city.avgDiff > 0
          const trendDown = city.avgDiff !== null && city.avgDiff < 0

          return (
            <Pressable
              accessibilityHint="Uzun basarak bu ili ana şehir yap"
              key={city.name}
              onLongPress={() => handleMakePrimaryCity(city.name)}
              style={({ pressed }) => [styles.flatRow, pressed && styles.pressed]}
            >
              <Text style={styles.rankText}>{index + 1}</Text>

              <View style={styles.cityInfo}>
                <View style={styles.cityNameRow}>
                  <Text style={styles.cityName}>{city.name}</Text>
                  <Pressable
                    accessibilityLabel={
                      city.isFavorite
                        ? `${city.name} favorilerden çıkar`
                        : `${city.name} favorilere ekle`
                    }
                    accessibilityRole="button"
                    accessibilityState={{ selected: city.isFavorite }}
                    hitSlop={8}
                    onPress={() => handleToggleFavorite(city.name)}
                    style={styles.heartButton}
                  >
                    <Ionicons
                      name={city.isFavorite ? 'heart' : 'heart-outline'}
                      size={18}
                      color={city.isFavorite ? colors.favorite : colors.muted}
                    />
                  </Pressable>
                </View>
                {city.avgDiff !== null && Math.abs(city.avgDiff) >= 0.005 ? (
                  <View style={styles.cityChangeWrap}>
                    <Ionicons
                      name={trendUp ? 'caret-up' : trendDown ? 'caret-down' : 'remove'}
                      size={12}
                      color={trendUp ? colors.priceRise : trendDown ? colors.priceFall : colors.mutedSoft}
                    />
                    <Text
                      style={[
                        styles.cityChange,
                        trendUp && styles.cityChangeRise,
                        trendDown && styles.cityChangeFall,
                      ]}
                    >
                      {formatSignedCurrencyTr(city.avgDiff)} 81 il ort.
                    </Text>
                  </View>
                ) : null}
              </View>

              <Text style={styles.price}>{city.price}</Text>
            </Pressable>
          )
        })}
        </View>
        ) : null}
        </>
        ) : null}
      </ScrollView>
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
    paddingHorizontal: spacing.screen,
    paddingTop: spacing.sm,
    paddingBottom: 96,
    width: '100%',
  },
  leadText: {
    color: colors.mutedSoft,
    fontSize: typography.caption,
    fontWeight: '500',
    marginBottom: spacing.md,
  },
  sourceText: {
    color: colors.mutedSoft,
    fontSize: typography.micro,
    marginBottom: spacing.md,
    marginTop: -spacing.sm,
  },
  sourceTextStale: {
    color: colors.toastWarning,
    fontWeight: '600',
  },
  flatListBlock: {
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  flatRow: {
    alignItems: 'center',
    borderTopWidth: 1,
    borderTopColor: colors.border,
    flexDirection: 'row',
    gap: spacing.md,
    paddingVertical: spacing.lg,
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
  searchBox: {
    alignItems: 'center',
    backgroundColor: colors.bgSoft,
    borderColor: colors.border,
    borderRadius: 8,
    borderWidth: 1,
    flexDirection: 'row',
    marginBottom: 16,
    minHeight: 50,
    paddingHorizontal: 14,
  },
  searchInput: {
    color: colors.mutedSoft,
    flex: 1,
    fontSize: 14,
    fontWeight: '800',
    marginLeft: 10,
    minHeight: 44,
    paddingVertical: 0,
  },
  clearSearchButton: {
    alignItems: 'center',
    alignSelf: 'center',
    backgroundColor: colors.surface,
    borderColor: colors.border,
    borderRadius: 8,
    borderWidth: 1,
    height: 40,
    justifyContent: 'center',
    marginLeft: 8,
    width: 40,
  },
  titleRow: {
    alignItems: 'flex-start',
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 14,
  },
  titleCopy: {
    flex: 1,
    paddingRight: 12,
  },
  titleActions: {
    alignItems: 'center',
    flexDirection: 'row',
  },
  title: {
    color: colors.text,
    fontSize: 21,
    fontWeight: '900',
  },
  subtitle: {
    color: colors.muted,
    fontSize: 12,
    fontWeight: '700',
    marginTop: 6,
  },
  countBadge: {
    backgroundColor: colors.accentDark,
    borderColor: colors.accent,
    borderRadius: 8,
    borderWidth: 1,
    paddingHorizontal: 10,
    paddingVertical: 7,
  },
  countBadgeText: {
    color: colors.accent,
    fontSize: 11,
    fontWeight: '900',
  },
  refreshButton: {
    alignItems: 'center',
    backgroundColor: colors.bgSoft,
    borderColor: colors.border,
    borderRadius: 8,
    borderWidth: 1,
    height: 34,
    justifyContent: 'center',
    marginRight: 8,
    width: 34,
  },
  pressed: {
    opacity: 0.72,
  },
  segmentRow: {
    alignItems: 'center',
    flexDirection: 'row',
    marginBottom: 12,
  },
  segment: {
    alignItems: 'center',
    alignSelf: 'center',
    backgroundColor: colors.bgSoft,
    borderColor: colors.border,
    borderRadius: 8,
    borderWidth: 1,
    flexDirection: 'row',
    height: 44,
    justifyContent: 'center',
    marginRight: 8,
    paddingHorizontal: 10,
  },
  fuelSegmentChip: {
    marginRight: spacing.sm,
    minWidth: 92,
  },
  favoriteSegmentActive: {
    backgroundColor: colors.favoriteSoft,
    borderColor: colors.favorite,
  },
  favoriteSegmentText: {
    color: colors.favorite,
  },
  cityNameRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 6,
  },
  heartButton: {
    padding: 2,
  },
  segmentText: {
    color: colors.mutedSoft,
    fontSize: 12,
    fontWeight: '900',
    marginLeft: 5,
  },
  insightCard: {
    alignItems: 'center',
    borderBottomWidth: 1,
    borderBottomColor: colors.border,
    flexDirection: 'row',
    marginBottom: spacing.md,
    paddingVertical: spacing.md,
  },
  insightIcon: {
    alignItems: 'center',
    backgroundColor: colors.bgSoft,
    borderRadius: 8,
    height: 42,
    justifyContent: 'center',
    marginRight: 12,
    width: 42,
  },
  insightCopy: {
    flex: 1,
    paddingRight: 8,
  },
  insightTitle: {
    color: colors.text,
    fontSize: 14,
    fontWeight: '900',
  },
  insightDesc: {
    color: colors.mutedSoft,
    fontSize: 11,
    fontWeight: '700',
    marginTop: 4,
  },
  insightPrice: {
    color: colors.text,
    fontSize: typography.body,
    fontWeight: '600',
    fontVariant: ['tabular-nums'],
  },
  listHeader: {
    alignItems: 'center',
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 8,
  },
  listTitle: {
    color: colors.text,
    fontSize: 14,
    fontWeight: '900',
  },
  listMeta: {
    color: colors.muted,
    fontSize: 11,
    fontWeight: '800',
  },
  emptyCard: {
    alignItems: 'center',
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.xl,
  },
  emptyTitle: {
    color: colors.text,
    fontSize: 15,
    fontWeight: '900',
    marginTop: 10,
  },
  emptyText: {
    color: colors.mutedSoft,
    fontSize: 12,
    fontWeight: '700',
    marginTop: 5,
    textAlign: 'center',
  },
  rankText: {
    color: colors.mutedSoft,
    fontSize: typography.caption,
    fontWeight: '600',
    width: 24,
    textAlign: 'center',
    fontVariant: ['tabular-nums'],
  },
  cityInfo: {
    flex: 1,
    paddingRight: 10,
  },
  cityName: {
    color: colors.text,
    fontSize: 16,
    fontWeight: '900',
  },
  cityMetaRow: {
    alignItems: 'center',
    flexDirection: 'row',
    marginTop: 4,
  },
  cityMeta: {
    color: colors.muted,
    fontSize: 10,
    fontWeight: '700',
    marginLeft: 4,
  },
  cityChangeWrap: {
    alignItems: 'center',
    flexDirection: 'row',
    marginTop: 4,
  },
  cityChange: {
    fontSize: 11,
    fontWeight: '800',
    marginLeft: 4,
  },
  cityChangeRise: {
    color: colors.priceRise,
  },
  cityChangeFall: {
    color: colors.priceFall,
  },
  priceWrap: {
    alignItems: 'flex-end',
  },
  price: {
    color: colors.text,
    fontSize: 18,
    fontWeight: '900',
  },
  priceUnit: {
    color: colors.muted,
    fontSize: 10,
    fontWeight: '800',
    marginTop: 3,
  },
  viewModeToggleRow: {
    flexDirection: 'row',
    backgroundColor: colors.bgSoft,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: colors.border,
    padding: 3,
    marginBottom: 12,
  },
  viewModeBtn: {
    flex: 1,
    height: 36,
    borderRadius: 6,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
  },
  viewModeBtnActive: {
    backgroundColor: colors.accent,
  },
  viewModeBtnText: {
    color: colors.mutedSoft,
    fontSize: 12,
    fontWeight: '700',
  },
  viewModeBtnTextActive: {
    color: colors.bg,
    fontWeight: '900',
  },
  singleGpsCard: {
    backgroundColor: colors.surface,
    borderColor: colors.border,
    borderRadius: 10,
    borderWidth: 1,
    padding: 12,
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 12,
    ...shadows.soft,
  },
  singleGpsCardActive: {
    backgroundColor: colors.accent,
    borderColor: colors.accent,
  },
  singleGpsIconBox: {
    width: 38,
    height: 38,
    borderRadius: 8,
    backgroundColor: colors.bgSoft,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: 10,
  },
  singleGpsIconBoxActive: {
    backgroundColor: colors.surfaceAlt,
  },
  singleGpsCopy: {
    flex: 1,
  },
  singleGpsTitle: {
    color: colors.text,
    fontSize: 13,
    fontWeight: '900',
  },
  singleGpsTextActive: {
    color: colors.bg,
  },
  singleGpsSubtitle: {
    color: colors.mutedSoft,
    fontSize: 10,
    fontWeight: '700',
    marginTop: 2,
  },
  singleGpsSubActive: {
    color: colors.bg,
    opacity: 0.9,
  },
  stationSortRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 10,
    marginTop: 4,
  },
  sortTogglePill: {
    flexDirection: 'row',
    backgroundColor: colors.bgSoft,
    borderRadius: 6,
    borderWidth: 1,
    borderColor: colors.border,
    padding: 2,
  },
  sortSubBtn: {
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: 4,
  },
  sortSubBtnActive: {
    backgroundColor: colors.surfaceAlt,
  },
  sortSubText: {
    color: colors.muted,
    fontSize: 10,
    fontWeight: '700',
  },
  sortSubTextActive: {
    color: colors.accent,
    fontWeight: '900',
  },
  stationCard: {
    backgroundColor: colors.surface,
    borderColor: colors.border,
    borderRadius: 10,
    borderWidth: 1,
    padding: 14,
    marginBottom: 12,
    ...shadows.card,
  },
  stationTopRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 6,
  },
  stationBrandBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
  },
  stationBrandText: {
    color: colors.accent,
    fontSize: 12,
    fontWeight: '900',
  },
  distanceChip: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: colors.bgSoft,
    borderRadius: 6,
    paddingHorizontal: 8,
    paddingVertical: 3,
    gap: 4,
  },
  distanceChipText: {
    color: colors.text,
    fontSize: 11,
    fontWeight: '800',
  },
  stationName: {
    color: colors.text,
    fontSize: 15,
    fontWeight: '900',
    marginBottom: 2,
  },
  stationAddress: {
    color: colors.mutedSoft,
    fontSize: 11,
    fontWeight: '700',
    marginBottom: 12,
  },
  stationPricesRow: {
    flexDirection: 'row',
    backgroundColor: colors.bgSoft,
    borderRadius: 8,
    padding: 8,
    justifyContent: 'space-around',
    marginBottom: 12,
  },
  stationPriceBox: {
    alignItems: 'center',
  },
  stFuelLabel: {
    color: colors.muted,
    fontSize: 10,
    fontWeight: '700',
  },
  stFuelVal: {
    color: colors.text,
    fontSize: 13,
    fontWeight: '900',
    marginTop: 2,
  },
  stationFooterRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  servicesChipRow: {
    flexDirection: 'row',
    gap: 4,
    flex: 1,
  },
  srvBadge: {
    backgroundColor: colors.bgSoft,
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: 4,
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  srvBadgeText: {
    color: colors.mutedSoft,
    fontSize: 9,
    fontWeight: '700',
  },
  mapDirectionsBtn: {
    backgroundColor: colors.accent,
    borderRadius: 6,
    paddingHorizontal: 10,
    paddingVertical: 6,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
  },
  mapDirectionsBtnText: {
    color: colors.bg,
    fontSize: 11,
    fontWeight: '900',
  },
})
