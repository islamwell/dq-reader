import fs from 'node:fs';
import path from 'node:path';
import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, within } from '@testing-library/react';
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

const grammarDir = path.resolve(process.cwd(), 'public/data/grammar');
const versesJson = JSON.parse(
  fs.readFileSync(path.resolve(process.cwd(), 'public/data/quran-verses.json'), 'utf-8')
);

describe('All 114 Surahs Enhanced v2 Grammar Coverage', () => {
  beforeEach(() => {
    mockContextState.grammarMode = 'colored';
    mockContextState.theme = 'light';
    mockContextState.grammarData = {};
  });

  it('provides all 114 surah JSON files with 100% Uthmani parity, segment concatenation parity, valid ism cases, and valid verb tenses across all 6,236 ayahs', () => {
    expect(CLEAN_INLINE_GRAMMAR_SURAHS.size).toBe(114);

    let totalAyahs = 0;
    let totalWords = 0;

    for (let s = 1; s <= 114; s++) {
      const filePath = path.join(grammarDir, `surah_${s}.json`);
      expect(fs.existsSync(filePath)).toBe(true);

      const surahData = JSON.parse(fs.readFileSync(filePath, 'utf-8'));
      const expectedVerses = versesJson[String(s)].verses;

      expect(surahData.surah_number).toBe(s);
      expect(surahData.enhanced).toBe(true);
      expect(surahData.total_verses).toBe(expectedVerses.length);
      expect(Object.keys(surahData.ayahs)).toHaveLength(expectedVerses.length);

      for (const qVerse of expectedVerses) {
        const vn = qVerse.verse_number;
        const ayahObj = surahData.ayahs[String(vn)];
        expect(ayahObj).toBeDefined();

        const qWords = qVerse.text_uthmani.trim().split(/\s+/);
        expect(ayahObj.words).toHaveLength(qWords.length);

        for (let idx = 0; idx < qWords.length; idx++) {
          const word = ayahObj.words[idx];
          expect(word.text_uthmani).toBe(qWords[idx]);
          const joined = (word.segments || []).map((seg) => seg.text).join('');
          expect(joined).toBe(word.text_uthmani);

          if (word.primary_category === 'ism') {
            expect(['rafa', 'nasab', 'jar']).toContain(getIsmCaseMeta(word).key);
          }

          if (word.sarf?.verb) {
            const resolved = resolveVerbTense({ ...word, surahNumber: s, ayahNumber: vn });
            expect(['past', 'present', 'command']).toContain(resolved);
            const groups = buildFeatureGroups({ ...word, surahNumber: s, ayahNumber: vn }, 'surah_103', false);
            expect(['Past', 'Present', 'Command']).toContain(groups[0].tiles[0].title);
          }

          totalWords += 1;
        }
        totalAyahs += 1;
      }
    }

    expect(totalAyahs).toBe(6236);
    expect(totalWords).toBe(77433);
  });

  it('renders clean inline grammar text, toggle dots, and accurate Command/Present modals on newly added surahs (Surah 36 & Surah 112)', () => {
    const surah36 = JSON.parse(fs.readFileSync(path.join(grammarDir, 'surah_36.json'), 'utf-8'));
    const surah112 = JSON.parse(fs.readFileSync(path.join(grammarDir, 'surah_112.json'), 'utf-8'));
    mockContextState.grammarData = { 36: surah36, 112: surah112 };

    render(<AyahGrammarText words={surah36.ayahs['2'].words} surahNumber={36} ayahNumber={2} />);
    expect(screen.queryByTestId('interlinear-word')).not.toBeInTheDocument();

    const { container } = render(<GrammarToggle surahNumber={112} />);
    expect(screen.queryByTestId('interlinear-toggle')).not.toBeInTheDocument();
    expect(container.querySelector('.bg-red-600')).toBeTruthy();
    expect(container.querySelector('.bg-emerald-600')).toBeTruthy();
    expect(container.querySelector('.bg-yellow-500')).toBeTruthy();

    // 112:1:1 قُلْ -> Command
    const qul = { ...surah112.ayahs['1'].words[0], ayahNumber: 1, surahNumber: 112 };
    const { rerender } = render(
      <GrammarBottomSheet
        word={qul}
        theme="light"
        onClose={vi.fn()}
        onNavigateWord={vi.fn()}
        hasPreviousWord={false}
        hasNextWord={true}
      />
    );
    expect(screen.getByTestId('feature-group-verb-col')).toHaveTextContent('Command');

    // 112:3:2 يَلِدْ -> Present
    const yalid = { ...surah112.ayahs['3'].words[1], ayahNumber: 3, surahNumber: 112 };
    rerender(
      <GrammarBottomSheet
        word={yalid}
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

  it('classifies interrogative hamza as harf/INTG and fixes Surah 114 definiteness, lemmas, and fluid English', () => {
    const loadSurah = (n) => JSON.parse(fs.readFileSync(path.join(grammarDir, `surah_${n}.json`), 'utf-8'));

    const s2 = loadSurah(2);
    const atajal = s2.ayahs['30'].words[10]; // أَتَجْعَلُ
    expect(atajal.primary_category).toBe('fil');
    expect(atajal.segments[0].category).toBe('harf');
    expect(atajal.segments[0].tag).toBe('INTG');

    const alam2 = s2.ayahs['33'].words[8]; // أَلَمْ
    expect(alam2.primary_category).toBe('harf');
    expect(alam2.segments[0].category).toBe('harf');
    expect(alam2.segments[0].tag).toBe('INTG');

    const s105 = loadSurah(105);
    expect(s105.ayahs['1'].words[0].primary_category).toBe('harf');
    expect(s105.ayahs['1'].words[0].segments[0].tag).toBe('INTG');

    const s107 = loadSurah(107);
    expect(s107.ayahs['1'].words[0].primary_category).toBe('fil');
    expect(s107.ayahs['1'].words[0].segments[0].category).toBe('harf');
    expect(s107.ayahs['1'].words[0].segments[0].tag).toBe('INTG');

    const s114 = loadSurah(114);
    const aoodhu = s114.ayahs['1'].words[1]; // أَعُوذُ
    expect(aoodhu.sarf.verb.conjugation_table.verb_lemma_ar).toBe('عَاذَ');
    expect(aoodhu.sarf.verb.conjugation_table.verb_lemma_en).toBe('to seek refuge');

    const yuwaswisu = s114.ayahs['5'].words[1]; // يُوَسْوِسُ
    expect(yuwaswisu.sarf.verb.conjugation_table.verb_lemma_ar).toBe('وَسْوَسَ');
    expect(yuwaswisu.sarf.verb.conjugation_table.verb_lemma_en).toBe('to whisper');

    // Muḍāf nouns linked to definite ٱلنَّاسِ / ٱلْوَسْوَاسِ are Definite (Muḍāf)
    for (const [a, p] of [['1', 2], ['2', 0], ['3', 0], ['4', 1], ['5', 3]]) {
      expect(s114.ayahs[a].words[p].sarf.noun.definiteness_en).toBe('Definite (Muḍāf)');
    }

    // Fixed relative pronoun ٱلَّذِى has no false Nominative (Rafa) claim in irab.en
    expect(s114.ayahs['5'].words[0].irab.en).not.toContain('Nominative (Rafa)');

    // Zero placeholder/redundant text anywhere in Surah 114
    const raw114 = JSON.stringify(s114);
    expect(raw114).not.toContain('core idea of');
    expect(raw114).not.toContain('root meaning of');
    expect(raw114).not.toContain('Noun (Jar) in Genitive (Jar)');
  });

  it('fixes QAC v0.4 verb person, tense, mood, voice, prohibitive la, and malformed lemma errors across surahs', () => {
    const loadSurah = (n) => JSON.parse(fs.readFileSync(path.join(grammarDir, `surah_${n}.json`), 'utf-8'));

    // 9:40:20 تَحْزَنْ (do not grieve) + 9:40:19 لَا
    const s9 = loadSurah(9);
    const la940 = s9.ayahs['40'].words[18];
    expect(la940.segments.some((seg) => seg.tag === 'PRO')).toBe(true);
    const tahzan9 = s9.ayahs['40'].words[19];
    expect(tahzan9.sarf.verb.person_en).toBe('You (2nd masc. singular)');
    expect(tahzan9.sarf.verb.mood_en).toBe('Jussive (Jazm)');
    expect(tahzan9.sarf.verb.tense_en).toBe('Present');
    expect(tahzan9.sarf.verb.pattern).toBe('حَزِنَ');
    expect(tahzan9.sarf.verb.conjugation_table.rows.find((r) => r.pronoun_ar === 'أَنتَ')?.in_ayah).toBe(true);

    // 9:84:2 تُصَلِّ (do not pray) + 9:84:1 وَلَا
    const wala984 = s9.ayahs['84'].words[0];
    expect(wala984.segments.some((seg) => seg.tag === 'PRO')).toBe(true);
    const tusalli9 = s9.ayahs['84'].words[1];
    expect(tusalli9.sarf.verb.person_en).toBe('You (2nd masc. singular)');
    expect(tusalli9.sarf.verb.mood_en).toBe('Jussive (Jazm)');
    expect(tusalli9.sarf.verb.conjugation[1].ar).toBe('يُصَلِّي');

    // 10:94:20 تَكُونَنَّ (do not be) + 10:94:19 فَلَا
    const s10 = loadSurah(10);
    const fala1094 = s10.ayahs['94'].words[18];
    expect(fala1094.segments.some((seg) => seg.tag === 'PRO')).toBe(true);
    const takunanna10 = s10.ayahs['94'].words[19];
    expect(takunanna10.sarf.verb.person_en).toBe('You (2nd masc. singular)');
    expect(takunanna10.sarf.verb.mood_en).toBe('Jussive (Jazm)');

    // 16:127:7 تَحْزَنْ (do not grieve) + 16:127:6 وَلَا
    const s16 = loadSurah(16);
    const wala16127 = s16.ayahs['127'].words[5];
    expect(wala16127.segments.some((seg) => seg.tag === 'PRO')).toBe(true);
    const tahzan16 = s16.ayahs['127'].words[6];
    expect(tahzan16.sarf.verb.person_en).toBe('You (2nd masc. singular)');
    expect(tahzan16.sarf.verb.mood_en).toBe('Jussive (Jazm)');

    // Spot-check additional systemic QAC v0.4 fixes
    const s7 = loadSurah(7);
    expect(s7.ayahs['17'].words[1].sarf.verb.person_en).toContain('1st singular');
    expect(s7.ayahs['189'].words[12].sarf.verb.tense_en).toBe('Past');

    const s69 = loadSurah(69);
    expect(s69.ayahs['25'].words[8].sarf.verb.person_en).toContain('1st singular');

    const s59 = loadSurah(59);
    expect(s59.ayahs['7'].words[28].sarf.verb.tense_en).toBe('Past');

    expect(s10.ayahs['42'].words[5].sarf.verb.person_en).toContain('2nd masc. singular');

    const s28 = loadSurah(28);
    expect(s28.ayahs['86'].words[12].sarf.verb.person_en).toContain('2nd masc. singular');
    expect(s28.ayahs['86'].words[12].sarf.verb.mood_en).toBe('Jussive (Jazm)');

    const s21 = loadSurah(21);
    expect(s21.ayahs['47'].words[6].sarf.verb.voice_en).toBe('Passive voice');
    expect(s21.ayahs['47'].words[6].sarf.verb.mood_en).toBe('Indicative (Rafa)');
  });

  it('fixes deep hidden Arabic sarf, particle, dual, frozen-verb, mood, and pronoun-role issues across surahs', () => {
    const loadSurah = (n) => JSON.parse(fs.readFileSync(path.join(grammarDir, `surah_${n}.json`), 'utf-8'));

    // 1. Defective command & irregular English past: 66:11:11 ٱبْنِ -> built, يَبْنُونَ, اِبْنُوا
    const s66 = loadSurah(66);
    const ibni = s66.ayahs['11'].words[10];
    expect(ibni.sarf.verb.conjugation_table.rows[0].past_en).toBe('he built');
    expect(ibni.sarf.verb.conjugation_table.rows[2].present_ar).toBe('يَبْنُونَ');
    expect(ibni.sarf.verb.conjugation_table.imperative[1].ar).toBe('اِبْنُوا');

    // 2. Weak/assimilated/doubled/hamzated derived verbs: 2:3:4 يُقِيمُونَ, 2:21:11 تَتَّقُونَ, 2:24:12 أُعِدَّتْ, 2:113:3 لَيْسَتِ
    const s2 = loadSurah(2);
    const yuqimuna = s2.ayahs['3'].words[3];
    expect(yuqimuna.sarf.verb.conjugation.map((c) => c.ar)).toEqual(['أَقامَ', 'يُقِيمُ', 'أَقِمْ', 'إِقَامَة', 'مُقِيم']);

    const tattaquna = s2.ayahs['21'].words[10];
    expect(tattaquna.sarf.verb.conjugation.map((c) => c.ar)).toEqual(['اتَّقَى', 'يَتَّقِي', 'اِتَّقِ', 'اِتِّقَاء', 'مُتَّقٍ']);

    const uiddat = s2.ayahs['24'].words[11];
    expect(uiddat.sarf.verb.conjugation[1].ar).toBe('يُعِدُّ');
    expect(uiddat.sarf.verb.conjugation_table.rows[1].past_ar).toBe('أَعَدَّتْ');
    expect(uiddat.sarf.verb.conjugation_table.rows[4].past_ar).toBe('أَعْدَدْتَ');

    // Frozen verb لَيْسَ has no fake present/command
    const laysat = s2.ayahs['113'].words[2];
    expect(laysat.sarf.verb.conjugation_table.rows[0].present_ar).toBe('—');
    expect(laysat.sarf.verb.conjugation_table.imperative).toEqual([]);

    // 3. Dual command 2MD: 2:125:17 طَهِّرَا -> You both (2nd masc. dual)
    const tahhira = s2.ayahs['125'].words[16];
    expect(tahhira.sarf.verb.person_en).toBe('You both (2nd masc. dual)');
    const dualGroups = buildFeatureGroups(tahhira, 'surah_103', false);
    expect(dualGroups[1].title).toBe('You both');

    // 4. Subject ending vs Object pronoun on verbs: 2:191:7 أَخْرَجُوكُمْ & 2:201:5 ءَاتِنَا
    const akhrajukum = s2.ayahs['191'].words[6];
    expect(akhrajukum.segments[1].category).toBe('fil');
    expect(akhrajukum.segments[1].is_subject_ending).toBe(true);
    expect(akhrajukum.segments[2].category).toBe('ism');

    const atina = s2.ayahs['201'].words[4]; // رَبَّنَآ ءَاتِنَا (2MS command + 1P object نَا)
    const naSeg = atina.segments.find((sg) => sg.role === 'suffix');
    expect(naSeg.category).toBe('ism');
    expect(naSeg.is_subject_ending).toBeUndefined();

    // 5. Particle disambiguation: 2:21:1 يَـٰٓأَيُّهَا has ATT (no fake Jar ending_note) & 68:51:1 وَإِن has no "(qad)"
    const yaAyyuha = s2.ayahs['21'].words[0];
    expect(yaAyyuha.ending_note).toBeUndefined();
    expect(yaAyyuha.segments.some((sg) => sg.tag === 'ATT')).toBe(true);

    const s68 = loadSurah(68);
    expect(s68.ayahs['51'].words[0].role_en).toBe('Certainty particle');

    // 6. Form IV Past 3MS mistagged IMPF|1S (9:74:20 أَغْنَىٰهُمُ), 3FP nūn al-niswah (2:237:16 يَعْفُونَ), & mood fixes
    const s9 = loadSurah(9);
    expect(s9.ayahs['74'].words[19].sarf.verb.tense_en).toBe('Past');
    expect(s9.ayahs['74'].words[19].sarf.verb.form).toBe('IV');
    expect(s9.ayahs['74'].words[19].sarf.verb.person_en).toBe('He (3rd masc. singular)');

    expect(s2.ayahs['237'].words[15].sarf.verb.person_en).toBe('They (3rd fem. plural)');
    expect(s2.ayahs['237'].words[15].sarf.verb.mood_en).toBe('Subjunctive (Nasab)');

    const s53 = loadSurah(53);
    expect(s53.ayahs['40'].words[3].sarf.verb.mood_en).toBe('Indicative (Rafa)'); // سَوْفَ يُرَىٰ

    const s62 = loadSurah(62);
    expect(s62.ayahs['3'].words[3].sarf.verb.mood_en).toBe('Jussive (Jazm)'); // وَلَمَّا يَلْحَقُوا۟
  });

  it('normalizes English verb conjugations (no -inged, proper -eed pasts, dual fixes) and preserves accurate past/present on 59:16:4', () => {
    const loadSurah = (n) => JSON.parse(fs.readFileSync(path.join(grammarDir, `surah_${n}.json`), 'utf-8'));

    // 59:16:4 قَالَ -> Past verb, conjugation table shows he said / he says
    const s59 = loadSurah(59);
    const qala = s59.ayahs['16'].words[3];
    expect(qala.sarf.verb.tense_en).toBe('Past');
    expect(qala.sarf.verb.person_en).toBe('He (3rd masc. singular)');
    expect(qala.sarf.verb.conjugation_table.rows[0].past_en).toBe('he said');
    expect(qala.sarf.verb.conjugation_table.rows[0].present_en).toBe('he says');

    // Gerunds normalized (no "he afflictinged" / "he lookinged" / "to doing")
    const s2 = loadSurah(2);
    expect(s2.ayahs['49'].words[5].sarf.verb.conjugation_table.verb_lemma_en).toBe('to afflict');
    expect(s2.ayahs['49'].words[5].sarf.verb.conjugation_table.rows[0].past_en).toBe('he afflicted');
    expect(s2.ayahs['50'].words[9].sarf.verb.conjugation_table.verb_lemma_en).toBe('to look');
    expect(s2.ayahs['57'].words[17].sarf.verb.conjugation_table.verb_lemma_en).toBe('to do wrong');
    expect(s2.ayahs['284'].words[17].sarf.verb.conjugation_table.verb_lemma_en).not.toContain('then,');

    // -eed verbs properly conjugated ("he succeeded", "he exceeded")
    const s5 = loadSurah(5);
    expect(s5.ayahs['35'].words[12].sarf.verb.conjugation_table.rows[0].past_en).toBe('he succeeded');
    expect(s5.ayahs['77'].words[4].sarf.verb.conjugation_table.rows[0].past_en).toBe('he exceeded');

    // Dual person fixes
    const s3 = loadSurah(3);
    expect(s3.ayahs['122'].words[5].sarf.verb.person_en).toBe('They both (3rd fem. dual)');
    const s35 = loadSurah(35);
    expect(s35.ayahs['41'].words[6].sarf.verb.person_en).toBe('They both (3rd fem. dual)');
    const s46 = loadSurah(46);
    expect(s46.ayahs['17'].words[5].sarf.verb.person_en).toBe('You both (2nd masc. dual)');
  });

  it('upgrades Surahs 70–114 with 100% Related/Contrast relations, fused words, hamza orthography, chained idafa, zero duplicate Conjunction, and Spotter Clues column', () => {
    const loadSurah = (n) => JSON.parse(fs.readFileSync(path.join(grammarDir, `surah_${n}.json`), 'utf-8'));

    // 1. Every word in Surahs 50–114 has synonym & opposite (where opposite !== null)
    for (let s = 50; s <= 114; s++) {
      const data = loadSurah(s);
      for (const ayahObj of Object.values(data.ayahs)) {
        for (const w of ayahObj.words) {
          expect(w.synonym?.ar, `Missing synonym.ar on ${s}:${ayahObj.verse_number}:${w.position}`).toBeTruthy();
          expect(w.synonym?.en, `Missing synonym.en on ${s}:${ayahObj.verse_number}:${w.position}`).toBeTruthy();
          if (w.opposite !== null) {
            expect(w.opposite?.ar, `Missing opposite.ar on ${s}:${ayahObj.verse_number}:${w.position}`).toBeTruthy();
            expect(w.opposite?.en, `Missing opposite.en on ${s}:${ayahObj.verse_number}:${w.position}`).toBeTruthy();
          }
        }
      }
    }

    // 2. Two-words-combined / fused tokens: 78:1:1 عَمَّ, 79:43:1 فِيمَ, 86:5:3 مِمَّ, 75:3:3 أَلَّن, 75:10:3 يَوْمَئِذٍ
    const s78 = loadSurah(78);
    const amma = s78.ayahs['1'].words[0];
    expect(amma.role_en).toContain('Two Words Combined');
    expect(amma.in_verse?.a?.ar).toBe('عَنْ');
    expect(amma.in_verse?.b?.ar).toBe('مَا');
    expect(amma.irab?.en).toContain('عَنْ');

    const s79 = loadSurah(79);
    const fima = s79.ayahs['43'].words[0];
    expect(fima.role_en).toContain('Two Words Combined');
    expect(fima.in_verse?.b?.ar).toBe('مَا');

    const s86 = loadSurah(86);
    const mimma86 = s86.ayahs['5'].words[2];
    expect(mimma86.segments.some((sg) => sg.tag === 'INTG')).toBe(true);
    expect(mimma86.segments.some((sg) => sg.tag === 'REL')).toBe(false);
    expect(mimma86.in_verse?.a?.ar).toBe('مِنْ');
    expect(mimma86.in_verse?.b?.ar).toBe('مَا');

    const s75 = loadSurah(75);
    const allan = s75.ayahs['3'].words[2];
    expect(allan.in_verse?.a?.ar).toBe('أَنْ');
    expect(allan.in_verse?.b?.ar).toBe('لَنْ');
    const yawmaidhin = s75.ayahs['10'].words[2];
    expect(yawmaidhin.role_en).toContain('Two Time Words Combined');
    expect(yawmaidhin.in_verse?.b?.ar).toBe('إِذٍ');

    // 3. Medial hamza seats on 78:1:2 يَتَسَآءَلُونَ
    const yatasaaluna = s78.ayahs['1'].words[1];
    expect(yatasaaluna.sarf.verb.conjugation.map((c) => c.ar)).toEqual(
      expect.arrayContaining(['تَسَاءَلَ', 'يَتَسَاءَلُ', 'تَسَاؤُل', 'مُتَسَائِل'])
    );

    // 4. Prohibitive لَا + emphatic verb in 71:23:2–3 & 71:23:5–6
    const s71 = loadSurah(71);
    expect(s71.ayahs['23'].words[1].segments.some((sg) => sg.tag === 'PRO')).toBe(true);
    expect(s71.ayahs['23'].words[2].sarf.verb.mood_en).toBe('Jussive (Jazm)');
    expect(s71.ayahs['23'].words[4].segments.some((sg) => sg.tag === 'PRO')).toBe(true);
    expect(s71.ayahs['23'].words[5].sarf.verb.mood_en).toBe('Jussive (Jazm)');

    // 5. Transitive آمَنَ ("grant security") on 106:4:5 وَءَامَنَهُم
    const s106 = loadSurah(106);
    const amanahum = s106.ayahs['4'].words[4];
    expect(amanahum.sarf.verb.conjugation_table.verb_lemma_en).toContain('security');
    expect(amanahum.sarf.verb.conjugation_table.rows[0].past_en).not.toBe('he believed');

    // 6. Future particle سَوْفَ vs prefix سَـ
    const s84 = loadSurah(84);
    expect(s84.ayahs['8'].words[0].role_en).toBe('Future particle (sawfa)');
    const s102 = loadSurah(102);
    expect(s102.ayahs['3'].words[1].role_en).toBe('Future particle (sawfa)');

    // 7. Chained iḍāfa on 111:1:2–4 يَدَآ أَبِى لَهَبٍ
    const s111 = loadSurah(111);
    expect(s111.ayahs['1'].words[1].sarf.noun.definiteness_en).toBe('Definite (Muḍāf)');
    expect(s111.ayahs['1'].words[2].sarf.noun.definiteness_en).toBe('Definite (Muḍāf)');

    // 8. UI: ثُمَّ (95:5:1) has zero duplicate "Conjunction" on Facts tab & renders Related/Contrast in visual-feature-groups
    const s95 = loadSurah(95);
    const thumma = { ...s95.ayahs['5'].words[0], surahNumber: 95, ayahNumber: 5 };
    const { rerender } = render(
      <GrammarBottomSheet
        word={thumma}
        theme="light"
        onClose={vi.fn()}
        onNavigateWord={vi.fn()}
        hasPreviousWord={false}
        hasNextWord={true}
      />
    );
    const factsPanel = screen.getByTestId('facts-panel');
    expect(within(factsPanel).getAllByText(/^Conjunction$/i)).toHaveLength(1);
    expect(screen.queryByTestId('visual-root-card')).not.toBeInTheDocument();
    expect(screen.queryByTestId('visual-duo-row')).not.toBeInTheDocument();
    const featureGroups = screen.getByTestId('visual-feature-groups');
    expect(featureGroups).toContainElement(screen.getByTestId('root-synonym-opposite'));
    expect(screen.getAllByTestId('related-contrast-tile')).toHaveLength(2);

    // 9. UI: Conjugation Table replaces "Pronoun" column with "Spotter Clues" (never renders "Pronoun")
    rerender(
      <GrammarBottomSheet
        word={{ ...yatasaaluna, surahNumber: 78, ayahNumber: 1 }}
        theme="light"
        onClose={vi.fn()}
        onNavigateWord={vi.fn()}
        hasPreviousWord={true}
        hasNextWord={false}
      />
    );
    fireEvent.click(screen.getByTestId('open-conjugation-modal'));
    const modal = screen.getByTestId('verb-conjugation-modal');
    expect(within(modal).getByRole('columnheader', { name: /Spotter Clues/i })).toBeInTheDocument();
    expect(within(modal).queryByRole('columnheader', { name: /Pronoun/i })).not.toBeInTheDocument();
    expect(within(modal).getByTestId('conjugation-ayah-row')).toHaveTextContent('3rd masc. pl.');
    expect(within(modal).getByTestId('conjugation-ayah-row')).toHaveTextContent('ـُوا');
    expect(within(modal).getByTestId('conjugation-ayah-row')).toHaveTextContent('يَ…ـُونَ');
  });

  it('upgrades Surahs 60–70 with ha al-sakt, fused amman, idafa to proper names, QAC overrides, and clean verb English', () => {
    const loadSurah = (n) => JSON.parse(fs.readFileSync(path.join(grammarDir, `surah_${n}.json`), 'utf-8'));

    // 1. Fused أَمَّنْ / أَمَّن (67:20:1, 67:21:1, 67:22:7)
    const s67 = loadSurah(67);
    for (const [vn, idx, expectedTag] of [[20, 0, 'INTG'], [21, 0, 'INTG'], [22, 6, 'REL']]) {
      const w = s67.ayahs[String(vn)].words[idx];
      expect(w.role_en).toContain('Two Words Combined');
      expect(w.in_verse?.a?.ar).toBe('أَمْ');
      expect(w.in_verse?.b?.ar).toBe('مَنْ');
      expect(w.segments.some((sg) => sg.tag === expectedTag)).toBe(true);
    }

    // 2. Surah 69 hāʾ al-sakt words (3 segments ending in SIL) + 69:25:10 ACC + 69:26:3 INTG + 69:28:2 Form IV
    const s69 = loadSurah(69);
    for (const [vn, idx, expectedCase] of [
      [19, 8, 'Accusative (Nasab)'],
      [20, 4, 'Accusative (Nasab)'],
      [25, 9, 'Accusative (Nasab)'],
      [26, 3, 'Nominative (Rafa)'],
      [28, 3, 'Nominative (Rafa)'],
      [29, 2, 'Nominative (Rafa)']
    ]) {
      const w = s69.ayahs[String(vn)].words[idx];
      expect(w.segments).toHaveLength(3);
      expect(w.segments[2].tag).toBe('SIL');
      expect(w.sarf.noun.case_en).toBe(expectedCase);
      expect(w.sarf.noun.definiteness_en).toBe('Definite (Muḍāf)');
    }
    expect(s69.ayahs['26'].words[2].segments.some((sg) => sg.tag === 'INTG')).toBe(true);
    expect(s69.ayahs['28'].words[1].sarf.verb.form).toBe('IV');
    expect(s69.ayahs['19'].words[6].irab.en).toContain('ism fiʿl');

    // 3. Form VI overrides (63:5:4 تَعَالَوْا۟ & 68:21:1 فَتَنَادَوْا۟)
    const s63 = loadSurah(63);
    const s68 = loadSurah(68);
    expect(s63.ayahs['5'].words[3].sarf.verb.form).toBe('VI');
    expect(s68.ayahs['21'].words[0].sarf.verb.form).toBe('VI');

    // 4. 60:12 6× Subjunctive (Nasab) 3FP verbs
    const s60 = loadSurah(60);
    for (const wPos of [10, 14, 16, 18, 21, 28]) {
      const v = s60.ayahs['12'].words[wPos - 1].sarf.verb;
      expect(v.mood_en).toBe('Subjunctive (Nasab)');
    }

    // 5. Implicit dropped ـِى on 63:10:12 رَبِّ
    const rabbi = s63.ayahs['10'].words[11];
    expect(rabbi.sarf.noun.definiteness_en).toBe('Definite (Muḍāf)');
    expect(rabbi.ending_note?.badge).toContain('Dropped');

    // 6. Iḍāfa linking to rootless proper names (66:12:2–3 ٱبْنَتَ عِمْرَٰنَ, 61:6:6–7 يَـٰبَنِىٓ إِسْرَٰٓءِيلَ)
    const s66 = loadSurah(66);
    expect(s66.ayahs['12'].words[1].idafa?.type).toBe('mudaf');
    expect(s66.ayahs['12'].words[1].sarf.noun.definiteness_en).toBe('Definite (Muḍāf)');
    expect(s66.ayahs['12'].words[2].idafa?.type).toBe('mudaf_ilayhi');
    const s61 = loadSurah(61);
    expect(s61.ayahs['6'].words[5].idafa?.type).toBe('mudaf');
    expect(s61.ayahs['6'].words[5].sarf.noun.definiteness_en).toBe('Definite (Muḍāf)');
    expect(s61.ayahs['6'].words[6].idafa?.type).toBe('mudaf_ilayhi');

    // 7. Clean English verb lemmas & past forms in Surahs 60–69
    expect(s60.ayahs['4'].words[22].sarf.verb.conjugation_table.verb_lemma_en).toBe('to appear');
    expect(s60.ayahs['4'].words[39].sarf.verb.conjugation_table.verb_lemma_en).toBe('to have power');
    expect(s60.ayahs['1'].words[42].sarf.verb.conjugation_table.verb_lemma_en).toBe('to do');
    expect(s63.ayahs['4'].words[17].sarf.verb.conjugation_table.rows[0].past_en).toBe('he was wary of');
    expect(s66.ayahs['4'].words[1].sarf.verb.conjugation_table.verb_lemma_en).toBe('to turn');
    expect(s67.ayahs['1'].words[0].sarf.verb.conjugation_table.verb_lemma_en).toBe('to be blessed');
    expect(s67.ayahs['8'].words[0].sarf.verb.conjugation_table.verb_lemma_en).toBe('to be about to');
    expect(s68.ayahs['44'].words[5].sarf.verb.conjugation_table.rows[0].past_en).toBe('he led');
    expect(s69.ayahs['12'].words[3].sarf.verb.conjugation_table.verb_lemma_en).toBe('to heed');
    expect(s69.ayahs['29'].words[0].sarf.verb.conjugation_table.verb_lemma_en).toBe('to be gone');
  });

  it('upgrades Surahs 50–59 with QAC VF/voice fixes, prohibitive la, fused words, dual/idafa cases, and clean verb English', () => {
    const loadSurah = (n) => JSON.parse(fs.readFileSync(path.join(grammarDir, `surah_${n}.json`), 'utf-8'));

    const s50 = loadSurah(50);
    const s51 = loadSurah(51);
    const s53 = loadSurah(53);
    const s54 = loadSurah(54);
    const s55 = loadSurah(55);
    const s56 = loadSurah(56);
    const s57 = loadSurah(57);
    const s58 = loadSurah(58);
    const s59 = loadSurah(59);

    // 1. QAC VF / voice / lemma overrides
    expect(s53.ayahs['8'].words[2].sarf.verb.form).toBe('V');
    expect(s53.ayahs['12'].words[0].sarf.verb.form).toBe('III');
    expect(s53.ayahs['12'].words[0].sarf.verb.voice_en).toBe('Active voice');
    expect(s53.ayahs['51'].words[2].sarf.verb.form).toBe('IV');
    expect(s54.ayahs['29'].words[2].sarf.verb.form).toBe('VI');
    expect(s54.ayahs['9'].words[8].sarf.verb.conjugation_table.verb_lemma_ar).toBe('اِزْدَجَرَ');

    // 2. Prohibitive لَا
    expect(s51.ayahs['59'].words[7].segments.some((sg) => sg.tag === 'PRO')).toBe(true);
    expect(s59.ayahs['10'].words[12].segments.some((sg) => sg.tag === 'PRO')).toBe(true);

    // 3. Fused words & compound لَدَىَّ
    expect(s51.ayahs['5'].words[0].segments.some((sg) => sg.tag === 'REL')).toBe(true);
    expect(s51.ayahs['5'].words[0].in_verse?.b?.en).toContain('relative');
    expect(s55.ayahs['8'].words[0].role_en).toContain('Two Words Combined');
    expect(s55.ayahs['8'].words[0].in_verse?.b?.ar).toBe('لَا');
    expect(s59.ayahs['23'].words[17].role_en).toContain('Two Words Combined');
    expect(s59.ayahs['23'].words[17].in_verse?.a?.ar).toBe('عَنْ');
    expect(s50.ayahs['23'].words[4].idafa?.type).toBe('compound');
    expect(s50.ayahs['23'].words[4].idafa?.mudaf_ilayhi_ar).toBe('ـِى');

    // 4. Dual oblique cases & iḍāfa pairs
    expect(s50.ayahs['14'].words[0].idafa?.type).toBe('mudaf');
    expect(s50.ayahs['14'].words[1].idafa?.type).toBe('mudaf_ilayhi');
    expect(s53.ayahs['9'].words[1].idafa?.type).toBe('mudaf');
    expect(s53.ayahs['9'].words[2].sarf.noun.case_en).toBe('Genitive (Jar)');
    expect(s53.ayahs['49'].words[2].idafa?.type).toBe('mudaf');
    expect(s53.ayahs['49'].words[3].sarf.noun.case_en).toBe('Genitive (Jar)');
    expect(s54.ayahs['41'].words[2].idafa?.type).toBe('mudaf');
    expect(s54.ayahs['41'].words[3].idafa?.type).toBe('mudaf_ilayhi');
    expect(s54.ayahs['41'].words[3].role_en).toContain('(Jar)');
    expect(s55.ayahs['17'].words[0].idafa?.type).toBe('mudaf');
    expect(s55.ayahs['17'].words[1].sarf.noun.case_en).toBe('Genitive (Jar)');
    expect(s55.ayahs['17'].words[2].idafa?.type).toBe('mudaf');
    expect(s55.ayahs['17'].words[3].sarf.noun.case_en).toBe('Genitive (Jar)');
    expect(s55.ayahs['54'].words[6].idafa?.type).toBe('mudaf');
    expect(s55.ayahs['54'].words[7].sarf.noun.case_en).toBe('Genitive (Jar)');
    expect(s57.ayahs['27'].words[7].idafa?.type).toBe('mudaf');
    expect(s57.ayahs['27'].words[8].role_en).toContain('(Jar)');
    expect(s57.ayahs['27'].words[13].idafa?.type).toBe('mudaf');
    expect(s57.ayahs['27'].words[14].idafa?.type).toBe('mudaf_ilayhi');
    expect(s58.ayahs['12'].words[7].idafa?.type).toBe('mudaf');
    expect(s58.ayahs['12'].words[8].idafa?.type).toBe('mudaf');
    expect(s58.ayahs['12'].words[8].sarf.noun.case_en).toBe('Genitive (Jar)');
    expect(s58.ayahs['12'].words[9].idafa?.type).toBe('compound');

    // 5. Clean English verb conjugations (50–59 + 92:14:3)
    expect(s50.ayahs['15'].words[0].sarf.verb.conjugation_table.verb_lemma_en).toBe('to grow weary');
    expect(s51.ayahs['10'].words[0].sarf.verb.conjugation_table.verb_lemma_en).toBe('to be cursed');
    expect(s53.ayahs['2'].words[4].sarf.verb.conjugation_table.verb_lemma_en).toBe('to err');
    expect(s53.ayahs['11'].words[1].sarf.verb.conjugation_table.rows[0].past_en).toBe('he lied');
    expect(s53.ayahs['53'].words[1].sarf.verb.conjugation_table.rows[0].past_en).toBe('he overthrew');
    expect(s54.ayahs['29'].words[3].sarf.verb.conjugation_table.rows[0].past_en).toBe('he hamstrung');
    expect(s54.ayahs['45'].words[0].sarf.verb.conjugation_table.verb_lemma_en).toBe('to defeat');
    expect(s55.ayahs['19'].words[2].sarf.verb.conjugation_table.verb_lemma_en).toBe('to meet');
    expect(s56.ayahs['60'].words[1].sarf.verb.conjugation_table.verb_lemma_en).toBe('to decree');
    expect(s58.ayahs['12'].words[4].sarf.verb.conjugation_table.rows[0].past_en).toBe('he consulted privately');
    expect(s59.ayahs['10'].words[10].sarf.verb.conjugation_table.verb_lemma_en).toBe('to precede');
    const s92 = loadSurah(92);
    expect(s92.ayahs['14'].words[2].sarf.verb.conjugation_table.verb_lemma_en).toBe('to blaze');
  });
});
