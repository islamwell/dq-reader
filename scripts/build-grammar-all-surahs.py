# -*- coding: utf-8 -*-
"""
Builds enhanced (v2) sarf + i'rab datasets for all remaining 106 surahs
(leaving existing surahs {1, 2, 18, 32, 99, 100, 101, 103} untouched).

Lean, redundancy-free v2 schema:
- Exact Uthmani word parity with public/data/quran-verses.json
- Exact segment concatenation parity (segments join to text_uthmani)
- Concise verb tense_en ("Past", "Present", "Command")
- No duplicate sarf.verb.passive, no future_ar/future_en in conjugation_table.rows
- No in_verse alongside idafa or on single-segment nouns/verbs, no boilerplate ending_note
- No legacy top-level root/wazn/root_meaning, no structure_ar/sarf_note_ar/irab.ar
- All sarf.family entries verified verbatim against public/data/quran-verses.json
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
import glob
import json
import os
import re
import time
import unicodedata
import urllib.request

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAMMAR_DIR = os.path.join(ROOT_DIR, "public", "data", "grammar")
VERSES_PATH = os.path.join(ROOT_DIR, "public", "data", "quran-verses.json")
SAHIH_PATH = os.path.join(ROOT_DIR, "public", "data", "en.sahih.txt")
QURAN_DATA_JS = os.path.join(ROOT_DIR, "src", "data", "quran-data.js")

PRESERVED_SURAHS = {1, 2, 18, 32, 99, 100, 101, 103}
MORPH_CACHE = "/tmp/quran-morphology.txt"
WBW_CACHE_DIR = "/tmp/quran-wbw-cache"

DROP_SKEL = set("\u0640\u0670\u06e5\u06e6\u06dc\u06df\u06e0\u06e2\u06e3\u06ea\u06eb\u06ec\u06ed")
DIACRITICS_RE = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")

ROMAN_FORMS = {
    "1": "I", "2": "II", "3": "III", "4": "IV", "5": "V",
    "6": "VI", "7": "VII", "8": "VIII", "9": "IX", "10": "X",
}

FORM_MEANINGS = {
    "I": "Base action of the root",
    "II": "Form II (intensive / causative)",
    "III": "Form III (directed / interactive action)",
    "IV": "Form IV (causative — to make or bring about)",
    "V": "Form V (reflexive / gradual uptake)",
    "VI": "Form VI (mutual / reciprocal action)",
    "VII": "Form VII (passive-reflexive — to become affected)",
    "VIII": "Form VIII (deliberate / reflexive action)",
    "IX": "Form IX (color or physical quality)",
    "X": "Form X (seeking or considering)",
}

EMPHASIS_TAGS = {"EMPH", "CERT"}

PREPOSITION_GLOSS = {
    "ب": "in / with / by",
    "ل": "for / to",
    "ك": "like / as",
    "ف": "in / within",
    "م": "from / of",
    "إ": "to / toward",
    "ع": "on / upon / from",
    "ح": "until",
}


def ensure_morphology():
    if not os.path.exists(MORPH_CACHE):
        url = "https://raw.githubusercontent.com/mustafa0x/quran-morphology/master/quran-morphology.txt"
        urllib.request.urlretrieve(url, MORPH_CACHE)


def fetch_wbw_surah(surah_num):
    os.makedirs(WBW_CACHE_DIR, exist_ok=True)
    cache_path = os.path.join(WBW_CACHE_DIR, f"surah_{surah_num}.json")
    if os.path.exists(cache_path):
        return json.load(open(cache_path, encoding="utf-8"))

    all_verses = {}
    page = 1
    while True:
        url = (
            f"https://api.quran.com/api/v4/verses/by_chapter/{surah_num}"
            f"?words=true&word_fields=text_uthmani,translation&per_page=50&page={page}"
        )
        for attempt in range(4):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "NurulQuranBuilder/1.0"})
                with urllib.request.urlopen(req, timeout=25) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
                break
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(0.8 * (attempt + 1))

        for v in payload.get("verses", []):
            vn = v["verse_number"]
            words = [
                (w.get("translation") or {}).get("text") or ""
                for w in v.get("words", [])
                if w.get("char_type_name") == "word"
            ]
            all_verses[str(vn)] = words

        total_pages = (payload.get("pagination") or {}).get("total_pages", 1)
        if page >= total_pages:
            break
        page += 1

    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(all_verses, f, ensure_ascii=False)
    return all_verses


def load_surah_metadata():
    txt = open(QURAN_DATA_JS, encoding="utf-8").read()
    meta = {}
    for m in re.finditer(
        r'\{\s*id:\s*(\d+),\s*name_simple:\s*"([^"]+)",\s*name_arabic:\s*"([^"]+)"',
        txt,
    ):
        meta[int(m.group(1))] = (m.group(2), m.group(3))
    return meta


def strip_marks(txt):
    return DIACRITICS_RE.sub("", txt or "")


def skeleton(txt):
    out = []
    n = len(txt)
    for i, ch in enumerate(txt):
        if ch == "\u0640" and i + 1 < n and txt[i + 1] == "\u0654":
            out.append((i, "ء"))
            continue
        if unicodedata.category(ch) == "Mn" or ch in DROP_SKEL:
            continue
        out.append((i, ch))
    return out


def align_segments(uthmani, raw_segs):
    non_empty = [(sf, pos, feats) for sf, pos, feats in raw_segs if sf and skeleton(sf)]
    if not non_empty:
        non_empty = [raw_segs[0]]

    if len(non_empty) == 1:
        return [uthmani], non_empty

    # Explicit Uthmani dual vocative case: يَـٰصَـٰحِبَىِ (12:39:1, 12:41:1)
    if uthmani == "يَـٰصَـٰحِبَىِ" and len(non_empty) == 3:
        return ["يَـٰ", "صَـٰحِبَ", "ىِ"], non_empty

    u_skel = skeleton(uthmani)
    s_skels = [skeleton(sf) for sf, _, _ in non_empty]
    if len(u_skel) != sum(len(x) for x in s_skels):
        raise ValueError(f"Cannot align {uthmani} with {[x[0] for x in non_empty]}")

    cuts = [0]
    idx = 0
    for sk in s_skels[:-1]:
        idx += len(sk)
        cuts.append(u_skel[idx][0])
    cuts.append(len(uthmani))
    return [uthmani[cuts[i]:cuts[i + 1]] for i in range(len(non_empty))], non_empty


def parse_feats(feat_str):
    out = {"raw": feat_str.split("|")}
    for item in out["raw"]:
        if ":" in item:
            k, v = item.split(":", 1)
            out[k] = v
        else:
            out[item] = True
    return out


def load_curated_knowledge():
    root_meanings = {}
    verb_tables = {}
    noun_forms = {}

    for s_num in sorted(PRESERVED_SURAHS):
        path = os.path.join(GRAMMAR_DIR, f"surah_{s_num}.json")
        if not os.path.exists(path):
            continue
        data = json.load(open(path, encoding="utf-8"))
        for ayah in data.get("ayahs", {}).values():
            for w in ayah.get("words", []):
                sarf = w.get("sarf") or {}
                root = sarf.get("root")
                if root and sarf.get("root_meaning"):
                    root_meanings.setdefault("".join(root), sarf["root_meaning"])
                v = sarf.get("verb")
                if v and v.get("conjugation_table"):
                    ct = v["conjugation_table"]
                    lemma_clean = strip_marks(ct.get("verb_lemma_ar", ""))
                    form_str = str(v.get("form", "")).strip()
                    if root and form_str:
                        verb_tables.setdefault(("".join(root), form_str), v)
                    if lemma_clean and form_str:
                        verb_tables.setdefault((lemma_clean, form_str), v)
                n = sarf.get("noun")
                if n and root:
                    r_key = "".join(root)
                    if n.get("plural_ar"):
                        noun_forms.setdefault(
                            (r_key, strip_marks(w["text_uthmani"])),
                            {"plural_ar": n.get("plural_ar"), "plural_en": n.get("plural_en")},
                        )
                    elif n.get("singular_ar"):
                        noun_forms.setdefault(
                            (r_key, strip_marks(w["text_uthmani"])),
                            {"singular_ar": n.get("singular_ar"), "singular_en": n.get("singular_en")},
                        )
    return root_meanings, verb_tables, noun_forms


def clean_gloss(gloss):
    if not gloss:
        return ""
    g = re.sub(r"\s*\([^)]*\)\s*", " ", gloss).strip()
    return re.sub(r"\s+", " ", g)


def clean_verb_infinitive(gloss):
    g = clean_gloss(gloss).lower()
    g = re.sub(r"^(?:has|have|had|will|shall|would|may|might|can|could|to|and|then|so|that)\s+", "", g)
    g = re.sub(r"^(?:be|is|are|was|were)\s+", "", g)
    return g or "act"


def derive_principal_parts(f1, f2, f3, form_roman):
    if form_roman == "II":
        return f"يُ{f1}َ{f2}ِّ{f3}ُ", f"{f1}َ{f2}ِّ{f3}ْ", f"تَ{f1}ْ{f2}ِي{f3}", f"مُ{f1}َ{f2}ِّ{f3}", f"{f1}ُ{f2}ِّ{f3}َ", f"يُ{f1}َ{f2}َّ{f3}ُ"
    if form_roman == "III":
        return f"يُ{f1}َا{f2}ِ{f3}ُ", f"{f1}َا{f2}ِ{f3}ْ", f"مُ{f1}َا{f2}َ{f3}َة", f"مُ{f1}َا{f2}ِ{f3}", f"{f1}ُو{f2}ِ{f3}َ", f"يُ{f1}َا{f2}َ{f3}ُ"
    if form_roman == "IV":
        return f"يُ{f1}ْ{f2}ِ{f3}ُ", f"أَ{f1}ْ{f2}ِ{f3}ْ", f"إِ{f1}ْ{f2}َا{f3}", f"مُ{f1}ْ{f2}ِ{f3}", f"أُ{f1}ْ{f2}ِ{f3}َ", f"يُ{f1}ْ{f2}َ{f3}ُ"
    if form_roman == "V":
        return f"يَتَ{f1}َ{f2}َّ{f3}ُ", f"تَ{f1}َ{f2}َّ{f3}ْ", f"تَ{f1}َ{f2}ُّ{f3}", f"مُتَ{f1}َ{f2}ِّ{f3}", f"تُ{f1}ُ{f2}ِّ{f3}َ", f"يُتَ{f1}َ{f2}َّ{f3}ُ"
    if form_roman == "VI":
        return f"يَتَ{f1}َا{f2}َ{f3}ُ", f"تَ{f1}َا{f2}َ{f3}ْ", f"تَ{f1}َا{f2}ُ{f3}", f"مُتَ{f1}َا{f2}ِ{f3}", f"تُ{f1}ُو{f2}ِ{f3}َ", f"يُتَ{f1}َا{f2}َ{f3}ُ"
    if form_roman == "VII":
        return f"يَن{f1}َ{f2}ِ{f3}ُ", f"اِن{f1}َ{f2}ِ{f3}ْ", f"اِن{f1}ِ{f2}َا{f3}", f"مُن{f1}َ{f2}ِ{f3}", f"أُن{f1}ُ{f2}ِ{f3}َ", f"يُن{f1}َ{f2}َ{f3}ُ"
    if form_roman == "VIII":
        return f"يَ{f1}ْتَ{f2}ِ{f3}ُ", f"اِ{f1}ْتَ{f2}ِ{f3}ْ", f"اِ{f1}ْتِ{f2}َا{f3}", f"مُ{f1}ْتَ{f2}ِ{f3}", f"أُ{f1}ْتُ{f2}ِ{f3}َ", f"يُ{f1}ْتَ{f2}َ{f3}ُ"
    if form_roman == "X":
        return f"يَسْتَ{f1}ْ{f2}ِ{f3}ُ", f"اِسْتَ{f1}ْ{f2}ِ{f3}ْ", f"اِسْتِ{f1}ْ{f2}َا{f3}", f"مُسْتَ{f1}ْ{f2}ِ{f3}", f"أُسْتُ{f1}ْ{f2}ِ{f3}َ", f"يُسْتَ{f1}ْ{f2}َ{f3}ُ"
    if f2 == "و":
        return f"يَ{f1}ُو{f3}ُ", f"{f1}ُ{f3}ْ", f"{f1}َوْ{f3}", f"{f1}َا{f2}ِ{f3}", f"{f1}ِي{f3}َ", f"يُ{f1}َا{f3}ُ"
    if f2 == "ي":
        return f"يَ{f1}ِي{f3}ُ", f"{f1}ِ{f3}ْ", f"{f1}َيْ{f3}", f"{f1}َا{f2}ِ{f3}", f"{f1}ِي{f3}َ", f"يُ{f1}َا{f3}ُ"
    if f3 in ("ي", "و"):
        return f"يَ{f1}ْ{f2}ِي", f"اِ{f1}ْ{f2}ِ", f"{f1}َ{f2}ْ{f3}", f"{f1}َا{f2}ٍ", f"{f1}ُ{f2}ِيَ", f"يُ{f1}ْ{f2}َىٰ"
    return f"يَ{f1}ْ{f2}ُ{f3}ُ", f"اُ{f1}ْ{f2}ُ{f3}ْ", f"{f1}َ{f2}ْ{f3}", f"{f1}َا{f2}ِ{f3}", f"{f1}ُ{f2}ِ{f3}َ", f"يُ{f1}ْ{f2}َ{f3}ُ"


def tag_conjugation_in_ayah(ct, person_code, tense_en, voice_en):
    p_map = {
        "3MS": "هُوَ", "3MD": "هُوَ", "3FS": "هِيَ", "3MP": "هُمْ", "3FP": "هُنَّ",
        "2MS": "أَنتَ", "2FS": "أَنتِ", "2MP": "أَنتُمْ", "2FP": "أَنتُمْ",
        "1S": "أَنَا", "1P": "نَحْنُ", "3D": "هُوَ", "2D": "أَنتَ",
    }
    target_ar = p_map.get(person_code, "هُوَ")
    if "Passive" in voice_en:
        target_label = "Past Passive" if tense_en == "Past" else "Present Passive"
        passive_list = ct.get("passive", [])
        matched = False
        for p in passive_list:
            if target_label in p.get("label_en", "") and not matched:
                p["in_ayah"] = True
                matched = True
        if not matched and passive_list:
            passive_list[0]["in_ayah"] = True
    elif tense_en == "Command":
        imp_list = ct.get("imperative", [])
        for c in imp_list:
            if c.get("pronoun_ar") == target_ar:
                c["in_ayah"] = True
                return
        if imp_list:
            imp_list[0]["in_ayah"] = True
    else:
        for row in ct.get("rows", []):
            if row.get("pronoun_ar") == target_ar:
                row["in_ayah"] = True
                return
        if ct.get("rows"):
            ct["rows"][0]["in_ayah"] = True


def make_conjugation_table(root_str, form_roman, lemma_ar, gloss, person_code, tense_en, voice_en, curated_tables):
    lemma_clean = strip_marks(lemma_ar or "")
    template = curated_tables.get((lemma_clean, form_roman)) or curated_tables.get((root_str, form_roman))

    if template:
        v_copy = json.loads(json.dumps(template))
        v_copy.pop("passive", None)
        ct = v_copy.get("conjugation_table", {})
        for row in ct.get("rows", []):
            row.pop("future_ar", None)
            row.pop("future_en", None)
            row.pop("in_ayah", None)
        for p in ct.get("passive", []):
            p.pop("in_ayah", None)
        for c in ct.get("imperative", []):
            c.pop("in_ayah", None)

        tag_conjugation_in_ayah(ct, person_code, tense_en, voice_en)
        return v_copy.get("conjugation", []), ct

    r = list(root_str)
    f1, f2, f3 = (r + ["", "", ""])[:3]
    past_3ms = lemma_ar or f"{f1}َ{f2}َ{f3}َ"
    verb_en = clean_verb_infinitive(gloss)
    pres_3ms, cmd_2ms, masdar, doer, pass_past, pass_pres = derive_principal_parts(f1, f2, f3, form_roman)

    past_stem = re.sub(r"[َُِ]$", "", past_3ms)
    if past_stem.endswith("ى") or past_stem.endswith("ا"):
        past_12_stem = past_stem[:-1] + ("يْ" if past_stem.endswith("ى") else "وْ")
        past_3mp = past_stem[:-1] + "وْا"
        past_3fs = past_stem[:-1] + "تْ"
    elif len(r) == 3 and f2 in ("و", "ي") and form_roman == "I":
        past_12_stem = f"{f1}ُ" + f3 + "ْ" if f2 == "و" else f"{f1}ِ" + f3 + "ْ"
        past_3mp = f"{past_stem}وا"
        past_3fs = f"{past_stem}تْ"
    elif len(r) == 3 and f2 == f3 and form_roman == "I":
        past_12_stem = f"{f1}َ{f2}َ{f3}ْ"
        past_3mp = f"{past_stem}وا"
        past_3fs = f"{past_stem}تْ"
    else:
        past_12_stem = f"{past_stem}ْ"
        past_3mp = f"{past_stem}وا"
        past_3fs = f"{past_stem}تْ"

    pres_body = pres_3ms[1:] if pres_3ms and pres_3ms[0] in ("ي", "ت", "أ", "ن") else pres_3ms
    pres_no_end = re.sub(r"[َُِ]$", "", pres_body)
    if pres_no_end.endswith("ى") or pres_no_end.endswith("ي") or pres_no_end.endswith("و"):
        pres_pl_tail = pres_no_end[:-1] + "ونَ"
        pres_2fs_tail = pres_no_end[:-1] + "ينَ"
    else:
        pres_pl_tail = pres_no_end + "ونَ"
        pres_2fs_tail = pres_no_end + "ينَ"

    rows = [
        {"pronoun_ar": "هُوَ", "pronoun_en": "He", "past_ar": past_3ms, "past_en": f"he ({verb_en})", "present_ar": pres_3ms, "present_en": f"he ({verb_en})"},
        {"pronoun_ar": "هِيَ", "pronoun_en": "She", "past_ar": past_3fs, "past_en": f"she ({verb_en})", "present_ar": f"ت{pres_body}", "present_en": f"she ({verb_en})"},
        {"pronoun_ar": "هُمْ", "pronoun_en": "They (m.)", "past_ar": past_3mp, "past_en": f"they ({verb_en})", "present_ar": f"ي{pres_pl_tail}", "present_en": f"they ({verb_en})"},
        {"pronoun_ar": "هُنَّ", "pronoun_en": "They (f.)", "past_ar": f"{past_12_stem}نَ", "past_en": f"they f. ({verb_en})", "present_ar": f"ي{pres_no_end}ْنَ", "present_en": f"they f. ({verb_en})"},
        {"pronoun_ar": "أَنتَ", "pronoun_en": "You (m. sg.)", "past_ar": f"{past_12_stem}تَ", "past_en": f"you ({verb_en})", "present_ar": f"ت{pres_body}", "present_en": f"you ({verb_en})"},
        {"pronoun_ar": "أَنتِ", "pronoun_en": "You (f. sg.)", "past_ar": f"{past_12_stem}تِ", "past_en": f"you f. ({verb_en})", "present_ar": f"ت{pres_2fs_tail}", "present_en": f"you f. ({verb_en})"},
        {"pronoun_ar": "أَنتُمْ", "pronoun_en": "You (all)", "past_ar": f"{past_12_stem}تُمْ", "past_en": f"you all ({verb_en})", "present_ar": f"ت{pres_pl_tail}", "present_en": f"you all ({verb_en})"},
        {"pronoun_ar": "أَنَا", "pronoun_en": "I", "past_ar": f"{past_12_stem}تُ", "past_en": f"I ({verb_en})", "present_ar": f"أ{pres_body}", "present_en": f"I ({verb_en})"},
        {"pronoun_ar": "نَحْنُ", "pronoun_en": "We", "past_ar": f"{past_12_stem}نَا", "past_en": f"we ({verb_en})", "present_ar": f"ن{pres_body}", "present_en": f"we ({verb_en})"},
    ]

    cmd_pl = re.sub(r"ْ$", "", cmd_2ms) + "وا"
    ct = {
        "verb_lemma_ar": past_3ms,
        "verb_lemma_en": f"to {verb_en}",
        "form": f"Form {form_roman}",
        "rows": rows,
        "passive": [
            {"label_en": "Past Passive", "ar": pass_past, "en": f"was ({verb_en})"},
            {"label_en": "Present Passive", "ar": pass_pres, "en": f"is ({verb_en})"},
        ],
        "imperative": [
            {"pronoun_ar": "أَنتَ", "pronoun_en": "You (m. sg.)", "ar": cmd_2ms, "en": f"{verb_en.capitalize()}!"},
            {"pronoun_ar": "أَنتُمْ", "pronoun_en": "You (all)", "ar": cmd_pl, "en": f"{verb_en.capitalize()}! (all)"},
        ],
    }

    tag_conjugation_in_ayah(ct, person_code, tense_en, voice_en)

    strip = [
        {"label_en": "Past (he)", "ar": past_3ms},
        {"label_en": "Present (he)", "ar": pres_3ms},
        {"label_en": "Command", "ar": cmd_2ms},
        {"label_en": "Action noun", "ar": masdar},
        {"label_en": "Doer", "ar": doer},
    ]
    return strip, ct


def person_en_from_code(code):
    return {
        "3MS": "He (3rd masc. singular)",
        "3FS": "She / It (3rd fem. singular)",
        "3MD": "They both (3rd masc. dual)",
        "3D": "They both (3rd dual)",
        "3MP": "They (3rd masc. plural)",
        "3FP": "They (3rd fem. plural)",
        "2MS": "You (2nd masc. singular)",
        "2FS": "You (2nd fem. singular)",
        "2D": "You both (2nd dual)",
        "2MP": "You all (2nd masc. plural)",
        "2FP": "You all (2nd fem. plural)",
        "1S": "I (1st singular)",
        "1P": "We (1st plural)",
    }.get(code, "He (3rd masc. singular)")


def case_en_from_feats(feats, uthmani, is_indef=False, prev_is_prep=False):
    if feats.get("GEN"):
        return "Genitive (Jar)"
    if feats.get("ACC"):
        return "Accusative (Nasab)"
    if feats.get("NOM"):
        if uthmani.endswith("ًا") or (is_indef and uthmani.endswith("ا") and not prev_is_prep):
            return "Accusative (Nasab)"
        return "Nominative (Rafa)"
    return "Nominative (Rafa)"


def number_en_from_feats(feats):
    if any(k in feats for k in ("MP", "FP", "P")):
        return "Plural"
    if any(k in feats for k in ("MD", "FD", "D")):
        return "Dual"
    return "Singular"


def gender_en_from_feats(feats):
    if any(k in feats for k in ("F", "FS", "FP", "FD", "2FS", "3FS", "3FP")):
        return "Feminine"
    return "Masculine"


def resolve_segment_meta(pos, feats, seg_text, is_verb_word):
    if pos == "V":
        tense_label = "Command" if feats.get("IMPV") else ("Present" if feats.get("IMPF") else "Past")
        return "fil", "V", "stem", f"Verb ({tense_label})", "Root action stem"

    if pos == "P":
        if feats.get("DET"):
            return "harf", "DET", "prefix", "Definite article (al-)", "Makes the noun specific"
        if feats.get("CONJ"):
            return "harf", "CONJ", "prefix", "Conjunction", "Connects clauses or words"
        if feats.get("REM"):
            return "harf", "REM", "prefix", "Resumption particle", "Begins a connected clause"
        if feats.get("PRP"):
            return "harf", "P", "prefix", "Purpose particle (li-)", "Expresses purpose (\"in order to\")"
        if feats.get("EMPH"):
            return "harf", "EMPH", "prefix", "Emphasis particle", "Adds certainty or stress"
        if feats.get("CERT"):
            return "harf", "CERT", "stem", "Certainty particle (qad)", "Confirms realization or certainty"
        if feats.get("FUT"):
            return "harf", "FUT", "prefix", "Future prefix (sa-)", "Indicates near future"
        if feats.get("INTG"):
            return "harf", "INTG", "prefix", "Question particle", "Introduces a question"
        if feats.get("NEG"):
            return "harf", "NEG", "stem", "Negation particle", "Negates the following verb or noun"
        if feats.get("EXP"):
            return "harf", "EXP", "stem", "Exceptive particle", "Marks an exception"
        if feats.get("RES"):
            return "harf", "RES", "stem", "Restriction particle", "Restricts the statement to what follows"
        if feats.get("ACC"):
            return "harf", "ACC", "stem", "Emphasis particle (inna/anna)", "Confirms the statement and puts its subject in Nasab"
        if feats.get("COND"):
            return "harf", "COND", "stem", "Conditional particle", "Introduces a condition"
        if feats.get("INL"):
            return "harf", "INL", "stem", "Qur'anic opening letters", "Standalone opening letters"
        if feats.get("P"):
            first = strip_marks(seg_text)[:1]
            gloss = PREPOSITION_GLOSS.get(first, "connects word")
            role = "prefix" if feats.get("PREF") else "stem"
            return "harf", "P", role, "Preposition", f"Links the noun ({gloss})"
        return "harf", "P", ("prefix" if feats.get("PREF") else "stem"), "Particle", "Connects or shapes meaning"

    if feats.get("PRON"):
        if feats.get("SUFF"):
            if is_verb_word:
                clean = strip_marks(seg_text)
                if clean in ("ا", "وا", "ون", "ن", "ت", "تم", "تما", "تن", "نا", "ي", "ين", "ان"):
                    return "fil", "PRON", "suffix", "Subject ending", "Verb subject ending"
            return "ism", "PRON", "suffix", "Attached pronoun", "Attached pronoun"
        return "ism", "PRON", "stem", "Pronoun", "Independent pronoun"

    if feats.get("REL"):
        return "ism", "REL", "stem", "Relative pronoun", "Connects a descriptive clause"
    if feats.get("DEM"):
        return "ism", "DEM", "stem", "Demonstrative", "Points to a specific referent"
    if feats.get("PN"):
        return "ism", "PN", "stem", "Proper name", "Specific name"
    if feats.get("ADJ"):
        return "ism", "ADJ", "stem", "Adjective", "Describes a preceding noun"
    return "ism", "N", "stem", "Noun", "Core noun stem"


def detect_idafa_pairs(ayah_words, surah_num, vn):
    n = len(ayah_words)
    i = 0
    while i < n:
        w = ayah_words[i]
        segs = w["segments"]
        stem_seg = next((s for s in segs if s["role"] == "stem"), segs[0])
        has_det = any(s["tag"] == "DET" for s in segs)
        has_pron_suffix = any(s["role"] == "suffix" and s["category"] == "ism" for s in segs)

        if w["primary_category"] == "ism" and stem_seg["tag"] in ("N", "VN", "ADJ", "LOC", "T") and has_pron_suffix:
            suff = next(s for s in segs if s["role"] == "suffix" and s["category"] == "ism")
            w["idafa"] = {
                "type": "compound",
                "pair_id": f"{surah_num}:{vn}-{w['position']}",
                "label_en": "Muḍāf + Pronoun",
                "mudaf_ar": stem_seg["text"],
                "mudaf_en": clean_gloss(w["translation"]),
                "mudaf_ilayhi_ar": suff["text"],
                "mudaf_ilayhi_en": "possessive pronoun",
                "explanation_en": f"{stem_seg['text']} links as Muḍāf to the attached pronoun {suff['text']}.",
            }
            w.pop("in_verse", None)
            i += 1
            continue

        if (
            i + 1 < n
            and w["primary_category"] == "ism"
            and stem_seg["tag"] in ("N", "VN")
            and not has_det
            and not any(ch in w["text_uthmani"] for ch in ("ً", "ٌ", "ٍ"))
            and not has_pron_suffix
        ):
            nxt = ayah_words[i + 1]
            nxt_case = (nxt.get("sarf", {}).get("noun", {}) or {}).get("case_en", "")
            nxt_has_prep = any(s["tag"] == "P" for s in nxt["segments"])
            if nxt["primary_category"] == "ism" and "Jar" in nxt_case and not nxt_has_prep and "idafa" not in nxt:
                pair_id = f"{surah_num}:{vn}-{w['position']}-{nxt['position']}"
                explanation = (
                    f"{w['text_uthmani']} drops tanwīn because it links as Muḍāf to {nxt['text_uthmani']}."
                )
                w["idafa"] = {
                    "type": "mudaf",
                    "pair_id": pair_id,
                    "label_en": "Muḍāf (of…)",
                    "mudaf_ar": w["text_uthmani"],
                    "mudaf_en": clean_gloss(w["translation"]),
                    "mudaf_ilayhi_ar": nxt["text_uthmani"],
                    "mudaf_ilayhi_en": clean_gloss(nxt["translation"]),
                    "explanation_en": explanation,
                }
                nxt["idafa"] = {
                    "type": "mudaf_ilayhi",
                    "pair_id": pair_id,
                    "label_en": "Muḍāf Ilayhi",
                    "mudaf_ar": w["text_uthmani"],
                    "mudaf_en": clean_gloss(w["translation"]),
                    "mudaf_ilayhi_ar": nxt["text_uthmani"],
                    "mudaf_ilayhi_en": clean_gloss(nxt["translation"]),
                    "explanation_en": explanation,
                }
                w.pop("in_verse", None)
                nxt.pop("in_verse", None)
                i += 2
                continue
        i += 1


def split_corpus_word(morph_dict, s, v, w_idx, split_at_seg):
    max_w = max(w for (ss, vv, w) in morph_dict if ss == s and vv == v)
    for k in range(max_w, w_idx, -1):
        morph_dict[(s, v, k + 1)] = morph_dict.pop((s, v, k))
    orig = morph_dict[(s, v, w_idx)]
    morph_dict[(s, v, w_idx)] = orig[:split_at_seg]
    morph_dict[(s, v, w_idx + 1)] = orig[split_at_seg:]


def main():
    ensure_morphology()
    verses_data = json.load(open(VERSES_PATH, encoding="utf-8"))
    surah_meta = load_surah_metadata()

    sahih_map = {}
    if os.path.exists(SAHIH_PATH):
        for line in open(SAHIH_PATH, encoding="utf-8"):
            parts = line.strip().split("|", 2)
            if len(parts) == 3 and parts[0].isdigit():
                sahih_map[(int(parts[0]), int(parts[1]))] = parts[2]

    # Build verses lookup and morphology index across all 114 surahs
    verses_lookup = {}
    verse_words_lookup = {}
    for s_str, s_obj in verses_data.items():
        if not s_str.isdigit():
            continue
        s_num = int(s_str)
        for v in s_obj["verses"]:
            vn = v["verse_number"]
            verses_lookup[f"{s_num}:{vn}"] = v["text_uthmani"]
            verse_words_lookup[(s_num, vn)] = v["text_uthmani"].strip().split()

    morph = {}
    by_root = {}
    for line in open(MORPH_CACHE, encoding="utf-8"):
        if not line.strip() or not line[0].isdigit():
            continue
        parts = line.strip().split("\t")
        s_s, v_s, w_s, _ = parts[0].split(":")
        s_n, v_n, w_n = int(s_s), int(v_s), int(w_s)
        feats = parse_feats(parts[3])
        morph.setdefault((s_n, v_n, w_n), []).append((parts[1], parts[2], feats))
        r_str = feats.get("ROOT")
        if r_str:
            words_list = verse_words_lookup.get((s_n, v_n))
            if words_list and 1 <= w_n <= len(words_list):
                by_root.setdefault(r_str, []).append((words_list[w_n - 1], f"{s_n}:{v_n}"))

    # Apply the 3 known word splits (8:6, 13:37, 37:130)
    split_corpus_word(morph, 8, 6, 4, 1)
    split_corpus_word(morph, 13, 37, 8, 1)
    # 37:130:3 ("إِلْ يَاسِينَ") -> split into 2 tokens
    max_37 = max(w for (ss, vv, w) in morph if ss == 37 and vv == 130)
    if max_37 == 3:
        orig = morph[(37, 130, 3)]
        morph[(37, 130, 3)] = [("إِلْ", orig[0][1], orig[0][2])]
        morph[(37, 130, 4)] = [("يَاسِينَ", orig[0][1], orig[0][2])]

    target_surahs = [s for s in range(1, 115) if s not in PRESERVED_SURAHS]
    print(f"Fetching WBW data for {len(target_surahs)} surahs...")
    wbw_all = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        futs = {pool.submit(fetch_wbw_surah, s): s for s in target_surahs}
        for fut in as_completed(futs):
            s = futs[fut]
            wbw_all[s] = fut.result()

    # Apply the 3 WBW splits for 8:6, 13:37, 37:130
    if 8 in wbw_all and len(wbw_all[8]["6"]) == 11:
        wbw_all[8]["6"] = wbw_all[8]["6"][:3] + ["after", "what"] + wbw_all[8]["6"][4:]
    if 13 in wbw_all and len(wbw_all[13]["37"]) == 19:
        wbw_all[13]["37"] = wbw_all[13]["37"][:7] + ["after", "what"] + wbw_all[13]["37"][8:]
    if 37 in wbw_all and len(wbw_all[37]["130"]) == 3:
        wbw_all[37]["130"] = wbw_all[37]["130"][:2] + ["Ilyas", "(Elijah)"]

    root_meanings, curated_tables, noun_forms = load_curated_knowledge()

    def family_for_root(root_str, current_ref):
        if not root_str:
            return []
        occs = by_root.get(root_str, [])
        res = []
        seen = set()
        for tok, ref in occs:
            if ref == current_ref or ref in seen:
                continue
            if ref in verses_lookup and tok in verses_lookup[ref]:
                seen.add(ref)
                res.append({"ar": tok, "en": f"Surah {ref.replace(':', ', Ayah ')}", "ref": ref})
                if len(res) >= 3:
                    break
        return res

    total_words_built = 0
    for s_num in target_surahs:
        s_verses = verses_data[str(s_num)]["verses"]
        wbw_surah = wbw_all[s_num]
        name_en, name_ar = surah_meta.get(s_num, (f"Surah {s_num}", ""))

        ayahs_out = {}
        surah_words = 0
        for qv in s_verses:
            vn = qv["verse_number"]
            u_words = qv["text_uthmani"].strip().split()
            w_glosses = wbw_surah.get(str(vn), [])
            if len(w_glosses) != len(u_words):
                w_glosses = (w_glosses + [""] * len(u_words))[: len(u_words)]

            built_words = []
            for pos_idx, (u_word, gloss) in enumerate(zip(u_words, w_glosses), 1):
                raw_segs = morph[(s_num, vn, pos_idx)]
                aligned_texts, kept_segs = align_segments(u_word, raw_segs)

                is_verb_word = any(p == "V" for _, p, _ in kept_segs)
                segments = []
                has_emphasis = False
                stem_info = None

                for seg_text, (_, pos, feats) in zip(aligned_texts, kept_segs):
                    cat, tag, role, pos_name_en, desc_en = resolve_segment_meta(pos, feats, seg_text, is_verb_word)
                    seg_obj = {
                        "text": seg_text,
                        "category": cat,
                        "tag": tag,
                        "role": role,
                        "pos_name_en": pos_name_en,
                        "desc_en": desc_en,
                    }
                    if cat == "fil" and role == "suffix":
                        seg_obj["is_subject_ending"] = True
                    if cat == "harf" and (tag in EMPHASIS_TAGS or tag == "ACC"):
                        seg_obj["emphasis"] = True
                        has_emphasis = True
                    segments.append(seg_obj)
                    if role == "stem" and stem_info is None:
                        stem_info = (pos, feats, seg_text)

                if stem_info is None:
                    stem_info = (kept_segs[0][1], kept_segs[0][2], aligned_texts[0])

                s_pos, s_feats, s_text = stem_info
                if is_verb_word:
                    primary_cat = "fil"
                    v_idx = next(idx for idx, (_, p, _) in enumerate(kept_segs) if p == "V")
                    s_pos, s_feats, s_text = kept_segs[v_idx][1], kept_segs[v_idx][2], aligned_texts[v_idx]
                elif s_pos == "N":
                    primary_cat = "ism"
                else:
                    primary_cat = "harf"

                root_str = s_feats.get("ROOT")
                lemma_str = s_feats.get("LEM")

                word_obj = {
                    "id": f"{s_num}:{vn}:{pos_idx}",
                    "position": pos_idx,
                    "text_uthmani": u_word,
                    "translation": gloss,
                    "primary_category": primary_cat,
                    "segments": segments,
                }
                if has_emphasis:
                    word_obj["has_emphasis"] = True

                if primary_cat == "fil":
                    vf_num = s_feats.get("VF", "1")
                    form_roman = ROMAN_FORMS.get(vf_num, "I")
                    tense_en = "Command" if s_feats.get("IMPV") else ("Present" if s_feats.get("IMPF") else "Past")
                    voice_en = "Passive voice" if s_feats.get("PASS") else "Active voice"
                    person_code = next(
                        (k for k in ("3MS", "3FS", "3MD", "3D", "3MP", "3FP", "2MS", "2FS", "2D", "2MP", "2FP", "1S", "1P") if s_feats.get(k)),
                        "3MS",
                    )
                    person_en = person_en_from_code(person_code)
                    mood_code = s_feats.get("MOOD")
                    mood_en = {"IND": "Indicative (Rafa)", "SUBJ": "Subjunctive (Nasab)", "JUS": "Jussive (Jazm)"}.get(mood_code)

                    r_letters = list(root_str) if root_str else []
                    r_meaning = root_meanings.get(root_str, f"root meaning of {clean_gloss(gloss) or 'action'}")
                    strip, ct = make_conjugation_table(
                        root_str or "", form_roman, lemma_str, gloss, person_code, tense_en, voice_en, curated_tables
                    )

                    verb_data = {
                        "form": form_roman,
                        "pattern": f"{ct.get('verb_lemma_ar', lemma_str or s_text)}",
                        "meaning_of_form_en": FORM_MEANINGS.get(form_roman, "Verb action"),
                        "tense_en": tense_en,
                        "person_en": person_en,
                        "voice_en": voice_en,
                        "conjugation": strip,
                        "conjugation_table": ct,
                    }
                    if mood_en:
                        verb_data["mood_en"] = mood_en

                    word_obj["role_en"] = f"Form {form_roman} {tense_en} Verb"
                    word_obj["sarf"] = {
                        "root": r_letters,
                        "root_meaning": r_meaning,
                        "word_type_en": f"Verb — Form {form_roman} ({tense_en})",
                        "verb": verb_data,
                        "family": family_for_root(root_str, f"{s_num}:{vn}"),
                    }
                    word_obj["irab"] = {
                        "en": f"Form {form_roman} {tense_en.lower()} verb ({voice_en.lower()}), {person_en.split('(')[0].strip()}"
                        + (f", {mood_en}" if mood_en else "")
                        + "."
                    }

                elif primary_cat == "ism":
                    prev_prep = any(s["tag"] == "P" for s in segments)
                    has_det = any(s["tag"] == "DET" for s in segments)
                    has_pron_suff = any(s["role"] == "suffix" for s in segments)
                    is_indef = bool(s_feats.get("INDEF")) or (
                        not has_det and not has_pron_suff and not s_feats.get("PN") and not s_feats.get("PRON") and not s_feats.get("REL") and not s_feats.get("DEM")
                    )
                    case_en = case_en_from_feats(s_feats, u_word, is_indef, prev_prep)
                    num_en = number_en_from_feats(s_feats)
                    gen_en = gender_en_from_feats(s_feats)
                    def_en = "Indefinite (Nakira)" if is_indef else "Definite"
                    if root_str:
                        r_letters = list(root_str)
                        r_meaning = root_meanings.get(root_str, f"core idea of {clean_gloss(gloss) or 'noun'}")
                        noun_meta = {
                            "number_en": num_en,
                            "gender_en": gen_en,
                            "definiteness_en": def_en,
                            "case_en": case_en,
                        }
                        extra = noun_forms.get((root_str, strip_marks(u_word)))
                        if extra:
                            noun_meta.update({k: v for k, v in extra.items() if v})

                        word_obj["role_en"] = f"Noun ({case_en.split('(')[1].rstrip(')')})"
                        word_obj["sarf"] = {
                            "root": r_letters,
                            "root_meaning": r_meaning,
                            "word_type_en": "Adjective" if s_feats.get("ADJ") else ("Proper Name" if s_feats.get("PN") else "Noun"),
                            "noun": noun_meta,
                            "family": family_for_root(root_str, f"{s_num}:{vn}"),
                        }
                    else:
                        word_obj["role_en"] = "Fixed Noun / Pronoun" if (s_feats.get("PRON") or s_feats.get("REL") or s_feats.get("DEM")) else "Fixed Noun"
                        word_obj["sarf_note_en"] = "Fixed word form — keeps one spelling across grammatical roles."

                    word_obj["irab"] = {"en": f"{word_obj['role_en']} in {case_en}."}
                    if prev_prep:
                        prep_seg = next(s for s in segments if s["tag"] == "P")
                        word_obj["ending_note"] = {
                            "badge": "Jar (جَرّ)",
                            "title": "Why Genitive (Jar)?",
                            "trigger_ar": prep_seg["text"],
                            "trigger_en": "preposition",
                            "target_ar": s_text,
                            "target_en": "governed in Jar",
                            "reason": f"Preceded by the attached preposition {prep_seg['text']}, placing the noun in Jar.",
                        }
                    if len(segments) > 1:
                        word_obj["in_verse"] = {
                            "a": {"ar": segments[0]["text"], "en": segments[0]["pos_name_en"], "tone": segments[0]["category"]},
                            "op": "+",
                            "b": {"ar": segments[-1]["text"], "en": clean_gloss(gloss) or "meaning", "tone": "ism"},
                            "result": clean_gloss(gloss) or u_word,
                            "note": case_en,
                        }
                else:
                    word_obj["role_en"] = segments[-1]["pos_name_en"]
                    word_obj["sarf_note_en"] = f"Fixed particle ({segments[-1]['pos_name_en']}) — never changes form."
                    word_obj["irab"] = {"en": f"{segments[-1]['pos_name_en']} (fixed particle, مبني)."}

                built_words.append(word_obj)
                surah_words += 1

            detect_idafa_pairs(built_words, s_num, vn)
            sahih_line = sahih_map.get((s_num, vn), "")
            ayahs_out[str(vn)] = {
                "verse_key": f"{s_num}:{vn}",
                "verse_number": vn,
                "structure_en": f"Ayah {vn}: {sahih_line}" if sahih_line else f"Surah {s_num}, Ayah {vn}",
                "words": built_words,
            }

        # Strict per-surah self-assertions
        assert len(ayahs_out) == len(s_verses)
        for qv in s_verses:
            vn = qv["verse_number"]
            a_obj = ayahs_out[str(vn)]
            assert "structure_ar" not in a_obj
            assert " ".join(w["text_uthmani"] for w in a_obj["words"]) == qv["text_uthmani"]
            for w in a_obj["words"]:
                assert "".join(s["text"] for s in w["segments"]) == w["text_uthmani"]
                for legacy_key in ("root", "root_meaning", "wazn", "sarf_note_ar"):
                    assert legacy_key not in w
                assert "ar" not in (w.get("irab") or {})
                if w.get("idafa"):
                    assert "in_verse" not in w
                v_data = (w.get("sarf") or {}).get("verb")
                if v_data:
                    assert v_data["tense_en"] in {"Past", "Present", "Command"}
                    assert "passive" not in v_data
                    for row in v_data["conjugation_table"]["rows"]:
                        assert "future_ar" not in row and "future_en" not in row
                for fam in (w.get("sarf") or {}).get("family", []):
                    assert fam["ar"] in verses_lookup[fam["ref"]]

        dataset = {
            "surah_number": s_num,
            "surah_name": name_en,
            "surah_name_ar": name_ar,
            "total_verses": len(s_verses),
            "version": 2,
            "enhanced": True,
            "color_palette": "surah_103",
            "sources": [
                "Quranic Arabic Corpus v0.4 (corpus.quran.com)",
                "Quran.com Word-by-Word v4 API",
                "Public Uthmani Quran Verses (quran-verses.json)",
            ],
            "ayahs": ayahs_out,
        }

        out_path = os.path.join(GRAMMAR_DIR, f"surah_{s_num}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(dataset, f, ensure_ascii=False, separators=(",", ":"))
        total_words_built += surah_words

    missing = [s for s in range(1, 115) if not os.path.exists(os.path.join(GRAMMAR_DIR, f"surah_{s}.json"))]
    assert not missing, f"Missing surah JSONs: {missing}"
    print(f"Successfully generated {len(target_surahs)} surahs ({total_words_built} words). All 114 surah JSONs present!")


if __name__ == "__main__":
    main()
