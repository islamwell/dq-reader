import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import fs from 'node:fs';
import path from 'node:path';
import AyahGrammarText from '../grammar/AyahGrammarText';
import GrammarToggle from '../grammar/GrammarToggle';
import GrammarBottomSheet from '../grammar/GrammarBottomSheet';
import { CLEAN_INLINE_GRAMMAR_SURAHS, getIsmCaseMeta } from '../grammar/sarfStyles';

const surah99 = JSON.parse(
  fs.readFileSync(path.resolve(process.cwd(), 'public/data/grammar/surah_99.json'), 'utf8')
);
const surah101 = JSON.parse(
  fs.readFileSync(path.resolve(process.cwd(), 'public/data/grammar/surah_101.json'), 'utf8')
);
const quranVerses = JSON.parse(
  fs.readFileSync(path.resolve(process.cwd(), 'public/data/quran-verses.json'), 'utf8')
);

const mockContextState = {
  grammarMode: 'colored',
  theme: 'light',
  selectedGrammarWord: null,
  setSelectedGrammarWord: vi.fn(),
  grammarData: {
    99: surah99,
    101: surah101
  },
  showInterlinear: true,
  setShowInterlinear: vi.fn(),
  toggleGrammarMode: vi.fn(),
  setGrammarMode: vi.fn()
};

vi.mock('../../contexts/QuranContext', () => ({
  useQuranData: () => mockContextState,
  GRAMMAR_SURAHS: new Set([1, 32, 99, 100, 101, 103])
}));

const getSurahWords = (surah) =>
  Object.values(surah.ayahs)
    .sort((a, b) => a.verse_number - b.verse_number)
    .flatMap((ayah) =>
      ayah.words.map((word) => ({
        ...word,
        surahNumber: surah.surah_number,
        ayahNumber: ayah.verse_number,
        color_palette: surah.color_palette,
        wordsInAyah: ayah.words
      }))
    );

