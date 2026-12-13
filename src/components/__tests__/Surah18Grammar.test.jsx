import fs from 'node:fs';
import path from 'node:path';
import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import GrammarBottomSheet, {
  buildFeatureGroups,
  resolveVerbTense
} from '../grammar/GrammarBottomSheet';
import AyahGrammarText from '../grammar/AyahGrammarText';
import GrammarToggle from '../grammar/GrammarToggle';
import { CLEAN_INLINE_GRAMMAR_SURAHS, getIsmCaseMeta } from '../grammar/sarfStyles';

const mockContextState = {
  grammarMode: 'colored',
  theme: 'light',
  selectedGrammarWord: null,
  setSelectedGrammarWord: vi.fn(),
  grammarData: {},
  showInterlinear: true,
  setShowInterlinear: vi.fn(),
  emphasisPulsePaused: false,
  setEmphasisPulsePaused: vi.fn(),
  toggleGrammarMode: vi.fn(),
  setGrammarMode: vi.fn()
};

vi.mock('../../contexts/QuranContext', () => ({
  useQuranData: () => mockContextState
}));

const surah18 = JSON.parse(
  fs.readFileSync(path.resolve(process.cwd(), 'public/data/grammar/surah_18.json'), 'utf-8')
);
const versesJson = JSON.parse(
  fs.readFileSync(path.resolve(process.cwd(), 'public/data/quran-verses.json'), 'utf-8')
);

const getAllWords = (surah) => {
  const out = [];
  for (let a = 1; a <= surah.total_verses; a++) {
    const ayah = surah.ayahs[String(a)];
    for (const w of ayah.words) {
      out.push({ ...w, ayahNumber: a, surahNumber: surah.surah_number });
    }
  }
  return out;
};

