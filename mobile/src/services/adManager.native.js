import AsyncStorage from '@react-native-async-storage/async-storage'
import { Platform } from 'react-native'
import mobileAds, { AdEventType, InterstitialAd, TestIds } from 'react-native-google-mobile-ads'
import { prepareAdsConsent, showPrivacyOptionsForm } from './adConsent'
import {
  createInterstitialPolicyState,
  markInterstitialShown,
  recordTabTransition,
  restoreInterstitialPolicyState,
  serializeInterstitialPolicyState,
  shouldOfferInterstitial,
} from './adInterstitialPolicy'
import { resolveBannerUnitId, resolveInterstitialUnitId } from './adUnitIdLogic'
import { logError } from '../utils/logger'

export { MIN_TAB_TRANSITIONS_BEFORE_AD as AD_INTERACTION_THRESHOLD } from './adInterstitialPolicy'

const AD_POLICY_STORAGE_KEY = '@yakit-radar/ad-policy-state'

let policyState = createInterstitialPolicyState()
let interstitialAd = null
let isAdLoaded = false
let isAdLoading = false
let adsEnabled = false
let requestNonPersonalizedAdsOnly = true
let privacyOptionsAvailable = false
let initPromise = null
const statusListeners = new Set()

function notifyAdStatusListeners() {
  for (const listener of statusListeners) {
    try {
      listener()
    } catch {
      // ignore listener errors
    }
  }
}

function persistPolicyState(nextState) {
  AsyncStorage.setItem(
    AD_POLICY_STORAGE_KEY,
    JSON.stringify(serializeInterstitialPolicyState(nextState)),
  ).catch(() => {})
}

function resolveNativeInterstitialUnitId() {
  const logicalId = resolveInterstitialUnitId({
    platform: Platform.OS,
    devMode: __DEV__,
    androidUnitId: process.env.EXPO_PUBLIC_ADMOB_INTERSTITIAL_ID_ANDROID,
    iosUnitId: process.env.EXPO_PUBLIC_ADMOB_INTERSTITIAL_ID_IOS,
  })

  if (!logicalId) {
    return null
  }

  if (__DEV__) {
    return TestIds.INTERSTITIAL
  }

  return logicalId
}

function resolveNativeBannerUnitId() {
  const logicalId = resolveBannerUnitId({
    platform: Platform.OS,
    devMode: __DEV__,
    androidUnitId: process.env.EXPO_PUBLIC_ADMOB_BANNER_ID_ANDROID,
    iosUnitId: process.env.EXPO_PUBLIC_ADMOB_BANNER_ID_IOS,
  })

  if (!logicalId) {
    return null
  }

  if (__DEV__) {
    return TestIds.ADAPTIVE_BANNER ?? TestIds.BANNER
  }

  return logicalId
}

async function restoreStoredPolicyState() {
  try {
    const raw = await AsyncStorage.getItem(AD_POLICY_STORAGE_KEY)
    if (!raw) {
      return
    }
    const parsed = JSON.parse(raw)
    policyState = restoreInterstitialPolicyState(parsed)
  } catch {
    // ignore corrupted cache
  }
}

async function enableAndLoadAds(interstitialUnitId) {
  try {
    await mobileAds().initialize()
    adsEnabled = true
    if (interstitialUnitId) {
      loadNextInterstitial(interstitialUnitId)
    }
    notifyAdStatusListeners()
    return true
  } catch (error) {
    adsEnabled = false
    notifyAdStatusListeners()
    logError('ads.init', error)
    return false
  }
}

export async function initAds() {
  if (initPromise) {
    return initPromise
  }

  initPromise = (async () => {
    await restoreStoredPolicyState()

    const interstitialUnitId = resolveNativeInterstitialUnitId()
    const bannerUnitId = resolveNativeBannerUnitId()

    if (!interstitialUnitId && !bannerUnitId) {
      adsEnabled = false
      privacyOptionsAvailable = false
      notifyAdStatusListeners()
      return
    }

    const consent = await prepareAdsConsent()
    privacyOptionsAvailable = Boolean(consent.canShowPrivacyOptions)

    if (!consent.canRequestAds) {
      adsEnabled = false
      notifyAdStatusListeners()
      return
    }

    requestNonPersonalizedAdsOnly = consent.requestNonPersonalizedAdsOnly
    await enableAndLoadAds(interstitialUnitId)
  })().finally(() => {
    initPromise = null
  })

  return initPromise
}

export function subscribeAdStatus(listener) {
  if (typeof listener !== 'function') {
    return () => {}
  }
  statusListeners.add(listener)
  return () => {
    statusListeners.delete(listener)
  }
}

export function getBannerConfig() {
  const unitId = adsEnabled ? resolveNativeBannerUnitId() : null
  return {
    enabled: Boolean(adsEnabled && unitId),
    unitId,
    requestNonPersonalizedAdsOnly,
  }
}

export function isPrivacyOptionsAvailable() {
  return privacyOptionsAvailable
}

export async function openAdPrivacyOptions() {
  const opened = await showPrivacyOptionsForm()
  if (!opened) {
    return false
  }

  const interstitialUnitId = resolveNativeInterstitialUnitId()
  const bannerUnitId = resolveNativeBannerUnitId()
  const consent = await prepareAdsConsent()
  privacyOptionsAvailable = Boolean(consent.canShowPrivacyOptions)
  requestNonPersonalizedAdsOnly = consent.requestNonPersonalizedAdsOnly
  interstitialAd = null
  isAdLoaded = false
  isAdLoading = false

  if ((!interstitialUnitId && !bannerUnitId) || !consent.canRequestAds) {
    adsEnabled = false
    notifyAdStatusListeners()
    return true
  }

  await enableAndLoadAds(interstitialUnitId)
  return true
}

export function loadNextInterstitial(adUnitId = resolveNativeInterstitialUnitId()) {
  if (!adsEnabled || !adUnitId || isAdLoading || isAdLoaded) {
    return
  }

  try {
    isAdLoading = true
    interstitialAd = InterstitialAd.createForAdRequest(adUnitId, {
      requestNonPersonalizedAdsOnly,
    })

    interstitialAd.addAdEventListener(AdEventType.LOADED, () => {
      isAdLoaded = true
      isAdLoading = false
    })

    interstitialAd.addAdEventListener(AdEventType.CLOSED, () => {
      isAdLoaded = false
      isAdLoading = false
      loadNextInterstitial(adUnitId)
    })

    interstitialAd.addAdEventListener(AdEventType.ERROR, () => {
      isAdLoaded = false
      isAdLoading = false
    })

    interstitialAd.load()
  } catch (error) {
    isAdLoading = false
    isAdLoaded = false
    logError('ads.load', error)
  }
}

export function trackAdInteraction() {
  if (!adsEnabled) {
    return false
  }

  policyState = recordTabTransition(policyState)

  if (!shouldOfferInterstitial(policyState)) {
    persistPolicyState(policyState)
    return false
  }

  const shown = showInterstitialAd()

  if (shown) {
    policyState = markInterstitialShown(policyState)
  }

  persistPolicyState(policyState)
  return shown
}

export function showInterstitialAd() {
  if (!adsEnabled) {
    return false
  }

  if (interstitialAd && isAdLoaded) {
    try {
      interstitialAd.show()
      isAdLoaded = false
      return true
    } catch (error) {
      logError('ads.show', error)
      loadNextInterstitial()
      return false
    }
  }

  loadNextInterstitial()
  return false
}

export function getAdClickCount() {
  return policyState.tabTransitions
}

export function resetAdClickCount() {
  policyState = createInterstitialPolicyState()
}
