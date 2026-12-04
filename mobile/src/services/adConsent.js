export async function prepareAdsConsent() {
  return {
    canRequestAds: false,
    requestNonPersonalizedAdsOnly: true,
    canShowPrivacyOptions: false,
  }
}

export async function showPrivacyOptionsForm() {
  return false
}
