import * as Location from 'expo-location'
import { provinceCenters } from './provinceCenters'

const LOCATION_TIMEOUT_MS = 10000
const LAST_KNOWN_MAX_AGE_MS = 6 * 60 * 60 * 1000
const LAST_KNOWN_REQUIRED_ACCURACY_M = 25000

function createLocationError(code, extra = {}) {
  const error = new Error(code)
  error.code = code
  Object.assign(error, extra)
  return error
}

function toRadians(degrees) {
  return (degrees * Math.PI) / 180
}

function distanceKm(lat1, lon1, lat2, lon2) {
  const earthRadiusKm = 6371
  const dLat = toRadians(lat2 - lat1)
  const dLon = toRadians(lon2 - lon1)
  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2)
    + Math.cos(toRadians(lat1)) * Math.cos(toRadians(lat2)) * Math.sin(dLon / 2) * Math.sin(dLon / 2)
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a))
  return earthRadiusKm * c
}

export function nearestProvinceByCoordinates(latitude, longitude) {
  let nearest = provinceCenters[0]?.name ?? 'Ankara'
  let bestDistance = Infinity

  for (const center of provinceCenters) {
    const d = distanceKm(latitude, longitude, center.latitude, center.longitude)
    if (d < bestDistance) {
      bestDistance = d
      nearest = center.name
    }
  }

  return nearest
}

async function getCurrentCoordinates() {
  const permission = await Location.requestForegroundPermissionsAsync()
  if (permission.status !== 'granted') {
    throw createLocationError('permission_denied', {
      canAskAgain: permission.canAskAgain !== false,
    })
  }

  const servicesEnabled = await Location.hasServicesEnabledAsync().catch(() => true)
  if (!servicesEnabled) {
    throw createLocationError('location_disabled')
  }

  const recentLastKnown = await Location.getLastKnownPositionAsync({
    maxAge: LAST_KNOWN_MAX_AGE_MS,
    requiredAccuracy: LAST_KNOWN_REQUIRED_ACCURACY_M,
  }).catch(() => null)

  if (recentLastKnown?.coords) {
    return {
      latitude: recentLastKnown.coords.latitude,
      longitude: recentLastKnown.coords.longitude,
    }
  }

  let timeoutId
  const timeoutPromise = new Promise((_, reject) => {
    timeoutId = setTimeout(() => reject(createLocationError('timeout')), LOCATION_TIMEOUT_MS)
  })

  try {
    const position = await Promise.race([
      Location.getCurrentPositionAsync({
        accuracy: Location.Accuracy.Low,
      }),
      timeoutPromise,
    ])
    return {
      latitude: position.coords.latitude,
      longitude: position.coords.longitude,
    }
  } catch (error) {
    const fallbackLastKnown = await Location.getLastKnownPositionAsync().catch(() => null)
    if (fallbackLastKnown?.coords) {
      return {
        latitude: fallbackLastKnown.coords.latitude,
        longitude: fallbackLastKnown.coords.longitude,
      }
    }
    throw error
  } finally {
    if (timeoutId) {
      clearTimeout(timeoutId)
    }
  }
}

/** Koordinatlar sunucuya gönderilmez; yalnızca cihaz içi Haversine ile il adı döner. */
export async function resolveHomeCityFromDeviceLocation() {
  const { latitude, longitude } = await getCurrentCoordinates()
  return nearestProvinceByCoordinates(latitude, longitude)
}
