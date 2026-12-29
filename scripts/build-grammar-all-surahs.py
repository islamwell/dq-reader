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
import sys
import time
import unicodedata
import urllib.request

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)
from quran_word_relations import EXTRA_ROOT_MEANINGS, resolve_word_relations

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
    "قسط": "justice, fairness, acting equitably",
    "شرك": "sharing, associating partners",
    "صبح": "morning, dawn; entering upon a state",
    "بني": "building, constructing; son or descendants",
    "كلل": "wholeness, entirety, every part",
    "حكم": "wise judgment, authority, firm wisdom",
    "صدق": "truthfulness, sincerity, confirming truth",
    "كذب": "lying, denying truth as false",
    "شهد": "witnessing firsthand, testifying, being present",
    "قضي": "decreeing, completing, settling a matter",
    "هدي": "guiding onto the right path",
    "ضلل": "straying, losing the right path",
    "غفر": "forgiving, covering and protecting from harm",
    "عذب": "torment, painful punishment",
    "نعم": "blessing, comfort, ease and favor",
    "بأس": "hardship, might, severe distress",
    "ليس": "negating a state (is not / are not)",
    "عسي": "hoping or expecting (perhaps / it may be)",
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
    "حَىَّ": "حَيِيَ",
    # Surahs 60–70 passive, defective, imperative & unvoweled verb lemmas
    "تَعالَ": "تَعَالَىٰ",
    "تَنادَ": "تَنَادَىٰ",
    "عَصا": "عَصَىٰ",
    "تَلَى": "تَلَا",
    "غَدَ": "غَدَا",
    "تَدْرِي": "دَرَىٰ",
    "اقْتَدِهْ": "اِقْتَدَىٰ",
    "يَتَسَنَّهْ": "تَسَنَّهَ",
    "أُوذِيَ": "آذَىٰ",
    "أُدْخِلَ": "أَدْخَلَ",
    "حُمِّلَ": "حَمَّلَ",
    "أُفِكَ": "أَفَكَ",
    "قُطِعَ": "قَطَعَ",
    "أَعْلَن": "أَعْلَنَ",
    "أَسْكَن": "أَسْكَنَ",
    "صَغَتْ": "صَغَا",
    "تَظاهَرُ": "تَظَاهَرَ",
    "جَرَيْ": "جَرَىٰ",
    # Surahs 50–59 malformed QAC verb lemmas
    "ازْدُجِرَ": "اِزْدَجَرَ",
    "اُزْدُجِرَ": "اِزْدَجَرَ",
    "نَبْرَأَ": "بَرَأَ",
    "رَعَ": "رَعَىٰ",
    "خَشَعَتِ": "خَشَعَ",
    "أَزِفَتِ": "أَزِفَ",
    "حَلَفْ": "حَلَفَ",
    "انشُزُ": "نَشَزَ",
    "يَزِرُ": "وَزَرَ",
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
    # 7 Form IV Past 3MS verbs mistagged IMPF|1S in QAC v0.4
    (4, 105, 10): {"tense": "PERF", "vf": "4", "person": "3MS"},
    (7, 190, 2): {"tense": "PERF", "vf": "4", "person": "3MS"},
    (7, 190, 8): {"tense": "PERF", "vf": "4", "person": "3MS"},
    (9, 74, 20): {"tense": "PERF", "vf": "4", "person": "3MS"},
    (9, 75, 6): {"tense": "PERF", "vf": "4", "person": "3MS"},
    (65, 7, 20): {"tense": "PERF", "vf": "4", "person": "3MS"},
    (79, 32, 2): {"tense": "PERF", "vf": "4", "person": "3MS"},
    # 2:237:16 إِلَّا أَن يَعْفُونَ (3FP nūn al-niswah in subjunctive slot, mistagged 3MP|IND)
    (2, 237, 16): {"person": "3FP", "mood": "SUBJ"},
    # 3 dual person mistags in QAC v0.4
    (3, 122, 6): {"person": "3FD"},
    (35, 41, 7): {"person": "3FD"},
    (46, 17, 6): {"person": "2MD"},
    # Subjunctive after أَن mistagged IND in QAC / mustafa0x
    (2, 228, 10): {"mood": "SUBJ"},
    (2, 232, 9): {"mood": "SUBJ"},
    (4, 19, 19): {"mood": "SUBJ"},
    (24, 60, 12): {"mood": "SUBJ"},
    (28, 86, 5): {"mood": "SUBJ"},
    (33, 37, 25): {"mood": "SUBJ"},
    (33, 72, 10): {"mood": "SUBJ"},
    (65, 1, 21): {"mood": "SUBJ"},
    (65, 4, 19): {"mood": "SUBJ"},
    (74, 52, 7): {"mood": "SUBJ"},
    # Jussive after لَمْ / لَمَّا / لَا الناهية / إِنْ الشرطية / جواب الطلب mistagged SUBJ or IND
    (2, 233, 23): {"mood": "JUS"},
    (5, 41, 39): {"mood": "JUS"},
    (8, 73, 7): {"mood": "JUS"},
    (9, 8, 3): {"mood": "JUS"},
    (9, 50, 8): {"mood": "JUS"},
    (9, 50, 14): {"mood": "JUS"},
    (9, 74, 26): {"mood": "JUS"},
    (9, 74, 31): {"mood": "JUS"},
    (11, 14, 2): {"mood": "JUS"},
    (11, 38, 13): {"mood": "JUS"},
    (14, 8, 4): {"mood": "JUS"},
    (14, 31, 5): {"mood": "JUS"},
    (14, 31, 7): {"mood": "JUS"},
    (14, 34, 7): {"mood": "JUS"},
    (15, 3, 2): {"mood": "JUS"},
    (15, 3, 3): {"mood": "JUS"},
    (16, 18, 2): {"mood": "JUS"},
    (17, 25, 7): {"mood": "JUS"},
    (17, 53, 3): {"mood": "JUS"},
    (18, 20, 3): {"mood": "JUS"},
    (18, 20, 5): {"mood": "JUS"},
    (18, 29, 19): {"mood": "JUS"},
    (18, 29, 20): {"mood": "JUS"},
    (18, 82, 33): {"mood": "JUS"},
    (22, 27, 5): {"mood": "JUS"},
    (22, 42, 2): {"mood": "JUS"},
    (24, 32, 9): {"mood": "JUS"},
    (24, 49, 5): {"mood": "JUS"},
    (24, 54, 7): {"mood": "JUS"},
    (24, 54, 16): {"mood": "JUS"},
    (24, 54, 17): {"mood": "JUS"},
    (26, 37, 1): {"mood": "JUS"},
    (29, 18, 2): {"mood": "JUS"},
    (33, 20, 8): {"mood": "JUS"},
    (33, 54, 2): {"mood": "JUS"},
    (35, 4, 2): {"mood": "JUS"},
    (35, 14, 2): {"mood": "JUS"},
    (35, 25, 2): {"mood": "JUS"},
    (39, 7, 2): {"mood": "JUS"},
    (39, 7, 12): {"mood": "JUS"},
    (40, 12, 11): {"mood": "JUS"},
    (43, 83, 2): {"mood": "JUS"},
    (43, 83, 3): {"mood": "JUS"},
    (45, 14, 4): {"mood": "JUS"},
    (47, 35, 3): {"mood": "JUS"},
    (47, 36, 7): {"mood": "JUS"},
    (47, 36, 8): {"mood": "JUS"},
    (47, 37, 4): {"mood": "JUS"},
    (47, 38, 22): {"mood": "JUS"},
    (48, 16, 21): {"mood": "JUS"},
    (49, 14, 16): {"mood": "JUS"},
    (52, 44, 2): {"mood": "JUS"},
    (52, 44, 7): {"mood": "JUS"},
    (54, 2, 2): {"mood": "JUS"},
    (54, 2, 4): {"mood": "JUS"},
    (54, 2, 5): {"mood": "JUS"},
    (62, 3, 4): {"mood": "JUS"},
    # Defective -ā (ـَىٰ) Indicative verbs mistagged MOOD:SUBJ in QAC v0.4
    (3, 5, 4): {"mood": "IND"},
    (4, 108, 14): {"mood": "IND"},
    (4, 127, 9): {"mood": "IND"},
    (6, 50, 20): {"mood": "IND"},
    (6, 160, 11): {"mood": "IND"},
    (7, 203, 12): {"mood": "IND"},
    (9, 94, 17): {"mood": "IND"},
    (9, 96, 11): {"mood": "IND"},
    (9, 105, 3): {"mood": "IND"},
    (9, 127, 10): {"mood": "IND"},
    (10, 104, 21): {"mood": "IND"},
    (10, 109, 3): {"mood": "IND"},
    (11, 12, 5): {"mood": "IND"},
    (11, 27, 8): {"mood": "IND"},
    (11, 27, 13): {"mood": "IND"},
    (11, 84, 19): {"mood": "IND"},
    (11, 91, 9): {"mood": "IND"},
    (12, 36, 8): {"mood": "IND"},
    (12, 36, 14): {"mood": "IND"},
    (12, 36, 25): {"mood": "IND"},
    (12, 78, 13): {"mood": "IND"},
    (12, 111, 11): {"mood": "IND"},
    (14, 38, 9): {"mood": "IND"},
    (16, 59, 1): {"mood": "IND"},
    (16, 70, 4): {"mood": "IND"},
    (16, 90, 9): {"mood": "IND"},
    (17, 13, 12): {"mood": "IND"},
    (17, 18, 16): {"mood": "IND"},
    (17, 107, 14): {"mood": "IND"},
    (18, 110, 6): {"mood": "IND"},
    (22, 30, 16): {"mood": "IND"},
    (23, 37, 7): {"mood": "IND"},
    (24, 40, 23): {"mood": "IND"},
    (24, 47, 7): {"mood": "IND"},
    (26, 218, 2): {"mood": "IND"},
    (28, 20, 6): {"mood": "IND"},
    (28, 53, 2): {"mood": "IND"},
    (28, 57, 14): {"mood": "IND"},
    (28, 80, 14): {"mood": "IND"},
    (28, 84, 11): {"mood": "IND"},
    (29, 51, 7): {"mood": "IND"},
    (33, 2, 3): {"mood": "IND"},
    (33, 34, 3): {"mood": "IND"},
    (34, 6, 1): {"mood": "IND"},
    (35, 18, 30): {"mood": "IND"},
    (35, 28, 9): {"mood": "IND"},
    (35, 36, 7): {"mood": "IND"},
    (36, 20, 6): {"mood": "IND"},
    (38, 70, 2): {"mood": "IND"},
    (39, 7, 8): {"mood": "IND"},
    (39, 10, 17): {"mood": "IND"},
    (39, 42, 2): {"mood": "IND"},
    (40, 16, 5): {"mood": "IND"},
    (40, 40, 5): {"mood": "IND"},
    (41, 6, 6): {"mood": "IND"},
    (41, 35, 2): {"mood": "IND"},
    (41, 35, 7): {"mood": "IND"},
    (45, 24, 8): {"mood": "IND"},
    (45, 34, 3): {"mood": "IND"},
    (46, 9, 18): {"mood": "IND"},
    (46, 25, 8): {"mood": "IND"},
    (50, 17, 2): {"mood": "IND"},
    (53, 4, 5): {"mood": "IND"},
    (53, 12, 4): {"mood": "IND"},
    (53, 35, 5): {"mood": "IND"},
    (53, 40, 4): {"mood": "IND"},
    (53, 41, 2): {"mood": "IND"},
    (55, 27, 1): {"mood": "IND"},
    # Prohibitive لا + emphatic imperfect verbs mistagged IND instead of JUS in QAC v0.4
    (2, 147, 5): {"mood": "JUS"},
    (3, 102, 9): {"mood": "JUS"},
    (3, 180, 2): {"mood": "JUS"},
    (3, 188, 2): {"mood": "JUS"},
    (3, 188, 14): {"mood": "JUS"},
    (6, 14, 22): {"mood": "JUS"},
    (6, 35, 26): {"mood": "JUS"},
    (6, 114, 21): {"mood": "JUS"},
    (7, 27, 4): {"mood": "JUS"},
    (8, 59, 2): {"mood": "JUS"},
    (11, 89, 3): {"mood": "JUS"},
    (14, 42, 2): {"mood": "JUS"},
    (14, 47, 2): {"mood": "JUS"},
    (15, 88, 2): {"mood": "JUS"},
    (18, 19, 36): {"mood": "JUS"},
    (20, 117, 9): {"mood": "JUS"},
    (22, 67, 8): {"mood": "JUS", "person": "3MP"},
    (27, 18, 14): {"mood": "JUS"},
    (28, 87, 2): {"mood": "JUS"},
    (30, 60, 7): {"mood": "JUS"},
    (43, 61, 5): {"mood": "JUS"},
    (43, 62, 2): {"mood": "JUS"},
    (71, 23, 3): {"mood": "JUS"},
    (71, 23, 6): {"mood": "JUS"},
    # 6 Subjunctive 3FP verbs in 60:12 (after عَلَىٰٓ أَن لَّا) mistagged JUS in QAC v0.4
    (60, 12, 10): {"mood": "SUBJ"},
    (60, 12, 14): {"mood": "SUBJ"},
    (60, 12, 16): {"mood": "SUBJ"},
    (60, 12, 18): {"mood": "SUBJ"},
    (60, 12, 21): {"mood": "SUBJ"},
    (60, 12, 28): {"mood": "SUBJ"},
    # 10 Form IV أَغْنَىٰ verbs mistagged VF:1 in QAC v0.4
    (7, 48, 9): {"vf": "4"},
    (15, 84, 2): {"vf": "4"},
    (26, 207, 2): {"vf": "4"},
    (39, 50, 7): {"vf": "4"},
    (40, 82, 21): {"vf": "4"},
    (46, 26, 13): {"vf": "4"},
    (53, 48, 3): {"vf": "4"},
    (69, 28, 2): {"vf": "4"},
    (93, 8, 3): {"vf": "4"},
    (111, 2, 2): {"vf": "4"},
    # 4 Form I غَنِيَ verbs whose LEM was mistagged as أَغْنَى
    (7, 92, 6): {"lem": "غَنِيَ"},
    (10, 24, 37): {"lem": "غَنِيَ"},
    (11, 68, 3): {"lem": "غَنِيَ"},
    (11, 95, 3): {"lem": "غَنِيَ"},
    # 8 Form VI تَعَالَوْا۟ / تَعَالَيْنَ mistagged VF:4 + 68:21:1 فَتَنَادَوْا۟ mistagged VF:1
    (3, 61, 11): {"vf": "6", "lem": "تَعَالَىٰ"},
    (3, 64, 4): {"vf": "6", "lem": "تَعَالَىٰ"},
    (3, 167, 6): {"vf": "6", "lem": "تَعَالَىٰ"},
    (4, 61, 4): {"vf": "6", "lem": "تَعَالَىٰ"},
    (5, 104, 4): {"vf": "6", "lem": "تَعَالَىٰ"},
    (6, 151, 2): {"vf": "6", "lem": "تَعَالَىٰ"},
    (33, 28, 11): {"vf": "6", "lem": "تَعَالَىٰ"},
    (63, 5, 4): {"vf": "6", "lem": "تَعَالَىٰ"},
    (68, 21, 1): {"vf": "6", "lem": "تَنَادَىٰ"},
    # Surahs 50–59 derived verbs mistagged VF:1 (+ 53:12:1 active mistagged PASS)
    (53, 8, 3): {"vf": "5", "lem": "تَدَلَّىٰ"},
    (53, 12, 1): {"vf": "3", "active": True, "lem": "مَارَىٰ"},
    (53, 24, 4): {"vf": "5", "lem": "تَمَنَّىٰ"},
    (53, 51, 3): {"vf": "4", "lem": "أَبْقَىٰ"},
    (53, 53, 2): {"vf": "4", "lem": "أَهْوَىٰ"},
    (53, 55, 4): {"vf": "6", "lem": "تَمَارَىٰ"},
    (54, 29, 3): {"vf": "6", "lem": "تَعَاطَىٰ"},
    (54, 36, 4): {"vf": "6", "lem": "تَمَارَىٰ"},
    # Systemic companion derived verbs mistagged VF:1 across Surahs 2–92
    (2, 175, 9): {"vf": "4", "lem": "أَصْبَرَ"},
    (3, 152, 18): {"vf": "4", "lem": "أَرَىٰ"},
    (4, 42, 8): {"vf": "2", "lem": "سَوَّىٰ"},
    (6, 43, 5): {"vf": "5", "lem": "تَضَرَّعَ"},
    (7, 143, 25): {"vf": "5", "lem": "تَجَلَّىٰ"},
    (8, 43, 8): {"vf": "4", "lem": "أَرَىٰ"},
    (19, 23, 1): {"vf": "4", "lem": "أَجَاءَ"},
    (19, 90, 3): {"vf": "5", "lem": "تَفَطَّرَ"},
    (22, 52, 11): {"vf": "5", "lem": "تَمَنَّىٰ"},
    (28, 82, 3): {"vf": "5", "lem": "تَمَنَّىٰ"},
    (33, 14, 11): {"vf": "5", "lem": "تَلَبَّثَ"},
    (42, 5, 3): {"vf": "5", "lem": "تَفَطَّرَ"},
    (47, 23, 6): {"vf": "4", "lem": "أَعْمَىٰ"},
    (60, 12, 23): {"vf": "8", "lem": "اِفْتَرَىٰ"},
    (72, 14, 9): {"vf": "5", "lem": "تَحَرَّىٰ"},
    (79, 20, 1): {"vf": "4", "lem": "أَرَىٰ"},
    (80, 10, 3): {"vf": "5", "lem": "تَلَهَّىٰ"},
    (91, 10, 4): {"vf": "2", "lem": "دَسَّىٰ"},
    (92, 2, 3): {"vf": "5", "lem": "تَجَلَّىٰ"},
    (92, 14, 3): {"vf": "5", "lem": "تَلَظَّىٰ"},
}

