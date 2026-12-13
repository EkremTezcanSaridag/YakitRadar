import { useEffect, useState } from 'react'
import { StyleSheet, View } from 'react-native'
import { BannerAd, BannerAdSize } from 'react-native-google-mobile-ads'
import { getBannerConfig, subscribeAdStatus } from '../services/adManager'
import { colors, radii, spacing } from '../theme'

const ADAPTIVE_SIZE = BannerAdSize.ANCHORED_ADAPTIVE_BANNER ?? BannerAdSize.BANNER

export default function BannerAdSlot({ style }) {
  const [bannerConfig, setBannerConfig] = useState(() => getBannerConfig())
  const [adFailed, setAdFailed] = useState(false)

  useEffect(() => {
    setBannerConfig(getBannerConfig())
    return subscribeAdStatus(() => {
      setAdFailed(false)
      setBannerConfig(getBannerConfig())
    })
  }, [])

  if (!bannerConfig.enabled || !bannerConfig.unitId || adFailed) {
    return null
  }

  return (
    <View style={[styles.container, style]}>
      <BannerAd
        onAdFailedToLoad={() => setAdFailed(true)}
        requestOptions={{
          requestNonPersonalizedAdsOnly: bannerConfig.requestNonPersonalizedAdsOnly,
        }}
        size={ADAPTIVE_SIZE}
        unitId={bannerConfig.unitId}
      />
    </View>
  )
}

const styles = StyleSheet.create({
  container: {
    alignItems: 'center',
    backgroundColor: colors.surface,
    borderColor: colors.border,
    borderRadius: radii.card,
    borderWidth: 1,
    justifyContent: 'center',
    overflow: 'hidden',
    paddingVertical: spacing.xs,
    width: '100%',
  },
})
