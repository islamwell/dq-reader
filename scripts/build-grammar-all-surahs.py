# -*- coding: utf-8 -*-
"""
Builds enhanced (v2) sarf + i'rab datasets for all 108 generated surahs
(preserving handcrafted surahs {1, 32, 99, 100, 101, 103} untouched).

Fixes & quality rules:
- Normalizes interrogative/equalization hamza أَ/ءَ (INTG|PREF, EQ) to harf/INTG
- Keeps prefix particles out of primary_category resolution (أَلَمْ/أَفَلَا/أَوَلَمْ -> harf)
- Sets definiteness_en = "Definite (Muḍāf)" on construct nouns linked to definite Muḍāf Ilayhi or pronouns
- Maps imperative/hollow Corpus lemmas to proper past-3ms lemmas & conjugates 4-letter quadriliteral roots
- Clean, parenthetical-free English infinitives and conjugation glosses
- Fluid, non-redundant plain English for root_meaning, irab.en, sarf_note_en, and family[].en (actual WBW gloss)
- Exact Uthmani word parity and segment concatenation parity across all 108 surahs
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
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

PRESERVED_SURAHS = {1, 32, 99, 100, 101, 103}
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
    "II": "Intensive or causative action",
    "III": "Directed or mutual action",
    "IV": "Causative — making or bringing about",
    "V": "Reflexive or gradual uptake",
    "VI": "Mutual or reciprocal action",
    "VII": "Becoming affected by the action",
    "VIII": "Deliberate or reflexive action",
    "IX": "Color or physical quality",
    "X": "Seeking or considering",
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

# Hand-curated core meanings for common roots not already in the 6 preserved surahs
CURATED_ROOT_MEANINGS = {
    "عوذ": "seeking refuge, protection, and shelter",
    "وسوس": "whispering softly and repeatedly into the heart",
    "خنس": "withdrawing, shrinking back, hiding away",
    "صدر": "chest, breast; going forth or issuing",
    "شرر": "evil, harm, and sparks of wrongdoing",
    "جنن": "covering, veiling; hidden beings (jinn) and lush gardens",
    "فلق": "splitting open, breaking forth (like dawn)",
    "غسق": "deepening darkness of night",
    "عقد": "tying knots, binding firmly",
    "حسد": "envy, wishing a blessing removed",
    "وقب": "entering deeply and settling over",
    "نفث": "blowing softly",
    "أحد": "absolute oneness, unique and alone",
    "صمد": "eternal refuge, needed by all and needing none",
    "ولد": "giving birth, bearing offspring",
    "كفأ": "being equal, comparable, or a match",
    "تبت": "perishing, being cut off in loss",
    "لهب": "blazing flame",
    "كسب": "earning, acquiring through effort",
    "حمل": "carrying, bearing a burden",
    "حطب": "firewood, fuel",
    "جيد": "neck",
    "حبل": "rope, cord, bond",
    "مسد": "twisted palm fiber",
    "نصر": "victory, decisive help and support",
    "فتح": "opening, victory, clear resolution",
    "دخل": "entering",
    "فوج": "crowd, wave, group",
    "سبح": "declaring absolute perfection and glory",
    "غفر": "covering over sins with forgiving protection",
    "توب": "turning back in sincere repentance",
    "كفر": "rejecting, covering over clear truth",
    "عبد": "worship, humble devotion, servitude",
    "دين": "religion, way of life, recompense and judgment",
    "كوثر": "abundant overflowing good",
    "صلو": "prayer, devoted connection",
    "نحر": "sacrificing earnestly",
    "بتر": "cutting off without trace",
    "شنأ": "deep hatred, hostility",
    "أرأي": "seeing, considering, reflecting",
    "كذب": "denying as false, lying",
    "دعع": "pushing away harshly",
    "يتم": "being orphaned, left without a father",
    "حضض": "urging, encouraging others",
    "طعم": "food, feeding",
    "سكن": "stillness, dwelling; deep poverty or comfort",
    "ويل": "woe, ruin, grief",
    "سهو": "being heedless, neglectful, distracted",
    "رأي": "seeing, perceiving, noticing",
    "منع": "withholding, refusing, preventing",
    "معن": "small acts of kindness, everyday help",
    "ألف": "bringing together, familiarity, harmony",
    "رحل": "journeying, setting out",
    "شتو": "winter",
    "صيف": "summer",
    "بيت": "house, dwelling, staying overnight",
    "جوع": "hunger",
    "فيل": "elephant",
    "كيد": "scheming, plotting",
    "ضلل": "going astray, losing the way",
    "طير": "flying, birds",
    "رمي": "throwing, hurling, striking",
    "حجر": "stone",
    "سجل": "baked clay, inscribed record",
    "عصف": "chaff, dry crushed straw",
    "همز": "mocking, goading, slandering behind backs",
    "لمز": "fault-finding, belittling",
    "جمع": "gathering, collecting, bringing together",
    "عدد": "counting, numbering",
    "حسب": "supposing, assuming, reckoning",
    "خلد": "lasting forever, eternity",
    "نبذ": "flinging, casting away",
    "حطم": "crushing, shattering into pieces",
    "وقد": "kindling, setting ablaze",
    "فأد": "heart, inner mind",
    "أصد": "closing tightly, sealing shut",
    "عمد": "columns, towering pillars",
    "مدد": "extending, stretching out",
    "كأث": "multiplying, competing for more",
    "لهو": "distracting, diverting attention",
    "زور": "visiting; turning toward",
    "قبر": "grave, burial place",
    "سأل": "asking, questioning",
    "نعم": "blessing, favor, comfort",
    "تبع": "following, walking after",
    "جعل": "making, placing, appointing",
    "قول": "saying, speaking, declaring",
    "كون": "being, existing, becoming",
    "علم": "knowing, clear awareness",
    "عمل": "doing, working, acting",
    "أمن": "safety, trust, sincere faith",
    "هدي": "guiding gently onto the right path",
    "رحم": "deep, nurturing mercy and compassion",
    "ملك": "owning, ruling, full sovereignty",
    "أله": "worshipping, turning to in awe (God)",
    "ربب": "nurturing, raising, sustaining with care",
    "خلق": "creating with exact measure and design",
    "أخذ": "taking, adopting, seizing",
    "جاء": "coming, arriving",
    "جيأ": "coming, arriving",
    "أتى": "coming, bringing",
    "أتي": "coming, giving, bringing",
    "نزل": "coming down, sending down in stages",
    "رسل": "sending a messenger with a mission",
    "كتب": "writing, recording, decreeing",
    "قرأ": "reading, reciting, gathering",
    "ذكر": "remembering, reminding, mentioning",
    "شكر": "recognizing blessings with gratitude",
    "صبر": "holding steady with patience and resolve",
    "سمع": "hearing, listening attentively",
    "بصر": "seeing clearly, insight",
    "عقل": "reasoning, understanding deeply",
    "فهم": "understanding, grasping",
    "فكر": "thinking, reflecting",
    "أمر": "commanding; affair, matter",
    "نهي": "forbidding, restraining",
    "خير": "good, benefit, best choice",
    "حقّ": "truth, established reality, right",
    "حقق": "truth, established reality, right",
    "بطل": "falsehood, coming to nothing",
    "عدل": "justice, fairness, balance",
    "ظلم": "wrongdoing, placing things out of place, darkness",
    "نور": "light, clarity, illumination",
    "موت": "death, lifelessness",
    "حيي": "living, life",
    "بعث": "sending out, raising up",
    "رجع": "returning, going back",
    "حشر": "gathering together",
    "نشر": "spreading out, resurrecting",
    "وعد": "promising",
    "وعظ": "advising warmly, admonishing",
    "نذر": "warning clearly",
    "بشر": "bringing glad tidings; human skin/mankind",
    "رزق": "providing sustenance and livelihood",
    "نفق": "spending; passing through",
    "صرف": "turning away, varying, explaining from angles",
    "بدل": "exchanging, replacing, altering",
    "سأل": "asking, questioning",
    "جوب": "answering, responding",
    "سمو": "being high, exalted; heaven, name",
    "أرض": "earth, land, ground",
    "ماء": "water",
    "شمس": "sun",
    "قمر": "moon",
    "نجم": "star",
    "ليل": "night",
    "نهر": "daytime, river",
    "يوم": "day, appointed time",
    "نفس": "soul, self, person",
    "قلب": "heart, turning over",
    "يدد": "hand, power",
    "يدي": "hand, power",
    "عين": "eye, spring of water",
    "أذن": "ear; permitting",
    "لسن": "tongue, language",
    "فوه": "mouth",
    "قوم": "people, standing upright",
    "أنس": "humanity, companionship, familiarity",
    "رجل": "man, foot",
    "مرأ": "woman, person",
    "أهل": "family, people worthy of",
    "صاحب": "companion, friend",
    "صحب": "accompanying, companionship",
    "ولي": "close protector, ally, guardian",
    "عدو": "enemy, crossing bounds",
    "شيطن": "being far from good, rebellious (Satan)",
    "شطن": "being far from good, rebellious (Satan)",
}

# Imperative / short Corpus lemmas mapped to proper past 3ms lemmas
LEMMA_FIXES = {
    "عُذْ": "عَاذَ",
    "قُلْ": "قَالَ",
    "كُن": "كَانَ",
    "كُنْ": "كَانَ",
    "قُمْ": "قَامَ",
    "زُرْ": "زَارَ",
    "صُمْ": "صَامَ",
    "ذُقْ": "ذَاقَ",
    "سِرْ": "سَارَ",
    "بِعْ": "بَاعَ",
    "جِئْ": "جَاءَ",
    "خَفْ": "خَافَ",
    "نَمْ": "نَامَ",
    "عِشْ": "عَاشَ",
    "طِرْ": "طَارَ",
    "تُبْ": "تَابَ",
    "دُمْ": "دَامَ",
    "فُزْ": "فَازَ",
    "ذَرْ": "وَدَعَ",
    "دَعْ": "وَدَعَ",
    "هَبْ": "وَهَبَ",
    "صِلْ": "وَصَلَ",
    "ضَعْ": "وَضَعَ",
    "زِنْ": "وَزَنَ",
    "صِفْ": "وَصَفَ",
    "قِفْ": "وَقَفَ",
    "عِ": "وَعَىٰ",
    "قِ": "وَقَىٰ",
    "رَ": "رَأَىٰ",
    "سَلْ": "سَأَلَ",
    "كُلْ": "أَكَلَ",
    "خُذْ": "أَخَذَ",
    "مُرْ": "أَمَرَ",
    "ارْمِ": "رَمَىٰ",
    "ادْعُ": "دَعَا",
    "اهْدِ": "هَدَىٰ",
    "اتْلُ": "تَلَا",
    "اقْضِ": "قَضَىٰ",
    "امْضِ": "مَضَىٰ",
    "ابْنِ": "بَنَىٰ",
    "أَتِ": "أَتَىٰ",
    "بُشِّرَ": "بَشَّرَ",
    "يَحْزُن": "حَزِنَ",
    "يَذَرَ": "ذَرَ",
    "مَلَكَتْ": "مَلَكَ",
    "أَغْنَتْ": "أَغْنَى",
    "تَبْتَئِسْ": "اِبْتَأَسَ",
}

# Verified corrections to Quranic Arabic Corpus v0.4 verb tagging errors
# (47 homographic تَـ/تُـ verbs mistagged 3FS instead of 2MS, plus 8 prefix/tense/voice/mood fixes)
VERB_CORPUS_OVERRIDES = {
    # 47 3FS -> 2MS fixes
    (4, 105, 13): {"person": "2MS"},
    (4, 113, 28): {"person": "2MS"},
    (7, 23, 9): {"person": "2MS"},
    (7, 150, 32): {"person": "2MS"},
    (9, 40, 20): {"person": "2MS"},
    (9, 49, 7): {"person": "2MS"},
    (9, 84, 2): {"person": "2MS"},
    (10, 42, 6): {"person": "2MS"},
    (10, 43, 6): {"person": "2MS"},
    (10, 78, 3): {"person": "2MS"},
    (10, 94, 20): {"person": "2MS", "mood": "JUS"},
    (10, 95, 2): {"person": "2MS", "mood": "JUS"},
    (10, 99, 11): {"person": "2MS"},
    (11, 17, 27): {"person": "2MS"},
    (11, 36, 14): {"person": "2MS"},
    (11, 46, 12): {"person": "2MS"},
    (11, 49, 9): {"person": "2MS"},
    (16, 127, 7): {"person": "2MS"},
    (20, 131, 2): {"person": "2MS"},
    (21, 89, 7): {"person": "2MS"},
    (23, 27, 27): {"person": "2MS"},
    (25, 45, 2): {"person": "2MS"},
    (25, 52, 2): {"person": "2MS"},
    (26, 87, 2): {"person": "2MS"},
    (26, 213, 2): {"person": "2MS"},
    (27, 70, 2): {"person": "2MS"},
    (27, 80, 3): {"person": "2MS"},
    (27, 88, 3): {"person": "2MS"},
    (28, 19, 14): {"person": "2MS"},
    (28, 45, 13): {"person": "2MS"},
    (28, 56, 3): {"person": "2MS"},
    (28, 76, 24): {"person": "2MS"},
    (28, 86, 3): {"person": "2MS"},
    (28, 86, 13): {"person": "2MS", "mood": "JUS"},
    (28, 87, 14): {"person": "2MS", "mood": "JUS"},
    (28, 88, 2): {"person": "2MS"},
    (29, 8, 15): {"person": "2MS"},
    (29, 48, 3): {"person": "2MS"},
    (31, 15, 13): {"person": "2MS"},
    (33, 37, 20): {"person": "2MS"},
    (36, 10, 6): {"person": "2MS"},
    (37, 56, 5): {"person": "2MS"},
    (38, 22, 19): {"person": "2MS"},
    (39, 19, 7): {"person": "2MS"},
    (39, 46, 10): {"person": "2MS"},
    (41, 39, 4): {"person": "2MS"},
    (42, 7, 11): {"person": "2MS"},
    # 8 prefix/person, tense, voice, and mood fixes
    (7, 17, 2): {"person": "1S"},
    (69, 25, 9): {"person": "1S"},
    (7, 189, 13): {"tense": "PERF"},
    (59, 7, 29): {"tense": "PERF"},
    (21, 47, 7): {"passive": True, "mood": "IND"},
    (36, 54, 3): {"passive": True, "mood": "IND"},
    (28, 58, 10): {"passive": True},
    (22, 46, 16): {"mood": "IND"},
}

VERB_PERSON_CODES = (
    "3MS", "3FS", "3MD", "3FD", "3D", "3MP", "3FP",
    "2MS", "2FS", "2MD", "2FD", "2D", "2MP", "2FP",
    "1S", "1P",
)

# Prohibitive لا particles mistagged NEG instead of PRO in QAC v0.4
PROHIBITIVE_LA_OVERRIDES = {
    (4, 105, 12), (9, 40, 19), (9, 49, 6), (9, 84, 1), (10, 94, 19), (10, 95, 1),
    (11, 17, 26), (11, 36, 13), (11, 46, 11), (16, 127, 6), (21, 89, 6), (23, 27, 26),
    (25, 52, 1), (26, 87, 1), (26, 213, 1), (27, 70, 1), (28, 76, 23), (28, 86, 12),
    (28, 87, 13), (28, 88, 1), (29, 8, 14), (31, 15, 12),
}

# Minimal clean mapping for common irregular English verbs (to produce natural past/present forms)
IRREG_PAST = {
    "be": "was", "say": "said", "make": "made", "know": "knew", "give": "gave",
    "take": "took", "come": "came", "go": "went", "see": "saw", "do": "did",
    "bring": "brought", "send": "sent", "tell": "told", "hear": "heard", "find": "found",
    "leave": "left", "keep": "kept", "put": "put", "set": "set", "hold": "held",
    "stand": "stood", "eat": "ate", "drink": "drank", "read": "read", "write": "wrote",
    "speak": "spoke", "break": "broke", "choose": "chose", "forget": "forgot", "hide": "hid",
    "lead": "led", "meet": "met", "pay": "paid", "rise": "rose", "run": "ran",
    "seek": "sought", "sell": "sold", "show": "showed", "sleep": "slept", "spend": "spent",
    "strike": "struck", "swear": "swore", "teach": "taught", "think": "thought",
    "throw": "threw", "understand": "understood", "win": "won", "begin": "began",
    "bear": "bore", "buy": "bought", "cast": "cast", "cut": "cut", "draw": "drew",
    "drive": "drove", "fall": "fell", "feed": "fed", "feel": "felt", "fight": "fought",
    "flee": "fled", "forgive": "forgave", "get": "got", "grow": "grew", "hurt": "hurt",
    "lose": "lost", "mean": "meant", "sit": "sat", "wear": "wore", "become": "became",
}

# Words ending in 's' that should NOT have 's' stripped as 3rd-person singular
KEEP_FINAL_S = {
    "bless", "pass", "cross", "miss", "kiss", "dress", "press", "guess", "confess",
    "witness", "possess", "discuss", "focus", "address", "express", "oppress",
    "suppress", "distress", "progress", "assess", "less", "thus", "plus", "yes",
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

    if uthmani == "يَـٰصَـٰحِبَىِ" and len(non_empty) == 3:
        return ["يَـٰ", "صَـٰحِبَ", "ىِ"], non_empty
    if uthmani == "إِلَىَّ" and len(non_empty) == 2:
        return ["إِلَى", "َّ"], non_empty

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
    root_meanings = dict(CURATED_ROOT_MEANINGS)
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
    g = re.sub(r"\[[^\]]*\]", " ", g).strip()
    return re.sub(r"\s+", " ", g)


def clean_noun_root_gloss(gloss):
    g = clean_gloss(gloss).lower().strip(" .,;:!?\"'")
    g = re.sub(r"^(?:the|a|an|of|to|in|from|by|with|for|and|or|on|at|any|every|all)\s+", "", g)
    g = re.sub(r"^(?:the|a|an)\s+", "", g)
    return g or "this meaning"


def clean_verb_infinitive(gloss):
    """Turn a WBW verb gloss like '(I) seek refuge' or 'whispers' or 'has sent down' into a clean base verb."""
    g = clean_gloss(gloss).lower().strip(" .,;:!?\"'")
    # Iteratively strip leading conjunctions, pronouns, and auxiliaries
    strip_rx = re.compile(
        r"^(?:and|then|so|that|but|or|not|never|truly|surely|verily|indeed|if|when|who|which|"
        r"i|we|you|he|she|they|it|those|them|him|her|us|"
        r"do|does|did|don't|didn't|won't|will|shall|would|should|may|might|can|could|must|"
        r"has|have|had|be|is|are|was|were|am|being|been|to)\s+"
    )
    for _ in range(5):
        nxt = strip_rx.sub("", g)
        if nxt == g:
            break
        g = nxt
    g = g.strip()
    if not g:
        return "act"

    words = g.split()
    first = words[0]
    # Normalize simple 3rd-person singular -s on the first verb word
    if len(first) > 3 and first.endswith("s") and first not in KEEP_FINAL_S and not first.endswith("ss"):
        if first.endswith("ies") and len(first) > 4:
            first = first[:-3] + "y"
        elif first.endswith(("ches", "shes", "xes", "zes", "oes")):
            first = first[:-2]
        else:
            first = first[:-1]
    words[0] = first
    return " ".join(words)


def to_past_en(base_verb):
    words = base_verb.split()
    if not words:
        return "acted"
    v = words[0]
    if v in IRREG_PAST:
        past = IRREG_PAST[v]
    elif v.endswith("ed"):
        past = v
    elif v.endswith("e"):
        past = v + "d"
    elif v.endswith("y") and len(v) > 2 and v[-2] not in "aeiou":
        past = v[:-1] + "ied"
    else:
        past = v + "ed"
    words[0] = past
    return " ".join(words)


def to_pres3s_en(base_verb):
    words = base_verb.split()
    if not words:
        return "acts"
    v = words[0]
    if v == "be":
        pres = "is"
    elif v == "have":
        pres = "has"
    elif v.endswith(("s", "x", "z", "ch", "sh", "o")):
        pres = v + "es"
    elif v.endswith("y") and len(v) > 2 and v[-2] not in "aeiou":
        pres = v[:-1] + "ies"
    else:
        pres = v + "s"
    words[0] = pres
    return " ".join(words)


def derive_past_3ms(r, form_roman):
    if len(r) == 4:
        f1, f2, f3, f4 = r
        return f"{f1}َ{f2}ْ{f3}َ{f4}َ"
    f1, f2, f3 = (r + ["", "", ""])[:3]
    is_hollow = f2 in ("و", "ي")
    is_defective = f3 in ("و", "ي")
    is_doubled = bool(f2 and f2 == f3)
    if form_roman == "II":
        return f"{f1}َ{f2}َّى" if is_defective else f"{f1}َ{f2}َّ{f3}َ"
    if form_roman == "III":
        return f"{f1}َا{f2}َى" if is_defective else f"{f1}َا{f2}َ{f3}َ"
    if form_roman == "IV":
        if is_hollow:
            return f"أَ{f1}َا{f3}َ"
        return f"أَ{f1}ْ{f2}َى" if is_defective else f"أَ{f1}ْ{f2}َ{f3}َ"
    if form_roman == "V":
        return f"تَ{f1}َ{f2}َّى" if is_defective else f"تَ{f1}َ{f2}َّ{f3}َ"
    if form_roman == "VI":
        return f"تَ{f1}َا{f2}َى" if is_defective else f"تَ{f1}َا{f2}َ{f3}َ"
    if form_roman == "VII":
        return f"اِن{f1}َ{f2}َ{f3}َ"
    if form_roman == "VIII":
        return f"اِ{f1}ْتَ{f2}َى" if is_defective else f"اِ{f1}ْتَ{f2}َ{f3}َ"
    if form_roman == "X":
        if is_hollow:
            return f"اِسْتَ{f1}َا{f3}َ"
        return f"اِسْتَ{f1}ْ{f2}َى" if is_defective else f"اِسْتَ{f1}ْ{f2}َ{f3}َ"
    # Form I
    if is_hollow:
        return f"{f1}َا{f3}َ"
    if is_doubled:
        return f"{f1}َ{f2}َّ"
    if f3 == "و":
        return f"{f1}َ{f2}َا"
    if f3 == "ي":
        return f"{f1}َ{f2}َى"
    return f"{f1}َ{f2}َ{f3}َ"


def is_malformed_past_lemma(lemma, r, form_roman):
    if not lemma:
        return True
    first_root = r[0] if r else ""
    last_root = r[-1] if r else ""
    if form_roman not in ("V", "VI") and lemma[0] in ("ي", "ت") and first_root not in ("ي", "ت"):
        return True
    if (lemma.endswith("تْ") or lemma.endswith("تَ")) and last_root != "ت":
        return True
    if lemma.endswith(("ْ", "ُ")):
        return True
    return False


def derive_principal_parts(r, form_roman):
    if len(r) == 4:
        f1, f2, f3, f4 = r
        return (
            f"يُ{f1}َ{f2}ْ{f3}ِ{f4}ُ",
            f"{f1}َ{f2}ْ{f3}ِ{f4}ْ",
            f"{f1}َ{f2}ْ{f3}َ{f4}َة",
            f"مُ{f1}َ{f2}ْ{f3}ِ{f4}",
            f"{f1}ُ{f2}ْ{f3}ِ{f4}َ",
            f"يُ{f1}َ{f2}ْ{f3}َ{f4}ُ",
        )
    f1, f2, f3 = (r + ["", "", ""])[:3]
    if form_roman == "II":
        if f3 in ("و", "ي"):
            return f"يُ{f1}َ{f2}ِّي", f"{f1}َ{f2}ِّ", f"تَ{f1}ْ{f2}ِيَة", f"مُ{f1}َ{f2}ٍّ", f"{f1}ُ{f2}ِّيَ", f"يُ{f1}َ{f2}َّى"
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
    fixed_lemma = LEMMA_FIXES.get(lemma_ar, lemma_ar) if lemma_ar else None
    lemma_clean = strip_marks(fixed_lemma or "")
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
    if len(r) == 4:
        f1, f2, f3, f4 = r
        past_3ms = fixed_lemma or derive_past_3ms(r, form_roman)
        if len(strip_marks(past_3ms)) != 4 or is_malformed_past_lemma(past_3ms, r, form_roman):
            past_3ms = derive_past_3ms(r, form_roman)
    else:
        f1, f2, f3 = (r + ["", "", ""])[:3]
        past_3ms = fixed_lemma or derive_past_3ms(r, form_roman)
        if is_malformed_past_lemma(past_3ms, r, form_roman):
            past_3ms = derive_past_3ms(r, form_roman)

    base_en = clean_verb_infinitive(gloss)
    past_en = to_past_en(base_en)
    pres3s_en = to_pres3s_en(base_en)
    pres_3ms, cmd_2ms, masdar, doer, pass_past, pass_pres = derive_principal_parts(r, form_roman)

    past_stem = re.sub(r"[َُِ]$", "", past_3ms)
    if past_stem.endswith("ى") or past_stem.endswith("ا"):
        past_12_stem = past_stem[:-1] + ("يْ" if past_stem.endswith("ى") else "وْ")
        past_3mp = past_stem[:-1] + "وْا"
        past_3fs = past_stem[:-1] + "تْ"
    elif len(r) == 3 and f2 in ("و", "ي") and form_roman == "I":
        past_12_stem = f"{f1}ُ{f3}ْ" if f2 == "و" else f"{f1}ِ{f3}ْ"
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
    if pres_no_end.endswith(("ى", "ي", "و")):
        pres_pl_tail = pres_no_end[:-1] + "ونَ"
        pres_2fs_tail = pres_no_end[:-1] + "ينَ"
    else:
        pres_pl_tail = pres_no_end + "ونَ"
        pres_2fs_tail = pres_no_end + "ينَ"

    rows = [
        {"pronoun_ar": "هُوَ", "pronoun_en": "He", "past_ar": past_3ms, "past_en": f"he {past_en}", "present_ar": pres_3ms, "present_en": f"he {pres3s_en}"},
        {"pronoun_ar": "هِيَ", "pronoun_en": "She", "past_ar": past_3fs, "past_en": f"she {past_en}", "present_ar": f"ت{pres_body}", "present_en": f"she {pres3s_en}"},
        {"pronoun_ar": "هُمْ", "pronoun_en": "They (m.)", "past_ar": past_3mp, "past_en": f"they {past_en}", "present_ar": f"ي{pres_pl_tail}", "present_en": f"they {base_en}"},
        {"pronoun_ar": "هُنَّ", "pronoun_en": "They (f.)", "past_ar": f"{past_12_stem}نَ", "past_en": f"they f. {past_en}", "present_ar": f"ي{pres_no_end}ْنَ", "present_en": f"they f. {base_en}"},
        {"pronoun_ar": "أَنتَ", "pronoun_en": "You (m. sg.)", "past_ar": f"{past_12_stem}تَ", "past_en": f"you {past_en}", "present_ar": f"ت{pres_body}", "present_en": f"you {base_en}"},
        {"pronoun_ar": "أَنتِ", "pronoun_en": "You (f. sg.)", "past_ar": f"{past_12_stem}تِ", "past_en": f"you f. {past_en}", "present_ar": f"ت{pres_2fs_tail}", "present_en": f"you f. {base_en}"},
        {"pronoun_ar": "أَنتُمْ", "pronoun_en": "You (all)", "past_ar": f"{past_12_stem}تُمْ", "past_en": f"you all {past_en}", "present_ar": f"ت{pres_pl_tail}", "present_en": f"you all {base_en}"},
        {"pronoun_ar": "أَنَا", "pronoun_en": "I", "past_ar": f"{past_12_stem}تُ", "past_en": f"I {past_en}", "present_ar": f"أ{pres_body}", "present_en": f"I {base_en}"},
        {"pronoun_ar": "نَحْنُ", "pronoun_en": "We", "past_ar": f"{past_12_stem}نَا", "past_en": f"we {past_en}", "present_ar": f"ن{pres_body}", "present_en": f"we {base_en}"},
    ]

    cmd_pl = re.sub(r"ْ$", "", cmd_2ms) + "وا"
    form_label = "Quadriliteral" if len(r) == 4 else f"Form {form_roman}"
    ct = {
        "verb_lemma_ar": past_3ms,
        "verb_lemma_en": f"to {base_en}",
        "form": form_label,
        "rows": rows,
        "passive": [
            {"label_en": "Past Passive", "ar": pass_past, "en": f"was {past_en}"},
            {"label_en": "Present Passive", "ar": pass_pres, "en": f"is {past_en}"},
        ],
        "imperative": [
            {"pronoun_ar": "أَنتَ", "pronoun_en": "You (m. sg.)", "ar": cmd_2ms, "en": f"{base_en.capitalize()}!"},
            {"pronoun_ar": "أَنتُمْ", "pronoun_en": "You (all)", "ar": cmd_pl, "en": f"{base_en.capitalize()}! (all)"},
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
    return None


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
        if feats.get("INTG") or feats.get("EQ"):
            return "harf", "INTG", "prefix" if feats.get("PREF") else "stem", "Question particle", "Turns the statement into a question"
        if feats.get("DET"):
            return "harf", "DET", "prefix", "Definite article (al-)", "Makes the noun specific"
        if feats.get("CONJ"):
            return "harf", "CONJ", "prefix" if feats.get("PREF") else "stem", "Conjunction", "Connects clauses or words"
        if feats.get("REM"):
            return "harf", "REM", "prefix" if feats.get("PREF") else "stem", "Resumption particle", "Starts the next statement"
        if feats.get("PRP"):
            return "harf", "P", "prefix", "Purpose particle (li-)", "Means \"in order to\""
        if feats.get("EMPH"):
            return "harf", "EMPH", "prefix" if feats.get("PREF") else "stem", "Emphasis particle", "Adds certainty or stress"
        if feats.get("CERT"):
            return "harf", "CERT", "stem", "Certainty particle (qad)", "Confirms that it truly happens"
        if feats.get("FUT"):
            return "harf", "FUT", "prefix", "Future prefix (sa-)", "Marks the near future"
        if feats.get("NEG"):
            return "harf", "NEG", "stem", "Negation particle", "Says \"not\" or \"never\""
        if feats.get("PRO"):
            return "harf", "PRO", "stem", "Prohibition (do not)", "Tells someone not to do something"
        if feats.get("EXP"):
            return "harf", "EXP", "stem", "Exceptive particle", "Marks an exception"
        if feats.get("RES"):
            return "harf", "RES", "stem", "Restriction particle", "Limits the statement to what follows"
        if feats.get("ACC"):
            return "harf", "ACC", "stem", "Emphasis particle (inna/anna)", "Stresses the sentence and marks its subject with fatḥa"
        if feats.get("COND"):
            return "harf", "COND", "stem", "Conditional particle", "Introduces an \"if\" clause"
        if feats.get("VOC"):
            return "harf", "VOC", "prefix" if feats.get("PREF") else "stem", "Calling particle (O…)", "Calls directly to someone"
        if feats.get("SUB"):
            return "harf", "SUB", "stem", "Subordinating particle", "Links a dependent clause"
        if feats.get("RSLT"):
            return "harf", "RES", "prefix" if feats.get("PREF") else "stem", "Result particle", "Introduces the outcome (\"so / then\")"
        if feats.get("CAUS"):
            return "harf", "CAUS", "prefix" if feats.get("PREF") else "stem", "Cause particle", "Gives the reason (\"because\")"
        if feats.get("CIRC"):
            return "harf", "CIRC", "prefix" if feats.get("PREF") else "stem", "Circumstantial particle", "Shows a simultaneous state (\"while\")"
        if feats.get("ANS"):
            return "harf", "ANS", "stem", "Answer particle", "Replies \"yes\" or \"no\""
        if feats.get("AMD"):
            return "harf", "AMD", "stem", "Correction particle", "Means \"but\" or \"rather\""
        if feats.get("AVR"):
            return "harf", "AVR", "stem", "Aversion particle", "Strong rejection (\"no indeed!\")"
        if feats.get("EXL"):
            return "harf", "EXL", "stem", "Explanation particle", "Explains what came before"
        if feats.get("EXH"):
            return "harf", "EXH", "stem", "Encouragement particle", "Urges action (\"why not…?\")"
        if feats.get("SUP"):
            return "harf", "SUP", "prefix" if feats.get("PREF") else "stem", "Supporting particle", "Smooths the flow of the sentence"
        if feats.get("PREV"):
            return "harf", "PREV", "stem", "Preventive particle", "Stops the previous particle from changing the noun ending"
        if feats.get("INC"):
            return "harf", "INC", "stem", "Opening particle", "Draws attention at the start of a verse"
        if feats.get("RET"):
            return "harf", "RET", "stem", "Retraction particle", "Shifts to a truer point (\"rather / nay\")"
        if feats.get("SUR"):
            return "harf", "SUR", "stem", "Surprise particle", "Shows suddenness (\"behold!\")"
        if feats.get("INL"):
            return "harf", "INL", "stem", "Opening letters", "Standalone letters opening a surah"
        if feats.get("P"):
            first = strip_marks(seg_text)[:1]
            gloss = PREPOSITION_GLOSS.get(first, "links the word")
            role = "prefix" if feats.get("PREF") else "stem"
            return "harf", "P", role, "Preposition", f"Links the noun ({gloss})"
        return "harf", "P", ("prefix" if feats.get("PREF") else "stem"), "Particle", "Connects or shapes meaning"

    if feats.get("PRON"):
        if feats.get("SUFF"):
            if is_verb_word:
                clean = strip_marks(seg_text)
                if clean in ("ا", "وا", "ون", "ن", "ت", "تم", "تما", "تن", "نا", "ي", "ين", "ان"):
                    return "fil", "PRON", "suffix", "Subject ending", "Shows who does the action"
            return "ism", "PRON", "suffix", "Attached pronoun", "Attached pronoun"
        return "ism", "PRON", "stem", "Pronoun", "Stands in for a person or thing"

    if feats.get("REL"):
        return "ism", "REL", "stem", "Relative pronoun", "Links a describing clause (\"who / which\")"
    if feats.get("DEM"):
        return "ism", "DEM", "stem", "Demonstrative", "Points to someone or something (\"this / that\")"
    if feats.get("INTG"):
        return "ism", "INTG", "stem", "Question word", "Asks \"who\", \"what\", \"when\", or \"how\""
    if feats.get("COND"):
        return "ism", "COND", "stem", "Conditional noun", "Introduces a condition (\"whoever / whatever\")"
    if feats.get("T"):
        return "ism", "T", "stem", "Time noun", "Marks when something happens"
    if feats.get("LOC"):
        return "ism", "LOC", "stem", "Place noun", "Marks where something happens"
    if feats.get("PN"):
        return "ism", "PN", "stem", "Proper name", "Specific name"
    if feats.get("ADJ"):
        return "ism", "ADJ", "stem", "Adjective", "Describes a noun"
    return "ism", "N", "stem", "Noun", "Core noun"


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
                "explanation_en": f"{stem_seg['text']} links as Muḍāf to the pronoun {suff['text']}.",
            }
            noun = (w.get("sarf") or {}).get("noun")
            if noun:
                noun["definiteness_en"] = "Definite (Muḍāf)"
                noun["definiteness_reason_en"] = f"Linked as Muḍāf to the pronoun {suff['text']}"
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
            nxt_noun = (nxt.get("sarf") or {}).get("noun") or {}
            nxt_case = nxt_noun.get("case_en", "")
            nxt_has_prep = any(s["tag"] == "P" for s in nxt["segments"])
            if nxt["primary_category"] == "ism" and "Jar" in nxt_case and not nxt_has_prep and "idafa" not in nxt:
                pair_id = f"{surah_num}:{vn}-{w['position']}-{nxt['position']}"
                explanation = f"{w['text_uthmani']} drops tanwīn to link directly with {nxt['text_uthmani']}."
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
                w_noun = (w.get("sarf") or {}).get("noun")
                if w_noun and "Indefinite" not in nxt_noun.get("definiteness_en", ""):
                    w_noun["definiteness_en"] = "Definite (Muḍāf)"
                    w_noun["definiteness_reason_en"] = f"Linked as Muḍāf to {nxt['text_uthmani']}"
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


def fluid_irab_for_ism(case_en, segs, feats):
    if case_en == "Genitive (Jar)":
        return "Genitive (Jar) — linked after a preposition or possessive pair."
    if case_en == "Accusative (Nasab)":
        return "Accusative (Nasab) — target or detail of the action."
    if case_en == "Nominative (Rafa)":
        return "Nominative (Rafa) — subject or main statement."
    # Uninflected fixed words without explicit case tag
    if feats.get("REL"):
        return "Fixed relative pronoun — takes its role from the sentence."
    if feats.get("DEM"):
        return "Fixed demonstrative — points to a noun in the sentence."
    if feats.get("INTG"):
        return "Fixed question word — introduces a question."
    if feats.get("COND"):
        return "Fixed conditional word — introduces a condition."
    if feats.get("T"):
        return "Fixed time word — tells when something happens."
    if feats.get("LOC"):
        return "Fixed place word — tells where something happens."
    if feats.get("PRON"):
        return "Fixed pronoun — stands in for a person or thing."
    return "Fixed noun — keeps one spelling across sentences."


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
        pos = parts[2]
        # Fix Corpus mis-tagging of interrogative/equalization hamza أَ/ءَ as N
        if pos == "N" and ((feats.get("INTG") and feats.get("PREF")) or feats.get("EQ")):
            pos = "P"
        # Fix Corpus v0.4 prohibitive لا particles mistagged NEG instead of PRO
        if pos == "P" and feats.get("NEG") and feats.get("LEM") == "لا" and (s_n, v_n, w_n) in PROHIBITIVE_LA_OVERRIDES:
            feats.pop("NEG", None)
            feats["PRO"] = True
            feats["raw"] = [t for t in feats["raw"] if t != "NEG"] + ["PRO"]
        # Fix verified Corpus v0.4 verb person, tense, mood, and voice tagging errors
        if pos == "V" and (s_n, v_n, w_n) in VERB_CORPUS_OVERRIDES:
            ov = VERB_CORPUS_OVERRIDES[(s_n, v_n, w_n)]
            if "person" in ov:
                for pk in VERB_PERSON_CODES:
                    feats.pop(pk, None)
                feats[ov["person"]] = True
                feats["raw"] = [t for t in feats["raw"] if t not in VERB_PERSON_CODES] + [ov["person"]]
            if ov.get("tense") == "PERF":
                feats.pop("IMPF", None)
                feats.pop("MOOD", None)
                feats["PERF"] = True
                feats["raw"] = [t for t in feats["raw"] if t != "IMPF" and not t.startswith("MOOD:")] + ["PERF"]
            if "mood" in ov:
                feats["MOOD"] = ov["mood"]
                feats["raw"] = [t for t in feats["raw"] if not t.startswith("MOOD:")] + [f"MOOD:{ov['mood']}"]
            if ov.get("passive"):
                feats["PASS"] = True
                if "PASS" not in feats["raw"]:
                    feats["raw"].append("PASS")
        morph.setdefault((s_n, v_n, w_n), []).append((parts[1], pos, feats))
        r_str = feats.get("ROOT")
        if r_str:
            words_list = verse_words_lookup.get((s_n, v_n))
            if words_list and 1 <= w_n <= len(words_list):
                by_root.setdefault(r_str, []).append((words_list[w_n - 1], f"{s_n}:{v_n}", w_n))

    # Apply the 4 known word splits (2:181, 8:6, 13:37, 37:130)
    split_corpus_word(morph, 2, 181, 3, 1)
    split_corpus_word(morph, 8, 6, 4, 1)
    split_corpus_word(morph, 13, 37, 8, 1)
    max_37 = max(w for (ss, vv, w) in morph if ss == 37 and vv == 130)
    if max_37 == 3:
        orig = morph[(37, 130, 3)]
        morph[(37, 130, 3)] = [("إِلْ", orig[0][1], orig[0][2])]
        morph[(37, 130, 4)] = [("يَاسِينَ", orig[0][1], orig[0][2])]

    # Fetch WBW for ALL 114 surahs so family entries can show real English word glosses
    print("Fetching/loading WBW data for all 114 surahs...")
    wbw_all = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        futs = {pool.submit(fetch_wbw_surah, s): s for s in range(1, 115)}
        for fut in as_completed(futs):
            s = futs[fut]
            wbw_all[s] = fut.result()

    # Apply matching WBW splits
    if len(wbw_all[2]["181"]) == 13:
        wbw_all[2]["181"] = wbw_all[2]["181"][:2] + ["after", "what"] + wbw_all[2]["181"][3:]
    if len(wbw_all[8]["6"]) == 11:
        wbw_all[8]["6"] = wbw_all[8]["6"][:3] + ["after", "what"] + wbw_all[8]["6"][4:]
    if len(wbw_all[13]["37"]) == 19:
        wbw_all[13]["37"] = wbw_all[13]["37"][:7] + ["after", "what"] + wbw_all[13]["37"][8:]
    if len(wbw_all[37]["130"]) == 3:
        wbw_all[37]["130"] = wbw_all[37]["130"][:2] + ["Ilyas", "(Elijah)"]

    root_meanings, curated_tables, noun_forms = load_curated_knowledge()

    def wbw_gloss_at(ref, w_n):
        s_s, v_s = ref.split(":")
        lst = wbw_all.get(int(s_s), {}).get(v_s, [])
        if 1 <= w_n <= len(lst):
            return clean_gloss(lst[w_n - 1])
        return ""

    def family_for_root(root_str, current_ref):
        if not root_str:
            return []
        occs = by_root.get(root_str, [])
        res = []
        seen = set()
        for tok, ref, w_n in occs:
            if ref == current_ref or ref in seen:
                continue
            if ref in verses_lookup and tok in verses_lookup[ref]:
                en = wbw_gloss_at(ref, w_n)
                if not en:
                    continue
                seen.add(ref)
                res.append({"ar": tok, "en": en, "ref": ref})
                if len(res) >= 3:
                    break
        return res

    target_surahs = [s for s in range(1, 115) if s not in PRESERVED_SURAHS]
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
                    # Prefer first non-prefix segment, falling back to last segment
                    idx_pick = next((i for i, seg in enumerate(segments) if seg["role"] != "prefix"), len(segments) - 1)
                    stem_info = (kept_segs[idx_pick][1], kept_segs[idx_pick][2], aligned_texts[idx_pick])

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
                    base_verb = clean_verb_infinitive(gloss)
                    r_meaning = root_meanings.get(root_str, f"to {base_verb}")
                    strip, ct = make_conjugation_table(
                        root_str or "", form_roman, lemma_str, gloss, person_code, tense_en, voice_en, curated_tables
                    )

                    verb_data = {
                        "form": form_roman,
                        "pattern": ct.get("verb_lemma_ar", lemma_str or s_text),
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
                    subject_short = person_en.split("(")[0].strip()
                    mood_note = f", {mood_en.lower()}" if mood_en else ""
                    word_obj["irab"] = {
                        "en": f"{tense_en} verb ({voice_en.lower()}), subject: {subject_short}{mood_note}."
                    }

                elif primary_cat == "ism":
                    prev_prep = any(s["tag"] == "P" for s in segments)
                    has_det = any(s["tag"] == "DET" for s in segments)
                    has_pron_suff = any(s["role"] == "suffix" for s in segments)
                    is_indef = bool(s_feats.get("INDEF")) or (
                        not has_det and not has_pron_suff and not s_feats.get("PN") and not s_feats.get("PRON") and not s_feats.get("REL") and not s_feats.get("DEM") and not s_feats.get("INTG") and not s_feats.get("COND") and not s_feats.get("T") and not s_feats.get("LOC")
                    )
                    case_en = case_en_from_feats(s_feats, u_word, is_indef, prev_prep)
                    num_en = number_en_from_feats(s_feats)
                    gen_en = gender_en_from_feats(s_feats)
                    def_en = "Indefinite (Nakira)" if is_indef else "Definite"
                    stem_label = next((s["pos_name_en"] for s in segments if s["role"] == "stem"), segments[-1]["pos_name_en"])

                    if root_str:
                        r_letters = list(root_str)
                        r_meaning = root_meanings.get(root_str, clean_noun_root_gloss(gloss))
                        noun_meta = {
                            "number_en": num_en,
                            "gender_en": gen_en,
                            "definiteness_en": def_en,
                            "case_en": case_en or "Nominative (Rafa)",
                        }
                        extra = noun_forms.get((root_str, strip_marks(u_word)))
                        if extra:
                            noun_meta.update({k: v for k, v in extra.items() if v})

                        word_obj["role_en"] = f"{stem_label} ({(case_en or 'Rafa').split('(')[1].rstrip(')')})" if case_en else stem_label
                        word_obj["sarf"] = {
                            "root": r_letters,
                            "root_meaning": r_meaning,
                            "word_type_en": stem_label,
                            "noun": noun_meta,
                            "family": family_for_root(root_str, f"{s_num}:{vn}"),
                        }
                    else:
                        word_obj["role_en"] = stem_label
                        word_obj["sarf_note_en"] = f"Fixed {stem_label.lower()} — keeps the same form across sentences."

                    word_obj["irab"] = {"en": fluid_irab_for_ism(case_en, segments, s_feats)}
                    if prev_prep:
                        prep_seg = next(s for s in segments if s["tag"] == "P")
                        word_obj["ending_note"] = {
                            "badge": "Jar (جَرّ)",
                            "title": "Why Genitive (Jar)?",
                            "trigger_ar": prep_seg["text"],
                            "trigger_en": "preposition",
                            "target_ar": s_text,
                            "target_en": "in Jar",
                            "reason": f"Follows the preposition {prep_seg['text']}, which places the noun in Jar.",
                        }
                    if len(segments) > 1:
                        word_obj["in_verse"] = {
                            "a": {"ar": segments[0]["text"], "en": segments[0]["pos_name_en"], "tone": segments[0]["category"]},
                            "op": "+",
                            "b": {"ar": segments[-1]["text"], "en": clean_gloss(gloss) or "meaning", "tone": "ism"},
                            "result": clean_gloss(gloss) or u_word,
                            "note": case_en or stem_label,
                        }
                else:
                    p_seg = next((s for s in segments if s["role"] != "prefix"), segments[-1])
                    word_obj["role_en"] = p_seg["pos_name_en"]
                    word_obj["sarf_note_en"] = p_seg["desc_en"]
                    word_obj["irab"] = {"en": f"{p_seg['pos_name_en']} — {p_seg['desc_en'].lower()}."}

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
                assert not re.search(r"\((Rafa|Nasab|Jar)\) in \w+ \(\1\)", (w.get("irab") or {}).get("en", ""))
                for seg in w["segments"]:
                    if seg["tag"] == "INTG" and seg["role"] == "prefix":
                        assert seg["category"] == "harf", f"INTG prefix misclassified on {w['id']}"
                if w.get("idafa"):
                    assert "in_verse" not in w
                sf = w.get("sarf") or {}
                rm = sf.get("root_meaning", "")
                assert not rm.startswith(("core idea of", "root meaning of")), f"Bad root_meaning on {w['id']}: {rm}"
                for fam in sf.get("family", []):
                    assert fam["ar"] in verses_lookup[fam["ref"]]
                    assert not fam["en"].startswith("Surah "), f"Redundant family en on {w['id']}: {fam['en']}"
                v_data = sf.get("verb")
                if v_data:
                    assert v_data["tense_en"] in {"Past", "Present", "Command"}
                    assert "passive" not in v_data
                    v_loc = (s_num, vn, w["position"])
                    if v_loc in VERB_CORPUS_OVERRIDES:
                        ov = VERB_CORPUS_OVERRIDES[v_loc]
                        if ov.get("person") == "2MS":
                            assert v_data["person_en"] != "She / It (3rd fem. singular)", f"Override failed on {w['id']}"
                            assert v_data["person_en"] == "You (2nd masc. singular)", f"Unexpected person on {w['id']}: {v_data['person_en']}"
                    r_letters = sf.get("root") or []
                    v_lemma = v_data["conjugation_table"].get("verb_lemma_ar", "")
                    if v_data["form"] not in {"V", "VI"} and r_letters and r_letters[0] != "ي":
                        assert not v_lemma.startswith("ي"), f"Malformed verb lemma on {w['id']}: {v_lemma} (root={''.join(r_letters)})"
                    for row in v_data["conjugation_table"]["rows"]:
                        assert "future_ar" not in row and "future_en" not in row
                        assert not re.search(r"^(?:he|she|they|you|we|I)(?:\s+(?:all|f\.))?\s+\((?!(?:f\.|m\.|all|sg\.|pl\.|du\.)\))", row["past_en"]), row["past_en"]
                        assert not re.search(r"^(?:he|she|they|you|we|I)(?:\s+(?:all|f\.))?\s+\((?!(?:f\.|m\.|all|sg\.|pl\.|du\.)\))", row["present_en"]), row["present_en"]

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
    print(f"Successfully regenerated {len(target_surahs)} surahs ({total_words_built} words). All assertions passed!")


if __name__ == "__main__":
    main()
