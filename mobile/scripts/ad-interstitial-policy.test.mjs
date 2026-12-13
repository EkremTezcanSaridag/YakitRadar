import assert from 'node:assert/strict'
import {
  createInterstitialPolicyState,
  markInterstitialShown,
  MIN_MS_BETWEEN_INTERSTITIALS,
  MIN_TAB_TRANSITIONS_BEFORE_AD,
  recordTabTransition,
  restoreInterstitialPolicyState,
  serializeInterstitialPolicyState,
  shouldOfferInterstitial,
} from '../src/services/adInterstitialPolicy.js'
import {
  hasProductionInterstitialConfig,
  resolveBannerUnitId,
  resolveInterstitialUnitId,
} from '../src/services/adUnitIdLogic.js'

assert.equal(MIN_TAB_TRANSITIONS_BEFORE_AD, 6)

let state = createInterstitialPolicyState(0)

for (let index = 0; index < MIN_TAB_TRANSITIONS_BEFORE_AD - 1; index += 1) {
  state = recordTabTransition(state)
  assert.equal(shouldOfferInterstitial(state, 1000), false)
}

state = recordTabTransition(state)
assert.equal(shouldOfferInterstitial(state, 1000), true)

const saved = serializeInterstitialPolicyState(state)
const restored = restoreInterstitialPolicyState(saved, 2000)
assert.equal(restored.tabTransitions, MIN_TAB_TRANSITIONS_BEFORE_AD)
assert.equal(shouldOfferInterstitial(restored, 2000), true)

state = markInterstitialShown(state, 5000)

for (let index = 0; index < MIN_TAB_TRANSITIONS_BEFORE_AD; index += 1) {
  state = recordTabTransition(state)
}

assert.equal(shouldOfferInterstitial(state, 5000 + MIN_MS_BETWEEN_INTERSTITIALS - 1), false)
assert.equal(shouldOfferInterstitial(state, 5000 + MIN_MS_BETWEEN_INTERSTITIALS), true)

assert.equal(resolveInterstitialUnitId({ platform: 'android', devMode: true, androidUnitId: '', iosUnitId: '' }), 'dev-test-interstitial')
assert.equal(
  resolveInterstitialUnitId({ platform: 'android', devMode: false, androidUnitId: 'unit-android', iosUnitId: '' }),
  'unit-android',
)
assert.equal(resolveInterstitialUnitId({ platform: 'android', devMode: false, androidUnitId: '', iosUnitId: '' }), null)
assert.equal(resolveBannerUnitId({ platform: 'android', devMode: true, androidUnitId: '', iosUnitId: '' }), 'dev-test-banner')
assert.equal(
  resolveBannerUnitId({ platform: 'android', devMode: false, androidUnitId: 'banner-android', iosUnitId: '' }),
  'banner-android',
)
assert.equal(resolveBannerUnitId({ platform: 'android', devMode: false, androidUnitId: '', iosUnitId: '' }), null)
assert.equal(hasProductionInterstitialConfig({ androidUnitId: 'x', iosUnitId: '' }), true)

console.log('ad-interstitial-policy tests passed')
