import React, { memo, useLayoutEffect, useMemo, useRef, useState } from 'react';
import GrammarWord from './GrammarWord';
import { CLEAN_INLINE_GRAMMAR_SURAHS } from './sarfStyles';
import { useQuranData } from '../../contexts/QuranContext';

// Surahs that show continuous wavy-mudaf idafa brackets on the main page
const IDAFA_BRACKET_SURAHS = new Set(Array.from({ length: 114 }, (_, i) => i + 1));

/**
 * Builds one continuous SVG path:
 * - curves smoothly up at both ends
 * - straight line under the muḍāf ilayh
 * - smooth curvy/wavy line under the muḍāf word above it
 */
const buildIdafaBracketPath = (width, mudafLeft, mudafRight) => {
  const w = Math.max(24, width);
  const y = 8;
  const yTop = 2;
  const r = Math.min(7, w * 0.12);
  const leftEnd = 1;
  const rightEnd = w - 1;
  const leftBase = leftEnd + r;
  const rightBase = rightEnd - r;

  const waveStart = Math.max(leftBase, Math.min(rightBase, mudafLeft));
  const waveEnd = Math.max(waveStart, Math.min(rightBase, mudafRight));
  const waveSpan = waveEnd - waveStart;

  const parts = [
    `M ${leftEnd.toFixed(1)},${yTop}`,
    `Q ${leftEnd.toFixed(1)},${y} ${leftBase.toFixed(1)},${y}`
  ];

  if (waveSpan >= 8) {
    if (waveStart > leftBase + 0.5) {
      parts.push(`L ${waveStart.toFixed(1)},${y}`);
    }
    const halfWaves = Math.max(2, Math.round(waveSpan / 7));
    const step = waveSpan / halfWaves;
    const amp = 2.6;
    const x1 = waveStart + step;
    parts.push(
      `Q ${(waveStart + step / 2).toFixed(1)},${(y - amp).toFixed(1)} ${x1.toFixed(1)},${y}`
    );
    for (let k = 2; k <= halfWaves; k += 1) {
      const xk = waveStart + k * step;
      parts.push(`T ${xk.toFixed(1)},${y}`);
    }
    if (rightBase > waveEnd + 0.5) {
      parts.push(`L ${rightBase.toFixed(1)},${y}`);
    }
  } else {
    parts.push(`L ${rightBase.toFixed(1)},${y}`);
  }

  parts.push(`Q ${rightEnd.toFixed(1)},${y} ${rightEnd.toFixed(1)},${yTop}`);
  return parts.join(' ');
};

