export const MIN_TAB_TRANSITIONS_BEFORE_AD = 6
export const MIN_MS_BETWEEN_INTERSTITIALS = 5 * 60 * 1000

export function createInterstitialPolicyState(nowMs = Date.now()) {
  return {
    tabTransitions: 0,
    lastShownAtMs: null,
    sessionStartedAtMs: nowMs,
  }
}

export function restoreInterstitialPolicyState(raw, nowMs = Date.now()) {
  if (!raw || typeof raw !== 'object') {
    return createInterstitialPolicyState(nowMs)
  }

  const tabTransitions =
    Number.isInteger(raw.tabTransitions) && raw.tabTransitions >= 0
      ? raw.tabTransitions
      : 0
  const lastShownAtMs =
    typeof raw.lastShownAtMs === 'number' && Number.isFinite(raw.lastShownAtMs) && raw.lastShownAtMs > 0
      ? raw.lastShownAtMs
      : null

  return {
    tabTransitions,
    lastShownAtMs,
    sessionStartedAtMs: nowMs,
  }
}

export function serializeInterstitialPolicyState(state) {
  return {
    tabTransitions: state?.tabTransitions ?? 0,
    lastShownAtMs: state?.lastShownAtMs ?? null,
  }
}

export function recordTabTransition(state) {
  return {
    ...state,
    tabTransitions: state.tabTransitions + 1,
  }
}

export function shouldOfferInterstitial(state, nowMs = Date.now()) {
  if (state.tabTransitions < MIN_TAB_TRANSITIONS_BEFORE_AD) {
    return false
  }

  if (state.lastShownAtMs == null) {
    return true
  }

  return nowMs - state.lastShownAtMs >= MIN_MS_BETWEEN_INTERSTITIALS
}

export function markInterstitialShown(state, nowMs = Date.now()) {
  return {
    ...state,
    tabTransitions: 0,
    lastShownAtMs: nowMs,
  }
}
