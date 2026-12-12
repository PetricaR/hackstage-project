/**
 * Delivered pixel sizes per output format — the display half of `services/formats.py`.
 *
 * The backend settles every brief onto one of these ratios (defaulting to Google's square
 * when the brief doesn't name one), so the only job here is to say what the exported file
 * will actually measure. Keep in step with the backend table.
 */

export const DEFAULT_FORMAT = '1:1'

export const FORMAT_SPECS: Record<string, { size: string; label: string }> = {
  '1:1': { size: '1200×1200', label: 'Square — required Google Ads asset; Meta feed' },
  '1.91:1': { size: '1200×628', label: 'Landscape — required Google Ads asset' },
  '4:5': { size: '1080×1350', label: 'Portrait — Meta feed, mobile-first' },
  '9:16': { size: '1080×1920', label: 'Story — Stories, Shorts, Reels, TikTok' },
  '16:9': { size: '1920×1080', label: 'Wide — in-store screens, YouTube' },
  '21:9': { size: '1920×823', label: 'Ultra-wide — website hero banner' },
  '3:2': { size: '1200×800', label: 'Card — website and app tiles' },
  '2:3': { size: '800×1200', label: 'Card portrait — website and app tiles' },
  '5:4': { size: '1200×960', label: 'Near-square — newsletter and app cards' },
  '3:4': { size: '900×1200', label: 'Portrait — catalogue, digital leaflet' },
  '4:3': { size: '1200×900', label: 'Landscape — catalogue, digital leaflet' },
}

export function formatSpec(ratio: string | null | undefined) {
  return FORMAT_SPECS[(ratio ?? '').trim()] ?? FORMAT_SPECS[DEFAULT_FORMAT]
}
