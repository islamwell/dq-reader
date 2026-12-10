import fs from 'node:fs';
import path from 'node:path';
import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, within } from '@testing-library/react';
import GrammarBottomSheet, {
  buildFeatureGroups,
  buildTraits,
  resolveVerbTense
} from '../grammar/GrammarBottomSheet';
import AyahGrammarText from '../grammar/AyahGrammarText';
import GrammarToggle from '../grammar/GrammarToggle';
import { getIsmCaseMeta } from '../grammar/sarfStyles';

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

const surah1 = JSON.parse(
  fs.readFileSync(path.resolve(process.cwd(), 'public/data/grammar/surah_1.json'), 'utf-8')
);
const surah32 = JSON.parse(
  fs.readFileSync(path.resolve(process.cwd(), 'public/data/grammar/surah_32.json'), 'utf-8')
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

describe('Surah 32 (As-Sajdah) v2 Grammar Dataset & Consolidated Modal UI', () => {
  beforeEach(() => {
    mockContextState.grammarMode = 'colored';
    mockContextState.theme = 'light';
  });

  it('matches v2 metadata and maintains 100% Uthmani and segment concatenation parity across all 30 ayahs (372 words)', () => {
    expect(surah32.surah_number).toBe(32);
    expect(surah32.version).toBe(2);
    expect(surah32.enhanced).toBe(true);
    expect(surah32.color_palette).toBe('surah_103');
    expect(surah32.total_verses).toBe(30);
    expect(Object.keys(surah32.ayahs)).toHaveLength(30);

    const s32Verses = versesJson['32'].verses;
    let totalWords = 0;

    for (let a = 1; a <= 30; a++) {
      const ayahObj = surah32.ayahs[String(a)];
      const qVerse = Array.isArray(s32Verses)
        ? s32Verses.find((v) => v.verse_number === a)
        : s32Verses[String(a)];
      const qWords = qVerse.text_uthmani.trim().split(/\s+/);

      expect(ayahObj.verse_key).toBe(`32:${a}`);
      expect(ayahObj.verse_number).toBe(a);
      expect(ayahObj.structure_en).toBeTruthy();
      expect(ayahObj.words).toHaveLength(qWords.length);

      ayahObj.words.forEach((word, idx) => {
        expect(word.id).toBe(`32:${a}:${idx + 1}`);
        expect(word.position).toBe(idx + 1);
        expect(word.text_uthmani).toBe(qWords[idx]);
        const joinedSegments = (word.segments || []).map((s) => s.text).join('');
        expect(joinedSegments).toBe(word.text_uthmani);
        totalWords += 1;
      });
    }

    expect(totalWords).toBe(372);
  });

  it('classifies every ism word cleanly via getIsmCaseMeta and fixes legacy linguistic annotations', () => {
    const allWords = getAllWords(surah32);
    const ismWords = allWords.filter((w) => w.primary_category === 'ism');
    expect(ismWords.length).toBeGreaterThan(150);

    ismWords.forEach((w) => {
      const meta = getIsmCaseMeta(w);
      expect(['rafa', 'nasab', 'jar']).toContain(meta.key);
    });

    // 32:1:1 الٓمٓ -> harf (INL)
    const alm = surah32.ayahs['1'].words[0];
    expect(alm.primary_category).toBe('harf');
    expect(alm.segments[0].tag).toBe('INL');

    // 32:2:3 لَا -> harf (NEG)
    const la = surah32.ayahs['2'].words[2];
    expect(la.primary_category).toBe('harf');
    expect(la.segments[0].tag).toBe('NEG');

    // 32:4:4 ٱلسَّمَـٰوَٰتِ -> nasab (direct object marked by kasra)
    const samawat = surah32.ayahs['4'].words[3];
    expect(getIsmCaseMeta(samawat).key).toBe('nasab');

    // 32:4:12 ٱسْتَوَىٰ & 32:18:8 يَسْتَوُۥنَ -> Form VIII
    const istawa = surah32.ayahs['4'].words[11];
    const yastawun = surah32.ayahs['18'].words[7];
    expect(istawa.sarf.verb.form).toBe('VIII');
    expect(yastawun.sarf.verb.form).toBe('VIII');

    // 32:12:5 نَاكِسُوا۟ -> wazn فَاعِلُونَ & mudaf
    const nakisuu = surah32.ayahs['12'].words[4];
    expect(nakisuu.sarf.wazn).toBe('فَاعِلُونَ');
    expect(nakisuu.idafa.type).toBe('mudaf');

    // 32:27:4 نَسُوقُ -> Active Form I (سَاقَ)
    const nasuqu = surah32.ayahs['27'].words[3];
    expect(nasuqu.sarf.verb.form).toBe('I');
    expect(nasuqu.sarf.verb.voice_en.toLowerCase()).toContain('active');
    expect(nasuqu.sarf.verb.conjugation_table.verb_lemma_ar).toBe('سَاقَ');

    // 32:29:11 يُنظَرُونَ -> Passive Form IV
    const yunzharun = surah32.ayahs['29'].words[10];
    expect(yunzharun.sarf.verb.form).toBe('IV');
    expect(yunzharun.sarf.verb.voice_en.toLowerCase()).toContain('passive');

    // Every verb conjugation_table omits future_ar & future_en, and every family entry is verbatim in quran-verses.json
    allWords.forEach((w) => {
      const table = w.sarf?.verb?.conjugation_table;
      if (table) {
        table.rows.forEach((row) => {
          expect(row).not.toHaveProperty('future_ar');
          expect(row).not.toHaveProperty('future_en');
        });
      }
      if (Array.isArray(w.sarf?.family)) {
        w.sarf.family.forEach((entry) => {
          const [sNum, vNum] = entry.ref.split(':');
          const sVerses = versesJson[sNum]?.verses;
          const vObj = Array.isArray(sVerses)
            ? sVerses.find((v) => String(v.verse_number) === vNum)
            : sVerses?.[vNum];
          expect(vObj?.text_uthmani).toContain(entry.ar);
        });
      }
    });
  });

  it('renders continuous wavy-mudaf brackets on Surah 32 Ayah 2 (تَنزِيلُ ٱلْكِتَـٰبِ and رَّبِّ ٱلْعَـٰلَمِينَ) and Surah 32 GrammarToggle dots', () => {
    render(<AyahGrammarText words={surah32.ayahs['2'].words} surahNumber={32} ayahNumber={2} />);
    expect(screen.getAllByTestId('idafa-bracket')).toHaveLength(2);

    const { container } = render(<GrammarToggle surahNumber={32} />);
    expect(screen.queryByTestId('interlinear-toggle')).not.toBeInTheDocument();
    expect(container.querySelector('.bg-red-600')).toBeTruthy();
    expect(container.querySelector('.bg-emerald-600')).toBeTruthy();
    expect(container.querySelector('.bg-yellow-500')).toBeTruthy();
  });

  it('consolidates IdafaCard inside visual-duo-row and avoids duplicates on 32:2:1 (تَنزِيلُ)', () => {
    const tanzil = { ...surah32.ayahs['2'].words[0], ayahNumber: 2, surahNumber: 32 };
    render(
      <GrammarBottomSheet
        word={tanzil}
        theme="light"
        onClose={vi.fn()}
        onNavigateWord={vi.fn()}
        hasPreviousWord={false}
        hasNextWord={true}
      />
    );

    const duoRow = screen.getByTestId('visual-duo-row');
    expect(within(duoRow).getByTestId('idafa-card')).toBeInTheDocument();
    expect(screen.getAllByTestId('idafa-card')).toHaveLength(1);
    expect(screen.getByTestId('visual-feature-groups')).toHaveTextContent('Pattern · تَفْعِيل');

    // Facts tab renders inline-more-details-body -> still only 1 IdafaCard
    expect(screen.getByTestId('inline-more-details-body')).toBeInTheDocument();
    expect(screen.getAllByTestId('idafa-card')).toHaveLength(1);

    // Switch to In this verse (syntax) tab -> SyntaxTab does not render a duplicate IdafaCard
    fireEvent.click(screen.getByRole('tab', { name: /In this verse/i }));
    expect(screen.queryByTestId('idafa-card')).not.toBeInTheDocument();
  });

  it('keeps singular form consolidated inside visual-feature-groups without plural-singular-badge on 32:2:8 (ٱلْعَـٰلَمِينَ)', () => {
    const alamin = { ...surah32.ayahs['2'].words[7], ayahNumber: 2, surahNumber: 32 };
    render(
      <GrammarBottomSheet
        word={alamin}
        theme="light"
        onClose={vi.fn()}
        onNavigateWord={vi.fn()}
        hasPreviousWord={true}
        hasNextWord={true}
      />
    );

    expect(screen.queryByTestId('plural-singular-badge')).not.toBeInTheDocument();
    expect(screen.getByTestId('visual-feature-groups')).toHaveTextContent('عَالَم');
    expect(screen.getByTestId('inline-more-details-body')).toBeInTheDocument();
    expect(screen.queryByText('Singular Form')).not.toBeInTheDocument();
  });

  it('opens VerbConjugationModal on 32:3:2 (يَقُولُونَ) without Future columns or duplicate verb quick-fact cards', () => {
    const yaqulun = { ...surah32.ayahs['3'].words[1], ayahNumber: 3, surahNumber: 32 };
    render(
      <GrammarBottomSheet
        word={yaqulun}
        theme="light"
        onClose={vi.fn()}
        onNavigateWord={vi.fn()}
        hasPreviousWord={true}
        hasNextWord={true}
      />
    );

    fireEvent.click(screen.getByText(/Conjugation Table/i));
    const dialogs = screen.getAllByRole('dialog');
    const verbDialog = dialogs[dialogs.length - 1];
    expect(within(verbDialog).getByRole('columnheader', { name: /Past/i })).toBeInTheDocument();
    expect(within(verbDialog).getByRole('columnheader', { name: /Present/i })).toBeInTheDocument();
    expect(within(verbDialog).queryByRole('columnheader', { name: /Future/i })).not.toBeInTheDocument();
    expect(within(verbDialog).queryByText('Future')).not.toBeInTheDocument();

    const moreDetailsToggle = within(verbDialog).queryByRole('button', { name: /More details/i });
    if (moreDetailsToggle) {
      fireEvent.click(moreDetailsToggle);
      expect(within(verbDialog).queryByText('Verb Form')).not.toBeInTheDocument();
      expect(within(verbDialog).queryByText('Tense & Time')).not.toBeInTheDocument();
    }
  });

  it('uses concise Past/Present/Command tense labels across all 101 Surah 32 verbs and fixes Present vs Past classification', () => {
    const allWords = getAllWords(surah32);
    const verbs = allWords.filter((w) => w.primary_category === 'fil');
    expect(verbs).toHaveLength(101);

    const counts = { Past: 0, Present: 0, Command: 0 };
    for (const verb of verbs) {
      const tenseEn = verb.sarf?.verb?.tense_en;
      expect(['Past', 'Present', 'Command']).toContain(tenseEn);
      counts[tenseEn] += 1;

      const groups = buildFeatureGroups(verb, 'surah_103', false);
      const tenseTile = groups[0].tiles.find((t) => t.key === 'tense');
      expect(tenseTile.title).toBe(tenseEn);
      expect(tenseTile.title).not.toBe('Now or later');
      expect(tenseTile.title).not.toBe('Certain future');

      const timeTrait = buildTraits(verb).find((t) => t.group === 'time');
      expect(timeTrait?.value).toBe(tenseEn);
    }

    expect(counts).toEqual({ Past: 50, Present: 43, Command: 8 });

    // Previously mislabeled Present verbs (containing "imperfect" or "past" in notes) and 32:10:3 ضَلَلْنَا
    const findVerb = (ayahNum, pos) =>
      verbs.find((w) => w.ayahNumber === ayahNum && w.position === pos);

    expect(resolveVerbTense(findVerb(3, 2))).toBe('present'); // يَقُولُونَ
    expect(resolveVerbTense(findVerb(14, 14))).toBe('present'); // تَعْمَلُونَ
    expect(resolveVerbTense(findVerb(26, 2))).toBe('present'); // يَهْدِ
    expect(resolveVerbTense(findVerb(27, 2))).toBe('present'); // يَرَوْا۟
    expect(resolveVerbTense(findVerb(10, 3))).toBe('past'); // ضَلَلْنَا

    // Surah 1 Present verb with "Imperfect" in tense_en also resolves to Present (not Past)
    const nabudu = { ...surah1.ayahs['5'].words[1], surahNumber: 1, ayahNumber: 5 };
    expect(resolveVerbTense(nabudu)).toBe('present');
    expect(buildFeatureGroups(nabudu, 'surah_103', false)[0].tiles[0].title).toBe('Present');

    // UI check on 32:3:2 (يَقُولُونَ) and 32:4:3 (خَلَقَ)
    const yaqulun = findVerb(3, 2);
    const khalaqa = findVerb(4, 3);
    const { rerender } = render(
      <GrammarBottomSheet
        word={yaqulun}
        theme="light"
        onClose={vi.fn()}
        onNavigateWord={vi.fn()}
        hasPreviousWord={true}
        hasNextWord={true}
      />
    );
    const verbCol = screen.getByTestId('feature-group-verb-col');
    expect(verbCol).toHaveTextContent('Present');
    expect(verbCol).not.toHaveTextContent('Now or later');

    rerender(
      <GrammarBottomSheet
        word={khalaqa}
        theme="light"
        onClose={vi.fn()}
        onNavigateWord={vi.fn()}
        hasPreviousWord={true}
        hasNextWord={true}
      />
    );
    expect(screen.getByTestId('feature-group-verb-col')).toHaveTextContent('Past');

    // Conjugation table in_ayah highlights on 32:15:2, 32:15:6, 32:16:1, 32:20:11
    const yuminu = findVerb(15, 2);
    expect(yuminu.sarf.verb.conjugation_table.rows.find((r) => r.in_ayah)?.pronoun_ar).toBe('هُوَ');

    const dhukkiru = findVerb(15, 6);
    expect(dhukkiru.sarf.verb.conjugation_table.passive.find((p) => p.in_ayah)?.ar).toBe('ذُكِّرُوا۟');

    const tatajafa = findVerb(16, 1);
    expect(tatajafa.sarf.verb.conjugation_table.rows.find((r) => r.in_ayah)?.pronoun_ar).toBe('هِيَ');

    const uidu = findVerb(20, 11);
    expect(uidu.sarf.verb.conjugation_table.passive.find((p) => p.in_ayah)?.ar).toBe('أُعِيدُوا۟');
  });
});
