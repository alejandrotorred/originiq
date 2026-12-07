"use client";

// The chosen language, kept in the browser (localStorage) so it survives a
// reload. No server work: the server always renders English, and the browser
// switches to the saved language as soon as the page starts (a short flash of
// English on first paint is the known cost of keeping pages static).

import { useSyncExternalStore } from "react";
import { copy, DEFAULT_LOCALE, LOCALES, type Copy, type Locale } from "./copy";

const STORAGE_KEY = "originiq:locale";
const listeners = new Set<() => void>();
let current: Locale | null = null;

export function isLocale(value: unknown): value is Locale {
  return typeof value === "string" && (LOCALES as string[]).includes(value);
}

function readSaved(): Locale {
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    return isLocale(saved) ? saved : DEFAULT_LOCALE;
  } catch {
    return DEFAULT_LOCALE; // storage blocked (private mode, strict settings)
  }
}

function getSnapshot(): Locale {
  if (current === null) current = readSaved();
  return current;
}

function subscribe(onChange: () => void): () => void {
  listeners.add(onChange);
  // Another tab changed the language: follow it.
  const onStorage = (e: StorageEvent) => {
    if (e.key === STORAGE_KEY) {
      current = readSaved();
      onChange();
    }
  };
  window.addEventListener("storage", onStorage);
  return () => {
    listeners.delete(onChange);
    window.removeEventListener("storage", onStorage);
  };
}

export function setLocale(locale: Locale): void {
  current = locale;
  try {
    window.localStorage.setItem(STORAGE_KEY, locale);
  } catch {
    // Not saved, but still switched for this page.
  }
  listeners.forEach((notify) => notify());
}

/** The saved language, for code outside React (the API client sends it to the
 * backend as Accept-Language so flag texts come back in this language, D-041). */
export function currentLocale(): Locale {
  return typeof window === "undefined" ? DEFAULT_LOCALE : getSnapshot();
}

/** The active language. Server render and first client render use English. */
export function useLocale(): Locale {
  return useSyncExternalStore(subscribe, getSnapshot, () => DEFAULT_LOCALE);
}

/** All UI text in the active language. */
export function useT(): Copy {
  return copy[useLocale()];
}
