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

const surah2 = JSON.parse(
  fs.readFileSync(path.resolve(process.cwd(), 'public/data/grammar/surah_2.json'), 'utf-8')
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

describe('Surah 2 (Al-Baqarah) v2 Grammar Dataset & Lean UI', () => {
  beforeEach(() => {
    mockContextState.grammarMode = 'colored';
    mockContextState.theme = 'light';
    mockContextState.grammarData = { 2: surah2 };
  });

  it('matches v2 metadata and maintains 100% Uthmani and segment concatenation parity across all 286 ayahs (6117 words)', () => {
    expect(surah2.surah_number).toBe(2);
    expect(surah2.version).toBe(2);
    expect(surah2.enhanced).toBe(true);
    expect(surah2.color_palette).toBe('surah_103');
    expect(surah2.total_verses).toBe(286);
    expect(Object.keys(surah2.ayahs)).toHaveLength(286);
    expect(CLEAN_INLINE_GRAMMAR_SURAHS.has(2)).toBe(true);

    const s2Verses = versesJson['2'].verses;
    let totalWords = 0;

    for (let a = 1; a <= 286; a++) {
      const ayahObj = surah2.ayahs[String(a)];
      const qVerse = s2Verses.find((v) => v.verse_number === a);
      const qWords = qVerse.text_uthmani.trim().split(/\s+/);

      expect(ayahObj.verse_key).toBe(`2:${a}`);
      expect(ayahObj.verse_number).toBe(a);
      expect(ayahObj.structure_en).toBeTruthy();
      expect(ayahObj.structure_ar).toBeUndefined();
      expect(ayahObj.words).toHaveLength(qWords.length);

      ayahObj.words.forEach((word, idx) => {
        expect(word.id).toBe(`2:${a}:${idx + 1}`);
        expect(word.position).toBe(idx + 1);
        expect(word.text_uthmani).toBe(qWords[idx]);
        const joinedSegments = (word.segments || []).map((s) => s.text).join('');
        expect(joinedSegments).toBe(word.text_uthmani);
        totalWords += 1;
      });
    }

    expect(totalWords).toBe(6117);
  });

  it('omits redundant fields, classifies every ism and fil cleanly, and verifies every family reference verbatim', () => {
    const allWords = getAllWords(surah2);
    const ismWords = allWords.filter((w) => w.primary_category === 'ism');
    const filWords = allWords.filter((w) => w.primary_category === 'fil');

    expect(ismWords.length).toBeGreaterThan(2000);
    expect(filWords.length).toBeGreaterThan(1000);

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
  });

  it('renders clean inline grammar text, idafa brackets, toggle dots, and accurate Past/Present modals on Surah 2', () => {
    render(<AyahGrammarText words={surah2.ayahs['19'].words} surahNumber={2} ayahNumber={19} />);
    expect(screen.queryByTestId('interlinear-word')).not.toBeInTheDocument();
    expect(screen.getAllByTestId('idafa-bracket').length).toBeGreaterThanOrEqual(1);

    const { container } = render(<GrammarToggle surahNumber={2} />);
    expect(screen.queryByTestId('interlinear-toggle')).not.toBeInTheDocument();
    expect(container.querySelector('.bg-red-600')).toBeTruthy();
    expect(container.querySelector('.bg-emerald-600')).toBeTruthy();
    expect(container.querySelector('.bg-yellow-500')).toBeTruthy();

    // 2:3:2 يُؤْمِنُونَ -> Present
    const yuminuna = { ...surah2.ayahs['3'].words[1], ayahNumber: 3, surahNumber: 2 };
    const { rerender } = render(
      <GrammarBottomSheet
        word={yuminuna}
        theme="light"
        onClose={vi.fn()}
        onNavigateWord={vi.fn()}
        hasPreviousWord={true}
        hasNextWord={true}
      />
    );
    expect(screen.getByTestId('feature-group-verb-col')).toHaveTextContent('Present');
    expect(screen.getByTestId('feature-group-verb-col')).not.toHaveTextContent('Now or later');

    // 2:4:4 أُنزِلَ -> Past
    const unzila = { ...surah2.ayahs['4'].words[3], ayahNumber: 4, surahNumber: 2 };
    rerender(
      <GrammarBottomSheet
        word={unzila}
        theme="light"
        onClose={vi.fn()}
        onNavigateWord={vi.fn()}
        hasPreviousWord={true}
        hasNextWord={true}
      />
    );
    expect(screen.getByTestId('feature-group-verb-col')).toHaveTextContent('Past');
  });
});
