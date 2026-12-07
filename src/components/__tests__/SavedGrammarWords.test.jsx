import React from 'react';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import SavedWordsPanel from '../grammar/SavedWordsPanel';
import GrammarBottomSheet from '../grammar/GrammarBottomSheet';
import {
  toggleGrammarBookmark,
  getGrammarBookmarkId,
  GRAMMAR_BOOKMARKS_STORAGE_KEY
} from '../../hooks/useGrammarBookmarks';

vi.mock('react-hot-toast', () => {
  const t = vi.fn();
  t.success = vi.fn();
  t.dismiss = vi.fn();
  return { default: t };
});

const word = {
  surahNumber: 103,
  ayahNumber: 1,
  position: 1,
  text_uthmani: 'وَٱلْعَصْرِ',
  translation: 'By time',
  segments: [{ text: 'وَٱلْعَصْرِ', category: 'ism' }],
  wordsInAyah: [{ position: 1 }, { position: 2 }]
};

describe('Saved grammar words', () => {
  beforeEach(() => {
    act(() => {
      // Store keeps an in-memory cache; reset it via the public API.
      if (toggleGrammarBookmark(word) === 'added') toggleGrammarBookmark(word);
    });
  });

  it('persists a snapshot without the heavy word list and toggles off', () => {
    expect(toggleGrammarBookmark(word)).toBe('added');
    const calls = localStorage.setItem.mock.calls.filter(([k]) => k === GRAMMAR_BOOKMARKS_STORAGE_KEY);
    const saved = JSON.parse(calls[calls.length - 1][1]);
    expect(saved[0].id).toBe(getGrammarBookmarkId(word));
    expect(saved[0].word.wordsInAyah).toBeUndefined();
    expect(toggleGrammarBookmark(word)).toBe('removed');
  });

  it('Review button is not treated as an outside click by the open grammar modal', () => {
    act(() => { toggleGrammarBookmark(word); });
    const onClose = vi.fn();
    render(
      <>
        <SavedWordsPanel theme="blue" surahLookup={{}} onStudy={vi.fn()} onOpenAyah={vi.fn()} />
        <GrammarBottomSheet word={word} theme="blue" onClose={onClose} />
      </>
    );
    const review = screen.getByTestId('saved-words-review');
    fireEvent.pointerDown(review);
    fireEvent.pointerUp(review);
    fireEvent.click(review);
    expect(onClose).not.toHaveBeenCalled();
  });

  it('renders saved words and opens study mode', () => {
    const onStudy = vi.fn();
    render(<SavedWordsPanel theme="blue" surahLookup={{ 103: { name_simple: 'Al-Asr' } }} onStudy={onStudy} onOpenAyah={vi.fn()} />);
    expect(screen.getByText('No saved words yet')).toBeTruthy();

    act(() => { toggleGrammarBookmark(word); });
    expect(screen.getByText('By time')).toBeTruthy();
    expect(screen.getByText('Al-Asr')).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: /^Study$/ }));
    expect(onStudy).toHaveBeenCalledTimes(1);
    expect(onStudy.mock.calls[0][0].id).toBe('103:1:1');
  });
});
