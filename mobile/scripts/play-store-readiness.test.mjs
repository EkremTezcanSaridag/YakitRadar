import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { prepareAdsConsent, showPrivacyOptionsForm } from '../src/services/adConsent.js'

const scriptsDir = dirname(fileURLToPath(import.meta.url))
const repoRoot = join(scriptsDir, '..', '..')

const readText = (relativePath) => readFileSync(join(repoRoot, relativePath), 'utf8')
const appJson = JSON.parse(readText('mobile/app.json'))
const googleServices = JSON.parse(readText('mobile/google-services.json'))

assert.equal(appJson.expo.android.package, 'com.yakitradar.app')
assert.equal(appJson.expo.ios.bundleIdentifier, 'com.yakitradar.app')
assert.equal(appJson.expo.scheme, 'yakitradar')

const firebaseAndroidPackages = (googleServices.client ?? [])
  .map((entry) => entry?.client_info?.android_client_info?.package_name)
  .filter(Boolean)
assert.ok(
  firebaseAndroidPackages.includes(appJson.expo.android.package),
  `google-services.json must include ${appJson.expo.android.package}`,
)

assert.ok(existsSync(join(repoRoot, 'docs/index.html')), 'docs/index.html must exist')
assert.ok(existsSync(join(repoRoot, 'docs/.nojekyll')), 'docs/.nojekyll must exist')
assert.ok(existsSync(join(repoRoot, 'docs/store-assets/icon-512.png')), '512x512 store icon must exist')
assert.ok(
  existsSync(join(repoRoot, 'docs/store-assets/feature-graphic-1024x500.png')),
  '1024x500 feature graphic must exist',
)

for (const docPath of ['PRIVACY_POLICY.md', 'docs/index.html', 'docs/data-safety.md']) {
  const content = readText(docPath)
  assert.doesNotMatch(content, /com\.pompametre\.app/, `${docPath} must not contain legacy package id`)
  assert.doesNotMatch(
    content,
    /işletim sisteminin (?:coğrafi kodlama|geocoder)/i,
    `${docPath} must reflect offline province lookup`,
  )
}

const privacyPolicy = readText('PRIVACY_POLICY.md')
assert.match(privacyPolicy, /price_change_alerts/, 'PRIVACY_POLICY.md must document price_change_alerts')
assert.doesNotMatch(privacyPolicy, /Test bildirimi/, 'PRIVACY_POLICY.md must not mention removed test push button')

const alertsScreen = readText('mobile/src/screens/Bildirimler.js')
assert.doesNotMatch(alertsScreen, /Test bildirimi gönder/, 'Bildirimler.js must not expose test push button')

const notificationsService = readText('mobile/src/services/notifications.js')
assert.doesNotMatch(
  notificationsService,
  /requestRemoteTestNotification|sendTestNotification/,
  'notifications.js must not keep unused test push helpers',
)

const webConsent = await prepareAdsConsent()
assert.equal(webConsent.canRequestAds, false)
assert.equal(webConsent.canShowPrivacyOptions, false)
assert.equal(await showPrivacyOptionsForm(), false)

console.log('play-store-readiness tests passed')
