import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';
import fs from 'node:fs';
import path from 'node:path';
import AyahGrammarText from '../grammar/AyahGrammarText';
import GrammarToggle from '../grammar/GrammarToggle';
import GrammarBottomSheet from '../grammar/GrammarBottomSheet';
import { CLEAN_INLINE_GRAMMAR_SURAHS, getIsmCaseMeta } from '../grammar/sarfStyles';

const surah1 = JSON.parse(
  fs.readFileSync(path.resolve(process.cwd(), 'public/data/grammar/surah_1.json'), 'utf8')
);
const surah100 = JSON.parse(
  fs.readFileSync(path.resolve(process.cwd(), 'public/data/grammar/surah_100.json'), 'utf8')
);
const surah103 = JSON.parse(
  fs.readFileSync(path.resolve(process.cwd(), 'public/data/grammar/surah_103.json'), 'utf8')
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
    1: surah1,
    100: surah100,
    103: surah103,
  },
  showInterlinear: true,
  setShowInterlinear: vi.fn(),
  toggleGrammarMode: vi.fn(),
  setGrammarMode: vi.fn(),
};

vi.mock('../../contexts/QuranContext', () => ({
  useQuranData: () => mockContextState,
  GRAMMAR_SURAHS: new Set([1, 32, 100, 103]),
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
        wordsInAyah: ayah.words,
      }))
    );

