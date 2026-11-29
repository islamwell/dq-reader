import fs from 'node:fs';
import path from 'node:path';
import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import GrammarBottomSheet from '../grammar/GrammarBottomSheet';

// Keep real Framer Motion: mocking it hides the retained exit layer.
const grammar = JSON.parse(
  fs.readFileSync(path.resolve(process.cwd(), 'public/data/grammar/surah_103.json'), 'utf8')
);
const words = Object.values(grammar.ayahs).flatMap((ayah) =>
  ayah.words.map((word) => ({
    ...word,
    ayahNumber: ayah.verse_number,
    surahNumber: 103
  }))
);

describe('Grammar sheet dismissal after word changes', () => {
  it.each(['close button', 'Escape', 'outside tap'])(
    'removes the entire touch layer after %s, even after switching words and tabs',
    async (method) => {
      const onClose = vi.fn();
      const sheet = (word) => (
        <div>
          <button data-testid="outside">Outside reader area</button>
          <GrammarBottomSheet word={word} onClose={onClose} />
        </div>
      );
      const { rerender } = render(sheet(words[0]));
      rerender(sheet(words[1]));
      fireEvent.click(screen.getByRole('tab', { name: /Insight/ }));
      rerender(sheet(words[13]));
      fireEvent.click(screen.getByRole('tab', { name: /Facts/ }));

      if (method === 'close button') {
        fireEvent.click(screen.getByRole('button', { name: 'Close grammar panel' }));
      } else if (method === 'Escape') {
        fireEvent.keyDown(window, { key: 'Escape' });
      } else {
        fireEvent.pointerDown(screen.getByTestId('outside'));
        fireEvent.pointerUp(screen.getByTestId('outside'));
      }
      expect(onClose).toHaveBeenCalledOnce();
      rerender(sheet(null));

      await waitFor(() => {
        expect(screen.queryByTestId('grammar-floating-wrapper')).not.toBeInTheDocument();
        expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
      });
      // A subsequent word must still open normally after dismissal.
      rerender(sheet(words[4]));
      expect(screen.getByRole('dialog')).toHaveAttribute(
        'aria-label', `Grammar details for ${words[4].text_uthmani}`
      );
    }
  );
});