VERB_PERSON_CODES = (
    "3MS", "3FS", "3MD", "3FD", "3D", "3MP", "3FP",
    "2MS", "2FS", "2MD", "2FD", "2D", "2MP", "2FP",
    "1S", "1P",
)

# Prohibitive لا particles mistagged NEG instead of PRO in QAC v0.4
PROHIBITIVE_LA_OVERRIDES = {
    (2, 132, 12), (2, 147, 4), (2, 233, 22), (3, 102, 8), (3, 180, 1), (3, 188, 1), (3, 188, 13),
    (4, 105, 12), (6, 14, 21), (6, 35, 25), (6, 114, 20), (7, 27, 3), (8, 59, 1),
    (9, 40, 19), (9, 49, 6), (9, 84, 1), (10, 94, 19), (10, 95, 1),
    (11, 17, 26), (11, 36, 13), (11, 46, 11), (11, 89, 2), (14, 42, 1), (14, 47, 1),
    (15, 88, 1), (16, 127, 6), (18, 19, 35), (20, 117, 8), (21, 89, 6), (22, 67, 7),
    (23, 27, 26), (25, 52, 1), (26, 87, 1), (26, 213, 1), (27, 18, 13), (27, 70, 1),
    (28, 76, 23), (28, 86, 12), (28, 87, 1), (28, 87, 13), (28, 88, 1), (29, 8, 14),
    (30, 60, 6), (31, 15, 12), (43, 61, 4), (43, 62, 1), (51, 59, 8), (59, 10, 13), (71, 23, 2), (71, 23, 5),
}

# Clean mapping for irregular English verbs (produces natural past forms without "builded", "forbidded", etc.)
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
    "build": "built", "spread": "spread", "split": "split", "forbid": "forbade",
    "strive": "strove", "bind": "bound", "grind": "ground", "wind": "wound",
    "shine": "shone", "arise": "arose", "awake": "awoke", "wake": "woke",
    "tear": "tore", "shake": "shook", "forsake": "forsook", "overtake": "overtook",
    "undertake": "undertook", "partake": "partook", "mistake": "mistook",
    "withdraw": "withdrew", "withhold": "withheld", "uphold": "upheld", "behold": "beheld",
    "overcome": "overcame", "outdo": "outdid", "undo": "undid", "mislead": "misled",
    "shed": "shed", "shut": "shut", "thrust": "thrust", "spit": "spat",
    "sink": "sank", "shrink": "shrank", "sing": "sang", "ring": "rang", "spring": "sprang",
    "cling": "clung", "fling": "flung", "sling": "slung", "sting": "stung", "wring": "wrung",
    "hang": "hung", "dig": "dug", "stick": "stuck", "spin": "spun", "swim": "swam",
    "fly": "flew", "blow": "blew", "slay": "slew", "lay": "laid",
    "bite": "bit", "light": "lit", "slide": "slid", "ride": "rode", "smite": "smote",
    "stride": "strode", "freeze": "froze", "weave": "wove", "steal": "stole",
    "weep": "wept", "sweep": "swept", "creep": "crept", "kneel": "knelt", "deal": "dealt",
    "leap": "leapt", "dwell": "dwelt", "bend": "bent", "lend": "lent", "rend": "rent",
    "breed": "bred", "bleed": "bled", "speed": "sped", "have": "had", "repay": "repaid",
    "let": "let", "quit": "quit", "cost": "cost", "hit": "hit", "rid": "rid",
    "bet": "bet", "fit": "fit", "wet": "wet", "upset": "upset",
    "burst": "burst", "broadcast": "broadcast",
    # Common CVC doubled-consonant past forms
    "commit": "committed", "admit": "admitted", "permit": "permitted",
    "submit": "submitted", "omit": "omitted", "emit": "emitted",
    "slip": "slipped", "occur": "occurred", "rebel": "rebelled",
    "regret": "regretted", "compel": "compelled", "expel": "expelled",
    "repel": "repelled", "stop": "stopped", "drop": "dropped",
    "plot": "plotted", "plan": "planned", "step": "stepped",
    "strip": "stripped", "wrap": "wrapped", "drag": "dragged",
    "beg": "begged", "rob": "robbed", "refer": "referred",
    "prefer": "preferred", "transfer": "transferred", "confer": "conferred",
    "worship": "worshipped", "travel": "travelled", "quarrel": "quarrelled",
    "cancel": "cancelled", "stir": "stirred", "mar": "marred",
    "scar": "scarred", "bar": "barred", "ban": "banned", "sin": "sinned",
    "dip": "dipped", "tip": "tipped", "rip": "ripped", "grin": "grinned",
    "overthrow": "overthrew", "hamstring": "hamstrung",
}