describe('Surah Al-Fatiha (Surah 1) grammar data & clean inline UX', () => {
  beforeEach(() => {
    mockContextState.grammarMode = 'colored';
    mockContextState.theme = 'light';
    mockContextState.selectedGrammarWord = null;
    mockContextState.setSelectedGrammarWord = vi.fn();
    mockContextState.toggleGrammarMode = vi.fn();
    mockContextState.setGrammarMode = vi.fn();
  });

  it('matches public/data/quran-verses.json Uthmani text verbatim across all 7 ayahs (29 words)', () => {
    expect(surah1.surah_number).toBe(1);
    expect(surah1.enhanced).toBe(true);
    expect(surah1.version).toBe(2);
    expect(surah1.color_palette).toBe('surah_103');
    expect(Object.keys(surah1.ayahs)).toHaveLength(7);

    const allWords = getSurahWords(surah1);
    expect(allWords).toHaveLength(29);

    const expectedVerses = quranVerses['1'].verses;
    expect(expectedVerses).toHaveLength(7);

    expectedVerses.forEach((expected) => {
      const ayah = surah1.ayahs[String(expected.verse_number)];
      expect(ayah).toBeDefined();
      expect(ayah.verse_number).toBe(expected.verse_number);
      const joinedWords = ayah.words.map((w) => w.text_uthmani).join(' ');
      expect(joinedWords).toBe(expected.text_uthmani);

      ayah.words.forEach((word) => {
        expect(word.segments.map((s) => s.text).join('')).toBe(word.text_uthmani);
        expect(word.ending_note).toBeTruthy();
        expect(word.in_verse).toBeTruthy();
        expect(word.irab).toBeTruthy();
        expect(word.synonym?.ar).toBeTruthy();
        expect(word.synonym?.en).toBeTruthy();
        expect(word.opposite?.ar).toBeTruthy();
        expect(word.opposite?.en).toBeTruthy();
        if (word.sarf?.root) {
          expect(Array.isArray(word.sarf.family)).toBe(true);
          expect(word.sarf.family.length).toBeGreaterThanOrEqual(3);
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

    const rootedWords = allWords.filter((w) => w.sarf?.root);
    expect(rootedWords).toHaveLength(23);
  });

  it('includes complete 7-row Past/Present/Command conjugation tables (no imperative section) for all 4 verbs and masdar for all 29 words in Surah 1', () => {
    const words = getSurahWords(surah1);
    expect(words).toHaveLength(29);
    words.forEach((word) => {
      expect(word.masdar?.ar).toBeTruthy();
      expect(word.masdar?.en).toBeTruthy();
    });

    const verbs = words.filter((w) => w.segments.some((s) => s.tag === 'V'));
    expect(verbs.map((v) => `${v.ayahNumber}:${v.position}`)).toEqual([
      '5:2',
      '5:4',
      '6:1',
      '7:3',
    ]);

    verbs.forEach((verb) => {
      const ct = verb.sarf?.verb?.conjugation_table;
      expect(ct).toBeTruthy();
      expect(Array.isArray(ct.rows)).toBe(true);
      expect(ct.rows).toHaveLength(7);
      ct.rows.forEach((row) => {
        expect(row.command_ar).toBeTruthy();
        expect(row.command_en).toBeTruthy();
      });
      expect(ct.imperative).toBeUndefined();
      expect(Array.isArray(ct.passive)).toBe(true);
      expect(ct.passive.length).toBeGreaterThanOrEqual(2);
    });
  });

  it('renders Past/Present/Command columns without Spotter Clues or redundant Command section for Surah 1 verbs', () => {
    const nabudu = getSurahWords(surah1).find((w) => w.ayahNumber === 5 && w.position === 2);
    const ihdina = getSurahWords(surah1).find((w) => w.ayahNumber === 6 && w.position === 1);
    const anamta = getSurahWords(surah1).find((w) => w.ayahNumber === 7 && w.position === 3);

    const { rerender } = render(<GrammarBottomSheet word={nabudu} onClose={vi.fn()} />);
    fireEvent.click(screen.getByTestId('open-conjugation-modal'));
    let modal = screen.getByTestId('verb-conjugation-modal');
    expect(within(modal).getByRole('columnheader', { name: /Past/i })).toBeInTheDocument();
    expect(within(modal).getByRole('columnheader', { name: /Present/i })).toBeInTheDocument();
    expect(within(modal).getByRole('columnheader', { name: /Command/i })).toBeInTheDocument();
    expect(within(modal).queryByRole('columnheader', { name: /Spotter Clues/i })).not.toBeInTheDocument();
    expect(within(modal).queryByTestId('conjugation-imperative-section')).not.toBeInTheDocument();
    expect(within(modal).getByTestId('conjugation-ayah-row')).toHaveTextContent('In this Ayah');
    expect(within(modal).getByTestId('conjugation-ayah-row')).toHaveTextContent('نَعْبُدُ');
    expect(within(modal).getByTestId('conjugation-ayah-row')).toHaveTextContent('لِنَعْبُدْ');

    rerender(<GrammarBottomSheet word={ihdina} onClose={vi.fn()} />);
    fireEvent.click(screen.getByTestId('open-conjugation-modal'));
    modal = screen.getByTestId('verb-conjugation-modal');
    expect(within(modal).queryByTestId('conjugation-imperative-section')).not.toBeInTheDocument();
    expect(within(modal).getByTestId('conjugation-ayah-row')).toHaveTextContent('ٱهْدِنَا');
    expect(within(modal).getByTestId('conjugation-ayah-row')).toHaveTextContent('In this Ayah');

    rerender(<GrammarBottomSheet word={anamta} onClose={vi.fn()} />);
    fireEvent.click(screen.getByTestId('open-conjugation-modal'));
    modal = screen.getByTestId('verb-conjugation-modal');
    expect(within(modal).queryByTestId('conjugation-imperative-section')).not.toBeInTheDocument();
    expect(within(modal).getByTestId('conjugation-ayah-row')).toHaveTextContent('أَنْعَمْتَ');
    expect(within(modal).getByTestId('conjugation-ayah-row')).toHaveTextContent('أَنْعِمْ');
    expect(within(modal).getByTestId('conjugation-ayah-row')).toHaveTextContent('In this Ayah');
  });

  it('closes inline Conjugation tab back to Facts when X button is clicked without closing GrammarBottomSheet', () => {
    const nabudu = getSurahWords(surah1).find((w) => w.ayahNumber === 5 && w.position === 2);
    const onClose = vi.fn();

    render(<GrammarBottomSheet word={nabudu} onClose={onClose} />);
    fireEvent.click(screen.getByRole('tab', { name: /Conjugation/i }));
    expect(screen.getByTestId('verb-conjugation-inline')).toBeInTheDocument();
    expect(screen.queryByTestId('facts-panel')).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Close verb conjugation' }));
    expect(screen.queryByTestId('verb-conjugation-inline')).not.toBeInTheDocument();
    expect(screen.getByTestId('facts-panel')).toBeInTheDocument();
    expect(onClose).not.toHaveBeenCalled();
  });

  it('displays Maṣdar tile in Facts panel for Surah 1 verbs and non-derived words', () => {
    const nabudu = getSurahWords(surah1).find((w) => w.ayahNumber === 5 && w.position === 2);
    const anamta = getSurahWords(surah1).find((w) => w.ayahNumber === 7 && w.position === 3);
    const iyyaka = getSurahWords(surah1).find((w) => w.ayahNumber === 5 && w.position === 1);

    const { rerender } = render(<GrammarBottomSheet word={nabudu} onClose={vi.fn()} />);
    expect(screen.getByTestId('masdar-tile')).toHaveTextContent('عِبَادَة');

    rerender(<GrammarBottomSheet word={anamta} onClose={vi.fn()} />);
    expect(screen.getByTestId('masdar-tile')).toHaveTextContent('إِنْعَام');

    rerender(<GrammarBottomSheet word={iyyaka} onClose={vi.fn()} />);
    expect(screen.getByTestId('masdar-tile')).toHaveTextContent(/no maṣdar/i);
  });

  it('uses W shortcut (not B) to save/unsave a word in GrammarBottomSheet and shows W in footer', () => {
    window.localStorage.clear();
    const word = getSurahWords(surah1).find((w) => w.ayahNumber === 1 && w.position === 1);
    render(<GrammarBottomSheet word={word} onClose={vi.fn()} />);

    const saveBtn = screen.getByTestId('grammar-save-word');
    expect(saveBtn).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getByText('W')).toBeInTheDocument();

    // Pressing B must NOT toggle grammar word bookmarking
    fireEvent.keyDown(window, { key: 'b' });
    expect(saveBtn).toHaveAttribute('aria-pressed', 'false');

    // Pressing W toggles saved on and off
    fireEvent.keyDown(window, { key: 'w' });
    expect(saveBtn).toHaveAttribute('aria-pressed', 'true');
    fireEvent.keyDown(window, { key: 'W' });
    expect(saveBtn).toHaveAttribute('aria-pressed', 'false');
  });

  it('gives top clearance in the hero box for tall diacritics like أَنْعَمْتَ', () => {
    const anamta = getSurahWords(surah1).find((w) => w.ayahNumber === 7 && w.position === 3);
    render(<GrammarBottomSheet word={anamta} onClose={vi.fn()} />);

    expect(screen.getByTestId('grammar-hero-stage').className).toContain('pt-6');
    expect(screen.getByTestId('grammar-hero-word').className).toContain('!leading-[1.95]');
  });

  it('excludes Surah 1 from inline interlinear cards and underlines', () => {
    expect(CLEAN_INLINE_GRAMMAR_SURAHS.has(1)).toBe(true);

    const { container } = render(
      <AyahGrammarText
        words={surah1.ayahs['1'].words}
        surahNumber={1}
        ayahNumber={1}
      />
    );

    const buttons = container.querySelectorAll('[data-arabic-word="true"]');
    expect(buttons.length).toBe(4);
    expect(container.querySelector('.interlinear-word')).toBeNull();
    expect(container.querySelector('.border-b')).toBeNull();

    fireEvent.click(buttons[0]);
    expect(mockContextState.setSelectedGrammarWord).toHaveBeenCalledTimes(1);
  });

  it('renders continuous wavy-mudaf brackets without gray dots or "click for grammar" tooltips, positioned below vowels', () => {
    const { container, rerender } = render(
      <AyahGrammarText words={surah1.ayahs['1'].words} surahNumber={1} ayahNumber={1} />
    );
    expect(screen.getAllByTestId('idafa-bracket')).toHaveLength(1);
    expect(screen.queryByTestId('idafa-mudaf-dot')).not.toBeInTheDocument();

    const path1 = screen.getByTestId('idafa-bracket-path');
    expect(path1.getAttribute('d')).toContain('Q ');
    expect(path1.getAttribute('d')).toContain('T ');

    const wordEls = container.querySelectorAll('[data-arabic-word="true"]');
    expect(wordEls).toHaveLength(4);
    wordEls.forEach((el) => {
      expect((el.getAttribute('title') || '').toLowerCase()).not.toContain('click for grammar');
    });

    rerender(
      <AyahGrammarText words={surah1.ayahs['4'].words} surahNumber={1} ayahNumber={4} />
    );
    const groups = screen.getAllByTestId('idafa-bracket-group');
    expect(groups).toHaveLength(2);
    expect(screen.queryByTestId('idafa-mudaf-dot')).not.toBeInTheDocument();
    // Outer bracket spans all three words, inner nested inside it
    expect(groups[0].querySelectorAll('[data-arabic-word="true"]')).toHaveLength(3);
    expect(groups[0].contains(groups[1])).toBe(true);
    expect(groups[1].querySelectorAll('[data-arabic-word="true"]')).toHaveLength(2);

    const brackets = screen.getAllByTestId('idafa-bracket');
    expect(brackets[0].style.pointerEvents).toBe('none');
    expect(brackets[0].style.bottom).toBe('-0.42em');
    expect(brackets[1].style.bottom).toBe('-0.72em');

    fireEvent.click(container.querySelectorAll('[data-arabic-word="true"]')[0]);
    expect(mockContextState.setSelectedGrammarWord).toHaveBeenCalled();
  });

  it('copies the main Arabic word to clipboard when clicked/tapped inside GrammarBottomSheet', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, 'clipboard', {
      value: { writeText },
      configurable: true
    });

    const word = getSurahWords(surah1)[0]; // بِسْمِ
    render(<GrammarBottomSheet word={word} onClose={vi.fn()} />);

    const heroWordBtn = screen.getByTestId('grammar-hero-word');
    fireEvent.click(heroWordBtn);

    expect(writeText).toHaveBeenCalledWith(word.text_uthmani);
    await waitFor(() => {
      expect(screen.getByTestId('grammar-word-copied')).toHaveTextContent('Copied');
    });
  });

  it('renders continuous wavy-mudaf brackets on Surah 100 Ayah 8 (لِحُبِّ ٱلْخَيْرِ) and omits brackets on unknown surah 999', () => {
    const { rerender } = render(
      <AyahGrammarText words={surah100.ayahs['8'].words} surahNumber={100} ayahNumber={8} />
    );
    expect(screen.getAllByTestId('idafa-bracket')).toHaveLength(1);

    rerender(
      <AyahGrammarText words={surah100.ayahs['8'].words} surahNumber={999} ayahNumber={8} />
    );
    expect(screen.queryByTestId('idafa-bracket')).not.toBeInTheDocument();
  });

  it('renders Surah 1 GrammarToggle without interlinear-toggle and shows Red/Green/Yellow dots', () => {
    const { container } = render(<GrammarToggle surahNumber={1} />);
    expect(screen.queryByTestId('interlinear-toggle')).not.toBeInTheDocument();
    expect(container.querySelector('.bg-red-600')).toBeTruthy();
    expect(container.querySelector('.bg-emerald-600')).toBeTruthy();
    expect(container.querySelector('.bg-yellow-500')).toBeTruthy();
  });
});

describe('Ism case (Rafa / Nasab / Jar) classification and modal badges', () => {
  it('classifies every ism word across Surahs 1, 100, and 103 as rafa, nasab, or jar', () => {
    const checkSurah = (surah, expectedCount) => {
      const ismWords = getSurahWords(surah).filter((w) => w.primary_category === 'ism');
      expect(ismWords).toHaveLength(expectedCount);
      ismWords.forEach((word) => {
        const meta = getIsmCaseMeta(word);
        expect(['rafa', 'nasab', 'jar']).toContain(meta.key);
      });
      return ismWords;
    };

    const s1 = checkSurah(surah1, 22);
    const s100 = checkSurah(surah100, 24);
    const s103 = checkSurah(surah103, 7);

    const findWord = (list, ayah, index) =>
      list.find((w) => w.ayahNumber === ayah && w.position === index);

    expect(getIsmCaseMeta(findWord(s1, 1, 1)).key).toBe('jar');
    expect(getIsmCaseMeta(findWord(s1, 1, 2)).key).toBe('jar');
    expect(getIsmCaseMeta(findWord(s1, 2, 1)).key).toBe('rafa');
    expect(getIsmCaseMeta(findWord(s1, 5, 1)).key).toBe('nasab');
    expect(getIsmCaseMeta(findWord(s1, 6, 2)).key).toBe('nasab');
    expect(getIsmCaseMeta(findWord(s1, 7, 2)).key).toBe('jar');

    expect(getIsmCaseMeta(findWord(s100, 6, 2)).key).toBe('nasab');
    expect(getIsmCaseMeta(findWord(s100, 9, 7)).key).toBe('jar');
    expect(getIsmCaseMeta(findWord(s100, 11, 2)).key).toBe('nasab');

    expect(getIsmCaseMeta(findWord(s103, 2, 4)).key).toBe('jar');
    expect(getIsmCaseMeta(findWord(s103, 3, 2)).key).toBe('nasab');
    expect(getIsmCaseMeta(findWord(s103, 3, 5)).key).toBe('nasab');
  });

  it.each([
    { surah: surah1, ayah: 2, index: 1, label: 'Rafa', ar: 'رَفْع', desc: '1:2 ٱلْحَمْدُ' },
    { surah: surah1, ayah: 5, index: 1, label: 'Nasab', ar: 'نَصْب', desc: '1:5 إِيَّاكَ' },
    { surah: surah1, ayah: 6, index: 2, label: 'Nasab', ar: 'نَصْب', desc: '1:6 ٱلصِّرَٰطَ' },
    { surah: surah1, ayah: 1, index: 1, label: 'Jar', ar: 'جَرّ', desc: '1:1 بِسْمِ' },
    { surah: surah1, ayah: 1, index: 2, label: 'Jar', ar: 'جَرّ', desc: '1:1 ٱللَّهِ' },
    { surah: surah1, ayah: 7, index: 2, label: 'Jar', ar: 'جَرّ', desc: '1:7 ٱلَّذِينَ' },
    { surah: surah100, ayah: 6, index: 2, label: 'Nasab', ar: 'نَصْب', desc: '100:6 ٱلْإِنسَـٰنَ' },
    { surah: surah100, ayah: 9, index: 7, label: 'Jar', ar: 'جَرّ', desc: '100:9 ٱلْقُبُورِ' },
    { surah: surah103, ayah: 3, index: 2, label: 'Nasab', ar: 'نَصْب', desc: '103:3 ٱلَّذِينَ' },
    { surah: surah103, ayah: 3, index: 5, label: 'Nasab', ar: 'نَصْب', desc: '103:3 ٱلصَّـٰلِحَـٰتِ' },
    { surah: surah103, ayah: 2, index: 4, label: 'Jar', ar: 'جَرّ', desc: '103:2 خُسْرٍ' },
  ])('displays $label badge inside GrammarBottomSheet for $desc', ({ surah, ayah, index, label, ar }) => {
    const word = getSurahWords(surah).find(
      (w) => w.ayahNumber === ayah && w.position === index
    );
    expect(word).toBeTruthy();

    render(<GrammarBottomSheet word={word} onClose={vi.fn()} />);

    const badge = screen.getByTestId('ism-case-pill');
    expect(badge).toHaveTextContent(label);
    expect(badge).toHaveTextContent(ar);
  });
});

describe('Surah 1 Root synonyms/opposites, Same Root in Qur\'an, and duplicate card removal', () => {
  it('shows Same Root in the Qur\'an, synonym & opposite inside Root card, and removes duplicate Count & Gender and 3-Letter Root cards for noun 1:2 ٱلْحَمْدُ', () => {
    const alHamd = getSurahWords(surah1).find((w) => w.ayahNumber === 2 && w.position === 1);
    const onOpenAyah = vi.fn();

    render(<GrammarBottomSheet word={alHamd} onClose={vi.fn()} onOpenAyah={onOpenAyah} />);

    // Top Singular · Masculine tiles remain visible
    expect(screen.getByText('Singular')).toBeInTheDocument();
    expect(screen.getByText('Masculine')).toBeInTheDocument();

    // Duplicate cards removed
    expect(screen.queryByText('Count & Gender')).not.toBeInTheDocument();
    expect(screen.queryByTestId('root-summary-card')).not.toBeInTheDocument();

    // Synonym & Opposite moved into visual-feature-groups as full-sized .grammar-tile pills
    const featureGroups = screen.getByTestId('visual-feature-groups');
    const rootCard = screen.getByTestId('visual-root-card');
    const lexBlock = screen.getByTestId('root-synonym-opposite');
    expect(featureGroups).toContainElement(lexBlock);
    expect(rootCard).not.toContainElement(lexBlock);
    expect(lexBlock).toHaveTextContent('Related');
    expect(lexBlock).toHaveTextContent(alHamd.synonym.ar);
    expect(lexBlock).toHaveTextContent('Contrast');
    expect(lexBlock).toHaveTextContent(alHamd.opposite.ar);

    // Same Root section renders and is clickable
    expect(screen.getByTestId('same-root-family-section')).toHaveTextContent(
      /Same Root \(ح – م – د\) in the Qur'an/i
    );
    const firstFamilyBtn = screen.getByRole('button', { name: /glorifies Him with His praise/i });
    fireEvent.click(firstFamilyBtn);
    expect(onOpenAyah).toHaveBeenCalledWith(17, 44);
  });

  it('shows Same Root in the Qur\'an and synonym/opposite on Surah 1 verb 1:5 نَعْبُدُ without opening conjugation modal', () => {
    const nabudu = getSurahWords(surah1).find((w) => w.ayahNumber === 5 && w.position === 2);
    const onOpenAyah = vi.fn();

    render(<GrammarBottomSheet word={nabudu} onClose={vi.fn()} onOpenAyah={onOpenAyah} />);

    expect(screen.getByTestId('same-root-family-section')).toHaveTextContent(
      /Same Root \(ع – ب – د\) in the Qur'an/i
    );
    const lexBlock = screen.getByTestId('root-synonym-opposite');
    expect(lexBlock).toHaveTextContent(nabudu.synonym.ar);
    expect(lexBlock).toHaveTextContent(nabudu.opposite.ar);

    const famBtn = screen.getByRole('button', { name: /except to worship Me/i });
    fireEvent.click(famBtn);
    expect(onOpenAyah).toHaveBeenCalledWith(51, 56);
  });

  it('shows synonym & opposite in visual-feature-groups without a redundant Root card for rootless fixed word 1:5 إِيَّاكَ', () => {
    const iyyaka = getSurahWords(surah1).find((w) => w.ayahNumber === 5 && w.position === 1);
    render(<GrammarBottomSheet word={iyyaka} onClose={vi.fn()} />);

    expect(screen.queryByTestId('visual-root-card')).not.toBeInTheDocument();
    const featureGroups = screen.getByTestId('visual-feature-groups');
    const lexBlock = screen.getByTestId('root-synonym-opposite');
    expect(featureGroups).toContainElement(lexBlock);
    expect(lexBlock).toHaveTextContent(iyyaka.synonym.ar);
    expect(lexBlock).toHaveTextContent(iyyaka.opposite.ar);
  });

  it('removes bottom Small word legend, includes womb in 1:3 الرَّحْمَـٰنِ root, and shows plural form instead of "one single noun"', () => {
    const alRahman = getSurahWords(surah1).find((w) => w.ayahNumber === 1 && w.position === 3);
    const { rerender } = render(<GrammarBottomSheet word={alRahman} onClose={vi.fn()} />);

    expect(screen.queryByText('Small word')).not.toBeInTheDocument();
    expect(screen.getByTestId('visual-root-card')).toHaveTextContent(/womb/i);
    expect(screen.queryByText('one single noun')).not.toBeInTheDocument();

    const yawmi = getSurahWords(surah1).find((w) => w.ayahNumber === 4 && w.position === 2);
    rerender(<GrammarBottomSheet word={yawmi} onClose={vi.fn()} />);
    expect(screen.queryByText('one single noun')).not.toBeInTheDocument();
    const formCol = screen.getByTestId('feature-group-form-col');
    expect(formCol).toHaveTextContent('Singular');
    expect(formCol).toHaveTextContent('Plural is أَيَّام (days)');

    const mixedNodes = document.querySelectorAll('[data-mixed-arabic="true"]');
    expect(mixedNodes.length).toBeGreaterThan(0);
    for (const node of mixedNodes) {
      expect(node.className).toContain('!text-[1.6em]');
    }
  });

  it('ensures Surahs 1, 100, and 103 provide plurals on all singular nouns and synonyms/opposites on all words', () => {
    for (const surah of [surah1, surah100, surah103]) {
      const words = getSurahWords(surah);
      for (const word of words) {
        expect(word.synonym?.ar).toBeTruthy();
        expect(word.synonym?.en).toBeTruthy();
        if (word.opposite !== null) {
          expect(word.opposite?.ar).toBeTruthy();
          expect(word.opposite?.en).toBeTruthy();
        }
        if (word.sarf?.noun && !/\bplur|\bdual\b/i.test(word.sarf.noun.number_en || '')) {
          expect(word.sarf.noun.plural_ar || word.sarf.noun.plural_note).toBeTruthy();
        }
      }
    }
  });
});
