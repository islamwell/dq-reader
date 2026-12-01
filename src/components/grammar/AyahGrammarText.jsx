import React, { memo, useMemo, useState } from 'react';
import GrammarWord from './GrammarWord';
import { CLEAN_INLINE_GRAMMAR_SURAHS } from './sarfStyles';
import { useQuranData } from '../../contexts/QuranContext';

// Surahs that show bracket-underline idafa markers on the main page
const IDAFA_BRACKET_SURAHS = new Set([1]);

const AyahGrammarText = ({
  words = [],
  surahNumber,
  ayahNumber,
  className = ''
}) => {
  const {
    grammarMode,
    theme,
    selectedGrammarWord,
    setSelectedGrammarWord,
    grammarData,
    showInterlinear,
    emphasisPulsePaused = false
  } = useQuranData();

  const [hoveredIdafaPair, setHoveredIdafaPair] = useState(null);
  const [hoveredBracket, setHoveredBracket] = useState(null);

  const surahGrammar = grammarData?.[surahNumber];
  const isEnhanced = Boolean(surahGrammar?.enhanced);
  const supportsInterlinearCards = Boolean(
    isEnhanced && !CLEAN_INLINE_GRAMMAR_SURAHS.has(Number(surahNumber))
  );
  const colorPalette = surahGrammar?.color_palette || 'default';
  const ayahGrammar = surahGrammar?.ayahs?.[String(ayahNumber)];
  const interlinear = supportsInterlinearCards && showInterlinear;

  // Enhanced surahs navigate word-by-word across the whole surah
  const surahWordList = useMemo(() => {
    if (!isEnhanced || !surahGrammar?.ayahs) return null;
    return Object.values(surahGrammar.ayahs)
      .sort((a, b) => a.verse_number - b.verse_number)
      .flatMap((ayah) =>
        ayah.words.map((w) => ({
          ...w,
          ayahNumber: ayah.verse_number,
          color_palette: w.color_palette || colorPalette
        }))
      );
  }, [isEnhanced, surahGrammar, colorPalette]);

  const showBrackets =
    IDAFA_BRACKET_SURAHS.has(Number(surahNumber)) && !interlinear;

  // Build idafa spans (word indices) from pair_id "v:ayah-start-end".
  // A span whose last word starts another idafa is extended through it.
  const idafaGroups = useMemo(() => {
    if (!showBrackets) return [];
    const indexByPos = new Map(words.map((w, i) => [w.position, i]));
    const seen = new Map();
    words.forEach((w) => {
      const id = w.idafa?.pair_id;
      if (!id || seen.has(id)) return;
      const m = /-(\d+)-(\d+)$/.exec(id);
      if (!m) return;
      const s = indexByPos.get(Number(m[1]));
      const e = indexByPos.get(Number(m[2]));
      if (s === undefined || e === undefined) return;
      seen.set(id, { key: id, start: s, end: e });
    });
    const groups = [...seen.values()];
    groups.forEach((g) => {
      const next = groups.find((x) => x !== g && x.start === g.end);
      if (next) g.end = Math.max(g.end, next.end);
    });
    return groups;
  }, [showBrackets, words]);

  if (!words || words.length === 0) {
    return null;
  }

  const handleSelectWord = (word) => {
    setSelectedGrammarWord({
      ...word,
      color_palette: word.color_palette || colorPalette,
      surahNumber,
      ayahNumber,
      wordsInAyah: surahWordList || words,
      ayahStructure: ayahGrammar?.structure_en
        ? { en: ayahGrammar.structure_en }
        : null
    });
  };

  const activeIdafaPair =
    hoveredIdafaPair || selectedGrammarWord?.idafa?.pair_id || null;
  const hasSelectedWordInAyah = Boolean(
    selectedGrammarWord &&
      selectedGrammarWord.surahNumber === surahNumber &&
      selectedGrammarWord.ayahNumber === ayahNumber
  );

  const renderWord = (word) => {
    const isSelected =
      hasSelectedWordInAyah && selectedGrammarWord.position === word.position;
    const isIdafaActive = Boolean(
      word.idafa?.pair_id && activeIdafaPair === word.idafa.pair_id
    );
    const el = (
      <GrammarWord
        key={`word-${surahNumber}-${ayahNumber}-${word.position}`}
        word={word}
        grammarMode={grammarMode}
        theme={theme}
        isSelected={Boolean(isSelected)}
        hasActiveWord={hasSelectedWordInAyah}
        onSelectWord={handleSelectWord}
        interlinear={interlinear}
        colorPalette={colorPalette}
        pulsePaused={Boolean(emphasisPulsePaused)}
        isIdafaActive={isIdafaActive}
        onHoverIdafaPair={setHoveredIdafaPair}
      />
    );
    if (!showBrackets || word.idafa?.type !== 'mudaf') return el;
    return (
      <span
        key={`mudaf-${word.position}`}
        data-testid="idafa-mudaf-dot"
        className="relative inline-flex"
      >
        {el}
        <span
          aria-hidden="true"
          className="pointer-events-none absolute"
          style={{
            left: '50%',
            bottom: '-0.04em',
            width: '0.16em',
            height: '0.16em',
            marginLeft: '-0.08em',
            borderRadius: '50%',
            background: '#9a9a9a'
          }}
        />
      </span>
    );
  };

  // Render words[from..to] (indices), wrapping idafa groups in brackets.
  const renderRange = (from, to, groups) => {
    const nodes = [];
    let maxDepth = -1;
    let i = from;
    while (i <= to) {
      const starting = groups
        .filter((g) => g.start === i && g.end <= to)
        .sort((a, b) => b.end - a.end);
      const g = starting[0];
      if (g) {
        const inner = renderRange(
          g.start,
          g.end,
          groups.filter((x) => x !== g)
        );
        const depth = inner.depth + 1;
        maxDepth = Math.max(maxDepth, depth);
        const hovered = hoveredBracket === g.key;
        nodes.push(
          <span
            key={`idafa-${g.key}`}
            role="group"
            aria-label="Muḍāf and muḍāf ilayh"
            data-testid="idafa-bracket-group"
            className="relative inline-flex flex-wrap items-center"
            onMouseOver={(e) => {
              e.stopPropagation();
              setHoveredBracket(g.key);
            }}
            onMouseLeave={() => setHoveredBracket(null)}
          >
            {inner.nodes}
            <span
              aria-hidden="true"
              data-testid="idafa-bracket"
              className="pointer-events-none absolute"
              style={{
                left: 0,
                right: 0,
                bottom: `${-(0.14 + depth * 0.22 - 0.22)}em`,
                height: '0.14em',
                border: `1.5px solid ${hovered ? '#444' : '#9a9a9a'}`,
                borderTop: 'none',
                borderRadius: '0 0 8px 8px',
                transition: 'border-color .25s'
              }}
            />
          </span>
        );
        i = g.end + 1;
      } else {
        nodes.push(renderWord(words[i]));
        i += 1;
      }
    }
    return { nodes, depth: maxDepth };
  };

  const bracketTree = showBrackets
    ? renderRange(0, words.length - 1, idafaGroups)
    : null;

  return (
    <div
      dir="rtl"
      className={`relative z-10 quran-text-pak text-right leading-loose flex flex-wrap items-center justify-start ${
        interlinear ? 'gap-x-1.5 gap-y-3 items-start' : 'gap-y-2'
      } ${showBrackets ? 'pb-3' : ''} ${className}`}
    >
      {bracketTree ? bracketTree.nodes : words.map(renderWord)}
    </div>
  );
};

export default memo(AyahGrammarText);