const IdafaBracketGroup = ({
  groupKey,
  mudafPosition,
  depth,
  hovered,
  isDark,
  onHover,
  children
}) => {
  const groupRef = useRef(null);
  const [geom, setGeom] = useState({ width: 200, mudafLeft: 112, mudafRight: 199 });

  useLayoutEffect(() => {
    const el = groupRef.current;
    if (!el) return undefined;

    const measure = () => {
      const groupRect = el.getBoundingClientRect();
      if (!groupRect || groupRect.width <= 0) return;
      const mudafEl = el.querySelector(`[data-word-pos="${mudafPosition}"]`);
      const mudafRect = mudafEl?.getBoundingClientRect();
      const width = groupRect.width;
      const mudafLeft =
        mudafRect && mudafRect.width > 0
          ? Math.max(0, mudafRect.left - groupRect.left)
          : width * 0.55;
      const mudafRight =
        mudafRect && mudafRect.width > 0
          ? Math.min(width, mudafRect.right - groupRect.left)
          : width;

      setGeom((prev) =>
        Math.abs(prev.width - width) < 0.5 &&
        Math.abs(prev.mudafLeft - mudafLeft) < 0.5 &&
        Math.abs(prev.mudafRight - mudafRight) < 0.5
          ? prev
          : { width, mudafLeft, mudafRight }
      );
    };

    measure();
    let cancelled = false;
    if (typeof document !== 'undefined' && document.fonts?.ready) {
      document.fonts.ready.then(() => {
        if (!cancelled) measure();
      });
    }

    let observer;
    if (typeof ResizeObserver !== 'undefined') {
      observer = new ResizeObserver(measure);
      observer.observe(el);
    }

    return () => {
      cancelled = true;
      observer?.disconnect();
    };
  }, [mudafPosition]);

  const strokeColor = hovered
    ? isDark
      ? '#e2e8f0'
      : '#444444'
    : isDark
      ? '#94a3b8'
      : '#9a9a9a';

  const pathD = useMemo(
    () => buildIdafaBracketPath(geom.width, geom.mudafLeft, geom.mudafRight),
    [geom.width, geom.mudafLeft, geom.mudafRight]
  );

  return (
    <span
      ref={groupRef}
      role="group"
      aria-label="Muḍāf and muḍāf ilayh"
      data-testid="idafa-bracket-group"
      className="relative inline-flex flex-wrap items-center"
      onMouseOver={(e) => {
        e.stopPropagation();
        onHover(groupKey);
      }}
      onMouseLeave={() => onHover(null)}
    >
      {children}
      <svg
        aria-hidden="true"
        data-testid="idafa-bracket"
        data-depth={depth}
        viewBox={`0 0 ${geom.width.toFixed(1)} 14`}
        preserveAspectRatio="none"
        className="pointer-events-none absolute overflow-visible"
        style={{
          left: 0,
          right: 0,
          width: '100%',
          height: '14px',
          bottom: `${-(0.42 + depth * 0.3)}em`,
          pointerEvents: 'none'
        }}
      >
        <path
          data-testid="idafa-bracket-path"
          d={pathD}
          fill="none"
          stroke={strokeColor}
          strokeWidth="1.6"
          strokeLinecap="round"
          strokeLinejoin="round"
          style={{ transition: 'stroke 0.25s ease' }}
        />
      </svg>
    </span>
  );
};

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
  const isDark = theme === 'dark';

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

  // Build idafa spans (word indices) from pair_id "v:ayah-start-end" or shared named pair_id.
  // Excludes single-word 'compound' idafas; chained mudaf->mudaf ilayhi extends outer span.
  const idafaGroups = useMemo(() => {
    if (!showBrackets) return [];
    const indexByPos = new Map(words.map((w, i) => [w.position, i]));
    const seen = new Map();
    const namedBuckets = new Map();

    words.forEach((w, idx) => {
      if (!w.idafa || w.idafa.type === 'compound') return;
      const id = w.idafa.pair_id;
      if (!id) return;
      const m = /-(\d+)-(\d+)$/.exec(id);
      if (m) {
        if (seen.has(id)) return;
        const s = indexByPos.get(Number(m[1]));
        const e = indexByPos.get(Number(m[2]));
        if (s === undefined || e === undefined || s === e) return;
        seen.set(id, { key: id, start: s, end: e, mudafPosition: Number(m[1]) });
      } else {
        if (!namedBuckets.has(id)) namedBuckets.set(id, []);
        namedBuckets.get(id).push({ idx, word: w });
      }
    });

    namedBuckets.forEach((items, id) => {
      if (items.length < 2) return;
      const indices = items.map((x) => x.idx);
      const start = Math.min(...indices);
      const end = Math.max(...indices);
      const mudafItem = items.find((x) => x.word.idafa?.type === 'mudaf') || items[0];
      seen.set(id, { key: id, start, end, mudafPosition: mudafItem.word.position });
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
    if (!showBrackets) return el;
    return (
      <span
        key={`word-pos-${word.position}`}
        data-word-pos={word.position}
        className="inline-flex"
      >
        {el}
      </span>
    );
  };

  // Render words[from..to] (indices), wrapping idafa groups in continuous wavy-mudaf brackets.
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
        nodes.push(
          <IdafaBracketGroup
            key={`idafa-${g.key}`}
            groupKey={g.key}
            mudafPosition={g.mudafPosition}
            depth={depth}
            hovered={hoveredBracket === g.key}
            isDark={isDark}
            onHover={setHoveredBracket}
          >
            {inner.nodes}
          </IdafaBracketGroup>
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
        interlinear ? 'gap-x-1.5 gap-y-3 items-start' : showBrackets ? 'gap-y-4 pb-5' : 'gap-y-2'
      } ${className}`}
    >
      {bracketTree ? bracketTree.nodes : words.map(renderWord)}
    </div>
  );
};

export default memo(AyahGrammarText);