describe('Surah 18 (Al-Kahf) v2 Grammar Dataset & Lean UI', () => {
  beforeEach(() => {
    mockContextState.grammarMode = 'colored';
    mockContextState.theme = 'light';
    mockContextState.grammarData = { 18: surah18 };
  });

  it('matches v2 metadata and maintains 100% Uthmani and segment concatenation parity across all 110 ayahs (1579 words)', () => {
    expect(surah18.surah_number).toBe(18);
    expect(surah18.version).toBe(2);
    expect(surah18.enhanced).toBe(true);
    expect(surah18.color_palette).toBe('surah_103');
    expect(surah18.total_verses).toBe(110);
    expect(Object.keys(surah18.ayahs)).toHaveLength(110);
    expect(CLEAN_INLINE_GRAMMAR_SURAHS.has(18)).toBe(true);

    const s18Verses = versesJson['18'].verses;
    let totalWords = 0;

    for (let a = 1; a <= 110; a++) {
      const ayahObj = surah18.ayahs[String(a)];
      const qVerse = s18Verses.find((v) => v.verse_number === a);
      const qWords = qVerse.text_uthmani.trim().split(/\s+/);

      expect(ayahObj.verse_key).toBe(`18:${a}`);
      expect(ayahObj.verse_number).toBe(a);
      expect(ayahObj.structure_en).toBeTruthy();
      expect(ayahObj.structure_ar).toBeUndefined();
      expect(ayahObj.words).toHaveLength(qWords.length);

      ayahObj.words.forEach((word, idx) => {
        expect(word.id).toBe(`18:${a}:${idx + 1}`);
        expect(word.position).toBe(idx + 1);
        expect(word.text_uthmani).toBe(qWords[idx]);
        const joinedSegments = (word.segments || []).map((s) => s.text).join('');
        expect(joinedSegments).toBe(word.text_uthmani);
        totalWords += 1;
      });
    }

    expect(totalWords).toBe(1579);
  });

  it('omits redundant fields, classifies every ism and fil cleanly, and verifies every family reference verbatim', () => {
    const allWords = getAllWords(surah18);
    const ismWords = allWords.filter((w) => w.primary_category === 'ism');
    const filWords = allWords.filter((w) => w.primary_category === 'fil');

    expect(ismWords.length).toBeGreaterThan(500);
    expect(filWords.length).toBeGreaterThan(300);

    for (const w of allWords) {
      expect(w.root).toBeUndefined();
      expect(w.root_meaning).toBeUndefined();
      expect(w.wazn).toBeUndefined();
      expect(w.sarf_note_ar).toBeUndefined();
      expect(w.irab?.ar).toBeUndefined();

      if (w.idafa) {
        expect(w.in_verse).toBeUndefined();
      }

      if (w.primary_category === 'ism') {
        expect(['rafa', 'nasab', 'jar']).toContain(getIsmCaseMeta(w).key);
        const stemSeg = w.segments.find((s) => s.role === 'stem') || w.segments[0];
        expect(stemSeg.category).toBe('ism');
        expect(stemSeg.tag).not.toBe('ACC');
      }

      if (w.sarf?.verb) {
        const v = w.sarf.verb;
        expect(['Past', 'Present', 'Command']).toContain(v.tense_en);
        expect(v.passive).toBeUndefined();

        const resolved = resolveVerbTense(w);
        const expected =
          v.tense_en === 'Past' ? 'past' : v.tense_en === 'Present' ? 'present' : 'command';
        expect(resolved).toBe(expected);

        const groups = buildFeatureGroups(w, 'surah_103', false);
        expect(groups[0].tiles[0].title).toBe(v.tense_en);

        for (const row of v.conjugation_table?.rows || []) {
          expect(row).not.toHaveProperty('future_ar');
          expect(row).not.toHaveProperty('future_en');
        }
      }

      for (const fam of w.sarf?.family || []) {
        const [sNum, vNum] = fam.ref.split(':');
        const vObj = versesJson[sNum]?.verses?.find((v) => String(v.verse_number) === vNum);
        expect(vObj?.text_uthmani).toContain(fam.ar);
      }
    }

    // 18:1:11 عِوَجَا is Nasab (Accusative)
    const iwaja = surah18.ayahs['1'].words[10];
    expect(getIsmCaseMeta(iwaja).key).toBe('nasab');
  });

  it('renders clean inline grammar text, idafa brackets, toggle dots, and accurate Past/Present modals on Surah 18', () => {
    render(<AyahGrammarText words={surah18.ayahs['9'].words} surahNumber={18} ayahNumber={9} />);
    expect(screen.queryByTestId('interlinear-word')).not.toBeInTheDocument();
    expect(screen.getAllByTestId('idafa-bracket').length).toBeGreaterThanOrEqual(1);

    const { container } = render(<GrammarToggle surahNumber={18} />);
    expect(screen.queryByTestId('interlinear-toggle')).not.toBeInTheDocument();
    expect(container.querySelector('.bg-red-600')).toBeTruthy();
    expect(container.querySelector('.bg-emerald-600')).toBeTruthy();
    expect(container.querySelector('.bg-yellow-500')).toBeTruthy();

    // 18:1:4 أَنزَلَ -> Past
    const anzala = { ...surah18.ayahs['1'].words[3], ayahNumber: 1, surahNumber: 18 };
    const { rerender } = render(
      <GrammarBottomSheet
        word={anzala}
        theme="light"
        onClose={vi.fn()}
        onNavigateWord={vi.fn()}
        hasPreviousWord={true}
        hasNextWord={true}
      />
    );
    expect(screen.getByTestId('feature-group-verb-col')).toHaveTextContent('Past');

    // 18:1:9 يَجْعَل -> Present
    const yajal = { ...surah18.ayahs['1'].words[8], ayahNumber: 1, surahNumber: 18 };
    rerender(
      <GrammarBottomSheet
        word={yajal}
        theme="light"
        onClose={vi.fn()}
        onNavigateWord={vi.fn()}
        hasPreviousWord={true}
        hasNextWord={true}
      />
    );
    expect(screen.getByTestId('feature-group-verb-col')).toHaveTextContent('Present');
    expect(screen.getByTestId('feature-group-verb-col')).not.toHaveTextContent('Now or later');
  });
});
