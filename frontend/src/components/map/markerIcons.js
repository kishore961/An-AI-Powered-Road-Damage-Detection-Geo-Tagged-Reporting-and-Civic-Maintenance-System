import L from 'leaflet';

const STATUS_COLORS = {
  submitted: '#0b1f3a',
  under_review: '#d97706',
  verified: '#0d9488',
  in_progress: '#0284c7',
  resolved: '#10b981',
  rejected: '#dc2626',
};

/**
 * Custom SVG pin icon colored by complaint status.
 * Uses L.divIcon so Vite production builds never suffer broken default PNG marker paths.
 */
export function createStatusMarkerIcon(status) {
  const fill = STATUS_COLORS[status] || '#0d9488';
  const html = `
    <svg xmlns="http://www.w3.org/2000/svg" width="30" height="38" viewBox="0 0 30 38">
      <path d="M15 0C6.716 0 0 6.716 0 15c0 10.5 15 23 15 23s15-12.5 15-23C30 6.716 23.284 0 15 0z" fill="${fill}" stroke="#ffffff" stroke-width="2"/>
      <circle cx="15" cy="14" r="5.5" fill="#ffffff"/>
    </svg>
  `;
  return L.divIcon({
    className: 'rc-map-pin',
    html,
    iconSize: [30, 38],
    iconAnchor: [15, 38],
    popupAnchor: [0, -34],
  });
}

export function createUserGpsIcon() {
  const html = `
    <div style="
      width: 18px;
      height: 18px;
      border-radius: 50%;
      background: #2563eb;
      border: 3px solid #ffffff;
      box-shadow: 0 0 0 4px rgba(37,99,235,0.28);
    "></div>
  `;
  return L.divIcon({
    className: 'rc-gps-dot',
    html,
    iconSize: [18, 18],
    iconAnchor: [9, 9],
    popupAnchor: [0, -10],
  });
}
