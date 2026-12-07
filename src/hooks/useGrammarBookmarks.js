import { useCallback, useSyncExternalStore } from 'react';

/**
 * Saved grammar words ("word bookmarks").
 *
 * A tiny localStorage-backed external store so the grammar modal and the
 * Bookmarks page stay in sync instantly (and across browser tabs) without
 * touching the large Quran context.
 */

export const GRAMMAR_BOOKMARKS_STORAGE_KEY = 'quran_grammar_bookmarks';

const EMPTY = [];
const listeners = new Set();
let cache = null;

const readStorage = () => {
  if (typeof window === 'undefined') return EMPTY;
  try {
    const raw = window.localStorage.getItem(GRAMMAR_BOOKMARKS_STORAGE_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed.filter((item) => item && item.id && item.word) : EMPTY;
  } catch {
    return EMPTY;
  }
};

const getSnapshot = () => {
  if (cache === null) cache = readStorage();
  return cache;
};

const getServerSnapshot = () => EMPTY;

const emit = () => listeners.forEach((listener) => listener());

const write = (next) => {
  cache = next;
  try {
    window.localStorage.setItem(GRAMMAR_BOOKMARKS_STORAGE_KEY, JSON.stringify(next));
  } catch (error) {
    console.error('Failed to persist saved grammar words:', error);
  }
  emit();
};

const subscribe = (listener) => {
  listeners.add(listener);
  const onStorage = (event) => {
    if (event.key === GRAMMAR_BOOKMARKS_STORAGE_KEY) {
      cache = readStorage();
      emit();
    }
  };
  if (typeof window !== 'undefined') window.addEventListener('storage', onStorage);
  return () => {
    listeners.delete(listener);
    if (typeof window !== 'undefined') window.removeEventListener('storage', onStorage);
  };
};

export const getGrammarBookmarkId = (word) =>
  word ? `${word.surahNumber ?? ''}:${word.ayahNumber ?? ''}:${word.position ?? ''}` : '';

/** Strip heavy / transient fields (the whole surah word list) before persisting. */
const toSnapshot = (word) => {
  const { wordsInAyah, ...rest } = word || {};
  try {
    return JSON.parse(JSON.stringify(rest));
  } catch {
    return rest;
  }
};

export const toggleGrammarBookmark = (word) => {
  const id = getGrammarBookmarkId(word);
  if (!id) return null;
  const current = getSnapshot();
  if (current.some((item) => item.id === id)) {
    write(current.filter((item) => item.id !== id));
    return 'removed';
  }
  write([{ id, savedAt: Date.now(), word: toSnapshot(word) }, ...current]);
  return 'added';
};

export const removeGrammarBookmark = (id) => {
  const current = getSnapshot();
  const removed = current.find((item) => item.id === id) || null;
  if (removed) write(current.filter((item) => item.id !== id));
  return removed;
};

/** Re-insert a previously removed item (used for "Undo"). */
export const restoreGrammarBookmark = (item) => {
  if (!item?.id) return;
  const current = getSnapshot();
  if (current.some((existing) => existing.id === item.id)) return;
  write([item, ...current].sort((a, b) => (b.savedAt || 0) - (a.savedAt || 0)));
};

const useGrammarBookmarks = () => {
  const items = useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);
  const isSaved = useCallback((id) => items.some((item) => item.id === id), [items]);
  return {
    items,
    isSaved,
    toggle: toggleGrammarBookmark,
    remove: removeGrammarBookmark,
    restore: restoreGrammarBookmark
  };
};

export default useGrammarBookmarks;