# Irregular English past participles for clean passive rows ("was thrown", not "was threw")
IRREG_PARTICIPLE = {
    "be": "been", "say": "said", "make": "made", "know": "known", "give": "given",
    "take": "taken", "come": "come", "go": "gone", "see": "seen", "do": "done",
    "bring": "brought", "send": "sent", "tell": "told", "hear": "heard", "find": "found",
    "leave": "left", "keep": "kept", "put": "put", "set": "set", "hold": "held",
    "stand": "stood", "eat": "eaten", "drink": "drunk", "read": "read", "write": "written",
    "speak": "spoken", "break": "broken", "choose": "chosen", "forget": "forgotten",
    "hide": "hidden", "lead": "led", "meet": "met", "pay": "paid", "rise": "risen",
    "run": "run", "seek": "sought", "sell": "sold", "show": "shown", "sleep": "slept",
    "spend": "spent", "strike": "struck", "swear": "sworn", "teach": "taught",
    "think": "thought", "throw": "thrown", "understand": "understood", "win": "won",
    "begin": "begun", "bear": "borne", "buy": "bought", "cast": "cast", "cut": "cut",
    "draw": "drawn", "drive": "driven", "fall": "fallen", "feed": "fed", "feel": "felt",
    "fight": "fought", "flee": "fled", "forgive": "forgiven", "get": "gotten",
    "grow": "grown", "hurt": "hurt", "lose": "lost", "mean": "meant", "sit": "sat",
    "wear": "worn", "become": "become", "build": "built", "spread": "spread",
    "split": "split", "forbid": "forbidden", "strive": "striven", "bind": "bound",
    "grind": "ground", "wind": "wound", "shine": "shone", "arise": "arisen",
    "awake": "awoken", "wake": "woken", "tear": "torn", "shake": "shaken",
    "forsake": "forsaken", "overtake": "overtaken", "undertake": "undertaken",
    "partake": "partaken", "mistake": "mistaken", "withdraw": "withdrawn",
    "withhold": "withheld", "uphold": "upheld", "behold": "beheld", "overcome": "overcome",
    "outdo": "outdone", "undo": "undone", "mislead": "misled", "sink": "sunk",
    "shrink": "shrunk", "sing": "sung", "ring": "rung", "spring": "sprung",
    "fly": "flown", "blow": "blown", "slay": "slain", "lay": "laid",
    "bite": "bitten", "ride": "ridden", "smite": "smitten", "stride": "stridden",
    "freeze": "frozen", "weave": "woven", "steal": "stolen", "beat": "beaten",
    "swim": "swum", "prove": "proven", "burst": "burst",
    "overthrow": "overthrown", "hamstring": "hamstrung",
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

    # Pre-seed from existing generated surah JSONs to avoid 108 redundant HTTP calls
    existing_path = os.path.join(GRAMMAR_DIR, f"surah_{surah_num}.json")
    if surah_num not in PRESERVED_SURAHS and os.path.exists(existing_path):
        existing = json.load(open(existing_path, encoding="utf-8"))
        seeded = {
            vn: [w.get("translation") or "" for w in a_obj.get("words", [])]
            for vn, a_obj in existing.get("ayahs", {}).items()
        }
        if seeded:
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump(seeded, f, ensure_ascii=False)
            return seeded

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
    root_meanings.update(EXTRA_ROOT_MEANINGS)
    verb_tables = {}
    noun_forms = {}
    harvested_root_rel = {}

    for s_num in sorted(PRESERVED_SURAHS):
        path = os.path.join(GRAMMAR_DIR, f"surah_{s_num}.json")
        if not os.path.exists(path):
            continue
        data = json.load(open(path, encoding="utf-8"))
        for ayah in data.get("ayahs", {}).values():
            for w in ayah.get("words", []):
                sarf = w.get("sarf") or {}
                root = sarf.get("root")
                if root:
                    r_key = "".join(root)
                    if sarf.get("root_meaning"):
                        root_meanings.setdefault(r_key, sarf["root_meaning"])
                    if w.get("synonym") and w.get("opposite"):
                        harvested_root_rel.setdefault(r_key, (w["synonym"], w["opposite"]))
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
    return root_meanings, verb_tables, noun_forms, harvested_root_rel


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


BAD_INFINITIVE_HEADS = {
    "has", "have", "had", "is", "are", "was", "were", "am", "not", "no", "never",
    "the", "a", "an", "in", "on", "of", "for", "with", "from", "to", "by", "at",
    "allah", "god",
}


def _degerund_en(word):
    """Turn an English -ing participle like 'afflicting'/'giving'/'running'/'carrying' into its base verb."""
    keep_ing = {
        "bring", "sing", "cling", "fling", "sling", "sting", "wring", "ring",
        "spring", "swing", "string", "king", "thing", "wing", "during", "nothing",
    }
    if word in keep_ing or not word.endswith("ing") or len(word) <= 4:
        return word
    # Verbs where stripping -ing leaves a silent -e stem
    silent_e_stems = {
        "mak", "tak", "giv", "liv", "lov", "mov", "sav", "hav", "com", "becom",
        "writ", "rid", "hid", "bit", "strik", "rais", "prais", "pleas", "amus",
        "disgrac", "disput", "dispers", "convers", "caus", "disclos", "reduc",
        "receiv", "deceiv", "believ", "achiev", "forgiv", "griev", "striv",
        "prov", "approv", "remov", "desir", "inquir", "expir", "retir", "inspir",
        "creat", "hat", "relat", "separat", "celebrat", "hesitat", "meditat",
        "decid", "provid", "divid", "guid", "abid", "slid", "glid", "resid",
        "judg", "chang", "challeng", "arrang", "enlarg", "emerg", "submerg",
        "exchang", "aveng", "acknowledg", "pledg", "charg", "urg", "purg",
        "choos", "clos", "los", "us", "abus", "accus", "excus", "refus", "confus",
        "oppos", "propos", "compos", "expos", "suppos", "impos", "dispos",
        "promis", "practis", "recogniz", "realiz", "despis", "aris", "ris",
        "car", "dar", "shar", "spar", "prepar", "compar", "declar", "star",
        "argu", "continu", "pursu", "rescu", "valu", "issu", "subdu",
        "observ", "serv", "deserv", "preserv", "reserv", "carv", "starv",
        "leav", "weav", "heav", "cleav", "perceiv", "conceiv", "surviv", "reviv",
        "deriv", "depriv", "arriv", "driv", "div", "thriving", "thriv", "carv",
        "shak", "wak", "awak", "forsak", "partak", "overtak", "undertak", "mistak",
        "bak", "quak", "escap", "shap", "hop", "wip", "rop", "cop", "grop",
        "glorif", "justif", "purif", "testif", "verif", "specif", "notif", "certif",
        "rac", "plac", "replac", "embrac", "fac", "trac", "grac", "produc", "seduc",
        "introduc", "induc", "deduc", "advanc", "glanc", "danc", "balanc", "forc",
        "pierrc", "notic", "rejoic", "entic", "denounc", "announc", "pronounc",
        "bounc", "pounc", "silenc", "commenc", "defenc", "experienc", "influenc",
        "convinc", "enabl", "trembl", "stumbl", "humbl", "assembl", "resembl",
        "troubl", "doubl", "sett", "battl", "handl", "kindl", "middl", "riddl",
        "dazzl", "trampl", "wrinkl", "mingl", "strang", "engag", "enrag", "manag",
        "damag", "discourag", "encourag", "imagin", "examin", "determin", "combin",
        "defin", "refin", "confin", "inclin", "declin", "reclin", "shin", "whin",
        "inton", "aton", "postpon", "commun", "ignor", "explor", "implor", "restor",
        "ador", "snor", "assur", "ensur", "secur", "endur", "incur", "injur", "measur",
        "treasur", "pressur", "ventur", "captur", "tortur", "nurtur", "cultur",
        "complicat", "communicat", "concentrat", "demonstrat", "generat", "illustrat",
        "indicat", "investigat", "motiv", "negoti", "operat", "participat", "tolerat",
        "translat", "violat", "associat", "appreciat", "humiliat", "deviat", "mediat",
        "alleviat", "exaggerat", "elaborat", "exagerat", "anticip", "emancipat",
        "wast", "tast", "hast", "past", "bat", "dat", "gat", "lat", "mat", "rat",
        "stat", "rotat", "dictat", "mitigat", "litigat", "propagat", "delegat",
        "congregat", "segregat", "elevat", "cultivat", "motivat", "activat",
        "recit", "invit", "incit", "excit", "ignit", "unit", "writ", "bit", "smok",
        "chok", "evok", "invok", "provok", "revok", "awak", "spok", "brok", "stol",
        "consol", "control", "rul", "fil", "smil", "exil", "reconcil", "compil",
        "becom", "overcom", "welcom", "consum", "assum", "presum", "resum", "blam",
        "flam", "nam", "fram", "sham", "tam", "tim", "rim", "chim", "fum", "plag",
        "wrestl", "whistl", "hustl", "rustl", "castl", "gentl", "subtl", "titl",
        "behold", "wield", "blaz", "gaz", "amaz", "graz",
    }
    stem = word[:-3]
    if stem == "dy":
        return "die"
    if stem == "ly":
        return "lie"
    if stem == "ty":
        return "tie"
    if stem == "vy":
        return "vie"
    if stem in ("be", "see", "flee", "free", "agree", "decree", "guarantee", "meet", "greet", "feed", "heed", "need", "seek", "seem", "feel", "keep", "weep", "sleep", "creep", "sweep", "leap", "reap", "heap", "eat", "beat", "seat", "treat", "cheat", "heat", "read", "lead", "plead", "bleed", "breed", "speed", "succeed", "exceed", "proceed"):
        return stem
    if stem in silent_e_stems:
        return stem + "e"
    # Doubled final consonant before -ing (e.g. running -> run, letting -> let, plotting -> plot, stopping -> stop, cutting -> cut)
    if len(stem) >= 3 and stem[-1] == stem[-2] and stem[-1] not in "lsz":
        return stem[:-1]
    # Suffixes that always drop silent -e before -ing (-ating -> -ate, -izing -> -ize, -ising -> -ise, -uring -> -ure, -using -> -use, -osing -> -ose, -acing -> -ace, -icing -> -ice, -ucing -> -uce, -iving -> -ive, -oving -> -ove, -aming -> -ame, -oming -> -ome, -uming -> -ume, -aning -> -ane, -ining -> -ine, -oning -> -one, -uning -> -une, -aping -> -ape, -iping -> -ipe, -oping -> -ope, -uping -> -upe, -ading -> -ade, -iding -> -ide, -oding -> -ode, -uding -> -ude, -aging -> -age, -eging -> -ege, -iging -> -ige, -oging -> -oge, -uging -> -uge, -ating -> -ate, -eting -> -ete, -iting -> -ite, -oting -> -ote, -uting -> -ute)
    if re.search(r"(?:at|iz|is|ur|us|os|ac|ic|uc|iv|am|om|um|in|on|un|ap|ip|op|up|ad|id|od|ud|ag|ug|et|it|ot|ut|ir|ar|or)ing$", word):
        # Exclude common non-silent-e verbs
        non_e = {
            "eating", "beating", "cheating", "heating", "seating", "treating", "repeating",
            "entering", "offering", "suffering", "uttering", "scattering", "gathering",
            "whispering", "remembering", "considering", "wandering", "wondering",
            "answering", "murmuring", "conquering", "hovering", "covering", "discovering",
            "recovering", "delivering", "shivering", "quivering", "uttering", "altering",
            "filtering", "watering", "flattering", "shattering", "spattering", "battering",
            "entering", "differing", "hearing", "fearing", "clearing", "wearing", "bearing",
            "tearing", "swearing", "appearing", "disappearing", "nearing", "smearing",
            "visiting", "limiting", "benefiting", "inheriting", "exhibiting", "inhibiting",
            "prohibiting", "depositing", "orbiting", "editing", "crediting", "profiting",
            "waiting", "baiting", "sitting", "hitting", "splitting", "committing",
            "submitting", "permitting", "admitting", "omitting", "emitting", "forgetting",
            "getting", "setting", "letting", "putting", "cutting", "shutting", "rotting",
            "plotting", "spotting", "jotting", "knottting", "opening", "happening",
            "listening", "fastening", "hastening", "loosening", "worsening", "lessening",
            "strengthening", "brightening", "frightening", "darkening", "wakening",
            "awakening", "threatening", "straightening", "lengthening", "widening",
            "softening", "hardening", "quickening", "thickening", "ripening", "sweetening",
            "sharpening", "deepening", "loosening", "freshening", "glistening", "shining",
            "beginning", "winning", "sinning", "spinning", "thinning", "grinning",
            "joining", "coining", "ruining", "staining", "gaining", "raining", "paining",
            "draining", "training", "straining", "obtaining", "containing", "sustaining",
            "retaining", "maintaining", "remaining", "attaining", "restraining", "abstaining",
            "complaining", "explaining", "proclaiming", "exclaiming", "claiming",
            "aiming", "naming", "taming", "blaming", "shaming", "framing", "flaming",
            "focusing", "promising", "rising", "praising", "raising", "crossing",
            "missing", "passing", "blessing", "dressing", "pressing", "guessing",
            "confessing", "witnessing", "possessing", "discussing", "addressing",
            "expressing", "oppressing", "suppressing", "distressing", "progressing",
            "assessing", "amassing", "surpassing", "trespassing", "encompassing",
            "harassing", "embarrassing", "kissing", "hissing", "tossing", "glossing",
            "returning", "turning", "burning", "learning", "earning", "yearning",
            "warning", "mourning", "adorning", "scorning", "concerning", "discerning",
            "governing", "pouring", "devouring", "scouring", "coloring", "honoring",
            "favoring", "laboring", "neighboring", "harboring", "anchoring", "tutoring",
            "ignoring", "imploring", "exploring", "restoring", "adoring", "storing",
            "snoring", "appearing", "cheering", "steering", "jeering", "sneering",
            "peering", "veering", "monitoring", "mentoring", "censoring", "sponsoring",
            "mirroring", "terroring", "uttering", "ordering", "murdering", "bordering",
            "surrendering", "rendering", "hindering", "pondering", "thundering",
            "plundering", "squandering", "wandering", "floundering", "laundering",
            "lingering", "fingering", "angering", "hungering", "lingering",
            "developing", "enveloping", "galloping", "worshiping", "worshipping",
            "gossiping", "camping", "jumping", "pumping", "dumping", "bumping",
            "stamping", "cramping", "grasping", "clasping", "gasping", "lisping",
            "whispering", "helping", "yelping", "keeping", "weeping", "sleeping",
            "creeping", "sweeping", "peeping", "seeping", "steeping", "leaping",
            "reaping", "heaping", "reading", "leading", "feeding", "needing",
            "heeding", "seeding", "weeding", "deeding", "bleeding", "breeding",
            "speeding", "succeeding", "exceeding", "proceeding", "pleading",
            "kneading", "treading", "spreading", "heading", "shedding", "wedding",
            "shredding", "avoiding", "guiding", "providing", "deciding", "dividing",
            "biding", "siding", "riding", "hiding", "sliding", "gliding",
            "striding", "chiding", "abiding", "residing", "confiding", "presiding",
            "coinciding", "colliding", "subsiding", "loading", "goading",
            "flooding", "brooding", "crowding", "beclouding", "shrouding",
            "guarding", "rewarding", "regarding", "discarding", "retarding",
            "bombarding", "hazarding", "upholding", "withholding", "beholding",
            "holding", "folding", "unfolding", "scolding", "molding", "golding",
            "demanding", "commanding", "standing", "understanding", "withstanding",
            "landing", "handing", "branding", "expanding", "bending", "lending",
            "mending", "rending", "sending", "tending", "vending", "blending",
            "spending", "ending", "depending", "defending", "offending", "pretending",
            "extending", "intending", "contending", "attending", "ascending",
            "descending", "transcending", "suspending", "appending", "amending",
            "commending", "recommending", "finding", "binding", "winding", "grinding",
            "minding", "blinding", "reminding", "sounding", "founding", "grounding",
            "rounding", "bounding", "pounding", "wounding", "compounding",
            "confounding", "expounding", "astounding", "resounding", "surrounding",
            "abounding", "rebounding",
        }
        if word in non_e:
            if word in ("shining", "guiding", "providing", "deciding", "dividing", "riding", "hiding", "sliding", "gliding", "striding", "abiding", "residing", "confiding", "presiding", "coinciding", "colliding", "subsiding", "ignoring", "imploring", "exploring", "restoring", "adoring", "storing", "snoring", "promising", "rising"):
                return stem + "e"
            if word in ("getting", "setting", "letting", "putting", "cutting", "shutting", "rotting", "plotting", "spotting", "sitting", "hitting", "splitting", "committing", "submitting", "permitting", "admitting", "omitting", "emitting", "forgetting", "beginning", "winning", "sinning", "spinning", "thinning", "grinning", "worshipping"):
                return stem[:-1]
            return stem
        return stem + "e"
    return stem


def clean_verb_infinitive(gloss, strip_trailing_obj=False, root_meaning_fallback=""):
    """Turn a WBW verb gloss like '(I) seek refuge' or 'they drove you out' or 'looking' into a clean base verb."""
    g = clean_gloss(gloss).lower().strip(" .,;:!?\"'")
    strip_rx = re.compile(
        r"^(?:and|then|so|that|but|or|not|never|truly|surely|verily|indeed|certainly|already|soon|hereafter|henceforth|"
        r"if|when|while|whether|who|whom|whose|which|where|whatever|whoever|whenever|wherever|let|lest|also|even|only|just|still|"
        r"both|there|almost|nearly|progressively|gradually|"
        r"as\s+long\s+as|long\s+as|as\s+much\s+as|allah|god|"
        r"i|we|you|he|she|they|it|those|them|him|her|us|both\s+of\s+you|all\s+of\s+you|my\s+lord|his\s+lord|our\s+lord|your\s+lord|"
        r"do|does|did|don't|didn't|won't|will|shall|would|should|may|might|can|could|must|"
        r"has|have|had|be|is|are|was|were|am|being|been|to)[,]?\s+"
    )
    for _ in range(10):
        nxt = strip_rx.sub("", g)
        if nxt == g:
            break
        g = nxt
    g = g.strip(" ,")

    # Handle specific awkward WBW phrasings before stripping pronouns
    idiom_map = {
        "voluntarily does": "do voluntarily",
        "stain has covered": "cover over",
        "deluded are they": "delude",
        "your turn comes": "retaliate in kind",
        "turn comes": "retaliate in kind",
        "backup each other": "back each other up",
        "back up each other": "back each other up",
        "call is made": "call out",
        "called is made": "call out",
        "evil is": "be evil",
        "great is": "be great",
        "blessed is": "be blessed",
        "bless is": "be blessed",
        "wretched is": "be wretched",
        "excellent is": "be excellent",
        "gone from": "escape from",
        "have gone from": "escape from",
        "gone": "be gone",
        "have gone": "go",
        "there came": "strike suddenly",
        "came": "come",
        "almost": "be about to",
        "does": "do",
        "did": "do",
        "beware of": "be wary of",
        "beware": "be wary",
        "without": "be self-sufficient",
        "do without": "be self-sufficient",
        "able": "be able",
        "certain": "be certain",
        "hopeful": "hope",
        "enemy": "show hostility",
        "enemies": "show hostility",
        "lawful": "be lawful",
        "wrath": "be angry",
        "stern": "be stern",
        "jew": "be Jewish",
        "jews": "be Jewish",
        "mercy upon": "show mercy to",
        "have mercy upon": "show mercy to",
        "conscious of": "heed",
        "power": "have power",
        "have power": "have power",
        "progressively lead": "lead on gradually",
        "away with": "take away",
        "away": "go away",
        "astray": "go astray",
        "hidden": "be hidden",
        "known": "know",
        "thrown": "throw",
        "cursed be": "be cursed",
        "curs be": "be cursed",
        "patient": "be patient",
        "stingy": "be stingy",
        "afraid": "be afraid",
        "hypocrite": "act hypocritically",
        "hypocrites": "act hypocritically",
        "do evil": "do evil",
        "evil": "do evil",
        "come time": "come",
        "tired": "grow weary",
        "erred": "err",
    }
    g_no_obj = re.sub(r"\s+\b(?:them|him|her|it|you|me|us)\b$", "", g).strip()
    if g in idiom_map:
        return idiom_map[g]
    if g_no_obj in idiom_map:
        return idiom_map[g_no_obj]
    if re.match(r"^can\s+do\s+without(?:\s+(?:them|him|her|us|you))?$", g):
        return "be self-sufficient"
    if re.match(r"^both\s+turn\b", g):
        return "turn in repentance"
    if re.match(r"^both\s+betray(?:ed)?\b", g):
        return "betray"
    if re.match(r"^(?:his|their|its|your|my|our)?\s*account\s+will\s+be\s+taken$", g):
        return "call to account"
    if re.match(r"^(?:their|his|your)\s+necks?\s+will\s+be\s+encircled$", g):
        return "encircle"
    if re.match(r"^gives?\s+(?:them|you|him|her|us|me)?\s*security$", g):
        return "grant security"
    if re.match(r"^ransome?d?$", g):
        return "ransom"
    if re.match(r"^progressively\s+lead\b", g):
        return "lead on gradually"
    if re.match(r"^be\s+conscious\s+of\b", g) or g == "conscious":
        return "heed"
    m_inv = re.match(r"^([a-z]+)\s+(?:is|are|was|were)\s+(?:he|she|they|it)$", g)
    if m_inv:
        adj = m_inv.group(1)
        if adj in ("ungrateful", "high", "sufficient", "wretched", "excellent", "great", "exalted", "blessed", "evil", "certain", "able", "stern", "hidden", "lawful"):
            return f"be {adj}"
        return adj
    # Topicalized object clauses like "crimes you commit", "sins we committed", "response you received"
    m_top = re.match(r"^[a-z]+\s+(?:you|we|they|i|he|she)\s+(?:were\s+)?([a-z]+)$", g)
    if m_top:
        g = m_top.group(1)

    if strip_trailing_obj and g:
        g = re.sub(r"\b(?:both of them|both of you|all of them|all of you|them|him|her|it|you|me|us)\b", " ", g)
        g = re.sub(r"\s+", " ", g).strip()
    # Strip trailing subject/object pronouns from inverted/optative clauses ("perish he", "think they", "distresses you")
    g = re.sub(r"\s+\b(?:he|she|they|we|you|him|her|them|it|us|me)\b$", "", g).strip()
    g = re.sub(r"^both\s+", "", g).strip()
    # Relocate leading -ly adverbs after the verb (e.g. "privately consult" -> "consult privately")
    m_adv = re.match(r"^([a-z]{3,}ly)\s+([a-z].*)$", g)
    if m_adv and m_adv.group(1) not in ("supply", "apply", "reply", "multiply", "comply", "rely", "imply", "fly", "only", "ally"):
        adv_words = m_adv.group(2).split()
        g = " ".join([adv_words[0], m_adv.group(1)] + adv_words[1:])
    # Normalize reflexive pronouns so 3MS rows read naturally ("he defended oneself")
    g = re.sub(r"\b(?:yourselves|ourselves|themselves|yourself|myself)\b", "oneself", g)

    if not g or g.split()[0] in BAD_INFINITIVE_HEADS or re.search(r"\b(?:you|we|they|he|she)\b", g):
        if root_meaning_fallback:
            rm = re.sub(r"\([^)]*\)", "", root_meaning_fallback.split(";")[0].split(",")[0]).strip().lower()
            if rm.startswith("to "):
                return rm[3:].strip() or "do"
            if rm:
                fb = rm.split()[0] if len(rm.split()) == 1 else rm
                if len(fb.split()) == 1 and fb.endswith("ing") and len(fb) > 4:
                    fb = _degerund_en(fb)
                return fb
        return "be" if "not" in (gloss or "").lower() else "do"

    if g in idiom_map:
        return idiom_map[g]

    words = g.split()
    first = words[0].strip(" ,")
    if first in ("blessed", "wretched", "exalted", "lawful", "certain", "able", "stern", "hidden", "cursed", "patient", "stingy", "afraid"):
        words[0] = first
        return "be " + " ".join(words)
    if len(first) > 3 and first.endswith("s") and first not in KEEP_FINAL_S and not first.endswith("ss"):
        if first.endswith("ies") and len(first) > 4:
            first = first[:-3] + "y"
        elif first.endswith(("ches", "shes", "xes", "zes", "oes", "sses")):
            first = first[:-2]
        else:
            first = first[:-1]
    rev_irreg = {v: k for k, v in IRREG_PAST.items() if k != "be" and v != k}
    rev_pp = {v: k for k, v in IRREG_PARTICIPLE.items() if k != "be" and v != k}
    if first in rev_irreg:
        first = rev_irreg[first]
    elif first in rev_pp:
        first = rev_pp[first]
    elif first in ("lied", "died", "tied", "vied"):
        first = first[:-1]
    elif first in ("decreed", "agreed", "freed", "guaranteed"):
        first = first[:-1]
    elif first == "erred":
        first = "err"
    elif first.endswith("ing") and len(first) > 4:
        first = _degerund_en(first)
    elif len(first) > 4 and first.endswith("ied"):
        first = first[:-3] + "y"
    elif len(first) > 4 and first.endswith("ed") and not first.endswith(("eed", "ied")):
        silent_e_ed = {
            "believ", "divorc", "recompens", "avail", "despair", "inclin",
            "tir", "swerv", "predestin", "releas", "increas", "decreas", "ceas",
            "crumbl", "stumbl", "trembl", "prescrib", "describ", "inscrib", "ascrib",
            "preced", "conced", "reced", "interced", "blaz", "gaz", "amaz", "graz",
            "receiv", "deceiv", "achiev", "forgiv", "griev", "striv",
            "caus", "prais", "rais", "pleas", "amus", "disgrac", "disput",
            "dispers", "convers", "disclos", "reduc", "produc", "seduc",
            "introduc", "induc", "deduc", "advanc", "balanc", "forc", "notic",
            "rejoic", "denounc", "announc", "pronounc", "silenc", "commenc",
            "convinc", "enabl", "humbl", "assembl", "resembl", "troubl", "doubl",
            "settl", "battl", "handl", "kindl", "dazzl", "trampl", "mingl",
            "engag", "enrag", "manag", "damag", "discourag", "encourag",
            "imagin", "examin", "determin", "combin", "defin", "refin", "confin",
            "declin", "reclin", "shin", "aton", "postpon", "ignor", "explor",
            "implor", "restor", "ador", "assur", "ensur", "secur", "endur",
            "incur", "injur", "measur", "treasur", "pressur", "captur", "tortur",
            "nurtur", "prepar", "compar", "declar", "shar", "spar", "car", "dar",
            "argu", "continu", "pursu", "rescu", "valu", "issu", "subdu",
            "observ", "serv", "deserv", "preserv", "reserv", "carv", "starv",
            "perceiv", "conceiv", "surviv", "reviv", "deriv", "depriv", "arriv",
            "thriv", "escap", "shap", "hop", "wip", "rac", "plac", "replac",
            "embrac", "fac", "trac", "creat", "hat", "relat", "separat",
            "celebrat", "hesitat", "meditat", "decid", "provid", "divid", "guid",
            "abid", "resid", "judg", "chang", "challeng", "arrang", "enlarg",
            "emerg", "submerg", "exchang", "aveng", "acknowledg", "pledg", "charg",
            "urg", "purg", "clos", "us", "abus", "accus", "excus", "refus",
            "confus", "oppos", "propos", "compos", "expos", "suppos", "impos",
            "dispos", "promis", "practis", "recogniz", "realiz", "despis",
            "recit", "invit", "incit", "excit", "ignit", "unit", "tast", "wast",
            "hast", "liv", "lov", "mov", "sav", "prov", "approv", "remov",
            "desir", "inquir", "expir", "retir", "inspir", "rule", "rul", "smil",
            "exil", "reconcil", "compil", "welcom", "consum", "assum", "presum",
            "resum", "blam", "nam", "fram", "sham", "tam", "tim", "evok", "invok",
            "provok", "revok", "chok", "smok", "awak", "bak", "quak", "wak",
            "overtak", "undertak", "forsak",
        }
        cand = first[:-2]
        if cand in silent_e_ed:
            first = cand + "e"
        elif cand.endswith(("at", "iz", "is", "ur", "ul", "ac", "ic", "uc", "ag", "ig", "ug", "od", "ud", "id", "ov", "iv", "am", "om", "um", "on", "un", "ap", "ip", "op", "up")) and cand not in (
            "occur", "prefer", "refer", "confer", "transfer", "visit", "limit",
            "defeat", "repeat", "treat", "retreat", "eat", "beat", "cheat", "heat", "seat",
            "benefit", "inherit", "exhibit", "inhibit", "prohibit", "deposit",
            "orbit", "edit", "credit", "profit", "deliver", "discover", "cover",
            "recover", "develop", "envelop", "consider", "wander", "wonder",
            "answer", "gather", "scatter", "suffer", "offer", "enter", "alter",
            "utter", "appear", "disappear", "despair", "impair", "repair",
            "avail", "prevail", "fail", "mail", "sail", "tail", "wail", "bewail",
            "rebel", "cancel", "travel", "quarrel", "counsel", "compel", "expel",
            "repel", "excel", "propel", "dispel", "worship", "equip", "favor",
            "honor", "labor", "harbor", "anchor", "monitor", "mirror", "terror",
            "poison", "prison", "reason", "season", "pardon", "beckon", "reckon",
            "listen", "hasten", "fasten", "lessen", "worsen", "loosen", "open",
            "happen", "ripen", "deepen", "sharpen", "weaken", "awaken", "waken",
            "threaten", "straighten", "strengthen", "brighten", "frighten",
            "darken", "soften", "harden", "quicken", "thicken", "sweeten",
            "abandon", "summon", "contain", "retain", "sustain", "maintain",
            "obtain", "remain", "attain", "restrain", "abstain", "complain",
            "explain", "proclaim", "exclaim", "claim", "train", "strain", "drain",
            "rain", "pain", "gain", "stain", "join", "coin", "ruin", "return",
            "turn", "burn", "learn", "earn", "yearn", "warn", "mourn", "adorn",
            "scorn", "concern", "discern", "govern", "pour", "devour", "scour",
        ):
            first = cand + "e"
        elif len(cand) >= 3 and cand[-1] == cand[-2] and cand[-1] not in "aeioulz" and not cand.endswith("ss"):
            first = cand[:-1]
        elif cand.endswith("ll") and cand not in ("call", "fall", "kill", "fill", "will", "tell", "sell", "roll", "pull", "yell", "dwell", "swell", "spell", "smell", "stroll", "scroll", "enroll", "install", "recall", "fulfill", "distill", "beffall", "thrill", "chill", "drill", "grill", "spill", "still", "null", "lull", "cull", "bull"):
            first = cand[:-1]
        else:
            first = cand
    if first in ("bewar",):
        first = "beware"
    if first == "ransome":
        first = "ransom"
    if first == "despaire":
        first = "despair"
    if first == "availe":
        first = "avail"
    if first == "appeare":
        first = "appear"
    if first == "exhibite":
        first = "exhibit"
    if first == "recompens":
        first = "recompense"
    if first == "divorc":
        first = "divorce"
    if first == "inclin":
        first = "incline"
    if first == "believ":
        first = "believe"
    words[0] = first
    return " ".join(words)


def to_past_participle_en(base_verb):
    words = base_verb.split()
    if not words:
        return "acted"
    v = words[0]
    if v in IRREG_PARTICIPLE:
        pp = IRREG_PARTICIPLE[v]
    else:
        pp = to_past_en(v)
    words[0] = pp
    return " ".join(words)


def to_past_en(base_verb):
    words = base_verb.split()
    if not words:
        return "acted"
    v = words[0]
    if v in IRREG_PAST:
        past = IRREG_PAST[v]
    elif v.endswith("eed"):
        past = v + "ed"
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


def _form_viii_prefix(f1):
    """Assimilate Form VIII infixed ت according to classical Arabic phonology."""
    if f1 in ("و", "ي", "أ"):
        return "تَّ"  # اتَّقَى، اتَّصَلَ، اتَّخَذَ
    if f1 in ("ص", "ض", "ط", "ظ"):
        return f"{f1}َّ" if f1 == "ط" else f"{f1}ْطَ"  # اصْطَفَى، اضْطَرَّ، اطَّلَعَ
    if f1 in ("د", "ذ", "ز"):
        return "دَّ" if f1 in ("د", "ذ") else "زْدَ"  # ازْدَادَ، ادَّكَرَ
    return f"{f1}ْتَ"


def _merge_hamza_Cluster(ar):
    """Normalize impossible Arabic hamza sequences into standard classical orthography."""
    # Initial / contraction clusters
    ar = ar.replace("أَأْ", "آ").replace("أَا", "آ").replace("إِأْ", "إِي").replace("أُأْ", "أُو")
    ar = ar.replace("اآ", "آ")
    # Medial hamza carrying kasra or following kasra -> seat on yāʾ (ئ)
    ar = ar.replace("ِأْ", "ِئْ").replace("ِأَ", "ِئَ").replace("ِأُ", "ِئُ").replace("ِأِ", "ِئِ")
    ar = ar.replace("اأِ", "ائِ").replace("ُأِ", "ُئِ").replace("وؤِ", "وئِ").replace("وأِ", "وئِ").replace("َأِ", "َئِ")
    # Hamza after long alif (ا): on line for fatha/sukūn/tanwīn-kasra/final, on wāw for ḍamma
    ar = ar.replace("اأٍ", "اءٍ").replace("اأُ", "اؤُ").replace("اأَ", "اءَ").replace("اأْ", "اءْ")
    ar = re.sub(r"اأ([ِْ]?)$", r"اء\1", ar)
    # Medial hamza after ḍamma -> seat on wāw (ؤ)
    ar = ar.replace("ُأَ", "ُؤَ").replace("ُأُ", "ُؤُ")
    ar = re.sub(r"(?<!^)ُأْ", "ُؤْ", ar)
    # Medial hamza after long yāʾ (ي) before vowel -> seat on yāʾ (ئ): يَجِيءُونَ -> يَجِيئُونَ
    ar = ar.replace("يءُو", "يئُو").replace("يءِي", "يئِي").replace("يءَ", "يئَ")
    return ar


def derive_past_3ms(r, form_roman):
    if len(r) == 4:
        f1, f2, f3, f4 = r
        return f"{f1}َ{f2}ْ{f3}َ{f4}َ"
    f1, f2, f3 = (r + ["", "", ""])[:3]
    is_defective = f3 in ("و", "ي")
    is_hollow = (f2 in ("و", "ي")) and not is_defective
    is_doubled = bool(f2 and f2 == f3) and not is_defective
    if form_roman == "II":
        out = f"{f1}َ{f2}َّى" if is_defective else f"{f1}َ{f2}َّ{f3}َ"
    elif form_roman == "III":
        if is_doubled:
            out = f"{f1}َا{f2}َّ"
        elif is_defective:
            out = f"{f1}َا{f2}َى"
        else:
            out = f"{f1}َا{f2}َ{f3}َ"
    elif form_roman == "IV":
        if is_hollow:
            out = f"أَ{f1}َا{'ءَ' if f3 == 'أ' else f3 + 'َ'}"
        elif is_doubled:
            out = f"أَ{f1}َ{f2}َّ"
        elif is_defective:
            out = f"أَ{f1}ْ{f2}َا" if f2 == "ي" else f"أَ{f1}ْ{f2}َى"
        else:
            out = f"أَ{f1}ْ{f2}َ{f3}َ"
    elif form_roman == "V":
        out = f"تَ{f1}َ{f2}َّى" if is_defective else f"تَ{f1}َ{f2}َّ{f3}َ"
    elif form_roman == "VI":
        if is_doubled:
            out = f"تَ{f1}َا{f2}َّ"
        elif is_defective:
            out = f"تَ{f1}َا{f2}َى"
        else:
            out = f"تَ{f1}َا{f2}َ{f3}َ"
    elif form_roman == "VII":
        if is_hollow:
            out = f"اِن{f1}َا{f3}َ"
        elif is_doubled:
            out = f"اِن{f1}َ{f2}َّ"
        elif is_defective:
            out = f"اِن{f1}َ{f2}َى"
        else:
            out = f"اِن{f1}َ{f2}َ{f3}َ"
    elif form_roman == "VIII":
        p8 = _form_viii_prefix(f1 if (f1 != "أ" or "".join(r) == "أخذ") else "ء").replace("ءْتَ", "ئْتَ")
        if is_hollow:
            out = f"اِ{p8[:-1]}َا{f3}َ"
        elif is_doubled:
            out = f"اِ{p8}{f2}َّ"
        elif is_defective:
            out = f"اِ{p8}{f2}َى"
        else:
            out = f"اِ{p8}{f2}َ{f3}َ"
    elif form_roman == "X":
        if is_hollow:
            out = f"اِسْتَ{f1}َا{'ءَ' if f3 == 'أ' else f3 + 'َ'}"
        elif is_doubled:
            out = f"اِسْتَ{f1}َ{f2}َّ"
        elif is_defective:
            out = f"اِسْتَ{f1}ْ{f2}َا" if f2 == "ي" else f"اِسْتَ{f1}ْ{f2}َى"
        else:
            out = f"اِسْتَ{f1}ْ{f2}َ{f3}َ"
    else:
        if is_hollow:
            out = f"{f1}َا{'ءَ' if f3 == 'أ' else f3 + 'َ'}"
        elif is_doubled:
            out = f"{f1}َ{f2}َّ"
        elif f3 == "و":
            out = f"{f1}َ{f2}َا"
        elif f3 == "ي":
            out = f"{f1}َ{f2}ِيَ" if f2 == "ي" else f"{f1}َ{f2}َى"
        else:
            out = f"{f1}َ{f2}َ{f3}َ"
    return _merge_hamza_Cluster(out)


def is_malformed_past_lemma(lemma, r, form_roman):
    if not lemma:
        return True
    first_root = r[0] if r else ""
    last_root = r[-1] if r else ""
    if lemma[0] == "ي" and first_root != "ي":
        return True
    if form_roman not in ("V", "VI") and lemma[0] == "ت" and first_root != "ت":
        return True
    if (lemma.endswith("تْ") or lemma.endswith("تَ") or lemma.endswith("تِ")) and last_root != "ت":
        return True
    if lemma.startswith("نَ") and first_root != "ن":
        return True
    if lemma.endswith(("ْ", "ُ")):
        return True
    # Reject unvoweled past lemmas ending in a bare consonant (e.g. أَعْلَن, أَسْكَن, تَدْرِي)
    if not re.search(r"[َٰىاّ]$", lemma):
        return True
    # Reject passive 3ms lemmas like أُوذِيَ, أُدْخِلَ, حُمِّلَ, أُفِكَ, قُطِعَ, بُشِّرَ, ازْدُجِرَ
    if re.search(r"^[ءأإا]ُ", lemma):
        return True
    if re.search(r"^[^أإآا]ُ.*(?:ِّ|ِ[^َُِ]+َ|ِيَ)$", lemma):
        return True
    if re.search(r"^ا.+ُ[^َُِ]+ِ", lemma):
        return True
    if form_roman != "I" and len(strip_marks(lemma)) < 3:
        return True
    if len(r) == 3 and r[2] in ("و", "ي") and form_roman in ("II", "III", "IV", "V", "VI", "VII", "VIII", "X") and lemma.endswith("َّ"):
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
    r_str = "".join(r)
    is_defective = f3 in ("و", "ي")
    is_hollow = (f2 in ("و", "ي")) and not is_defective
    is_doubled = bool(f2 and f2 == f3) and not is_defective
    f3_kasra = "ئ" if f3 == "أ" else f3

    def finalize(parts):
        return tuple(_merge_hamza_Cluster(p) for p in parts)

    if form_roman == "II":
        if is_defective:
            return finalize((f"يُ{f1}َ{f2}ِّي", f"{f1}َ{f2}ِّ", f"تَ{f1}ْ{f2}ِيَة", f"مُ{f1}َ{f2}ٍّ", f"{f1}ُ{f2}ِّيَ", f"يُ{f1}َ{f2}َّى"))
        if f3 == "أ":
            return finalize((f"يُ{f1}َ{f2}ِّئُ", f"{f1}َ{f2}ِّئْ", f"تَ{f1}ْ{f2}ِئَة", f"مُ{f1}َ{f2}ِّئ", f"{f1}ُ{f2}ِّئَ", f"يُ{f1}َ{f2}َّأُ"))
        return finalize((f"يُ{f1}َ{f2}ِّ{f3}ُ", f"{f1}َ{f2}ِّ{f3}ْ", f"تَ{f1}ْ{f2}ِي{f3}", f"مُ{f1}َ{f2}ِّ{f3}", f"{f1}ُ{f2}ِّ{f3}َ", f"يُ{f1}َ{f2}َّ{f3}ُ"))

    if form_roman == "III":
        f1_u = "ؤ" if f1 == "أ" else f1
        if is_defective:
            return finalize((f"يُ{f1_u}َا{f2}ِي", f"{f1}َا{f2}ِ", f"مُ{f1_u}َا{f2}َاة", f"مُ{f1_u}َا{f2}ٍ", f"{f1}ُو{f2}ِيَ", f"يُ{f1_u}َا{f2}َى"))
        if is_doubled:
            return finalize((f"يُ{f1_u}َا{f2}ُّ", f"{f1}َا{f2}َّ", f"مُ{f1_u}َا{f2}َّة", f"مُ{f1_u}َا{f2}ّ", f"{f1}ُو{f2}َّ", f"يُ{f1_u}َا{f2}ُّ"))
        return finalize((f"يُ{f1_u}َا{f2}ِ{f3_kasra}ُ", f"{f1}َا{f2}ِ{f3_kasra}ْ", f"مُ{f1_u}َا{f2}َ{f3}َة", f"مُ{f1_u}َا{f2}ِ{f3_kasra}", f"{f1}ُو{f2}ِ{f3}َ", f"يُ{f1_u}َا{f2}َ{f3}ُ"))

    if form_roman == "IV":
        f1_suk = "ؤْ" if f1 == "أ" else ("و" if f1 == "و" else f"{f1}ْ")
        f1_cmd = "آ" if f1 == "أ" else f"أَ{f1}ْ"
        f1_mas = "إِي" if f1 in ("أ", "و") else f"إِ{f1}ْ"
        if is_hollow:
            end_u = "ءُ" if f3 == "أ" else f"{f3}ُ"
            end_suk = "ئْ" if f3 == "أ" else f"{f3}ْ"
            end_a = "ءَة" if f3 == "أ" else f"{f3}َة"
            end_d = "ء" if f3 == "أ" else f3
            return finalize((f"يُ{f1}ِي{end_u}", f"أَ{f1}ِ{end_suk}", f"إِ{f1}َا{end_a}", f"مُ{f1}ِي{end_d}", f"أُ{f1}ِيمَ" if f3 == "م" else f"أُ{f1}ِي{end_d}َ", f"يُ{f1}َا{end_u}"))
        if is_doubled:
            return finalize((f"يُ{f1}ِ{f2}ُّ", f"أَ{f1}ِ{f2}َّ", f"{f1_mas}{f2}َا{f3}", f"مُ{f1}ِ{f2}ّ", f"أُ{f1}ِ{f2}َّ", f"يُ{f1}َ{f2}ُّ"))
        if is_defective:
            return finalize((f"يُ{f1_suk}{f2}ِي", f"{f1_cmd}{f2}ِ", f"{f1_mas}{f2}َاء", f"مُ{f1_suk}{f2}ٍ", f"أُو{f2}ِيَ" if f1 in ("أ", "و") else f"أُ{f1}ْ{f2}ِيَ", f"يُ{f1_suk}{f2}َى"))
        return finalize((f"يُ{f1_suk}{f2}ِ{f3_kasra}ُ", f"{f1_cmd}{f2}ِ{f3_kasra}ْ", f"{f1_mas}{f2}َا{f3}", f"مُ{f1_suk}{f2}ِ{f3_kasra}", f"أُو{f2}ِ{f3}َ" if f1 in ("أ", "و") else f"أُ{f1}ْ{f2}ِ{f3}َ", f"يُ{f1_suk}{f2}َ{f3}ُ"))

    if form_roman == "V":
        if is_defective:
            return finalize((f"يَتَ{f1}َ{f2}َّى", f"تَ{f1}َ{f2}َّ", f"تَ{f1}َ{f2}ٍّ", f"مُتَ{f1}َ{f2}ٍّ", f"تُ{f1}ُ{f2}ِّيَ", f"يُتَ{f1}َ{f2}َّى"))
        return finalize((f"يَتَ{f1}َ{f2}َّ{f3}ُ", f"تَ{f1}َ{f2}َّ{f3}ْ", f"تَ{f1}َ{f2}ُّ{f3}", f"مُتَ{f1}َ{f2}ِّ{f3_kasra}", f"تُ{f1}ُ{f2}ِّ{f3}َ", f"يُتَ{f1}َ{f2}َّ{f3}ُ"))

    if form_roman == "VI":
        if is_defective:
            return finalize((f"يَتَ{f1}َا{f2}َى", f"تَ{f1}َا{f2}َ", f"تَ{f1}َا{f2}ٍ", f"مُتَ{f1}َا{f2}ٍ", f"تُ{f1}ُو{f2}ِيَ", f"يُتَ{f1}َا{f2}َى"))
        if is_doubled:
            return finalize((f"يَتَ{f1}َا{f2}ُّ", f"تَ{f1}َا{f2}َّ", f"تَ{f1}َا{f2}ّ", f"مُتَ{f1}َا{f2}ّ", f"تُ{f1}ُو{f2}َّ", f"يُتَ{f1}َا{f2}ُّ"))
        return finalize((f"يَتَ{f1}َا{f2}َ{f3}ُ", f"تَ{f1}َا{f2}َ{f3}ْ", f"تَ{f1}َا{f2}ُ{f3}", f"مُتَ{f1}َا{f2}ِ{f3_kasra}", f"تُ{f1}ُو{f2}ِ{f3}َ", f"يُتَ{f1}َا{f2}َ{f3}ُ"))

    if form_roman == "VII":
        if is_hollow:
            return finalize((f"يَن{f1}َا{f3}ُ", f"اِن{f1}َ{f3}ْ", f"اِن{f1}ِيَا{f3}", f"مُن{f1}َا{f3}", f"أُن{f1}ِي{f3}َ", f"يُن{f1}َا{f3}ُ"))
        if is_doubled:
            return finalize((f"يَن{f1}َ{f2}ُّ", f"اِن{f1}َ{f2}َّ", f"اِن{f1}ِ{f2}َا{f3}", f"مُن{f1}َ{f2}ّ", f"أُن{f1}ُ{f2}َّ", f"يُن{f1}َ{f2}ُّ"))
        if is_defective:
            return finalize((f"يَن{f1}َ{f2}ِي", f"اِن{f1}َ{f2}ِ", f"اِن{f1}ِ{f2}َاء", f"مُن{f1}َ{f2}ٍ", f"أُن{f1}ُ{f2}ِيَ", f"يُن{f1}َ{f2}َى"))
        return finalize((f"يَن{f1}َ{f2}ِ{f3_kasra}ُ", f"اِن{f1}َ{f2}ِ{f3_kasra}ْ", f"اِن{f1}ِ{f2}َا{f3}", f"مُن{f1}َ{f2}ِ{f3_kasra}", f"أُن{f1}ُ{f2}ِ{f3}َ", f"يُن{f1}َ{f2}َ{f3}ُ"))

    if form_roman == "VIII":
        p8 = _form_viii_prefix(f1 if (f1 != "أ" or r_str == "أخذ") else "ء")
        p8_pres = p8.replace("ءْتَ", "أْتَ")
        p8_cmd = p8.replace("ءْتَ", "ئْتَ")
        p8_mas = p8_cmd[:-1] + "ِ"
        p8_part = p8.replace("ءْتَ", "ؤْتَ")
        p8_ppass = p8_part[:-1] + "ُ"
        if is_hollow:
            return finalize((f"يَ{p8_pres[:-1]}َا{f3}ُ", f"اِ{p8_cmd[:-1]}َ{f3}ْ", f"اِ{p8_mas}ِيَا{f3}", f"مُ{p8_part[:-1]}َا{f3}", f"أُ{p8_ppass[:-1]}ِي{f3}َ", f"يُ{p8_part[:-1]}َا{f3}ُ"))
        if is_doubled:
            return finalize((f"يَ{p8_pres}{f2}ُّ", f"اِ{p8_cmd}{f2}َّ", f"اِ{p8_mas}{f2}َا{f3}", f"مُ{p8_part}{f2}ّ", f"أُ{p8_ppass}{f2}َّ", f"يُ{p8_part}{f2}ُّ"))
        if is_defective:
            return finalize((f"يَ{p8_pres}{f2}ِي", f"اِ{p8_cmd}{f2}ِ", f"اِ{p8_mas}{f2}َاء", f"مُ{p8_part}{f2}ٍ", f"أُ{p8_ppass}{f2}ِيَ", f"يُ{p8_part}{f2}َى"))
        return finalize((f"يَ{p8_pres}{f2}ِ{f3_kasra}ُ", f"اِ{p8_cmd}{f2}ِ{f3_kasra}ْ", f"اِ{p8_mas}{f2}َا{f3}", f"مُ{p8_part}{f2}ِ{f3_kasra}", f"أُ{p8_ppass}{f2}ِ{f3}َ", f"يُ{p8_part}{f2}َ{f3}ُ"))

    if form_roman == "X":
        if is_hollow:
            end_u = "ءُ" if f3 == "أ" else f"{f3}ُ"
            end_suk = "ئْ" if f3 == "أ" else f"{f3}ْ"
            end_a = "ءَة" if f3 == "أ" else f"{f3}َة"
            end_d = "ء" if f3 == "أ" else f3
            return finalize((f"يَسْتَ{f1}ِي{end_u}", f"اِسْتَ{f1}ِ{end_suk}", f"اِسْتِ{f1}َا{end_a}", f"مُسْتَ{f1}ِي{end_d}", f"أُسْتُ{f1}ِي{end_d}َ", f"يُسْتَ{f1}َا{end_u}"))
        if is_doubled:
            return finalize((f"يَسْتَ{f1}ِ{f2}ُّ", f"اِسْتَ{f1}ِ{f2}َّ", f"اِسْتِ{f1}ْ{f2}َا{f3}", f"مُسْتَ{f1}ِ{f2}ّ", f"أُسْتُ{f1}ِ{f2}َّ", f"يُسْتَ{f1}َ{f2}ُّ"))
        if is_defective:
            return finalize((f"يَسْتَ{f1}ْ{f2}ِي", f"اِسْتَ{f1}ْ{f2}ِ", f"اِسْتِ{f1}ْ{f2}َاء", f"مُسْتَ{f1}ْ{f2}ٍ", f"أُسْتُ{f1}ْ{f2}ِيَ", f"يُسْتَ{f1}ْ{f2}َى"))
        return finalize((f"يَسْتَ{f1}ْ{f2}ِ{f3_kasra}ُ", f"اِسْتَ{f1}ْ{f2}ِ{f3_kasra}ْ", f"اِسْتِ{f1}ْ{f2}َا{f3}", f"مُسْتَ{f1}ْ{f2}ِ{f3_kasra}", f"أُسْتُ{f1}ْ{f2}ِ{f3}َ", f"يُسْتَ{f1}ْ{f2}َ{f3}ُ"))

    # Form I
    if r_str == "حيي":
        return ("يَحْيَا", "اِحْيَ", "حَيَاة", "حَيّ", "حُيِيَ", "يُحْيَا")
    doer_f1 = "آ" if f1 == "أ" else f"{f1}َا"
    if f2 == "و":
        end_d = "ء" if f3 == "أ" else f3
        return finalize((f"يَ{f1}ُو{end_d}ُ", f"{f1}ُ{end_d}ْ", f"{f1}َوْ{end_d}", f"{doer_f1}ئِ{end_d}", f"{f1}ِي{end_d}َ", f"يُ{f1}َا{end_d}ُ"))
    if f2 == "ي":
        if f3 == "أ":
            return finalize((f"يَ{f1}ِيءُ", f"{f1}ِئْ", f"{f1}َيْء", f"{doer_f1}ءٍ", f"{f1}ِيءَ", f"يُ{f1}َاءُ"))
        return finalize((f"يَ{f1}ِي{f3}ُ", f"{f1}ِ{f3}ْ", f"{f1}َيْ{f3}", f"{doer_f1}ئِ{f3}", f"{f1}ِي{f3}َ", f"يُ{f1}َا{f3}ُ"))
    if is_doubled:
        return finalize((f"يَ{f1}ُ{f2}ُّ", f"{f1}ُ{f2}َّ", f"{f1}َ{f2}ّ", f"{doer_f1}{f2}ّ", f"{f1}ُ{f2}َّ", f"يُ{f1}َ{f2}ُّ"))
    if f3 == "و":
        cmd = f"اُ{f1}ْ{f2}ُ" if f1 != "أ" else f"اُؤْ{f2}ُ"
        return finalize((f"يَ{f1}ْ{f2}ُو", cmd, f"{f1}َ{f2}ْو", f"{doer_f1}{f2}ٍ", f"{f1}ُ{f2}ِيَ", f"يُ{f1}ْ{f2}َىٰ"))
    if f3 == "ي":
        cmd = "اِئْتِ" if r_str == "أتي" else ("رَ" if r_str == "رأي" else (f"{f2}ِ" if f1 == "و" else (f"اِئْ{f2}ِ" if f1 == "أ" else f"اِ{f1}ْ{f2}ِ")))
        pres = f"يَ{f2}ِي" if f1 == "و" else ("يَرَىٰ" if r_str == "رأي" else f"يَ{f1}ْ{f2}ِي")
        return finalize((pres, cmd, f"{f1}َ{f2}ْي", f"{doer_f1}{f2}ٍ", f"{f1}ُ{f2}ِيَ", f"يُ{f1}ْ{f2}َىٰ"))
    if f1 == "و":
        return finalize((f"يَ{f2}ِ{f3_kasra}ُ", f"{f2}ِ{f3_kasra}ْ", f"وَ{f2}ْ{f3}", f"وَا{f2}ِ{f3_kasra}", f"وُ{f2}ِ{f3}َ", f"يُو{f2}َ{f3}ُ"))
    if r_str in ("أخذ", "أكل", "أمر"):
        cmd = {"أخذ": "خُذْ", "أكل": "كُلْ", "أمر": "مُرْ"}[r_str]
        return finalize((f"يَأْ{f2}ُ{f3}ُ", cmd, f"أَ{f2}ْ{f3}", f"آ{f2}ِ{f3}", f"أُ{f2}ِ{f3}َ", f"يُؤْ{f2}َ{f3}ُ"))
    if f1 == "أ":
        return finalize((f"يَأْ{f2}َ{f3}ُ", f"اِئْ{f2}َ{f3}ْ", f"أَ{f2}ْ{f3}", f"آ{f2}ِ{f3_kasra}", f"أُ{f2}ِ{f3}َ", f"يُؤْ{f2}َ{f3}ُ"))
    if f3 == "أ":
        return finalize((f"يَ{f1}ْ{f2}َأُ", f"اِ{f1}ْ{f2}َأْ", f"{f1}َ{f2}ْء", f"{doer_f1}{f2}ِئ", f"{f1}ُ{f2}ِئَ", f"يُ{f1}ْ{f2}َأُ"))
    return finalize((f"يَ{f1}ْ{f2}ُ{f3}ُ", f"اُ{f1}ْ{f2}ُ{f3}ْ", f"{f1}َ{f2}ْ{f3}", f"{doer_f1}{f2}ِ{f3}", f"{f1}ُ{f2}ِ{f3}َ", f"يُ{f1}ْ{f2}َ{f3}ُ"))


def tag_conjugation_in_ayah(ct, person_code, tense_en, voice_en):
    p_map = {
        "3MS": "هُوَ", "3MD": "هُوَ", "3FD": "هِيَ", "3FS": "هِيَ", "3MP": "هُمْ", "3FP": "هُنَّ",
        "2MS": "أَنتَ", "2MD": "أَنتَ", "2FD": "أَنتِ", "2FS": "أَنتِ", "2MP": "أَنتُمْ", "2FP": "أَنتُمْ",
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


def _make_frozen_verb_table(kind, person_code, tense_en, voice_en):
    """Authentic past-only tables for Arabic frozen verbs (الأفعال الجامدة: لَيْسَ، عَسَىٰ، نِعْمَ، بِئْسَ)."""
    if kind == "ليس":
        rows = [
            {"pronoun_ar": "هُوَ", "pronoun_en": "He", "past_ar": "لَيْسَ", "past_en": "he is not", "present_ar": "—", "present_en": "frozen verb (no present)"},
            {"pronoun_ar": "هِيَ", "pronoun_en": "She", "past_ar": "لَيْسَتْ", "past_en": "she is not", "present_ar": "—", "present_en": "frozen verb (no present)"},
            {"pronoun_ar": "هُمْ", "pronoun_en": "They (m.)", "past_ar": "لَيْسُوا", "past_en": "they are not", "present_ar": "—", "present_en": "frozen verb (no present)"},
            {"pronoun_ar": "هُنَّ", "pronoun_en": "They (f.)", "past_ar": "لَسْنَ", "past_en": "they f. are not", "present_ar": "—", "present_en": "frozen verb (no present)"},
            {"pronoun_ar": "أَنتَ", "pronoun_en": "You (m. sg.)", "past_ar": "لَسْتَ", "past_en": "you are not", "present_ar": "—", "present_en": "frozen verb (no present)"},
            {"pronoun_ar": "أَنتِ", "pronoun_en": "You (f. sg.)", "past_ar": "لَسْتِ", "past_en": "you f. are not", "present_ar": "—", "present_en": "frozen verb (no present)"},
            {"pronoun_ar": "أَنتُمْ", "pronoun_en": "You (all)", "past_ar": "لَسْتُمْ", "past_en": "you all are not", "present_ar": "—", "present_en": "frozen verb (no present)"},
            {"pronoun_ar": "أَنَا", "pronoun_en": "I", "past_ar": "لَسْتُ", "past_en": "I am not", "present_ar": "—", "present_en": "frozen verb (no present)"},
            {"pronoun_ar": "نَحْنُ", "pronoun_en": "We", "past_ar": "لَسْنَا", "past_en": "we are not", "present_ar": "—", "present_en": "frozen verb (no present)"},
        ]
        lemma_ar, lemma_en = "لَيْسَ", "not to be"
    elif kind == "عسى":
        rows = [
            {"pronoun_ar": "هُوَ", "pronoun_en": "He", "past_ar": "عَسَىٰ", "past_en": "perhaps he / it may be", "present_ar": "—", "present_en": "frozen verb (no present)"},
            {"pronoun_ar": "هِيَ", "pronoun_en": "She", "past_ar": "عَسَتْ", "past_en": "perhaps she", "present_ar": "—", "present_en": "frozen verb (no present)"},
            {"pronoun_ar": "هُمْ", "pronoun_en": "They (m.)", "past_ar": "عَسَوْا", "past_en": "perhaps they", "present_ar": "—", "present_en": "frozen verb (no present)"},
            {"pronoun_ar": "هُنَّ", "pronoun_en": "They (f.)", "past_ar": "عَسَيْنَ", "past_en": "perhaps they f.", "present_ar": "—", "present_en": "frozen verb (no present)"},
            {"pronoun_ar": "أَنتَ", "pronoun_en": "You (m. sg.)", "past_ar": "عَسَيْتَ", "past_en": "perhaps you", "present_ar": "—", "present_en": "frozen verb (no present)"},
            {"pronoun_ar": "أَنتِ", "pronoun_en": "You (f. sg.)", "past_ar": "عَسَيْتِ", "past_en": "perhaps you f.", "present_ar": "—", "present_en": "frozen verb (no present)"},
            {"pronoun_ar": "أَنتُمْ", "pronoun_en": "You (all)", "past_ar": "عَسَيْتُمْ", "past_en": "perhaps you all", "present_ar": "—", "present_en": "frozen verb (no present)"},
            {"pronoun_ar": "أَنَا", "pronoun_en": "I", "past_ar": "عَسَيْتُ", "past_en": "perhaps I", "present_ar": "—", "present_en": "frozen verb (no present)"},
            {"pronoun_ar": "نَحْنُ", "pronoun_en": "We", "past_ar": "عَسَيْنَا", "past_en": "perhaps we", "present_ar": "—", "present_en": "frozen verb (no present)"},
        ]
        lemma_ar, lemma_en = "عَسَىٰ", "to hope / perhaps be"
    else:
        is_nima = kind == "نعم"
        lemma_ar = "نِعْمَ" if is_nima else "بِئْسَ"
        lemma_en = "to be excellent" if is_nima else "to be wretched"
        gloss_en = "how excellent is" if is_nima else "how wretched is"
        rows = [
            {"pronoun_ar": "هُوَ", "pronoun_en": "He", "past_ar": lemma_ar, "past_en": f"{gloss_en} he / it", "present_ar": "—", "present_en": "frozen praise/blame verb"},
            {"pronoun_ar": "هِيَ", "pronoun_en": "She", "past_ar": f"{lemma_ar}تْ", "past_en": f"{gloss_en} she / it", "present_ar": "—", "present_en": "frozen praise/blame verb"},
        ]
    ct = {
        "verb_lemma_ar": lemma_ar,
        "verb_lemma_en": lemma_en,
        "form": "Form I (Frozen)",
        "rows": rows,
        "passive": [{"label_en": "Note", "ar": "فِعْلٌ جَامِد", "en": "frozen verb — past form only"}],
        "imperative": [],
    }
    tag_conjugation_in_ayah(ct, person_code, tense_en, voice_en)
    strip = [{"label_en": "Past (frozen)", "ar": lemma_ar}]
    return strip, ct


def make_conjugation_table(root_str, form_roman, lemma_ar, gloss, person_code, tense_en, voice_en, curated_tables, has_obj_pron=False, root_meaning=""):
    lem_stripped = strip_marks(lemma_ar or "")
    if root_str == "ليس" or lem_stripped == "ليس":
        return _make_frozen_verb_table("ليس", person_code, tense_en, voice_en)
    if root_str in ("عسي", "عسو") or lem_stripped == "عسى":
        return _make_frozen_verb_table("عسى", person_code, tense_en, voice_en)
    if lemma_ar in ("نِعْمَ", "بِئْسَ"):
        return _make_frozen_verb_table("نعم" if lemma_ar == "نِعْمَ" else "بئس", person_code, tense_en, voice_en)

    fixed_lemma = LEMMA_FIXES.get(lemma_ar, lemma_ar) if lemma_ar else None
    lemma_clean = strip_marks(fixed_lemma or "")
    # Do not reuse the "to believe" template for transitive آمَنَ ("grant security", e.g. 106:4:5 وَءَامَنَهُم)
    skip_believe_template = (
        root_str == "أمن" and form_roman == "IV" and re.search(r"secur|safe", gloss or "", re.I)
    )
    template = None if skip_believe_template else (
        curated_tables.get((lemma_clean, form_roman)) or curated_tables.get((root_str, form_roman))
    )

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

    # Ensure doubled verbs keep final shadda+fatha (e.g. أَعَدَّ, مَدَّ, حَاجَّ, تَمَاسَّ)
    is_defective_3 = len(r) == 3 and r[2] in ("و", "ي")
    if len(r) == 3 and r[1] == r[2] and not is_defective_3 and form_roman in ("I", "III", "IV", "VI", "VII", "VIII", "X") and not past_3ms.endswith("َّ"):
        past_3ms = derive_past_3ms(r, form_roman)

    base_en = clean_verb_infinitive(gloss, strip_trailing_obj=has_obj_pron, root_meaning_fallback=root_meaning)
    past_en = to_past_en(base_en)
    pp_en = to_past_participle_en(base_en)
    pres3s_en = to_pres3s_en(base_en)
    pres_3ms, cmd_2ms, masdar, doer, pass_past, pass_pres = derive_principal_parts(r, form_roman)

    is_doubled_3 = len(r) == 3 and f2 == f3 and not is_defective_3 and form_roman in ("I", "III", "IV", "VI", "VII", "VIII", "X")
    is_hollow_3 = len(r) == 3 and f2 in ("و", "ي") and not is_defective_3 and form_roman in ("I", "IV", "VII", "VIII", "X")
    past_stem = re.sub(r"[َُِ]$", "", past_3ms)

    if past_stem.endswith(("ى", "ىٰ")) or (past_stem.endswith("ا") and is_defective_3):
        base_def = re.sub(r"(?:ىٰ|ى|ا)$", "", past_stem)
        is_alif_w = (f3 == "و" and form_roman == "I")
        past_12_stem = base_def + ("وْ" if is_alif_w else "يْ")
        past_3mp = base_def + "وْا"
        past_3fs = base_def + "تْ"
    elif is_doubled_3:
        # Unroll gemination before consonant suffixes (أَعْدَدْتَ، مَدَدْتَ، حَاجَجْتَ، تَمَاسَسْتَ، اسْتَحْبَبْتَ)
        unrolled_map = {
            "I": f"{f1}َ{f2}َ{f3}ْ",
            "III": _merge_hamza_Cluster(f"{f1}َا{f2}َ{f3}ْ"),
            "IV": _merge_hamza_Cluster(f"أَ{f1}ْ{f2}َ{f3}ْ"),
            "VI": f"تَ{f1}َا{f2}َ{f3}ْ",
            "VII": f"اِن{f1}َ{f2}َ{f3}ْ",
            "VIII": f"اِ{_form_viii_prefix(f1)}{f2}َ{f3}ْ",
            "X": f"اِسْتَ{f1}ْ{f2}َ{f3}ْ",
        }
        past_12_stem = unrolled_map[form_roman]
        past_3mp = f"{past_stem}ُوا"
        past_3fs = f"{past_3ms}تْ"
    elif is_hollow_3:
        if form_roman == "I":
            past_12_stem = f"{f1}ُ{f3}ْ" if f2 == "و" else f"{f1}ِ{f3}ْ"
        else:
            # Derived hollow verbs shorten ā -> a before consonant suffixes (أَقَمْتَ، اسْتَقَمْتَ، اخْتَرْتَ)
            short_stem = re.sub(r"َا([^ا]+)$", r"َ\1", past_stem)
            past_12_stem = f"{short_stem}ْ"
        past_3mp = f"{past_stem}ُوا"
        past_3fs = f"{past_3ms}تْ"
    elif past_stem.endswith("ِي"):
        # e.g. حَيِيَ -> حَيِيتَ / حَيُوا / حَيِيَتْ
        past_12_stem = past_stem[:-1] + "ي"
        past_3mp = past_stem[:-2] + "ُوا"
        past_3fs = f"{past_3ms}تْ"
    else:
        past_12_stem = f"{past_stem}ْ"
        past_3mp = f"{past_stem}ُوا"
        past_3fs = f"{past_3ms}تْ"

    pres_body = pres_3ms[1:] if pres_3ms and pres_3ms[0] in ("ي", "ت", "أ", "ن") else pres_3ms
    pres_no_end = re.sub(r"[َُِ]$", "", pres_body)
    if pres_no_end.endswith(("ىٰ", "ى")):
        stem_no_weak = re.sub(r"[َُِ]?(?:ىٰ|ى)$", "", pres_no_end)
        pres_pl_tail = stem_no_weak + "َوْنَ"
        pres_2fs_tail = stem_no_weak + "َيْنَ"
        pres_3fp_tail = stem_no_weak + "َيْنَ"
    elif pres_no_end.endswith(("ي", "و")):
        stem_no_weak = re.sub(r"[ُِ]?[يو]$", "", pres_no_end)
        pres_pl_tail = stem_no_weak + "ُونَ"
        pres_2fs_tail = stem_no_weak + "ِينَ"
        pres_3fp_tail = stem_no_weak + ("ِينَ" if pres_no_end.endswith("ي") else "ُونَ")
    elif is_doubled_3:
        pres_pl_tail = pres_no_end + "ُونَ"
        pres_2fs_tail = pres_no_end + "ِينَ"
        # Unroll gemination in 3FP present (يَمْدُدْنَ، يُضْلِلْنَ)
        unroll_pres = {
            "I": f"ْ{f1}ُ{f2}ْ" if False else f"{f1}ْ{f2}ُ{f3}ْ",
        }
        pres_3fp_tail = pres_no_end.replace("ّ", f"ْ{f3}") + "ْنَ" if "ّ" in pres_no_end else pres_no_end + "ْنَ"
    else:
        pres_pl_tail = pres_no_end + "ُونَ"
        pres_2fs_tail = pres_no_end + "ِينَ"
        pres_3fp_tail = pres_no_end + "ْنَ"

    pres_1s = _merge_hamza_Cluster(f"أ{pres_body}")
    rows = [
        {"pronoun_ar": "هُوَ", "pronoun_en": "He", "past_ar": _merge_hamza_Cluster(past_3ms), "past_en": f"he {past_en}", "present_ar": _merge_hamza_Cluster(pres_3ms), "present_en": f"he {pres3s_en}"},
        {"pronoun_ar": "هِيَ", "pronoun_en": "She", "past_ar": _merge_hamza_Cluster(past_3fs), "past_en": f"she {past_en}", "present_ar": _merge_hamza_Cluster(f"ت{pres_body}"), "present_en": f"she {pres3s_en}"},
        {"pronoun_ar": "هُمْ", "pronoun_en": "They (m.)", "past_ar": _merge_hamza_Cluster(past_3mp), "past_en": f"they {past_en}", "present_ar": _merge_hamza_Cluster(f"ي{pres_pl_tail}"), "present_en": f"they {base_en}"},
        {"pronoun_ar": "هُنَّ", "pronoun_en": "They (f.)", "past_ar": _merge_hamza_Cluster(f"{past_12_stem}نَ"), "past_en": f"they f. {past_en}", "present_ar": _merge_hamza_Cluster(f"ي{pres_3fp_tail}"), "present_en": f"they f. {base_en}"},
        {"pronoun_ar": "أَنتَ", "pronoun_en": "You (m. sg.)", "past_ar": _merge_hamza_Cluster(f"{past_12_stem}تَ"), "past_en": f"you {past_en}", "present_ar": _merge_hamza_Cluster(f"ت{pres_body}"), "present_en": f"you {base_en}"},
        {"pronoun_ar": "أَنتِ", "pronoun_en": "You (f. sg.)", "past_ar": _merge_hamza_Cluster(f"{past_12_stem}تِ"), "past_en": f"you f. {past_en}", "present_ar": _merge_hamza_Cluster(f"ت{pres_2fs_tail}"), "present_en": f"you f. {base_en}"},
        {"pronoun_ar": "أَنتُمْ", "pronoun_en": "You (all)", "past_ar": _merge_hamza_Cluster(f"{past_12_stem}تُمْ"), "past_en": f"you all {past_en}", "present_ar": _merge_hamza_Cluster(f"ت{pres_pl_tail}"), "present_en": f"you all {base_en}"},
        {"pronoun_ar": "أَنَا", "pronoun_en": "I", "past_ar": _merge_hamza_Cluster(f"{past_12_stem}تُ"), "past_en": f"I {past_en}", "present_ar": pres_1s, "present_en": f"I {base_en}"},
        {"pronoun_ar": "نَحْنُ", "pronoun_en": "We", "past_ar": _merge_hamza_Cluster(f"{past_12_stem}نَا"), "past_en": f"we {past_en}", "present_ar": _merge_hamza_Cluster(f"ن{pres_body}"), "present_en": f"we {base_en}"},
    ]

    if cmd_2ms.endswith(("ِ", "ُ")):
        cmd_pl = cmd_2ms[:-1] + "ُوا"
    elif cmd_2ms.endswith("َ") and not is_doubled_3:
        cmd_pl = cmd_2ms[:-1] + "َوْا"
    elif is_doubled_3 and cmd_2ms.endswith("َّ"):
        cmd_pl = cmd_2ms[:-1] + "ُوا"
    elif is_hollow_3 and cmd_2ms.endswith("ْ"):
        # Restore long vowel in plural hollow command (قُمْ -> قُومُوا، أَقِمْ -> أَقِيمُوا، خَفْ -> خَافُوا)
        c_core = cmd_2ms[:-1]
        if c_core.endswith("ُ" + f3):
            cmd_pl = c_core[:-1] + "و" + f3 + "ُوا"
        elif c_core.endswith("ِ" + f3):
            cmd_pl = c_core[:-1] + "ي" + f3 + "ُوا"
        elif c_core.endswith("َ" + f3):
            cmd_pl = c_core[:-1] + "ا" + f3 + "ُوا"
        else:
            cmd_pl = c_core + "ُوا"
    else:
        cmd_pl = re.sub(r"ْ$", "", cmd_2ms) + "ُوا"

    form_label = "Quadriliteral" if len(r) == 4 else f"Form {form_roman}"
    ct = {
        "verb_lemma_ar": past_3ms,
        "verb_lemma_en": f"to {base_en}",
        "form": form_label,
        "rows": rows,
        "passive": [
            {"label_en": "Past Passive", "ar": pass_past, "en": f"was {pp_en}"},
            {"label_en": "Present Passive", "ar": pass_pres, "en": f"is {pp_en}"},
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
        "3FD": "They both (3rd fem. dual)",
        "3D": "They both (3rd dual)",
        "3MP": "They (3rd masc. plural)",
        "3FP": "They (3rd fem. plural)",
        "2MS": "You (2nd masc. singular)",
        "2FS": "You (2nd fem. singular)",
        "2MD": "You both (2nd masc. dual)",
        "2FD": "You both (2nd fem. dual)",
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
        # Fix QAC v0.4 oblique duals ending in -ayni/-ay mistagged NOM
        if any(k in feats for k in ("MD", "FD", "D")):
            u_clean = re.sub(r"[\u06df-\u06ed]+$", "", uthmani)
            if u_clean.endswith(("يْنِ", "ينِ", "َىْ", "َيْ")):
                return "Genitive (Jar)" if prev_is_prep else "Accusative (Nasab)"
        if uthmani.endswith("ًا") or (is_indef and uthmani.endswith("ا") and not prev_is_prep):
            return "Accusative (Nasab)"
        return "Nominative (Rafa)"
    # Infer case for caseless time/place adverbials (ظرف زمان / مكان)
    if feats.get("T") or feats.get("LOC"):
        if prev_is_prep:
            return "Genitive (Jar)"
        u_clean = re.sub(r"[\u06df-\u06ed]+$", "", uthmani)
        if u_clean.endswith("ِ") and "ئِذٍ" not in u_clean:
            return "Genitive (Jar)"
        return "Accusative (Nasab)"
    if prev_is_prep:
        return "Genitive (Jar)"
    return None


def number_en_from_feats(feats):
    if any(k in feats for k in ("MP", "FP", "P")):
        return "Plural"
    if any(k in feats for k in ("MD", "FD", "D")):
        return "Dual"
    return "Singular"


def gender_en_from_feats(feats):
    if any(k in feats for k in ("F", "FS", "FP", "FD", "2FS", "2FD", "3FS", "3FD", "3FP")):
        return "Feminine"
    return "Masculine"


def verb_has_hidden_subject(v_feats, person_code):
    if v_feats.get("IMPV"):
        return person_code == "2MS"
    if v_feats.get("IMPF"):
        return person_code in ("3MS", "3FS", "2MS", "1S", "1P")
    return person_code in ("3MS", "3FS")


def resolve_segment_meta(pos, feats, seg_text, is_verb_word, is_subj_pron=False):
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
            return "harf", "PRP", "prefix", "Purpose particle (li-)", "Means \"in order to\""
        if feats.get("IMPV"):
            return "harf", "IMPV", "prefix" if feats.get("PREF") else "stem", "Command particle (li-)", "Turns a present verb into \"let…\""
        if feats.get("EMPH"):
            if feats.get("PREF"):
                return "harf", "EMPH", "prefix", "Emphasis particle (la-)", "Adds certainty (\"surely\")"
            if is_verb_word or feats.get("SUFF"):
                if strip_marks(seg_text) == "ا":
                    return "harf", "EMPH", "suffix", "Light emphatic nūn", "Written as tanwīn alif for strong certainty"
                return "harf", "EMPH", "suffix", "Emphatic nūn", "Seals the verb with strong certainty"
            return "harf", "EMPH", "stem", "Emphasis particle", "Adds certainty or stress"
        if feats.get("CERT"):
            has_qad = "قد" in strip_marks(seg_text)
            label = "Certainty particle (qad)" if has_qad else "Certainty particle"
            return "harf", "CERT", "stem", label, "Confirms that it truly happens"
        if feats.get("FUT"):
            if feats.get("PREF") or strip_marks(seg_text) == "س":
                return "harf", "FUT", "prefix", "Future prefix (sa-)", "Marks the near future"
            return "harf", "FUT", "stem", "Future particle (sawfa)", "Marks the future (\"soon / will\")"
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
            return "harf", "CAUS", "prefix" if feats.get("PREF") else "stem", "Cause particle", "Gives the reason (\"because / so that\")"
        if feats.get("CIRC"):
            return "harf", "CIRC", "prefix" if feats.get("PREF") else "stem", "Circumstantial particle", "Shows a simultaneous state (\"while\")"
        if feats.get("COM"):
            return "harf", "COM", "prefix" if feats.get("PREF") else "stem", "Accompaniment particle (with)", "Means \"along with\" and places the noun in Nasab"
        if feats.get("ANS"):
            return "harf", "ANS", "stem", "Answer particle", "Replies \"yes\" or \"indeed\""
        if feats.get("AMD"):
            return "harf", "AMD", "stem", "Correction particle", "Means \"but\" or \"rather\""
        if feats.get("AVR"):
            return "harf", "AVR", "stem", "Aversion particle", "Strong rejection (\"no indeed!\")"
        if feats.get("EXL") or feats.get("INT"):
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
        if feats.get("ATT"):
            role = "prefix" if feats.get("PREF") else ("suffix" if feats.get("SUFF") else "stem")
            return "harf", "ATT", role, "Attention particle (hā-)", "Draws attention (\"behold / this\")"
        if feats.get("ADDR"):
            return "harf", "ADDR", "suffix", "Address marker", "Marks the person addressed in \"that\""
        if feats.get("DIST"):
            return "harf", "DIST", "suffix", "Distance marker", "Indicates farther distance (\"that\")"
        if feats.get("INL"):
            return "harf", "INL", "stem", "Opening letters", "Standalone letters opening a surah"
        if feats.get("SIL"):
            return "harf", "SIL", "suffix", "Pause hāʾ (hāʾ al-sakt)", "Soft breath marking the verse pause; adds no pronoun meaning"
        if feats.get("P"):
            stripped_p = strip_marks(seg_text)
            role = "prefix" if feats.get("PREF") else "stem"
            if stripped_p in ("و", "ت"):
                return "harf", "P", role, "Oath particle (By…)", "Swears an oath and places the noun in Jar"
            if stripped_p in ("عن", "ع"):
                gloss = "about / away from"
            elif stripped_p.startswith("عل"):
                gloss = "on / upon"
            else:
                first = stripped_p[:1]
                gloss = PREPOSITION_GLOSS.get(first, "links the word")
            return "harf", "P", role, "Preposition", f"Links the noun ({gloss})"
        return "harf", "PART", ("prefix" if feats.get("PREF") else "stem"), "Particle", "Connects or shapes meaning"

    if feats.get("PRON"):
        if feats.get("SUFF"):
            if is_verb_word:
                if is_subj_pron:
                    return "fil", "PRON", "suffix", "Subject ending", "Shows who does the action"
                return "ism", "PRON", "suffix", "Object pronoun", "Receives the action"
            return "ism", "PRON", "suffix", "Attached pronoun", "Attached pronoun"
        return "ism", "PRON", "stem", "Pronoun", "Stands in for a person or thing"

    if feats.get("NV"):
        return "ism", "NV", "stem", "Verbal noun (ism fiʿl)", "Fixed expression carrying the force of a verb"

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


def apply_fused_word_enrichment(word_obj, segments, s_feats, gloss):
    """Explicitly unpack two-word (and three-part) fused Quranic tokens."""
    u_word = word_obj["text_uthmani"]
    bare = strip_marks(u_word).replace("ٱ", "ا")
    g_clean = clean_gloss(gloss) or u_word
    tags = [sg["tag"] for sg in segments]
    non_pref = [sg for sg in segments if sg["role"] != "prefix"]

    # Case A: Preposition + shortened interrogative مَا (عَمَّ, فِيمَ, مِمَّ, بِمَ, فَبِمَ, لِمَ, فَلِمَ)
    if (
        len(segments) >= 2
        and "INTG" in tags
        and "P" in tags
        and bare.endswith("م")
        and not bare.endswith("ما")
        and bare not in ("فمال",)
    ):
        prep_seg = next(sg for sg in segments if sg["tag"] == "P")
        p_bare = strip_marks(prep_seg["text"])
        prep_info = {
            "ع": ("عَنْ", "about"),
            "في": ("فِى", "in"),
            "فى": ("فِى", "in"),
            "م": ("مِنْ", "from"),
            "ب": ("بِـ", "with / by"),
            "ل": ("لِـ", "for / why"),
        }.get(p_bare, (prep_seg["text"], "preposition"))
        prep_full, prep_gloss = prep_info
        has_fa = any(sg["role"] == "prefix" and strip_marks(sg["text"]) == "ف" for sg in segments)
        assimilated = p_bare in ("ع", "م")
        assim_note = "نْ merges into مّ and the final alif of مَا drops" if assimilated else "The final alif of question word مَا drops after the preposition"
        word_obj["role_en"] = (
            f"Three Parts Combined: فَـ + {prep_full} + Question Word (مَا)"
            if has_fa
            else f"Two Words Combined: Preposition ({prep_full}) + Question Word (مَا)"
        )
        word_obj["sarf_note_en"] = f"{u_word} combines {prep_full} ({prep_gloss}) and question word مَا (what?). {assim_note}."
        word_obj["in_verse"] = {
            "a": {"ar": prep_full, "en": f"{prep_gloss} (preposition)", "tone": "harf"},
            "op": "+",
            "b": {"ar": "مَا", "en": "what? (question word)", "tone": "ism"},
            "result": f"{u_word} — “{g_clean}?”",
            "note": assim_note,
        }
        word_obj["ending_note"] = {
            "badge": "Dropped Alif",
            "title": f"Why {u_word} instead of {prep_full} مَا?",
            "trigger_ar": prep_full,
            "trigger_en": "preposition",
            "target_ar": "مَ",
            "target_en": "shortened مَا (Jar slot)",
            "reason": f"Arabic drops the final alif of interrogative مَا after a preposition so you instantly recognize a question ({u_word}) instead of relative “that which” (which keeps the alif).",
        }
        word_obj["irab"] = {
            "en": f"Combined word: {prep_full} ({prep_gloss}) + shortened question word مَا (what?, in Jar slot)."
        }
        return

    # Case B: Assimilated preposition + مَا / مَنْ (مِمَّا, عَمَّا, مِمَّن, عَمَّن)
    if len(non_pref) >= 2 and non_pref[0]["tag"] == "P" and non_pref[1]["tag"] in ("REL", "PREV", "SUB"):
        p_bare = strip_marks(non_pref[0]["text"])
        prep_full, prep_gloss = {"م": ("مِنْ", "from"), "ع": ("عَنْ", "about / from")}.get(p_bare, (non_pref[0]["text"], "links"))
        is_prev = non_pref[1]["tag"] == "PREV"
        is_sub = non_pref[1]["tag"] == "SUB"
        is_man = bare.endswith("من")
        sec_ar = "مَنْ" if is_man else "مَا"
        sec_en = (
            "extra/preventive mā" if is_prev else (
                "verbal-clause مَا (“what / that”)" if is_sub else (
                    "who / those whom" if is_man else "what / that which"
                )
            )
        )
        sec_label = (
            "Preventive مَا" if is_prev else (
                "Verbal-clause مَا" if is_sub else (
                    "Relative مَنْ" if is_man else "Relative مَا"
                )
            )
        )
        word_obj["role_en"] = f"Two Words Combined: Preposition ({prep_full}) + {sec_label}"
        word_obj["sarf_note_en"] = f"{u_word} fuses {prep_full} ({prep_gloss}) + {sec_ar} ({sec_en}); نْ assimilates into مّ."
        word_obj["in_verse"] = {
            "a": {"ar": prep_full, "en": f"{prep_gloss} (preposition)", "tone": "harf"},
            "op": "+",
            "b": {"ar": sec_ar, "en": sec_en, "tone": "harf" if (is_prev or is_sub) else "ism"},
            "result": f"{u_word} — “{g_clean}”",
            "note": "نْ assimilates into مّ for smooth pronunciation",
        }
        word_obj["irab"] = {
            "en": f"Combined word: {prep_full} ({prep_gloss}) + {sec_ar} ({sec_en})."
        }
        return

    # Case C: Assimilated أَنْ compounds (أَلَّن, أَلَّا, لِئَلَّا, وَأَلَّوِ)
    if any(k in bare for k in ("ألن", "ألا", "لئلا", "ألو")) and any(t in tags for t in ("SUB", "EXL")) and any(t in tags for t in ("NEG", "PRO", "COND")):
        if "ألن" in bare:
            a_ar, a_en, b_ar, b_en, b_label, note = "أَنْ", "that", "لَنْ", "will never", "Negation لَنْ", "نْ merges completely into لّ"
        elif "ألو" in bare:
            a_ar, a_en, b_ar, b_en, b_label, note = "أَنْ", "that", "لَوْ", "if", "Conditional لَوْ", "نْ merges completely into لّ"
        elif "PRO" in tags:
            a_ar, a_en, b_ar, b_en, b_label, note = "أَنْ", "that (explanatory)", "لَا", "do not (prohibition)", "Prohibition لَا", "نْ merges completely into لّ"
        else:
            a_ar, a_en, b_ar, b_en, b_label, note = "أَنْ", "that", "لَا", "not", "Negation لَا", "نْ merges completely into لّ"
        head_label = "Explanatory" if ("EXL" in tags and "SUB" not in tags) else "Subordinating"
        word_obj["role_en"] = f"Two Words Combined: {head_label} {a_ar} + {b_label}"
        word_obj["sarf_note_en"] = f"{u_word} combines {a_ar} ({a_en}) + {b_ar} ({b_en}). {note}."
        word_obj["in_verse"] = {
            "a": {"ar": a_ar, "en": a_en, "tone": "harf"},
            "op": "+",
            "b": {"ar": b_ar, "en": b_en, "tone": "harf"},
            "result": f"{u_word} — “{g_clean}”",
            "note": note,
        }
        word_obj["irab"] = {
            "en": f"Combined word: {head_label.lower()} {a_ar} ({a_en}) + {b_label.lower()} ({b_en})."
        }
        return

    # Case D: إِنَّمَا / فَإِنَّمَا / كَأَنَّمَا / أَنَّمَا
    if len(non_pref) >= 2 and non_pref[0]["tag"] == "ACC" and non_pref[1]["tag"] in ("PREV", "REL"):
        a_ar = non_pref[0]["text"]
        is_rel = non_pref[1]["tag"] == "REL"
        if is_rel:
            b_en, b_label, note = "that which (relative)", "Relative مَا", "Here مَا means “that which” rather than “only”"
        else:
            b_en, b_label, note = "restrictive مَا (makes it “only”)", "Preventive مَا", "Prevents إِنَّ from forcing Nasab and limits meaning to “only”"
        word_obj["role_en"] = f"Two Words Combined: {a_ar} + {b_label}"
        word_obj["sarf_note_en"] = f"{u_word} fuses {a_ar} + مَا. {note}."
        word_obj["in_verse"] = {
            "a": {"ar": a_ar, "en": "indeed / surely", "tone": "harf"},
            "op": "+",
            "b": {"ar": "مَا", "en": b_en, "tone": "ism" if is_rel else "harf"},
            "result": f"{u_word} — “{g_clean}”",
            "note": note,
        }
        word_obj["irab"] = {
            "en": f"Combined word: {a_ar} + مَا — {note.lower()}."
        }
        return

    # Case E: فَمَالِ (فَـ + مَا + لِـ)
    if bare == "فمال" and "INTG" in tags and "P" in tags:
        word_obj["role_en"] = "Combined Uthmani Phrase: Question مَا + Preposition لِـ"
        word_obj["sarf_note_en"] = "Written together in Uthmani script: فَـ (so) + مَا (what?) + لِـ (is with / for)."
        word_obj["in_verse"] = {
            "a": {"ar": "فَمَا", "en": "so what?", "tone": "ism"},
            "op": "+",
            "b": {"ar": "لِـ", "en": "is with / for", "tone": "harf"},
            "result": f"{u_word} — “{g_clean}”",
            "note": "Preposition لِـ joins directly onto the following noun in Uthmani script",
        }
        word_obj["irab"] = {
            "en": "Combined Uthmani spelling: فَـ (so) + question word مَا (what?) + preposition لِـ (for / with)."
        }
        return

    # Case F: يَوْمَئِذٍ / يَوْمِئِذٍ / فَيَوْمَئِذٍ / حِينَئِذٍ
    if len(non_pref) >= 2 and non_pref[0]["tag"] == "T" and non_pref[1]["tag"] == "T":
        t1 = non_pref[0]["text"]
        non_pref[1]["pos_name_en"] = "Time word (idhin — “that moment”)"
        non_pref[1]["desc_en"] = "Tanwīn replaces the implied clause (“when that happens”)"
        word_obj["role_en"] = f"Two Time Words Combined: {t1} (time of) + إِذٍ (that moment)"
        word_obj["sarf_note_en"] = f"{u_word} fuses {t1} (Muḍāf) + إِذٍ (Muḍāf Ilayhi); tanwīn on إِذٍ replaces the implied scene."
        word_obj["in_verse"] = {
            "a": {"ar": t1, "en": "Day / time of", "tone": "ism"},
            "op": "+",
            "b": {"ar": "إِذٍ", "en": "that moment", "tone": "ism"},
            "result": f"{u_word} — “{g_clean}”",
            "note": "Muḍāf + Muḍāf Ilayhi fused into one word; tanwīn stands in for the previous scene",
        }
        word_obj["irab"] = {
            "en": f"Two time nouns fused together: {t1} (Muḍāf) + إِذٍ (Muḍāf Ilayhi in Jar slot)."
        }
        return

    # Case G: Single-segment QAC fusions (كُلَّمَا, إِمَّا)
    bare_nopref = strip_marks(non_pref[0]["text"]).replace("ٱ", "ا") if non_pref else bare
    if bare_nopref == "كلما" and "in_verse" not in word_obj:
        word_obj["role_en"] = "Two Words Combined: كُلَّ (every) + مَا (time that)"
        word_obj["in_verse"] = {
            "a": {"ar": "كُلَّ", "en": "every (time)", "tone": "ism"},
            "op": "+",
            "b": {"ar": "مَا", "en": "whenever / that", "tone": "harf"},
            "result": f"{u_word} — “{g_clean}”",
            "note": "Combined time expression meaning “every single time that…”",
        }
        word_obj["irab"] = {
            "en": "Combined time expression: كُلَّ (every) + temporal مَا (whenever)."
        }
    elif bare_nopref == "إما" and "EXL" in tags and "in_verse" not in word_obj:
        word_obj["role_en"] = "Two Words Combined: إِنْ (if) + مَا (extra)"
        word_obj["in_verse"] = {
            "a": {"ar": "إِنْ", "en": "if / whether", "tone": "harf"},
            "op": "+",
            "b": {"ar": "مَا", "en": "added for clarity", "tone": "harf"},
            "result": f"{u_word} — “{g_clean}”",
            "note": "نْ assimilates into مّ to give “either / whether”",
        }
        word_obj["irab"] = {
            "en": "Combined particle: إِنْ (if) + reinforcing مَا (نْ merges into مّ) — means “either / whether”."
        }
    # Case H: أَمَّنْ / أَمَّن (أَمْ + مَنْ) — e.g. 67:20:1, 67:21:1, 67:22:7
    elif bare == "أمن" and "CONJ" in tags and any(t in tags for t in ("INTG", "REL")):
        is_intg = "INTG" in tags
        sec_en = "who? (question word)" if is_intg else "the one who (relative)"
        sec_label = "Question مَنْ" if is_intg else "Relative مَنْ"
        word_obj["role_en"] = f"Two Words Combined: أَمْ (or) + {sec_label}"
        word_obj["sarf_note_en"] = f"{u_word} fuses أَمْ (or) + مَنْ ({sec_en}); مْ merges into مّ."
        word_obj["in_verse"] = {
            "a": {"ar": "أَمْ", "en": "or (conjunction)", "tone": "harf"},
            "op": "+",
            "b": {"ar": "مَنْ", "en": sec_en, "tone": "ism"},
            "result": f"{u_word} — “{g_clean}”",
            "note": "مْ assimilates into مّ for smooth pronunciation",
        }
        word_obj["irab"] = {
            "en": f"Combined word: conjunction أَمْ (or) + {'question word' if is_intg else 'relative pronoun'} مَنْ ({sec_en})."
        }


def detect_idafa_pairs(ayah_words, surah_num, vn):
    n = len(ayah_words)
    # Pass 1: compound word + possessive pronoun suffix (always inside a single word)
    for w in ayah_words:
        segs = w["segments"]
        stem_seg = next((s for s in segs if s["role"] == "stem"), segs[0])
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

    # Pass 2: right-to-left scan to capture chained iḍāfa (e.g. يَدَآ أَبِى لَهَبٍ) and ADJ/LOC/T construct heads
    fixed_time_words = {"إذا", "إذ", "متى", "أيان", "أنى", "كيف", "أين"}
    cutoff_adverbials = {"قبل", "بعد", "حيث", "قط"}
    for i in range(n - 2, -1, -1):
        w = ayah_words[i]
        if "idafa" in w:
            continue
        segs = w["segments"]
        stem_seg = next((s for s in segs if s["role"] == "stem"), segs[0])
        has_det = any(s["tag"] == "DET" for s in segs)
        has_pron_suffix = any(s["role"] == "suffix" and s["category"] == "ism" for s in segs)
        w_bare = strip_marks(stem_seg["text"]).replace("ٱ", "ا")
        w_u_clean = re.sub(r"[\u06df-\u06ed]+$", "", w["text_uthmani"])
        w_stem_vow = stem_seg["text"]
        w_noun_check = (w.get("sarf") or {}).get("noun") or {}
        # Exclude cut-off adverbials ending in -u (قَبْلُ, بَعْدُ, حَيْثُ, قَطُّ)
        is_cutoff_adv = w_bare in cutoff_adverbials and w_u_clean.endswith("ُ")
        # Exclude لَا إِلَـٰهَ (lā al-nāfiya lil-jins)
        prev_is_la = i > 0 and strip_marks(ayah_words[i - 1]["text_uthmani"]).replace("ٱ", "ا") == "لا"
        is_la_ilah = prev_is_la and w_bare in ("إله", "إلـه")
        # Exclude duals/sound plurals that KEEP final nūn (cannot be Muḍāf)
        keeps_nun = (
            (w_noun_check.get("number_en") == "Dual" and w_u_clean.endswith(("انِ", "يْنِ", "ينِ")))
            or (w_noun_check.get("number_en") == "Plural" and w_u_clean.endswith(("ُونَ", "ونَ", "ِينَ", "ينَ")))
        )
        if (
            w["primary_category"] == "ism"
            and stem_seg["tag"] in ("N", "VN", "ADJ", "LOC", "T")
            and w_bare not in fixed_time_words
            and not is_cutoff_adv
            and not is_la_ilah
            and not keeps_nun
            and not has_det
            and not any(ch in w["text_uthmani"] for ch in ("ً", "ٌ", "ٍ"))
            and not has_pron_suffix
            and not (stem_seg["tag"] == "T" and len([s for s in segs if s["tag"] == "T"]) >= 2)
        ):
            nxt = ayah_words[i + 1]
            nxt_noun = (nxt.get("sarf") or {}).get("noun") or {}
            nxt_role = nxt.get("role_en", "")
            nxt_stem_seg = next((sg for sg in nxt["segments"] if sg["role"] == "stem"), nxt["segments"][0])
            nxt_case = nxt_noun.get("case_en", "") or (
                "Genitive (Jar)" if "(Jar)" in nxt_role else (
                    "Accusative (Nasab)" if "(Nasab)" in nxt_role else (
                        "Nominative (Rafa)" if "(Rafa)" in nxt_role else ""
                    )
                )
            )
            nxt_has_prep = any(s["tag"] == "P" for s in nxt["segments"])
            nxt_idafa_type = (nxt.get("idafa") or {}).get("type")
            nxt_u_clean = re.sub(r"[\u06df-\u06ed]+$", "", nxt["text_uthmani"])
            nxt_stem_clean = re.sub(r"[\u06df-\u06ed]+$", "", nxt_stem_seg["text"])
            nxt_is_rootless_def = nxt_stem_seg["tag"] in ("PN", "PRON", "DEM", "REL")
            # Exclude أَفْعَلُ elatives / maqṣūr adjectives as Muḍāf unless nxt is already Genitive (Jar)
            is_afalu_or_maqsur_adj = (
                bool(re.match(r"^أَ.ْ.َ.$", w_stem_vow))
                or (stem_seg["tag"] in ("ADJ", "N") and w_bare in ("أخرى", "ذكرى", "شتى", "أدهى", "أدنى", "كبرى", "صغرى", "دنيا"))
            )
            # Exclude time nouns (يَوْمَ / حِينَ) before non-noun clauses or independent nominative pronouns
            if stem_seg["tag"] == "T" and nxt["primary_category"] != "ism":
                continue
            if w_bare in ("يوم", "حين") and nxt_stem_seg["tag"] == "PRON":
                continue

            is_oblique_dual = (
                nxt_noun.get("number_en") == "Dual"
                and nxt_u_clean.endswith(("يْنِ", "ينِ", "َىْ", "َيْ"))
            )
            is_diptote_pn_fatha = (
                nxt_stem_seg["tag"] == "PN"
                and nxt_u_clean.endswith("َ")
                and not is_afalu_or_maqsur_adj
            )
            w_has_construct_vowel = (
                w_u_clean.endswith(("َ", "ُ", "ِ", "َىْ", "َيْ", "َا"))
                or w_u_clean.endswith(("ى", "ىٰ"))
            )
            is_maqsur_nxt = (
                (nxt_u_clean.endswith(("ىٰ", "ى")) or nxt_stem_clean.endswith(("ىٰ", "ى")))
                and w_has_construct_vowel
                and not is_afalu_or_maqsur_adj
                and nxt_stem_seg["tag"] in ("N", "VN", "ADJ", "PN")
            )
            is_def_rel_or_dem = (
                (
                    (nxt_stem_seg["tag"] in ("REL", "DEM") and strip_marks(nxt_stem_seg["text"]) not in ("ما", "من"))
                    or w_bare in ("كل", "مثل", "كمثل")
                )
                and not is_afalu_or_maqsur_adj
                and w_bare not in ("يوم", "حين")
            )
            already_jar = "Jar" in nxt_case
            promote_jar = (not already_jar) and (
                is_oblique_dual or is_diptote_pn_fatha or is_maqsur_nxt
            )
            can_link_nxt = (
                nxt["primary_category"] == "ism"
                and not nxt_has_prep
                and nxt_idafa_type in (None, "mudaf", "compound")
                and (already_jar or promote_jar or is_def_rel_or_dem)
            )
            if can_link_nxt:
                # Special kunyah handling: أَبِى لَهَبٍ is a definite proper nickname
                if w_bare in ("أبى", "أبي", "أبو", "أبا") and strip_marks(nxt["text_uthmani"]) == "لهب":
                    w_noun_tmp = (w.get("sarf") or {}).get("noun")
                    if w_noun_tmp:
                        w_noun_tmp["definiteness_en"] = "Definite (Muḍāf)"
                        w_noun_tmp["definiteness_reason_en"] = f"Proper nickname (kunyah) linked to {nxt['text_uthmani']}"
                if promote_jar:
                    if nxt_noun:
                        nxt_noun["case_en"] = "Genitive (Jar)"
                    if "(Rafa)" in nxt.get("role_en", "") or "(Nasab)" in nxt.get("role_en", ""):
                        nxt["role_en"] = nxt["role_en"].replace("(Rafa)", "(Jar)").replace("(Nasab)", "(Jar)")
                    elif nxt_stem_seg["tag"] == "PN" and "(" not in nxt.get("role_en", ""):
                        nxt["role_en"] = f"{nxt['role_en']} (Jar)"
                    nxt["irab"] = {"en": "Genitive (Jar) — linked after a preposition or possessive pair."}
                    if "sarf_note_en" in nxt:
                        nxt["sarf_note_en"] = nxt["sarf_note_en"].replace("Accusative (Nasab)", "Genitive (Jar)").replace("Nominative (Rafa)", "Genitive (Jar)")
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
                if nxt_idafa_type is None:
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
                    nxt.pop("in_verse", None)
                w_noun = (w.get("sarf") or {}).get("noun")
                nxt_def = nxt_noun.get("definiteness_en", "")
                if w_noun and ((nxt_def and "Indefinite" not in nxt_def) or nxt_is_rootless_def):
                    w_noun["definiteness_en"] = "Definite (Muḍāf)"
                    w_noun["definiteness_reason_en"] = f"Linked as Muḍāf to {nxt['text_uthmani']}"
                w.pop("in_verse", None)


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
    if feats.get("NV"):
        return "Fixed verbal noun (ism fiʿl) — carries the force of a command verb."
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
        # Fix 86:5:3 مِمَّ (dropped alif proves interrogative مَا, not relative مَا) & 69:26:3 مَا (indirect question after أَدْرِ)
        if (s_n, v_n, w_n) in ((86, 5, 3), (69, 26, 3)) and feats.get("REL"):
            feats.pop("REL", None)
            feats["INTG"] = True
            feats["raw"] = [t for t in feats["raw"] if t != "REL"] + ["INTG"]
        # Fix 51:5:1 إِنَّمَا (مَا is relative "what you are promised", not preventive "only")
        if (s_n, v_n, w_n) == (51, 5, 1) and pos == "P" and feats.get("PREV"):
            pos = "N"
            feats.pop("PREV", None)
            feats["REL"] = True
            feats["raw"] = [t for t in feats["raw"] if t != "PREV"] + ["REL"]
        # Fill missing ROOT:أيك on LEM:أَيْكَة (50:14:2, 15:78:3, 26:176:3, 38:13:5)
        if feats.get("LEM") == "أَيْكَة" and not feats.get("ROOT"):
            feats["ROOT"] = "أيك"
            feats["raw"].append("ROOT:أيك")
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
            if "vf" in ov:
                feats["VF"] = ov["vf"]
                feats["raw"] = [t for t in feats["raw"] if not t.startswith("VF:")] + [f"VF:{ov['vf']}"]
            if "mood" in ov:
                feats["MOOD"] = ov["mood"]
                feats["raw"] = [t for t in feats["raw"] if not t.startswith("MOOD:")] + [f"MOOD:{ov['mood']}"]
            if ov.get("passive"):
                feats["PASS"] = True
                if "PASS" not in feats["raw"]:
                    feats["raw"].append("PASS")
            if ov.get("active"):
                feats.pop("PASS", None)
                feats["raw"] = [t for t in feats["raw"] if t != "PASS"]
            if "lem" in ov:
                feats["LEM"] = ov["lem"]
                feats["raw"] = [t for t in feats["raw"] if not t.startswith("LEM:")] + [f"LEM:{ov['lem']}"]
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

    # Normalize 6 Surah 69 hāʾ al-sakt words to 3 consistent segments ending in ("هْ", "P", SIL|SUFF)
    # and fix 69:25:10 كِتَـٰبِيَهْ case from NOM -> ACC (direct object of لَمْ أُوتَ)
    ha_sakt_specs = {
        (69, 19, 9): ("كِتَٰبِ", "ROOT:كتب|LEM:كِتاب|M|ACC"),
        (69, 20, 5): ("حِسَابِ", "VN|VF:3|ROOT:حسب|LEM:حِساب|M|ACC"),
        (69, 25, 10): ("كِتَٰبِ", "ROOT:كتب|LEM:كِتاب|M|ACC"),
        (69, 26, 4): ("حِسَابِ", "VN|VF:3|ROOT:حسب|LEM:حِساب|M|NOM"),
        (69, 28, 4): ("مَالِ", "ROOT:مول|LEM:مال|M|NOM"),
        (69, 29, 3): ("سُلْطَٰنِ", "ROOT:سلط|LEM:سُلْطان|M|NOM"),
    }
    for loc, (stem_txt, stem_feat_str) in ha_sakt_specs.items():
        morph[loc] = [
            (stem_txt, "N", parse_feats(stem_feat_str)),
            ("يَ", "N", parse_feats("PRON|SUFF|1S")),
            ("هْ", "P", parse_feats("SIL|SUFF")),
        ]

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

    root_meanings, curated_tables, noun_forms, harvested_root_rel = load_curated_knowledge()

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
                v_stem_feats = next((ft for _, p, ft in kept_segs if p == "V"), None)
                v_person_code = (
                    next((k for k in VERB_PERSON_CODES if v_stem_feats.get(k)), "3MS")
                    if v_stem_feats
                    else None
                )
                v_hidden_subj = verb_has_hidden_subject(v_stem_feats, v_person_code) if v_stem_feats else True
                subj_claimed = False
                segments = []
                has_emphasis = False
                stem_info = None

                for seg_text, (_, pos, feats) in zip(aligned_texts, kept_segs):
                    is_subj_pron = False
                    if is_verb_word and feats.get("PRON") and feats.get("SUFF") and not v_hidden_subj and not subj_claimed:
                        sp = next((k for k in VERB_PERSON_CODES if feats.get(k)), None)
                        dual_2 = {"2D", "2MD", "2FD"}
                        dual_3 = {"3D", "3MD", "3FD"}
                        if (
                            sp == v_person_code
                            or ({sp, v_person_code} <= dual_2)
                            or ({sp, v_person_code} <= dual_3)
                            or (s_num, vn, pos_idx) == (2, 237, 16)
                        ):
                            is_subj_pron = True
                            subj_claimed = True
                    cat, tag, role, pos_name_en, desc_en = resolve_segment_meta(
                        pos, feats, seg_text, is_verb_word, is_subj_pron=is_subj_pron
                    )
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
                    if cat == "harf" and (tag in EMPHASIS_TAGS or tag == "ACC" or pos_name_en.startswith("Oath particle")):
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
                        (k for k in VERB_PERSON_CODES if s_feats.get(k)),
                        "3MS",
                    )
                    person_en = person_en_from_code(person_code)
                    mood_code = None if tense_en == "Command" else s_feats.get("MOOD")
                    mood_en = {"IND": "Indicative (Rafa)", "SUBJ": "Subjunctive (Nasab)", "JUS": "Jussive (Jazm)"}.get(mood_code)

                    has_obj_pron = any(sg["role"] == "suffix" and sg["category"] == "ism" for sg in segments)
                    r_letters = list(root_str) if root_str else []
                    r_meaning_known = root_meanings.get(root_str, "")
                    base_verb = clean_verb_infinitive(gloss, strip_trailing_obj=has_obj_pron, root_meaning_fallback=r_meaning_known)
                    r_meaning = r_meaning_known or f"to {base_verb}"
                    strip, ct = make_conjugation_table(
                        root_str or "", form_roman, lemma_str, gloss, person_code, tense_en, voice_en, curated_tables,
                        has_obj_pron=has_obj_pron, root_meaning=r_meaning_known,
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

                    is_fixed_uninflected = bool(
                        not s_feats.get("NOM")
                        and not s_feats.get("ACC")
                        and not s_feats.get("GEN")
                        and (s_feats.get("INTG") or s_feats.get("COND") or s_feats.get("REL") or s_feats.get("DEM") or s_feats.get("PRON") or s_feats.get("NV"))
                    )
                    if root_str and not is_fixed_uninflected:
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

                        # Handle implicit dropped 1st-person pronoun ـِى (e.g. 63:10:12 رَبِّ)
                        has_dropped_1s = any(
                            p == "N" and ft.get("PRON") and ft.get("SUFF") and ft.get("1S") and not t
                            for t, p, ft in raw_segs
                        )
                        if has_dropped_1s and not has_pron_suff:
                            noun_meta["definiteness_en"] = "Definite (Muḍāf)"
                            noun_meta["definiteness_reason_en"] = "Possessive pronoun ـِى (“my”) is shortened to a kasra at the end"
                            word_obj["ending_note"] = {
                                "badge": "Dropped ـِى",
                                "title": f"Why does {u_word} end in kasra?",
                                "trigger_ar": "ـِى",
                                "trigger_en": "implied “my”",
                                "target_ar": u_word,
                                "target_en": "kasra stands for ـِى",
                                "reason": f"The possessive pronoun ـِى (“my”) is dropped in calling/direct speech, leaving the kasra ({u_word}) to carry the meaning “my {clean_gloss(gloss).replace('my ', '').replace('My ', '')}”.",
                            }

                        word_obj["role_en"] = f"{stem_label} ({(case_en or 'Rafa').split('(')[1].rstrip(')')})" if case_en else stem_label
                        word_obj["sarf"] = {
                            "root": r_letters,
                            "root_meaning": r_meaning,
                            "word_type_en": stem_label,
                            "noun": noun_meta,
                            "family": family_for_root(root_str, f"{s_num}:{vn}"),
                        }
                    else:
                        # Infer case for diptote proper names without explicit QAC case tag (e.g. 71:23 يَغُوثَ / وَيَعُوقَ)
                        if s_feats.get("PN") and not case_en:
                            u_end = re.sub(r"[\u06df-\u06ed]+$", "", u_word)
                            if u_end.endswith("َ"):
                                case_en = "Accusative (Nasab)"
                            elif u_end.endswith("ُ"):
                                case_en = "Nominative (Rafa)"
                            elif u_end.endswith("ِ"):
                                case_en = "Genitive (Jar)"
                        word_obj["role_en"] = (
                            f"{stem_label} ({case_en.split('(')[1].rstrip(')')})"
                            if (s_feats.get("PN") and case_en)
                            else stem_label
                        )
                        if s_feats.get("NV"):
                            word_obj["sarf_note_en"] = "Verbal noun (ism fiʿl) — fixed expression carrying the force of a verb."
                        elif s_feats.get("PN") and case_en:
                            word_obj["sarf_note_en"] = f"Proper name ({case_en}) — diptote/indeclinable pattern."
                        else:
                            word_obj["sarf_note_en"] = f"Fixed {stem_label.lower()} — keeps the same form across sentences."

                    word_obj["irab"] = {"en": fluid_irab_for_ism(case_en if not is_fixed_uninflected else (case_en if prev_prep else None), segments, s_feats)}
                    # Handle fused لَدَىَّ (لَدَىٰ + dropped/merged 1S pronoun ـِى, e.g. 50:23:5, 50:28:4, 50:29:4)
                    has_empty_1s = any(
                        p == "N" and ft.get("PRON") and ft.get("SUFF") and ft.get("1S") and not t
                        for t, p, ft in raw_segs
                    )
                    if s_feats.get("LOC") and strip_marks(u_word) == "لدى" and has_empty_1s:
                        word_obj["idafa"] = {
                            "type": "compound",
                            "pair_id": f"{s_num}:{vn}-{pos_idx}",
                            "label_en": "Muḍāf + Pronoun",
                            "mudaf_ar": "لَدَىٰ",
                            "mudaf_en": "with / in presence of",
                            "mudaf_ilayhi_ar": "ـِى",
                            "mudaf_ilayhi_en": "possessive pronoun (me/My)",
                            "explanation_en": "لَدَىٰ fuses with the 1st-person pronoun ـِى into لَدَىَّ.",
                        }
                        word_obj["sarf_note_en"] = "Place noun لَدَىٰ fused with the 1st-person pronoun ـِى (“me / My”)."
                        word_obj.pop("in_verse", None)
                    if prev_prep and (is_fixed_uninflected or "Jar" in (case_en or "")):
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
                    pref_segs = [sg for sg in segments if sg["role"] == "prefix"]
                    stem_seg_obj = next((sg for sg in segments if sg["role"] == "stem"), None)
                    if pref_segs and stem_seg_obj:
                        pref_ar = "".join(sg["text"] for sg in pref_segs)
                        pref_en = " + ".join(sg["pos_name_en"] for sg in pref_segs)
                        b_gloss = clean_gloss(gloss) or "meaning"
                        if any(sg["tag"] == "DET" for sg in pref_segs):
                            b_gloss = re.sub(r"^(?:and\s+|in\s+|by\s+|for\s+|to\s+)*the\s+", "", b_gloss, flags=re.I).strip() or b_gloss
                        word_obj["in_verse"] = {
                            "a": {"ar": pref_ar, "en": pref_en, "tone": pref_segs[-1]["category"]},
                            "op": "+",
                            "b": {"ar": stem_seg_obj["text"], "en": b_gloss, "tone": "ism"},
                            "result": clean_gloss(gloss) or u_word,
                            "note": case_en or stem_label,
                        }
                else:
                    p_seg = next((s for s in segments if s["role"] != "prefix"), segments[-1])
                    word_obj["role_en"] = p_seg["pos_name_en"]
                    word_obj["sarf_note_en"] = p_seg["desc_en"]
                    word_obj["irab"] = {"en": f"{p_seg['pos_name_en']} — {p_seg['desc_en'].lower()}."}

                apply_fused_word_enrichment(word_obj, segments, s_feats, gloss)
                syn_obj, opp_obj, used_fb = resolve_word_relations(
                    word_obj, root_str, s_feats, segments, harvested_root_rel, is_surah_70_plus=(s_num >= 50)
                )
                if s_num >= 50:
                    assert not used_fb, f"Missing curated relation on {word_obj['id']} {u_word} root={root_str} segs={segments}"
                word_obj["synonym"] = syn_obj
                word_obj["opposite"] = opp_obj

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
                assert w.get("synonym", {}).get("ar") and w.get("synonym", {}).get("en"), f"Missing synonym on {w['id']}"
                assert w.get("opposite", {}).get("ar") and w.get("opposite", {}).get("en"), f"Missing opposite on {w['id']}"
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
                    v_json_str = json.dumps(v_data["conjugation_table"], ensure_ascii=False)
                    assert not re.search(r"اأ|ُأَ|ُأِ|ِأْ|ِأَ|َأِ|وؤِ", v_json_str), f"Malformed hamza on {w['id']}: {v_json_str[:220]}"
                    for row in v_data["conjugation_table"]["rows"]:
                        assert "future_ar" not in row and "future_en" not in row
                        assert not re.search(r"\b(?:he sooned|he allahed|he certainlied|he whiled|he hised|he perished he)\b", row["past_en"], re.I), f"Bad verb en on {w['id']}: {row['past_en']}"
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
