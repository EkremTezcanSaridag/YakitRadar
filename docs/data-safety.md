# Google Play — Data safety özeti

Bu dosya Play Console **Data safety** formunu doldurmak için hazırlanmıştır. Değerler, `main` dalındaki mobil uygulama ve backend davranışına dayanır.

## Toplanan / paylaşılan veri türleri

| Veri türü (Play) | Toplanıyor | Paylaşılıyor | Amaç | Zorunlu | Şifreli aktarım | Silme |
|------------------|------------|--------------|------|---------|-----------------|-------|
| **Yaklaşık konum** (`Approximate location`) | Evet | Evet (Google AdMob SDK IP tahmini) | Uygulama işlevselliği, analiz, reklam/pazarlama, sahtekarlık önleme | Evet | Evet (TLS) | Uygulama verisini silme |
| **Kilitlenme günlükleri ve Teşhis** (`Crash logs`, `Diagnostics`) | Evet | Evet (Google AdMob SDK) | Analiz, sahtekarlık önleme | Evet | Evet (TLS) | — |
| **Uygulama etkileşimleri** (`App interactions`) | Evet | Evet (Google AdMob SDK + bildirim tercihleri) | Uygulama işlevselliği, analiz, reklam/pazarlama, sahtekarlık önleme | Evet | Evet (TLS) | Ayarları kapatma / e-posta |
| **Cihaz veya diğer kimlikler** (`Device or other IDs` — GAID, `installation_id`, `expo_push_token`) | Evet | Evet (Google AdMob SDK + Expo / FCM / APNs) | Uygulama işlevselliği, analiz, reklam/pazarlama, sahtekarlık önleme | Evet | Evet (TLS) | E-posta / cihaz reklam ayarları |

**Toplanmayan:** Ad, e-posta, telefon, finansal bilgi, hassas konum (fine), sağlık, kişiler listesi.

> **Konum notu:** Uygulamanın kendi konum kodu (`locationCity.js`) koordinatları hiçbir sunucuya veya harici coğrafi kodlama (geocoder) servisine göndermez; il tespiti cihaz içindeki 81 il merkeziyle çevrimdışı (Haversine) yapılır. Ancak **Google Mobile Ads (AdMob) SDK** reklam sunumu ve sahtekarlık önleme için IP tabanlı yaklaşık konum işlediğinden Play Console Data safety formunda **Yaklaşık konum**, **Kilitlenme günlükleri**, **Teşhis**, **Uygulama etkileşimleri** ve **Cihaz veya diğer kimlikler** kalemlerinin tamamı "Toplanıyor + Paylaşıldı" olarak beyan edilir.

## AD_ID bildirimi

- Uygulama **Google Mobile Ads SDK** kullanır → Play’de **Advertising ID** toplandığını beyan edin.
- Reklam kişiselleştirmesi: EEA/UK’de **UMP** onayı ve kullanıcı seçimi; onay yoksa reklam istenmez.
- `AndroidManifest` içinde AD_ID izni SDK tarafından yönetilir; mağaza formunda “reklam veya pazarlama” amaçlarını işaretleyin.

## Üçüncü taraf paylaşımı

| Alıcı | Veri | Amaç |
|--------|------|------|
| Google (AdMob) | Reklam kimliği, IP tabanlı yaklaşık konum, reklam etkileşimleri, teşhis/kilitlenme sinyalleri | Reklam, analiz, sahtekarlık önleme |
| Expo / Google FCM / Apple APNs | Push token, bildirim içeriği | Bildirim iletimi |
| Supabase (barındırma) | Push kaydı, anonim fiyat okumaları | Altyapı |

## İzinler (Play “App permissions” / açıklama metni)

| İzin | Kullanıcıya açıklama |
|------|----------------------|
| **POST_NOTIFICATIONS** | Seçtiğiniz şehir ve yakıt türleri için fiyat uyarıları ve haftalık özet göndermek için kullanılır. İsteğe bağlıdır. |
| **ACCESS_COARSE_LOCATION** | Yalnızca cihazınızda bulunduğunuz ili tahmin etmek için kullanılır; koordinatlar bizim sunucumuza gönderilmez. İsteğe bağlıdır. |

`ACCESS_FINE_LOCATION` ve `ACCESS_BACKGROUND_LOCATION` **istenmez** (`app.json` → `blockedPermissions`).

## Veri güvenliği

- Kullanıcı verileri sunucuya giderken **TLS** kullanılır.
- Push token tablosu: istemci doğrudan okuyamaz; RPC ile yazılır.

## Silme ve kullanıcı kontrolleri

- Bildirim anahtarlarını kapatma → sunucu kaydı güncellenir.
- Tam silme: **ets123main@gmail.com** (kurulum kimliği / push token silme talebi).
- Yerel veriler: Android uygulama bilgilerinden depolamayı temizleme veya uygulamayı kaldırma.

## Politika URL’si

Mağaza listesinde gösterilecek gizlilik politikası: GitHub Pages `docs/index.html` (Pages etkinleştirildiğinde `https://ekremtezcansaridag.github.io/YakitRadar/`) veya `EXPO_PUBLIC_PRIVACY_POLICY_URL` ile yapılandırılan URL.
