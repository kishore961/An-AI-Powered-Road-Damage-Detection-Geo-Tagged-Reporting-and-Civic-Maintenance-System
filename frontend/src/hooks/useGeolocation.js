import { useCallback, useState } from 'react';

function friendlyGeolocationError(err) {
  if (!err) return 'Unable to determine your GPS location.';
  if (err.code === 1) {
    return 'Location permission was denied. No coordinates were saved or substituted. Allow location access in your browser settings to capture your real GPS position.';
  }
  if (err.code === 2) {
    return 'Location information is currently unavailable from your device or network. No coordinates were substituted.';
  }
  if (err.code === 3) {
    return 'Location request timed out. Please try again outdoors or check your device location settings.';
  }
  return err.message || 'Unable to determine your GPS location.';
}

/**
 * Reusable Browser Geolocation API hook.
 *
 * STRICT HONESTY GUARANTEE:
 * - Only returns real coordinates reported by `navigator.geolocation`.
 * - Never invents, defaults, or substitutes fake coordinates when denied or unavailable.
 */
export function useGeolocation() {
  const isSupported = typeof navigator !== 'undefined' && 'geolocation' in navigator;

  const [status, setStatus] = useState('idle'); // idle | locating | success | error
  const [coords, setCoords] = useState(null);
  const [error, setError] = useState('');

  const captureLocation = useCallback(() => {
    setError('');

    if (!isSupported) {
      setCoords(null);
      setStatus('error');
      setError('This browser does not support the Geolocation API. No coordinates were substituted.');
      return;
    }

    setStatus('locating');
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setCoords({
          latitude: Number(position.coords.latitude.toFixed(6)),
          longitude: Number(position.coords.longitude.toFixed(6)),
          accuracy:
            typeof position.coords.accuracy === 'number'
              ? Number(position.coords.accuracy.toFixed(1))
              : null,
          capturedAt: new Date(position.timestamp).toISOString(),
        });
        setStatus('success');
      },
      (geoError) => {
        setCoords(null);
        setStatus('error');
        setError(friendlyGeolocationError(geoError));
      },
      {
        enableHighAccuracy: true,
        timeout: 12000,
        maximumAge: 0,
      }
    );
  }, [isSupported]);

  const clearLocation = useCallback(() => {
    setCoords(null);
    setError('');
    setStatus('idle');
  }, []);

  return {
    isSupported,
    status,
    coords,
    error,
    captureLocation,
    clearLocation,
  };
}
