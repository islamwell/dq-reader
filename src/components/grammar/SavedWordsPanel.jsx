import React, { useMemo, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import * as FiIcons from 'react-icons/fi';
import toast from 'react-hot-toast';
import SafeIcon from '../../common/SafeIcon';
import GrammarVisualIcon from './GrammarVisualIcons';
import { buildDiagramChips } from './GrammarBottomSheet';
import { getCategoryTextClass, isDarkSurface } from './sarfStyles';
import useGrammarBookmarks from '../../hooks/useGrammarBookmarks';

const { FiSearch, FiX, FiBookmark, FiTrash2, FiArrowUpRight, FiLayers, FiPlay, FiBookOpen } = FiIcons;

const SURFACE = {
  green: { card: 'bg-white/90 border-emerald-200/80 hover:border-emerald-300', soft: 'bg-emerald-50/80 border-emerald-200/70', accent: 'text-emerald-700', primary: 'bg-emerald-600 hover:bg-emerald-700 text-white', ring: 'focus-within:ring-emerald-400/40' },
  red: { card: 'bg-white/90 border-rose-200/80 hover:border-rose-300', soft: 'bg-rose-50/80 border-rose-200/70', accent: 'text-rose-700', primary: 'bg-rose-600 hover:bg-rose-700 text-white', ring: 'focus-within:ring-rose-400/40' },
  blue: { card: 'bg-white/90 border-blue-200/80 hover:border-blue-300', soft: 'bg-blue-50/80 border-blue-200/70', accent: 'text-blue-700', primary: 'bg-blue-600 hover:bg-blue-700 text-white', ring: 'focus-within:ring-blue-400/40' },
  light: { card: 'bg-white border-slate-200 hover:border-slate-300', soft: 'bg-slate-50 border-slate-200', accent: 'text-slate-600', primary: 'bg-slate-900 hover:bg-slate-800 text-white', ring: 'focus-within:ring-amber-400/40' },
  dark: { card: 'bg-slate-800/70 border-slate-700 hover:border-slate-500', soft: 'bg-slate-900/60 border-slate-700', accent: 'text-slate-300', primary: 'bg-amber-500 hover:bg-amber-400 text-slate-950', ring: 'focus-within:ring-amber-400/40' },
  sepia: { card: 'bg-amber-50/80 border-amber-300/80 hover:border-amber-400', soft: 'bg-amber-100/60 border-amber-300/70', accent: 'text-amber-800', primary: 'bg-amber-700 hover:bg-amber-800 text-white', ring: 'focus-within:ring-amber-500/40' }
};

const rtf = typeof Intl !== 'undefined' && Intl.RelativeTimeFormat
  ? new Intl.RelativeTimeFormat(undefined, { numeric: 'auto' })
  : null;

const timeAgo = (ts) => {
  if (!ts || !rtf) return '';
  const diff = (ts - Date.now()) / 1000;
  const steps = [
    ['year', 31536000], ['month', 2592000], ['week', 604800],
    ['day', 86400], ['hour', 3600], ['minute', 60]
  ];
  for (const [unit, secs] of steps) {
    if (Math.abs(diff) >= secs) return rtf.format(Math.round(diff / secs), unit);
  }
  return 'just now';
};

const resolvePalette = (word) =>
  word.color_palette === 'surah_100'
    ? 'surah_100'
    : word.color_palette === 'surah_103' || (Number(word.surahNumber) >= 1 && Number(word.surahNumber) <= 114 && Number(word.surahNumber) !== 100)
      ? 'surah_103'
      : 'default';

const getRootLetters = (word) => {
  const r = word?.sarf?.root;
  if (Array.isArray(r) && r.length) return r.join(' ');
  if (typeof word?.root === 'string' && word.root.trim()) return word.root;
  return '';
};

const SavedWordCard = ({ item, theme, dark, styles, surahName, reduce, onStudy, onOpenAyah, onRemove }) => {
  const { word } = item;
  const palette = resolvePalette(word);
  const segments = word.segments || [];
  const chips = useMemo(() => buildDiagramChips(word, palette, dark), [word, palette, dark]);
  const root = getRootLetters(word);
  const ref = [word.surahNumber, word.ayahNumber, word.position].filter((v) => v != null && v !== '').join(':');

  return (
    <motion.article
      layout={!reduce}
      initial={reduce ? false : { opacity: 0, y: 14, scale: 0.98 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={reduce ? { opacity: 0 } : { opacity: 0, scale: 0.94, transition: { duration: 0.18 } }}
      transition={{ type: 'spring', damping: 26, stiffness: 300 }}
      className={`grammar-word-card group relative flex flex-col rounded-3xl border p-4 sm:p-5 shadow-sm hover:shadow-lg transition-[box-shadow,border-color] duration-300 ${styles.card}`}
      style={{ '--chip-base': dark ? '#0f172a' : '#ffffff' }}
    >
      {/* Top row */}
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <span className={`inline-flex items-center gap-1.5 text-[11px] font-semibold font-mono px-2.5 py-1 rounded-full border ${styles.soft}`}>
            <SafeIcon icon={FiBookOpen} className="text-[11px] opacity-70" aria-hidden="true" />
            {ref}
          </span>
          {surahName && (
            <p className={`mt-1.5 text-xs font-medium truncate ${styles.accent}`}>{surahName}</p>
          )}
        </div>
        <button
          type="button"
          onClick={(e) => { e.stopPropagation(); onRemove(item); }}
          aria-label={`Remove ${word.text_uthmani} from saved words`}
          title="Remove"
          className={`shrink-0 w-9 h-9 grid place-items-center rounded-full border transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-400 ${
            dark
              ? 'border-slate-700 text-slate-400 hover:text-rose-300 hover:border-rose-400/50 hover:bg-rose-500/10'
              : 'border-transparent text-slate-400 hover:text-rose-600 hover:border-rose-200 hover:bg-rose-50'
          }`}
        >
          <SafeIcon icon={FiTrash2} className="text-sm" />
        </button>
      </div>

      {/* Hero word — tap to study */}
      <button
        type="button"
        onClick={() => onStudy(item)}
        className="mt-1 flex flex-col items-center text-center rounded-2xl py-2 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-400"
        aria-label={`Study grammar of ${word.text_uthmani}`}
      >
        <span
          dir="rtl"
          className="quran-text-pak !text-5xl !leading-[1.7] [text-shadow:none] !text-inherit transition-transform duration-300 group-hover:scale-[1.04]"
        >
          {segments.length
            ? segments.map((seg, i) => (
                <span key={i} className={getCategoryTextClass(seg.category, theme, seg, palette)}>{seg.text}</span>
              ))
            : word.text_uthmani}
        </span>
        {word.translation && (
          <span className="mt-1 text-lg font-extrabold tracking-tight leading-snug">{word.translation}</span>
        )}
      </button>

      {/* Morpheme chips */}
      {chips.length > 0 && (
        <div className="mt-3 flex flex-wrap justify-center gap-1.5">
          {chips.map((chip) => (
            <span
              key={chip.id}
              style={{ '--c': chip.color }}
              className="grammar-chip inline-flex items-center gap-1.5 py-0.5 pl-0.5 pr-2.5 rounded-full"
            >
              <span className="grammar-chip-dot w-5 h-5 rounded-full grid place-items-center text-white shrink-0">
                <GrammarVisualIcon name={chip.icon} className="w-3 h-3" />
              </span>
              <span className="text-[10px] font-extrabold uppercase tracking-[0.08em]" style={{ color: chip.color }}>
                {chip.title}
              </span>
            </span>
          ))}
        </div>
      )}

      {root && (
        <div className={`mt-3 mx-auto inline-flex items-center gap-2 px-3 py-1 rounded-full border text-xs ${styles.soft}`}>
          <span className="font-semibold uppercase tracking-wider opacity-70 text-[10px]">Root</span>
          <span dir="rtl" className="quran-text-pak !text-lg !leading-[1.6] [text-shadow:none] !text-inherit tracking-widest">{root}</span>
        </div>
      )}

      {/* Footer */}
      <div className="mt-auto pt-4 flex items-center justify-between gap-2">
        <span className="text-[11px] opacity-60">Saved {timeAgo(item.savedAt)}</span>
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => onOpenAyah(word)}
            className={`inline-flex items-center gap-1 px-3 py-1.5 rounded-full border text-xs font-semibold transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-400 ${
              dark ? 'border-slate-600 hover:bg-slate-700' : 'border-slate-200 hover:bg-slate-50'
            }`}
          >
            Ayah
            <SafeIcon icon={FiArrowUpRight} className="text-xs" />
          </button>
          <button
            type="button"
            onClick={() => onStudy(item)}
            className={`inline-flex items-center gap-1 px-3.5 py-1.5 rounded-full text-xs font-bold shadow-sm transition-all active:scale-95 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-400 ${styles.primary}`}
          >
            Study
            <SafeIcon icon={FiLayers} className="text-xs" />
          </button>
        </div>
      </div>
    </motion.article>
  );
};

const SavedWordsPanel = ({ theme, surahLookup, onStudy, onOpenAyah }) => {
  const { items, remove, restore } = useGrammarBookmarks();
  const [query, setQuery] = useState('');
  const reduce = useReducedMotion();
  const dark = isDarkSurface(theme);
  const styles = SURFACE[theme] || SURFACE.light;

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return items;
    return items.filter(({ word }) => {
      const surah = surahLookup[word.surahNumber];
      const hay = [
        word.text_uthmani,
        word.translation,
        getRootLetters(word),
        surah?.name_simple,
        `${word.surahNumber}:${word.ayahNumber}`
      ].filter(Boolean).join(' ').toLowerCase();
      return hay.includes(q);
    });
  }, [items, query, surahLookup]);

  const handleRemove = (item) => {
    const removed = remove(item.id);
    if (!removed) return;
    toast(
      (t) => (
        <span className="flex items-center gap-3 text-sm">
          <span>Removed <b dir="rtl" className="font-semibold">{removed.word.text_uthmani}</b></span>
          <button
            type="button"
            onClick={() => { restore(removed); toast.dismiss(t.id); }}
            className="px-2.5 py-1 rounded-full bg-amber-500 text-white text-xs font-bold hover:bg-amber-600"
          >
            Undo
          </button>
        </span>
      ),
      { id: `grammar-remove-${removed.id}`, duration: 5000 }
    );
  };

  const studyFrom = (item) => onStudy(item, filtered);

  if (items.length === 0) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        className={`rounded-3xl border border-dashed p-10 text-center ${styles.card}`}
      >
        <div className="relative mx-auto mb-5 w-20 h-20">
          <div className={`absolute inset-0 rounded-[28px] rotate-6 border ${styles.soft}`} />
          <div className={`absolute inset-0 rounded-[28px] -rotate-3 border grid place-items-center ${styles.soft}`}>
            <span dir="rtl" className="quran-text-pak !text-3xl !leading-none [text-shadow:none] !text-inherit">كَلِمَة</span>
          </div>
          <span className="absolute -top-2 -right-2 w-8 h-8 rounded-full grid place-items-center bg-amber-500 text-white shadow-lg">
            <SafeIcon icon={FiBookmark} className="text-sm" style={{ fill: 'currentColor' }} />
          </span>
        </div>
        <h2 className="text-xl font-bold mb-2">No saved words yet</h2>
        <p className="text-sm opacity-75 max-w-sm mx-auto">
          Open any word in grammar mode and tap the{' '}
          <span className="inline-flex align-middle items-center justify-center w-6 h-6 rounded-full border border-amber-300 bg-amber-50 text-amber-600">
            <SafeIcon icon={FiBookmark} className="text-xs" />
          </span>{' '}
          bookmark (or press <kbd className="px-1.5 py-0.5 rounded bg-black/10 font-mono text-xs">B</kbd>) to build your personal word deck.
        </p>
      </motion.div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Toolbar */}
      <div className="flex flex-col sm:flex-row gap-3 sm:items-center">
        <label
          className={`flex-1 flex items-center gap-2 px-4 h-11 rounded-full border ring-4 ring-transparent transition-shadow ${styles.card} ${styles.ring}`}
        >
          <SafeIcon icon={FiSearch} className="opacity-50 shrink-0" aria-hidden="true" />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search Arabic, meaning, root or surah…"
            aria-label="Search saved words"
            className="flex-1 min-w-0 bg-transparent border-0 outline-none text-sm placeholder:opacity-60 focus:ring-0"
          />
          {query && (
            <button type="button" onClick={() => setQuery('')} aria-label="Clear search" className="opacity-60 hover:opacity-100">
              <SafeIcon icon={FiX} />
            </button>
          )}
        </label>
        <button
          type="button"
          disabled={filtered.length === 0}
          onClick={() => filtered[0] && studyFrom(filtered[0])}
          className={`inline-flex items-center justify-center gap-2 h-11 px-5 rounded-full text-sm font-bold shadow-sm transition-all active:scale-95 disabled:opacity-40 disabled:pointer-events-none focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-400 ${styles.primary}`}
          data-grammar-opener
          data-testid="saved-words-review"
          title="Flip through your saved words with ← →"
        >
          <SafeIcon icon={FiPlay} />
          Review {filtered.length > 1 ? `all ${filtered.length}` : ''}
        </button>
      </div>

      {filtered.length === 0 ? (
        <p className="text-center text-sm opacity-70 py-10">No saved words match “{query}”.</p>
      ) : (
        <motion.div layout={!reduce} className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
          <AnimatePresence mode="popLayout" initial={false}>
            {filtered.map((item) => (
              <SavedWordCard
                key={item.id}
                item={item}
                theme={theme}
                dark={dark}
                styles={styles}
                reduce={reduce}
                surahName={surahLookup[item.word.surahNumber]?.name_simple}
                onStudy={studyFrom}
                onOpenAyah={onOpenAyah}
                onRemove={handleRemove}
              />
            ))}
          </AnimatePresence>
        </motion.div>
      )}
    </div>
  );
};

export default SavedWordsPanel;
