import * as THREE from 'three';

export const THEMES = [
  { id: 'teal-dark', label: 'Teal Dark' },
  { id: 'warm-light', label: 'Warm Light' },
  { id: 'blue-dark', label: 'Blue Dark' },
] as const;

export type ThemeId = (typeof THEMES)[number]['id'];

// index.html reads the same key before first paint.
export const THEME_STORAGE_KEY = 'medis.theme';
export const DEFAULT_THEME: ThemeId = 'teal-dark';

export function isThemeId(value: unknown): value is ThemeId {
  return THEMES.some((theme) => theme.id === value);
}

export function currentTheme(): ThemeId {
  const value = document.documentElement.dataset.theme;
  return isThemeId(value) ? value : DEFAULT_THEME;
}

export function isDarkTheme(): boolean {
  return currentTheme() !== 'warm-light';
}

export function themeColor(token: string, fallback: number): THREE.Color {
  const value = getComputedStyle(document.documentElement).getPropertyValue(`--${token}`).trim();
  return new THREE.Color(value || fallback);
}

/** Fired after the theme changes, for things CSS cannot restyle (the 3D backdrop). */
export const THEME_EVENT = 'medis:theme';

export function applyTheme(theme: ThemeId, save = true): void {
  document.documentElement.dataset.theme = theme;
  const meta = document.querySelector('meta[name="theme-color"]');
  const base = getComputedStyle(document.documentElement).getPropertyValue('--surface-base').trim();
  if (meta && base) meta.setAttribute('content', base);
  try {
    if (save) window.localStorage.setItem(THEME_STORAGE_KEY, theme);
  } catch {
    // Private browsing can refuse storage; the theme then lasts for this visit only.
  }
  window.dispatchEvent(new Event(THEME_EVENT));
}