describe('Surahs 99 (Az-Zalzalah) & 101 (Al-Qāriʿah) following Surah 1 model', () => {
  beforeEach(() => {
    mockContextState.grammarMode = 'colored';
    mockContextState.theme = 'light';
    mockContextState.selectedGrammarWord = null;
    mockContextState.setSelectedGrammarWord = vi.fn();
  });

  it.each([
    { surah: surah99, num: 99, ayahs: 8, wordsCount: 36, minFam: 1 },
    { surah: surah101, num: 101, ayahs: 11, wordsCount: 36, minFam: 1 }
  ])('matches quran-verses.json verbatim and fulfills full Surah 1 schema for Surah $num', ({ surah, num, ayahs, wordsCount, minFam }) => {
    expect(surah.surah_number).toBe(num);
    expect(surah.enhanced).toBe(true);
    expect(surah.version).toBe(2);
    expect(surah.color_palette).toBe('surah_103');
    expect(Object.keys(surah.ayahs)).toHaveLength(ayahs);

    const allWords = getSurahWords(surah);
    expect(allWords).toHaveLength(wordsCount);

    const expectedVerses = quranVerses[String(num)].verses;
    expect(expectedVerses).toHaveLength(ayahs);

    expectedVerses.forEach((expected) => {
      const ayah = surah.ayahs[String(expected.verse_number)];
      expect(ayah).toBeDefined();
      expect(ayah.words.map((w) => w.text_uthmani).join(' ')).toBe(expected.text_uthmani);

      ayah.words.forEach((word) => {
        expect(word.segments.map((s) => s.text).join('')).toBe(word.text_uthmani);
        expect(word.ending_note?.badge).toBeTruthy();
        expect(word.ending_note?.title).toBeTruthy();
        expect(word.ending_note?.trigger_ar).toBeTruthy();
        expect(word.ending_note?.target_ar).toBeTruthy();
        expect(word.ending_note?.reason).toBeTruthy();
        expect(word.in_verse?.a?.ar).toBeTruthy();
        expect(word.in_verse?.b?.ar).toBeTruthy();
        expect(word.in_verse?.result).toBeTruthy();
        expect(word.irab?.en).toBeTruthy();
        expect(word.insight?.en).toBeTruthy();
        expect(word.synonym?.ar).toBeTruthy();
        expect(word.synonym?.en).toBeTruthy();
        expect(word.opposite?.ar).toBeTruthy();
        expect(word.opposite?.en).toBeTruthy();

        if (word.primary_category === 'ism') {
          const caseMeta = getIsmCaseMeta(word);
          expect(['rafa', 'nasab', 'jar']).toContain(caseMeta.key);
        }

        if (word.sarf?.noun && !/\bplur|\bdual\b/i.test(word.sarf.noun.number_en || '')) {
          expect(word.sarf.noun.plural_ar || word.sarf.noun.plural_note).toBeTruthy();
        }

        if (word.sarf?.verb) {
          const ct = word.sarf.verb.conjugation_table;
          expect(ct).toBeTruthy();
          expect(ct.rows.length).toBeGreaterThanOrEqual(5);
          expect(ct.passive.length).toBeGreaterThanOrEqual(2);
          expect(ct.imperative.length).toBeGreaterThanOrEqual(3);
        }

        if (word.sarf?.family) {
          expect(word.sarf.family.length).toBeGreaterThanOrEqual(minFam);
          word.sarf.family.forEach((fam) => {
            const [sNum, aNum] = fam.ref.split(':');
            const targetVerse = quranVerses[sNum]?.verses?.find(
              (v) => v.verse_number === Number(aNum)
            );
            expect(targetVerse).toBeDefined();
            expect(targetVerse.text_uthmani).toContain(fam.ar);
          });
        }
      });
    });
  });

  it('renders clean inline flow + wavy-mudaf bracket on Surah 99 Ayah 7 and clean flow on Surah 101', () => {
    expect(CLEAN_INLINE_GRAMMAR_SURAHS.has(99)).toBe(true);
    expect(CLEAN_INLINE_GRAMMAR_SURAHS.has(101)).toBe(true);

    const { container, rerender } = render(
      <AyahGrammarText words={surah99.ayahs['7'].words} surahNumber={99} ayahNumber={7} />
    );
    expect(container.querySelector('.interlinear-word')).toBeNull();
    expect(container.querySelector('.border-b')).toBeNull();
    expect(screen.getAllByTestId('idafa-bracket')).toHaveLength(1);
    expect(container.querySelectorAll('[data-arabic-word="true"]')).toHaveLength(6);

    rerender(
      <AyahGrammarText words={surah101.ayahs['4'].words} surahNumber={101} ayahNumber={4} />
    );
    expect(container.querySelector('.interlinear-word')).toBeNull();
    expect(container.querySelectorAll('[data-arabic-word="true"]')).toHaveLength(5);
  });

  it('renders Red/Green/Yellow GrammarToggle without interlinear-toggle for Surahs 99 and 101', () => {
    const { container, rerender } = render(<GrammarToggle surahNumber={99} />);
    expect(screen.queryByTestId('interlinear-toggle')).not.toBeInTheDocument();
    expect(container.querySelector('.bg-red-600')).toBeTruthy();
    expect(container.querySelector('.bg-emerald-600')).toBeTruthy();
    expect(container.querySelector('.bg-yellow-500')).toBeTruthy();

    rerender(<GrammarToggle surahNumber={101} />);
    expect(screen.queryByTestId('interlinear-toggle')).not.toBeInTheDocument();
    expect(container.querySelector('.bg-red-600')).toBeTruthy();
    expect(container.querySelector('.bg-emerald-600')).toBeTruthy();
    expect(container.querySelector('.bg-yellow-500')).toBeTruthy();
  });

  it('displays Rafa/Nasab/Jar, plural subtitle, synonym/opposite, Same Root, and no duplicate cards in GrammarBottomSheet for Surahs 99 & 101', () => {
    const alArd = getSurahWords(surah99).find((w) => w.ayahNumber === 1 && w.position === 3);
    const onOpenAyah = vi.fn();
    const { rerender } = render(
      <GrammarBottomSheet word={alArd} onClose={vi.fn()} onOpenAyah={onOpenAyah} />
    );

    expect(screen.queryByText('Small word')).not.toBeInTheDocument();
    expect(screen.queryByText('one single noun')).not.toBeInTheDocument();
    expect(screen.queryByText('Count & Gender')).not.toBeInTheDocument();
    expect(screen.queryByTestId('root-summary-card')).not.toBeInTheDocument();
    expect(screen.getByTestId('ism-case-pill')).toHaveTextContent('Rafa');
    expect(screen.getByTestId('feature-group-form-col')).toHaveTextContent(alArd.sarf.noun.plural_ar);
    expect(screen.getByTestId('root-synonym-opposite')).toHaveTextContent(alArd.synonym.ar);
    expect(screen.getByTestId('same-root-family-section')).toHaveTextContent(/Same Root/i);

    const isha = getSurahWords(surah101).find((w) => w.ayahNumber === 7 && w.position === 3);
    rerender(<GrammarBottomSheet word={isha} onClose={vi.fn()} onOpenAyah={onOpenAyah} />);
    expect(screen.getByTestId('ism-case-pill')).toHaveTextContent('Jar');
    expect(screen.getByTestId('feature-group-form-col')).toHaveTextContent(isha.sarf.noun.plural_ar);
    expect(screen.getByTestId('root-synonym-opposite')).toHaveTextContent(isha.opposite.ar);

    const famBtn = screen.getByRole('button', { name: /Surah 69, Ayah 21/i });
    fireEvent.click(famBtn);
    expect(onOpenAyah).toHaveBeenCalledWith(69, 21);
  });
});
