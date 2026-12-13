function resolvePlatformUnitId({ platform, devMode, androidUnitId, iosUnitId, devUnitId }) {
  if (devMode) {
    return devUnitId
  }

  const configured = platform === 'ios' ? iosUnitId : androidUnitId
  const trimmed = configured?.trim()

  return trimmed || null
}

export function resolveInterstitialUnitId(options) {
  return resolvePlatformUnitId({
    ...options,
    devUnitId: 'dev-test-interstitial',
  })
}

export function resolveBannerUnitId(options) {
  return resolvePlatformUnitId({
    ...options,
    devUnitId: 'dev-test-banner',
  })
}

export function hasProductionInterstitialConfig({ androidUnitId, iosUnitId }) {
  return Boolean(androidUnitId?.trim() || iosUnitId?.trim())
}
