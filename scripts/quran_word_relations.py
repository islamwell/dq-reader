# -*- coding: utf-8 -*-
"""
Curated Quranic Arabic semantic relations (Related / synonym & Contrast / opposite)
and enriched core root meanings for all Surahs 70–114 roots + high-frequency
Quranic roots, fused words, particles, pronouns, and proper names.
"""
import re

DIACRITICS_RE = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")


def _strip(txt):
    return DIACRITICS_RE.sub("", txt or "")


def _rel(syn_ar, syn_en, opp_ar, opp_en):
    return ({"ar": syn_ar, "en": syn_en}, {"ar": opp_ar, "en": opp_en})


# Rich plain-English core meanings upgrading thin 1-word root meanings in Surahs 70–114
EXTRA_ROOT_MEANINGS = {
    "أبب": "herbage, pasture, and green fodder",
    "أبد": "eternity, lasting forever without end",
    "أبل": "camels; successive flocks",
    "أبو": "father, forefather, ancestor",
    "أثم": "sin, wrongdoing, falling into guilt",
    "أجر": "reward, fair wage, recompense",
    "أجل": "fixed term, appointed time",
    "أخر": "delaying, putting back, the Hereafter",
    "أخو": "brother, close companion, kin",
    "أرك": "raised couches, royal thrones",
    "أسر": "binding tightly; captive, physical frame",
    "أصل": "root, origin; late afternoon/evening",
    "أفق": "horizon, far rim of the sky",
    "ألم": "severe pain, intense suffering",
    "أمد": "long span, distant interval of time",
    "أنث": "female, woman, feminine kind",
    "أني": "reaching peak heat; vessels, appointed hour",
    "أول": "first, foremost, returning to origin",
    "أون": "present moment, now",
    "بتل": "cutting off distractions, pure devotion",
    "بحر": "vast sea, ocean, wide body of water",
    "بخس": "diminishing, underpaying, unfair loss",
    "برأ": "creating cleanly; creatures, innocence",
    "برج": "towering constellations, lofty mansions",
    "برد": "coolness, refreshing breeze",
    "برر": "righteousness, dutiful kindness, loyalty",
    "برق": "dazzling, flashing brightly, lightning",
    "بسر": "scowling, frowning darkly, grim face",
    "بسط": "spreading out wide, extending generously",
    "بطش": "seizing with overwhelming force and grip",
    "بعد": "being distant, far away, coming after",
    "بغي": "seeking earnestly; crossing proper bounds",
    "بقي": "remaining, lasting, enduring forever",
    "بكر": "early morning, first light of dawn",
    "بلد": "city, town, inhabited land",
    "بلغ": "reaching, arriving; conveying a message",
    "بوب": "door, gate, opening for entry",
    "تبر": "ruin, utter destruction, loss",
    "ترب": "soil, dust; well-matched companions",
    "تسع": "nine (number)",
    "تين": "fig fruit and fig tree",
    "ثبر": "ruin, destruction, crying out in woe",
    "ثقب": "piercing through darkness, shining star",
    "ثوب": "garment, clothing, outer covering",
    "جدث": "grave, burial place",
    "جري": "flowing, running smoothly, sailing",
    "جزع": "restless panic, impatience in hardship",
    "جمل": "beauty, graciousness, dignified conduct",
    "جمم": "great abundance, overflowing wealth",
    "جند": "army, troops, gathered hosts",
    "جهر": "speaking openly, public, clearly visible",
    "جوع": "hunger, lack of food",
    "جيد": "neck, throat",
    "حجر": "stone, rock; restraint and sound mind",
    "حدق": "walled gardens, lush enclosed orchards",
    "حرر": "silk; freedom from bondage",
    "حرس": "guarding, watching closely, protectors",
    "حرم": "sacred restraint; deprived or forbidden",
    "حفظ": "guarding, protecting, keeping faithfully",
    "حقب": "long ages, vast stretches of time",
    "حلل": "being lawful, untying, dwelling freely",
    "حمر": "donkeys; reddish hue",
    "حمم": "close friend; boiling water, intense heat",
    "حنف": "pure upright devotion, turning from falsehood",
    "حوط": "surrounding completely, encompassing",
    "حوي": "turning dark green or blackish stubble",
    "حين": "span of time, appointed period",
    "خدد": "deep trench, carved ditch or pit",
    "خشع": "deep humility, awe, lowered gaze",
    "خضر": "lush green color, thriving greenery",
    "خطأ": "sin, error, missing the right mark",
    "خطب": "serious affair, speaking or addressing",
    "خلص": "sincerity, purifying completely from alloy",
    "خمس": "five, fifty (number)",
    "دخل": "entering, stepping inside",
    "درر": "flowing generously, abundant rain",
    "دفع": "repelling, pushing away, averting",
    "دفق": "gushing forth, surging out with force",
    "دكك": "pounding flat, crushing to level dust",
    "دهر": "long stretch of time, age, era",
    "دهق": "filled to the brim, overflowing cup",
    "دور": "dwelling, house, inhabitant",
    "دوم": "continuing steadily, constant, lasting",
    "ذنب": "sin, offense, moral wrongdoing",
    "رجز": "filth, spiritual impurity, torment",
    "رجم": "stoning, driving away, accursed",
    "ردف": "following closely behind, second blast",
    "رصد": "watching intently, lying in wait, guard",
    "رفع": "raising high, lifting, exalting in rank",
    "رقب": "neck, freeing a slave; watching closely",
    "رقم": "writing firmly, inscribed permanent record",
    "رقي": "ascending; healing incantation or cure",
    "رهق": "overwhelming burden, covering in distress",
    "رهن": "pledge, held accountable as security",
    "زجر": "rebuking sharply, single driving shout",
    "زرب": "rich spread carpets, fine rugs",
    "زوج": "pair, spouse, matching mate or kind",
    "زيت": "olive tree and pure olive oil",
    "سأل": "asking, inquiring, questioning",
    "سبت": "restful sleep, stillness, cessation",
    "سبع": "seven (number)",
    "سبل": "road, clear path, way of life",
    "سجن": "prison; inscribed dark register (Sijjīn)",
    "سحر": "magic, illusion, early pre-dawn",
    "سدي": "left aimless, neglected without purpose",
    "سرب": "mirage, illusion; flowing openly",
    "سرج": "bright lamp, radiant source of light",
    "سرر": "secrecy, confiding privately; joy, couches",
    "سرع": "hurrying swiftly, racing forward",
    "سطر": "writing lines; ancient tales; controller",
    "سعر": "blazing fire, flaring intense heat",
    "سفر": "unveiling, brightening; noble scribes, travel",
    "سفل": "being low, descending to the lowest",
    "سلسل": "chains, linked fetters",
    "سلم": "peace, safety, wholehearted submission",
    "سنم": "lofty spring of Paradise (Tasnīm), high peak",
    "سهر": "wakefulness, staying alert, surface of earth",
    "سور": "bracelets; leaping over, high wall",
    "سوط": "whip, lash, sweeping stroke of punishment",
    "سوع": "the Hour, appointed moment; idol Suwāʿ",
    "شأم": "left hand, ill-omened side",
    "شأن": "serious matter, pressing affair",
    "شتو": "winter season, cold time",
    "شرب": "drinking, taking in water or liquid",
    "شرق": "rising place, east, glowing sunrise",
    "شعب": "branching into columns, splitting apart",
    "شفق": "evening twilight glow; anxious care",
    "شقق": "splitting open, cleaving apart deeply",
    "شمخ": "towering tall, lofty and majestic",
    "شمس": "sun, bright daytime star",
    "شمل": "left side; encompassing completely",
    "شهر": "month; making widely known",
    "شيب": "gray hair, turning aged from terror",
    "صبب": "pouring down heavily in abundance",
    "صحف": "written pages, scrolls, sheets",
    "صخر": "solid rock, massive boulders",
    "صفر": "yellow color, pale golden hue",
    "صلب": "backbone, spine; firm and solid",
    "صوب": "hitting the mark, true and correct",
    "صور": "horn/trumpet; shaping form and image",
    "صيف": "summer season, warm time",
    "ضحك": "laughing openly, smiling in joy",
    "ضرر": "harm, hurt, injury, distress",
    "ضعف": "weakness, feebleness; doubling",
    "ضنن": "withholding stingily, keeping back",
    "طبق": "layered stages, one above another",
    "طلع": "rising, emerging, mounting upward",
    "طهر": "purity, cleansing completely",
    "طور": "Mount (Sinai); successive stages",
    "طوف": "circling around, group, visiting by night",
    "طول": "long duration, stretching far, wealth",
    "طوي": "folding up; sacred valley of Ṭuwā",
    "عبس": "frowning, stern and harsh face",
    "عجب": "wonder, amazement, astonishment",
    "عجل": "hurrying, rushing, fleeting world",
    "عسر": "hardship, difficulty, tight distress",
    "عشو": "evening time, approaching nightfall",
    "عطو": "giving freely, generous gift",
    "عظم": "greatness, majesty; bones",
    "علو": "highness, loftiness, supreme exaltation",
    "عنب": "grapes, flourishing grapevines",
    "عيل": "poverty, pressing need, dependants",
    "غبر": "dust settling over faces; remaining",
    "غثو": "dry debris, withered stubble",
    "غدق": "copious rain, flowing abundance",
    "غرب": "setting place, west, vanishing",
    "غشو": "covering over, overwhelming wave",
    "غصص": "choking, food stuck in the throat",
    "غلل": "iron shackles, collars; deceit, nursing grudge",
    "فجج": "broad wide pass, open valley road",
    "فجر": "breaking open; wicked rebellion, dawn",
    "فرت": "fresh sweet drinkable water",
    "فرر": "fleeing, running away in escape",
    "فرق": "separating truth from falsehood, parting",
    "فسد": "corruption, ruining order and goodness",
    "فضض": "silver metal; dispersing apart",
    "فضل": "bounty, grace, extra generosity",
    "فكه": "fresh fruit; cheerful enjoyment",
    "فوز": "great success, triumph, joyful escape",
    "فيل": "elephant (mighty beast)",
    "قتر": "dark gloom, dusky smoke; stinginess",
    "قدد": "cutting cleanly; diverse sects and paths",
    "قدس": "holiness, sacred purity",
    "قرب": "nearness, drawing close, kin",
    "قرش": "tribe of Quraysh (gathering/trading)",
    "قرض": "loan, lending for future return",
    "قسر": "mighty lion; forcing by compulsion",
    "قسم": "swearing an oath; dividing shares",
    "قعد": "sitting, remaining seated; positions",
    "قلم": "writing pen, reed stylus",
    "قمر": "moon, bright night luminary",
    "قمطر": "grim, intensely distressing day",
    "قوي": "strength, firm power, vigor",
    "كأس": "drinking cup, brimming goblet",
    "كبد": "toil, struggle, hard labor",
    "كثر": "abundance, multiplying, competing for more",
    "كدح": "strenuous labor, relentless striving",
    "كرر": "returning again, repeating a cycle",
    "كرم": "honor, nobility, generous dignity",
    "كفت": "gathering and holding tightly inside",
    "كنس": "sweeping back, hiding out of sight",
    "كوب": "handleless drinking cups, goblets",
    "كوكب": "shining star, bright planet",
    "كيف": "how, in what manner or state",
    "لؤلؤ": "lustrous pearls, precious gems",
    "لبد": "crowding densely, abundant stacked mass",
    "لبس": "garment, covering; confusing truth",
    "لحد": "inclining aside, refuge, shelter",
    "لمم": "gathering greedily; minor slips",
    "لوح": "preserved tablet; scorching surface",
    "لوم": "blame, reproach, self-accusing conscience",
    "ليل": "nighttime, hours of darkness",
    "متع": "temporary enjoyment, useful provision",
    "مثل": "parable, likeness, clear example",
    "مجد": "glory, supreme honor, majesty",
    "مرض": "sickness, spiritual or bodily disease",
    "مسك": "sweet musk; holding firmly",
    "مشج": "mingled drop, blended mixture",
    "مكر": "plotting, subtle planning, scheming",
    "مكن": "firm power, secure resting place",
    "منن": "favor, blessing; reminding boastfully",
    "مني": "emitted drop; wishful longing",
    "مهد": "spreading smoothly, cradle, ease",
    "نبأ": "great news, momentous report",
    "نبت": "growing plants, sprouting from soil",
    "نثر": "scattering widely, dispersing",
    "نجم": "star, constellation, rising plant",
    "نخر": "crumbling, hollow decayed bones",
    "نخل": "date-palm trees, fruitful groves",
    "نزع": "pulling out forcefully, plucking",
    "نسر": "eagle; ancient idol Nasr",
    "نشأ": "rising up, growing, originating anew",
    "نشط": "drawing out smoothly and gently",
    "نصب": "exhausting toil; goal, standing marker",
    "نصي": "forelock, front hair of the head",
    "نضر": "radiant freshness, glowing joy",
    "نطف": "tiny fluid drop, semen-drop",
    "نفر": "small band, fleeing in alarm",
    "نمرق": "soft cushions, arrayed pillows",
    "هجر": "leaving behind, gracious parting",
    "هرب": "fleeing, running off in escape",
    "هزل": "jest, idle amusement, mockery",
    "هطع": "rushing forward, staring hurriedly",
    "هلع": "restless anxiety, extreme impatience",
    "هنأ": "wholesome enjoyment, glad satisfaction",
    "وبل": "heavy downpour, ruinous punishment",
    "وتد": "firm tent pegs, anchoring stakes",
    "وتر": "single odd number; diminishing",
    "وجه": "face, countenance, true direction",
    "وحد": "being one, single, utterly alone",
    "ورث": "inheriting, receiving after others",
    "وزر": "heavy burden of sin; safe refuge",
    "وفق": "exact harmony, fitting measure",
    "وقر": "solemn dignity, awe, grandeur",
    "وكأ": "reclining comfortably, leaning on",
    "وهج": "blazing brightly, glowing intense heat",
    "يسر": "ease, relief, making the path smooth",
}


# Curated Quranic Arabic (synonym, opposite) for ALL 534 non-preserved roots in Surahs 70–114
# Format: root -> ({"ar": ..., "en": ...}, {"ar": ..., "en": ...})
ROOT_RELATIONS = {
    "أبب": _rel("كَلَأٌ / عُشْبٌ", "pasture, green grass", "جَفَافٌ / قَحْطٌ", "barrenness, drought"),
    "أبد": _rel("سَرْمَدًا / خَالِدًا", "eternally, forever", "مُؤَقَّتًا / فَانِيًا", "temporary, fleeting"),
    "أبل": _rel("جِمَالٌ / نُوقٌ", "camels", "طَيْرٌ / هَوَامٌّ", "birds, small creatures"),
    "أبو": _rel("وَالِدٌ / جَدٌّ", "father, ancestor", "اِبْنٌ / وَلَدٌ", "son, child"),
    "أثر": _rel("اِتَّبَعَ / اِخْتَارَ", "follow, prefer", "تَرَكَ / أَعْرَضَ", "leave aside, ignore"),
    "أثم": _rel("مَعْصِيَةٌ / ذَنْبٌ", "sin, offense", "بِرٌّ / طَاعَةٌ", "righteousness, obedience"),
    "أجر": _rel("ثَوَابٌ / جَزَاءٌ", "reward, recompense", "عِقَابٌ / خُسْرَانٌ", "punishment, loss"),
    "أجل": _rel("مِيعَادٌ / أَمَدٌ", "appointed term", "فَوْرٌ / دَوَامٌ", "immediacy, no end"),
    "أحد": _rel("فَرْدٌ / وَاحِدٌ", "one, unique", "شَرِيكٌ / كَثْرَةٌ", "partner, multitude"),
    "أخذ": _rel("نَالَ / قَبَضَ", "take, seize", "تَرَكَ / أَعْطَىٰ", "leave, give away"),
    "أخر": _rel("أَجَّلَ / أَبْطَأَ", "delay, put back", "قَدَّمَ / عَجَّلَ", "bring forward, hasten"),
    "أخو": _rel("شَقِيقٌ / رَفِيقٌ", "brother, ally", "عَدُوٌّ / أَجْنَبِيٌّ", "enemy, stranger"),
    "أذن": _rel("سَمْعٌ / إِجَازَةٌ", "ear, permission", "صَمَمٌ / مَنْعٌ", "deafness, forbidding"),
    "أرك": _rel("سُرُرٌ / مَقَاعِدُ", "couches, thrones", "حَصِيرٌ / تُرَابٌ", "bare ground"),
    "أسر": _rel("مَأْسُورٌ / قَيْدٌ", "captive, bond", "طَلِيقٌ / حُرٌّ", "free, released"),
    "أصل": _rel("عَشِيٌّ / أَصِيلٌ", "late afternoon", "بُكْرَةٌ / فَجْرٌ", "early morning, dawn"),
    "أفق": _rel("سَمَاءٌ / مَدًى", "horizon, expanse", "بَاطِنٌ / دَاخِلٌ", "inner depth"),
    "ألم": _rel("وَجَعٌ / عَذَابٌ", "pain, agony", "رَاحَةٌ / نَعِيمٌ", "relief, comfort"),
    "أمد": _rel("زَمَنٌ / أَجَلٌ", "span of time", "لَحْظَةٌ / حِينٌ", "brief instant"),
    "أنث": _rel("مَرْأَةٌ / بِنْتٌ", "female, woman", "ذَكَرٌ / رَجُلٌ", "male, man"),
    "أني": _rel("حَمِيمٌ / قِدْرٌ", "boiling, vessel", "بَارِدٌ / صَقِيعٌ", "cool, freezing"),
    "أهل": _rel("آلٌ / جَدِيرٌ", "family, worthy", "غَرِيبٌ / مَحْرُومٌ", "stranger, unworthy"),
    "أوب": _rel("مَرْجِعٌ / مَصِيرٌ", "place of return", "مَهْرَبٌ / فِرَارٌ", "escape, flight"),
    "أول": _rel("سَابِقٌ / مَبْدَأٌ", "first, former", "آخِرٌ / مُتَأَخِّرٌ", "last, later"),
    "أون": _rel("ٱلْوَقْتُ ٱلْحَاضِرُ", "this present moment", "غَدًا / قَدِيمًا", "later, long ago"),
    "بتر": _rel("مَقْطُوعُ ٱلْأَثَرِ", "cut off without trace", "ذُو كَوْثَرٍ", "blessed with abundance"),
    "بتل": _rel("تَفَرَّغَ / أَخْلَصَ", "devote wholly", "اِنْشَغَلَ / تَشَتَّتَ", "be distracted"),
    "بحر": _rel("يَمٌّ / خِضَمٌّ", "vast sea, ocean", "بَرٌّ / يَابِسَةٌ", "dry land, desert"),
    "بخس": _rel("نَقْصٌ / غَبْنٌ", "unfair loss, shortchange", "وَفَاءٌ / زِيَادَةٌ", "full measure, increase"),
    "بخل": _rel("شَحَّ / مَنَعَ", "withhold stingily", "أَنفَقَ / جَادَ", "spend generously"),
    "بدل": _rel("غَيَّرَ / عَوَّضَ", "replace, exchange", "أَبْقَىٰ / ثَبَّتَ", "keep unchanged"),
    "برأ": _rel("خَلِيقَةٌ / بَرِيءٌ", "creature, innocent", "خَالِقٌ / آثِمٌ", "Creator, guilty"),
    "برج": _rel("كَوَاكِبُ / مَنَازِلُ", "constellations, mansions", "هَاوِيَةٌ / قَاعٌ", "low pit, abyss"),
    "برد": _rel("قُرٌّ / لَطَافَةٌ", "coolness, relief", "حَرٌّ / سَعِيرٌ", "scorching heat"),
    "برر": _rel("صَالِحُونَ / أَتْقِيَاءُ", "righteous, dutiful", "فُجَّارٌ / عُصَاةٌ", "wicked, rebellious"),
    "برز": _rel("ظَهَرَ / بَانَ", "appear plainly", "اِخْتَفَىٰ / تَوَارَىٰ", "hide, stay unseen"),
    "برق": _rel("لَمَعَ / بَهِرَ", "flash, dazzle", "خَبَا / أَظْلَمَ", "dim, grow dark"),
    "بسر": _rel("عَبَسَ / قَطَّبَ", "scowl grimly", "بَسَمَ / أَشْرَقَ", "smile, beam brightly"),
    "بسط": _rel("مَدَّ / وَسَّعَ", "spread out wide", "قَبَضَ / ضَيَّقَ", "clench, constrict"),
    "بشر": _rel("إِنسَانٌ / بَشَّرَ", "mankind, glad tidings", "مَلَكٌ / أَنذَرَ", "angel, warn"),
    "بطش": _rel("أَخْذٌ شَدِيدٌ", "severe seizing grip", "رِفْقٌ / عَفْوٌ", "gentleness, pardon"),
    "بعث": _rel("أَحْيَا / أَرْسَلَ", "raise up, send out", "أَمَاتَ / حَبَسَ", "put to death, hold back"),
    "بعد": _rel("نَائٍ / تَالٍ", "distant, after", "قَرِيبٌ / قَبْلَ", "near, before"),
    "بغي": _rel("طَلَبَ / جَاوَزَ", "seek, transgress", "زَهِدَ / عَدَلَ", "refrain, act justly"),
    "بقي": _rel("دَامَ / خَلَدَ", "remain, endure", "فَنِيَ / زَالَ", "perish, vanish"),
    "بكر": _rel("غُدُوٌّ / صَبَاحٌ", "early morning", "أَصِيلٌ / عَشِيٌّ", "late evening"),
    "بلد": _rel("دِيَارٌ / قُرًى", "cities, lands", "قَفْرٌ / فَلَاةٌ", "empty wilderness"),
    "بلغ": _rel("أَوصَلَ / وَصَلَ", "convey, reach", "كَتَمَ / قَصَرَ", "conceal, fall short"),
    "بلو": _rel("اِخْتَبَرَ / اِمْتَحَنَ", "test, put on trial", "أَهْمَلَ / عَافَىٰ", "leave untested, spare"),
    "بنن": _rel("أَطْرَافُ ٱلْأَصَابِعِ", "fingertips", "جَسَدٌ كُلُّهُ", "whole body"),
    "بني": _rel("أَوْلَادٌ / شَيَّدَ", "children, build up", "عَقْمٌ / هَدَمَ", "childless, demolish"),
    "بوب": _rel("مَدَاخِلُ / فُتُحَاتٌ", "gateways, doors", "سُدٌّ / جِدَارٌ", "sealed wall, barrier"),
    "بيت": _rel("دَارٌ / مَسْكَنٌ", "house, dwelling", "عَرَاءٌ / قَفْرٌ", "open barren ground"),
    "تبب": _rel("هَلَكَ / خَسِرَ", "perish, be ruined", "نَجَا / أَفْلَحَ", "survive, succeed"),
    "تبر": _rel("هَلَاكٌ / خَسَارٌ", "utter ruin", "فَلَاحٌ / نَجَاةٌ", "success, rescue"),
    "تبع": _rel("اِقْتَدَىٰ / سَارَ", "follow after", "خَالَفَ / تَوَلَّىٰ", "oppose, turn away"),
    "تحت": _rel("أَسْفَلَ / دُونَ", "beneath, below", "فَوْقَ / أَعْلَىٰ", "above, higher"),
    "ترب": _rel("ثَرًى / أَقْرَانٌ", "dust, matched peers", "سَمَاءٌ / مُخْتَلِفٌ", "sky, mismatched"),
    "ترق": _rel("عِظَامُ ٱلصَّدْرِ", "collarbones", "قَدَمَانِ / أَسْفَلُ", "feet, lower body"),
    "ترك": _rel("ذَرَ / أَبْقَىٰ", "leave behind", "أَخَذَ / لَزِمَ", "take, hold onto"),
    "تسع": _rel("عَدَدُ تِسْعَةٍ", "number nine", "وَاحِدٌ / قَلِيلٌ", "one, single"),
    "تلو": _rel("قَرَأَ / تَبِعَ", "recite, follow", "صَمَتَ / سَبَقَ", "stay silent, precede"),
    "توب": _rel("أَنَابَ / رَجَعَ", "repent, turn back", "أَصَرَّ / تَمَادَىٰ", "persist in sin"),
    "تين": _rel("ثَمَرٌ مُبَارَكٌ", "blessed fig fruit", "شَوْكٌ / ضَرِيعٌ", "thorns, bitter shrub"),
    "ثبر": _rel("وَيْلٌ / هَلَاكٌ", "ruin, woe", "بُشْرَىٰ / نَجَاةٌ", "glad tidings, safety"),
    "ثجج": _rel("غَزِيرٌ / مُنهَمِرٌ", "pouring abundantly", "قَحْطٌ / جَفَافٌ", "dryness, drought"),
    "ثقب": _rel("مُضِيءٌ / لَامِعٌ", "piercingly bright", "خَافِتٌ / مُنطَفِئٌ", "dim, extinguished"),
    "ثلث": _rel("جُزْءٌ مِن ثَلَاثَةٍ", "one third share", "كُلٌّ / تَامٌّ", "whole, entire"),
    "ثوب": _rel("لِبَاسٌ / رِدَاءٌ", "garment, clothing", "عُرْيٌ / تَجَرُّدٌ", "nakedness, bare"),
    "جحم": _rel("سَعِيرٌ / نَارٌ", "blazing Hellfire", "جَنَّةٌ / نَعِيمٌ", "Garden of Bliss"),
    "جدث": _rel("قُبُورٌ / أَضْرِحَةٌ", "graves, tombs", "بَيْتٌ / عُمْرَانٌ", "living home"),
    "جري": _rel("سَالَتْ / سَارَتْ", "flow, run along", "وَقَفَتْ / جَمَدَتْ", "halt, freeze still"),
    "جزع": _rel("هَلَعٌ / فَزَعٌ", "impatient panic", "صَبْرٌ / طُمَأْنِينَةٌ", "patience, calm"),
    "جلو": _rel("كَشَفَ / أَظْهَرَ", "reveal, display brightly", "غَطَّىٰ / أَخْفَىٰ", "cover, hide away"),
    "جمل": _rel("حَسَنٌ / كَرِيمٌ", "gracious, noble", "قَبِيحٌ / فَظٌّ", "harsh, ugly"),
    "جمم": _rel("كَثِيرٌ / وَافِرٌ", "immense, abundant", "قَلِيلٌ / نَزْرٌ", "scarce, meager"),
    "جند": _rel("عَسَاكِرُ / جُيُوشٌ", "armies, hosts", "فَرْدٌ / أَعْزَلُ", "lone, unarmed"),
    "جهر": _rel("عَلَنٌ / صَرَاحَةٌ", "openly, publicly", "سِرٌّ / إِخْفَاءٌ", "secretly, hidden"),
    "جوب": _rel("قَطَعَ / نَحَتَ", "carve out, respond", "تَرَكَ / صَمَتَ", "leave intact, silent"),
    "جور": _rel("أَنقَذَ / حَمَىٰ", "protect, shelter", "أَسْلَمَ / أَهْلَكَ", "abandon, destroy"),
    "جوع": _rel("مَسْغَبَةٌ / طَوًى", "hunger, famine", "شِبَعٌ / إِطْعَامٌ", "fullness, feeding"),
    "جيأ": _rel("أَتَىٰ / حَضَرَ", "come, arrive", "ذَهَبَ / اِنصَرَفَ", "depart, leave"),
    "جيد": _rel("عُنُقٌ / رَقَبَةٌ", "neck, throat", "قَدَمٌ / عَقِبٌ", "foot, heel"),
    "حبل": _rel("وَتَرٌ / مَسَدٌ", "rope, cord", "مُنفَصِلٌ / مَقْطُوعٌ", "severed, unbound"),
    "حجب": _rel("مَمْنُوعُونَ / مَسْتُورُونَ", "veiled, shut out", "مُقَرَّبُونَ / مُشَاهِدُونَ", "brought near, seeing"),
    "حجر": _rel("صَخْرٌ / عَقْلٌ", "stone, sound mind", "تُرَابٌ / سَفَهٌ", "soft dust, folly"),
    "حدق": _rel("بَسَاتِينُ / جَنَّاتٌ", "lush gardens", "صَحْرَاءُ / قَفْرٌ", "barren desert"),
    "حرر": _rel("دِيبَاجٌ / عَتِيقٌ", "fine silk, free", "خَشِنٌ / عَبْدٌ", "rough cloth, slave"),
    "حرس": _rel("حُفَّاظٌ / حُمَاةٌ", "guards, protectors", "لُصُوصٌ / مُغِيرُونَ", "raiders, intruders"),
    "حرق": _rel("لَهَبٌ / اِشْتِعَالٌ", "burning blaze", "بَرْدٌ / سَلَامٌ", "coolness, safety"),
    "حرك": _rel("هَزَّ / أَدَارَ", "move, stir", "سَكَنَ / ثَبَّتَ", "keep still, freeze"),
    "حرم": _rel("مَمْنُوعٌ / مُقَدَّسٌ", "deprived, sacred", "مَرْزُوقٌ / حَلَالٌ", "blessed, lawful"),
    "حري": _rel("قَصَدَ / طَلَبَ", "seek earnestly", "أَعْرَضَ / غَفَلَ", "neglect, drift away"),
    "حسب": _rel("ظَنَّ / قَدَّرَ", "suppose, reckon", "أَيْقَنَ / تَحَقَّقَ", "know for certain"),
    "حسد": _rel("حِقْدٌ / غَيْظٌ", "envy, resentment", "غِبْطَةٌ / مَحَبَّةٌ", "goodwill, love"),
    "حشر": _rel("جَمَعَ / سَاقَ", "gather together", "فَرَّقَ / شَتَّتَ", "scatter, disperse"),
    "حصي": _rel("عَدَّ / ضَبَطَ", "count exactly", "أَغْفَلَ / أَضَاعَ", "miss, lose track"),
    "حضر": _rel("قَدَّمَ / جَلَبَ", "bring forward, present", "غَابَ / أَخْفَىٰ", "be absent, conceal"),
    "حضض": _rel("حَثَّ / شَجَّعَ", "urge, encourage", "ثَبَّطَ / مَنَعَ", "discourage, hinder"),
    "حطب": _rel("وَقُودٌ / هَشِيمٌ", "firewood, fuel", "مَاءٌ / إِطْفَاءٌ", "water, quenching"),
    "حطم": _rel("سَحَقَ / كَسَرَ", "crush, shatter", "أَصْلَحَ / رَمَّمَ", "mend, keep intact"),
    "حفر": _rel("بِدَايَةٌ / حَالٌ أُولَىٰ", "former state", "نِهَايَةٌ / فَنَاءٌ", "final end, ruin"),
    "حفظ": _rel("صَانَ / رَعَىٰ", "guard, preserve", "أَضَاعَ / أَهْمَلَ", "neglect, lose"),
    "حقب": _rel("دُهُورٌ / أَعْصَارٌ", "long ages", "سَاعَةٌ / لَحْظَةٌ", "brief hour"),
    "حكم": _rel("قَضَاءٌ / حِكْمَةٌ", "judgment, wisdom", "فَوْضَىٰ / طَيْشٌ", "lawlessness, folly"),
    "حلل": _rel("مُبَاحٌ / طَلِيقٌ", "lawful, free", "حَرَامٌ / مُقَيَّدٌ", "forbidden, bound"),
    "حلي": _rel("زَيَّنَ / جَمَّلَ", "adorn, beautify", "شَوَّهَ / جَرَّدَ", "mar, strip bare"),
    "حمر": _rel("دَوَابٌّ / عِيرٌ", "donkeys", "خَيْلٌ / صَافِنَاتٌ", "swift horses"),
    "حمل": _rel("رَفَعَ / أَثْقَلَ", "carry, bear load", "وَضَعَ / أَلْقَىٰ", "set down, unload"),
    "حمم": _rel("صَدِيقٌ / حَارٌّ", "close friend, boiling", "عَدُوٌّ / بَارِدٌ", "foe, cool"),
    "حنف": _rel("مُسْتَقِيمٌ / مُوَحِّدٌ", "upright, pure monotheist", "مُشْرِكٌ / مُنحَرِفٌ", "polytheist, deviant"),
    "حور": _rel("رَجَعَ / عَادَ", "return, turn back", "مَضَىٰ / خَلَدَ", "pass away, stay gone"),
    "حوط": _rel("أَحْدَقَ / شَمِلَ", "encompass fully", "خَرَجَ / نَفَذَ", "escape beyond"),
    "حوي": _rel("أَسْوَدُ / يَابِسٌ", "darkened, withered", "أَخْضَرُ / نَضِرٌ", "fresh green"),
    "حين": _rel("زَمَانٌ / فَتْرَةٌ", "period, time span", "أَبَدٌ / سَرْمَدٌ", "endless eternity"),
    "حيي": _rel("عَاشَ / بَقِيَ", "live, have life", "مَاتَ / فَنِيَ", "die, perish"),
    "ختم": _rel("طَابَعٌ / غِلَاقٌ", "seal, closure", "فَتْحٌ / كَشْفٌ", "opening, unsealing"),
    "خدد": _rel("خَندَقٌ / شَقٌّ", "dug trench, pit", "سَطْحٌ / مُمَهَّدٌ", "level plain"),
    "خسف": _rel("أَظْلَمَ / ذَهَبَ ضَوْءُهُ", "eclipse, darken", "أَضَاءَ / أَشْرَقَ", "shine brightly"),
    "خشع": _rel("خَاضِعٌ / ذَلِيلٌ", "humbled, reverent", "مُسْتَكْبِرٌ / مُتَعَالٍ", "arrogant, haughty"),
    "خشي": _rel("خَافَ / رَهِبَ", "fear with awe", "أَمِنَ / اِطْمَأَنَّ", "feel safe, unafraid"),
    "خضر": _rel("نَاضِرٌ / أَخْضَرُ", "lush green", "أَصْفَرُ / يَابِسٌ", "parched, withered"),
    "خطأ": _rel("ذَنْبٌ / زَلَّةٌ", "sin, mistake", "صَوَابٌ / حَسَنَةٌ", "right deed, accuracy"),
    "خطب": _rel("كَلامٌ / حَدِيثٌ", "address, weighty matter", "صَمْتٌ / سُكُوتٌ", "silence"),
    "خلص": _rel("صَادِقٌ / نَقِيٌّ", "sincere, pure", "مُرَاءٍ / مَشُوبٌ", "insincere, mixed"),
    "خلو": _rel("فَرَغَ / صَفِرَ", "become empty", "اِمْتَلَأَ / اِزْدَحَمَ", "fill up, crowd"),
    "خمس": _rel("عَدَدُ خَمْسِينَ", "fifty", "قَلِيلٌ / وَاحِدٌ", "few, one"),
    "خنس": _rel("تَرَاجَعَ / اِسْتَتَرَ", "retreat, hide back", "ظَهَرَ / أَقْبَلَ", "appear, advance"),
    "خوض": _rel("خَرَصَ / لَغَا", "indulge in idle talk", "أَمسَكَ / صَدَقَ", "restrain speech, speak truth"),
    "خيب": _rel("خَسِرَ / أَخْفَقَ", "fail, lose out", "أَفْلَحَ / فَازَ", "succeed, triumph"),
    "دثر": _rel("تَغَطَّىٰ / تَلَفَّفَ", "wrap oneself up", "تَجَرَّدَ / بَرَزَ", "uncover, step out"),
    "دحو": _rel("بَسَطَ / مَهَّدَ", "spread out smoothly", "طَوَىٰ / قَبَضَ", "fold up, compress"),
    "دخل": _rel("وَلَجَ / وَرَدَ", "enter, go in", "خَرَجَ / صَدَرَ", "exit, come out"),
    "درر": _rel("غَزِيرٌ / وَافِرٌ", "abundant flowing rain", "قَحْطٌ / جَدْبٌ", "drought, barren"),
    "دسو": _rel("أَخْفَىٰ / أَفْسَدَ", "bury, corrupt", "زَكَّىٰ / أَظْهَرَ", "purify, elevate"),
    "دعع": _rel("دَفَعَ بِعُنفٍ", "push away harshly", "أَكْرَمَ / رَحَّبَ", "honor, welcome"),
    "دفع": _rel("مَانِعٌ / رَادٌّ", "repeller, preventer", "جَالِبٌ / مُسَهِّلٌ", "bringer, enabler"),
    "دفق": _rel("مَندَفِعٌ / مُتَدَفِّقٌ", "gushing, surging", "رَاكِدٌ / سَاكِنٌ", "stagnant, still"),
    "دكك": _rel("سُوِّيَ / سُحِقَ", "leveled, crushed", "شُيِّدَ / أُرْسِيَ", "built tall, firmly set"),
    "دمدم": _rel("أَطْبَقَ / أَهْلَكَ", "crush utterly", "أَنجَىٰ / حَمَىٰ", "rescue, spare"),
    "دهر": _rel("زَمَانٌ / عَصْرٌ", "age, long time", "لَحْظَةٌ / هُنَيْهَةٌ", "fleeting moment"),
    "دهق": _rel("مَمْلُوءٌ / مُتْرَعٌ", "full to the brim", "فَارِغٌ / خَالٍ", "empty"),
    "دور": _rel("سَاكِنٌ / أَهْلُ دَارٍ", "inhabitant, dweller", "خَلَاءٌ / قَفْرٌ", "empty ruin"),
    "دوم": _rel("مُسْتَمِرٌّ / ثَابِتٌ", "constant, steady", "مُنقَطِعٌ / عَارِضٌ", "broken off, passing"),
    "ذلل": _rel("خُضُوعٌ / دَنَا", "humiliation, bowed low", "عِزَّةٌ / شُمُوخٌ", "honor, lofty pride"),
    "ذنب": _rel("إِثْمٌ / خَطِيئَةٌ", "sin, offense", "طَاعَةٌ / حَسَنَةٌ", "obedience, good deed"),
    "ذهب": _rel("مَضَىٰ / سَارَ", "go away, depart", "أَتَىٰ / بَقِيَ", "come, remain"),
    "رتل": _rel("قَرَأَ بِتَأَنٍّ", "recite clearly and calmly", "عَجِلَ / هَذَرَ", "rush, mumble"),
    "رجز": _rel("أَذًى / شِرْكٌ", "impurity, filth", "طُهْرٌ / نَقَاءٌ", "purity, cleanliness"),
    "رجف": _rel("اِهْتَزَّ / زُلْزِلَ", "quake, shudder", "ثَبَتَ / اِسْتَقَرَّ", "stay steady, calm"),
    "رجل": _rel("إِنسَانٌ / ذَكَرٌ", "man, foot", "اِمْرَأَةٌ / رَاكِبٌ", "woman, rider"),
    "رجم": _rel("مَطْرُودٌ / مَلْعُونٌ", "cast out, accursed", "مُقَرَّبٌ / مَرْحُومٌ", "favored, blessed"),
    "رجو": _rel("أَمَّلَ / تَوَقَّعَ", "hope, expect", "يَئِسَ / قَنَطَ", "despair, lose hope"),
    "رحق": _rel("شَرَابٌ صَافٍ", "pure clear drink", "غَسَّاقٌ / كَدِرٌ", "foul, bitter drink"),
    "رحل": _rel("سَفَرٌ / اِنتِقَالٌ", "journey, departure", "إِقَامَةٌ / ثَبَاتٌ", "staying home, settling"),
    "ردد": _rel("أَعَادَ / أَرْجَعَ", "return, send back", "أَمسَكَ / أَبْقَىٰ", "keep, hold forward"),
    "ردف": _rel("تَالِيَةٌ / تَابِعَةٌ", "following, next", "سَابِقَةٌ / أُولَىٰ", "first, preceding"),
    "ردي": _rel("سَقَطَ / هَلَكَ", "fall to ruin", "نَجَا / اِرْتَفَعَ", "escape, rise"),
    "رسل": _rel("بَعَثَ / وَفَدَ", "send, messenger", "أَمسَكَ / حَبَسَ", "hold back, detain"),
    "رسو": _rel("ثَابِتَاتٌ / أَثْبَتَ", "firmly anchored", "زَائِلَاتٌ / مَائِلَاتٌ", "shifting, drifting"),
    "رشد": _rel("هُدًى / صَوَابٌ", "right guidance", "غَيٌّ / ضَلَالٌ", "error, straying"),
    "رصد": _rel("رَاقِبٌ / حَارِسٌ", "watcher, guard", "غَافِلٌ / مُهْمِلٌ", "heedless, unguarded"),
    "رعي": _rel("حَفِظَ / كَلَأَ", "keep, tend pasture", "أَهْمَلَ / أَضَاعَ", "neglect, abandon"),
    "رغب": _rel("أَقْبَلَ / طَمِعَ", "turn eagerly to", "زَهِدَ / أَعْرَضَ", "turn away from"),
    "رفع": _rel("أَعْلَىٰ / سَمَا", "raise, exalt", "خَفَضَ / وَضَعَ", "lower, humble"),
    "رقب": _rel("عُنُقٌ / عِتْقٌ", "neck, freeing slave", "أَسْرٌ / قَيْدٌ", "bondage, fetter"),
    "رقم": _rel("مَكْتُوبٌ / مُسَطَّرٌ", "written, inscribed", "مَمْحُوٌّ / مُبْهَمٌ", "erased, blank"),
    "رقي": _rel("شَافٍ / طَبِيبٌ", "healer, rising", "مُمْرِضٌ / سَاقِطٌ", "harmful, falling"),
    "ركب": _rel("صَنَعَ / صَعِدَ", "compose, embark", "فَكَّ / نَزَلَ", "dismantle, descend"),
    "ركع": _rel("اِنحَنَىٰ / خَضَعَ", "bow humbly", "تَكَبَّرَ / أَبَىٰ", "stand proud, refuse"),
    "رمي": _rel("أَلْقَىٰ / قَذَفَ", "hurl, cast", "أَمسَكَ / تَلَقَّىٰ", "catch, hold back"),
    "رهق": _rel("غَشِيَ / إِثْمٌ", "overwhelm, burden", "يُسْرٌ / خِفَّةٌ", "ease, relief"),
    "رهن": _rel("مُرْتَبِطٌ / مَكْفُولٌ", "pledged, held liable", "بَرِيءٌ / طَلِيقٌ", "free, unburdened"),
    "رين": _rel("صَدَأٌ / غِطَاءٌ", "stain, coating", "جَلَاءٌ / نَقَاءٌ", "clarity, purity"),
    "زبن": _rel("مَلَائِكَةُ ٱلْعَذَابِ", "stern angels of Hell", "مَلَائِكَةُ ٱلرَّحْمَةِ", "angels of mercy"),
    "زجر": _rel("نَهْرٌ / صَيْحَةٌ", "rebuke, sharp cry", "تَلَطُّفٌ / سَكِينَةٌ", "gentle hush, calm"),
    "زرب": _rel("بُسُطٌ / فُرُشٌ", "fine carpets", "صَعِيدٌ / تُرَابٌ", "bare dusty ground"),
    "زكو": _rel("طَهَّرَ / نَمَّىٰ", "purify, grow", "دَسَّىٰ / نَجَّسَ", "corrupt, taint"),
    "زلف": _rel("أُدْنِيَتْ / قُرِّبَتْ", "brought near", "أُبْعِدَتْ / نَأَتْ", "pushed far away"),
    "زمل": _rel("تَلَفَّفَ / تَدَثَّرَ", "wrap in cloak", "اِنكَشَفَ / قَامَ", "uncover, rise up"),
    "زمهر": _rel("بَرْدٌ قَارِسٌ", "bitter freezing cold", "سَعِيرٌ / حَمِيمٌ", "scorching heat"),
    "زوج": _rel("شَرِيكٌ / قَرِينٌ", "spouse, pair", "فَرْدٌ / وَحِيدٌ", "single, alone"),
    "زور": _rel("قَصَدَ / طَافَ", "visit, draw near", "هَجَرَ / تَبَاعَدَ", "desert, stay away"),
    "زيت": _rel("شَجَرَةٌ مُبَارَكَةٌ", "olive tree/oil", "عَوْسَجٌ / يَبَاسٌ", "dry thornbush"),
    "زيد": _rel("نَمَّىٰ / أَكْثَرَ", "increase, add", "نَقَصَ / قَلَّلَ", "decrease, lessen"),
    "سأل": _rel("اِسْتَفْهَمَ / طَلَبَ", "ask, inquire", "أَجَابَ / أَعْطَىٰ", "answer, give"),
    "سبت": _rel("رَاحَةٌ / هُدُوءٌ", "rest, stillness", "عَمَلٌ / كَدْحٌ", "labor, striving"),
    "سبع": _rel("عَدَدُ سَبْعَةٍ", "number seven", "فَرْدٌ / وَاحِدٌ", "one, single"),
    "سبق": _rel("تَقَدَّمَ / فَاتَ", "outstrip, race ahead", "تَأَخَّرَ / تَخَلَّفَ", "lag behind"),
    "سبل": _rel("طَرِيقٌ / مَسْلَكٌ", "path, clear road", "مَتَاهَةٌ / ضَلَالٌ", "dead end, straying"),
    "سجر": _rel("مُلِئَتْ / أُشْعِلَتْ", "overflow, ignite", "غَارَتْ / خَمَدَتْ", "dry up, die down"),
    "سجل": _rel("طِينٌ مَطْبُوخٌ", "baked inscribed clay", "رَمْلٌ / هَبَاءٌ", "loose sand, dust"),
    "سجن": _rel("حَبْسٌ / دِيوَانُ ٱلْفُجَّارِ", "prison, low register", "عِلِّيُّونَ / حُرِّيَّةٌ", "high register, freedom"),
    "سجو": _rel("سَكَنَ / أَظْلَمَ", "settle calmly dark", "تَجَلَّىٰ / أَشْرَقَ", "brighten, dawn"),
    "سحر": _rel("خِدَاعٌ / وَهْمٌ", "magic, illusion", "حَقٌّ / مُعْجِزَةٌ", "truth, clear sign"),
    "سدي": _rel("مُهْمَلًا / بِلَا غَايَةٍ", "left aimless", "مُحَاسَبًا / مَأْمُورًا", "held accountable"),
    "سرب": _rel("وَهْمٌ / سَرَابٌ", "mirage, illusion", "مَاءٌ حَقِيقِيٌّ", "real flowing water"),
    "سرج": _rel("مِصْبَاحٌ / نُورٌ", "bright lamp", "ظُلْمَةٌ / عَتَمَةٌ", "darkness, gloom"),
    "سرر": _rel("أَخْفَىٰ / نَاجَىٰ", "confide secretly", "أَعْلَنَ / جَهَرَ", "announce openly"),
    "سرع": _rel("عَاجِلِينَ / مُبَادِرِينَ", "racing rapidly", "بَطِيئِينَ / مُتَثَاقِلِينَ", "slow, hesitant"),
    "سري": _rel("مَضَىٰ / مَشَىٰ لَيْلًا", "pass, travel by night", "ثَبَتَ / أَقَامَ", "stay put, linger"),
    "سطح": _rel("مُدَّتْ / بُسِطَتْ", "spread out flat", "كُوِّرَتْ / طُوِيَتْ", "folded, heaped up"),
    "سطر": _rel("قِصَصٌ / مُهَيْمِنٌ", "tales, controller", "وَحْيٌ / نَذِيرٌ", "revelation, warner"),
    "سعر": _rel("جَحِيمٌ / لَظًى", "blazing fire", "بَرْدٌ / جَنَّةٌ", "coolness, garden"),
    "سعي": _rel("عَمِلَ / جَهِدَ", "strive, exert effort", "قَعَدَ / كَسِلَ", "sit idle, neglect"),
    "سغب": _rel("جُوعٌ شَدِيدٌ", "severe famine", "شِبَعٌ / خِصْبٌ", "plenty, fullness"),
    "سفر": _rel("أَضَاءَ / كَتَبَةٌ", "brighten, scribes", "أَظْلَمَ / مُنكِرٌ", "darken, denier"),
    "سفع": _rel("جَذَبَ / أَخَذَ", "drag, seize sharply", "أَطْلَقَ / رَفَعَ", "release, lift gently"),
    "سفل": _rel("أَدْنَىٰ / هَابِطٌ", "lowest, debased", "أَعْلَىٰ / رَفِيعٌ", "highest, exalted"),
    "سفه": _rel("جَاهِلٌ / طَائِشٌ", "foolish, reckless", "حَكِيمٌ / رَشِيدٌ", "wise, sound-minded"),
    "سقي": _rel("أَرْوَىٰ / شَرَابٌ", "give drink, quench", "أَظْمَأَ / مَنَعَ", "leave thirsty, deny"),
    "سلسل": _rel("أَغْلَالٌ / قُيُودٌ", "chains, fetters", "إِطْلَاقٌ / سَعَةٌ", "freedom, release"),
    "سلك": _rel("مَضَىٰ / أَدْخَلَ", "walk along, lead into", "تَوَقَّفَ / أَخْرَجَ", "halt, bring out"),
    "سلم": _rel("أَخْلَصَ / أَمِنَ", "submit, peace", "كَبُرَ / حَرْبٌ", "rebel, conflict"),
    "سمك": _rel("سَقْفٌ / اِرْتِفَاعٌ", "high ceiling, height", "قَاعٌ / أَسَاسٌ", "floor, foundation"),
    "سمن": _rel("أَشْبَعَ / غَذَّىٰ", "nourish, fatten", "أَهْزَلَ / أَجَاعَ", "starve, weaken"),
    "سنم": _rel("عَيْنٌ رَفِيعَةٌ", "lofty spring (Tasnīm)", "غَسَّاقٌ / حَمِيمٌ", "scalding drink"),
    "سهر": _rel("سَاحَةُ ٱلْحَشْرِ / يَقَظَةٌ", "open plain, awake", "نَوْمٌ / غَفْلَةٌ", "sleep, unawareness"),
    "سور": _rel("حُلِيٌّ / أَسَاوِرُ", "bracelets, jewelry", "أَغْلَالٌ / قُيُودٌ", "iron shackles"),
    "سوط": _rel("عَذَابٌ شَدِيدٌ", "scourge, lash", "رَحْمَةٌ / لُطْفٌ", "mercy, gentleness"),
    "سوع": _rel("يَوْمُ ٱلْقِيَامَةِ / وَقْتٌ", "the Hour, moment", "ٱلدُّنْيَا / خُلْدٌ", "this life, timeless"),
    "شأم": _rel("شِمَالٌ / مَيْسَرَةٌ", "left side", "يَمِينٌ / مَيْمَنَةٌ", "right side"),
    "شأن": _rel("أَمْرٌ / حَالٌ", "pressing affair", "فَرَاغٌ / أَمْنٌ", "leisure, calm"),
    "شتو": _rel("بَرْدٌ / قُرٌّ", "winter, cold season", "صَيْفٌ / حَرٌّ", "summer, warmth"),
    "شرب": _rel("نَهِلَ / اِرْتَوَىٰ", "drink, quench thirst", "ظَمِئَ / صَامَ", "thirst, abstain"),
    "شرح": _rel("وَسَّعَ / فَتَحَ", "expand, open wide", "ضَيَّقَ / أَغْلَقَ", "constrict, close"),
    "شرق": _rel("مَطْلِعٌ / فَجْرٌ", "east, rising place", "مَغْرِبٌ / أُفُولٌ", "west, setting"),
    "شرك": _rel("نِدٌّ / مَثِيلٌ", "partner, equal rival", "تَوْحِيدٌ / إِخْلَاصٌ", "pure monotheism"),
    "شطط": _rel("ظُلْمٌ / إِسْرَافٌ", "excessive lie/wrong", "قَصْدٌ / حَقٌّ", "balance, truth"),
    "شطن": _rel("إِبْلِيسُ / غَاوٍ", "rebel, Satan", "مَلَكٌ / هَادٍ", "angel, guide"),
    "شعب": _rel("أَفْرُعٌ / شُعَبٌ", "forked columns", "وَاحِدٌ / مُجْتَمِعٌ", "single, unified"),
    "شفق": _rel("حُمْرَةُ ٱلْغُرُوبِ / خَوْفٌ", "twilight, fearful awe", "فَجْرٌ / أَمْنٌ", "dawn, security"),
    "شفه": _rel("فَمٌ / لَفْظٌ", "lips, mouth", "صَمْتٌ / إِطْبَاقٌ", "silence, sealed"),
    "شقق": _rel("فَلَقَ / صَدَعَ", "split open, cleave", "رَتَقَ / جَمَعَ", "seal shut, join"),
    "شقو": _rel("تَعِيسٌ / فَاجِرٌ", "wretched, doomed", "سَعِيدٌ / تَقِيٌّ", "blessed, righteous"),
    "شمخ": _rel("شَاهِقٌ / عَالٍ", "towering, lofty", "مُتَطَامِنٌ / مُنخَفِضٌ", "low, flat"),
    "شمس": _rel("سِرَاجٌ وَهَّاجٌ", "radiant sun", "قَمَرٌ / لَيْلٌ", "moon, night"),
    "شمل": _rel("يَسَارٌ / مَشْأَمَةٌ", "left hand", "يَمِينٌ / مَيْمَنَةٌ", "right hand"),
    "شنأ": _rel("بُغْضٌ / عَدَاوَةٌ", "hatred, hostility", "مَحَبَّةٌ / مَوَدَّةٌ", "love, affection"),
    "شهب": _rel("شَرَرٌ / نُجُومٌ رَامِيَةٌ", "flaming shooting star", "سُكُونٌ / ظَلَامٌ", "still darkness"),
    "شهر": _rel("ثَلَاثُونَ يَوْمًا", "one month", "يَوْمٌ / لَيْلَةٌ", "single day/night"),
    "شهو": _rel("أَحَبَّ / تَمَنَّىٰ", "desire, long for", "كَرِهَ / زَهِدَ", "dislike, abstain"),
    "شوي": _rel("جِلْدُ ٱلرَّأْسِ", "scalp, outer skin", "عَظْمٌ / لُبٌّ", "marrow, core"),
    "شيب": _rel("هَرَمٌ / بَيَاضُ ٱلشَّعْرِ", "gray hair, old age", "شَبَابٌ / فُتُوَّةٌ", "youth, vigor"),
    "صبب": _rel("سَكَبَ / أَنزَلَ", "pour abundantly", "حَبَسَ / قَطَعَ", "withhold, stop"),
    "صبع": _rel("أَنَامِلُ / بَنَانٌ", "fingers, digits", "كَفٌّ / ذِرَاعٌ", "palm, forearm"),
    "صحب": _rel("زَوْجٌ / رَفِيقٌ", "companion, spouse", "عَدُوٌّ / غَرِيبٌ", "enemy, stranger"),
    "صحف": _rel("كُتُبٌ / أَوْرَاقٌ", "scrolls, pages", "أُمِّيَّةٌ / نِسْيَانٌ", "unwritten, forgotten"),
    "صخخ": _rel("صَيْحَةٌ عَظِيمَةٌ", "deafening blast", "هَمْسٌ / سُكُونٌ", "whisper, quiet"),
    "صخر": _rel("حِجَارَةٌ صَلْبَةٌ", "solid rocks", "رَمْلٌ / طِينٌ", "soft sand, clay"),
    "صدع": _rel("شَقٌّ / اِنفِتَاحٌ", "cracking open", "اِلتِئَامٌ / إِغْلَاقٌ", "sealing closed"),
    "صدي": _rel("أَقْبَلَ / اِهْتَمَّ", "give eager attention", "أَعْرَضَ / تَلَهَّىٰ", "ignore, turn away"),
    "صرر": _rel("ثَبَتَ عَلَىٰ / دَاوَمَ", "persist stubbornly", "تَابَ / أَقْلَعَ", "repent, stop"),
    "صعد": _rel("مَشَقَّةٌ / عَذَابٌ شَاقٌّ", "steep arduous torment", "سُهُولَةٌ / رَاحَةٌ", "ease, comfort"),
    "صفر": _rel("لَوْنُ ٱلذَّهَبِ / ذَابِلٌ", "yellow, pale dry", "أَخْضَرُ / نَضِرٌ", "fresh green"),
    "صفف": _rel("مُنَظَّمَةٌ / صُفُوفٌ", "neatly lined rows", "مُبَعْثَرَةٌ / فَوْضَىٰ", "scattered, disordered"),
    "صلب": _rel("ظَهْرٌ / عَمُودٌ", "backbone, spine", "صَدْرٌ / تَرَائِبُ", "chest, ribs"),
    "صلو": _rel("دُعَاءٌ / عِبَادَةٌ", "prayer, devotion", "غَفْلَةٌ / إِعْرَاضٌ", "heedlessness"),
    "صلي": _rel("دَخَلَ ٱلنَّارَ / لَاقَىٰ", "enter and burn", "نَجَا / بَرُدَ", "be saved, cool"),
    "صمد": _rel("ٱلْغَنِيُّ ٱلْمَقْصُودُ", "Eternal Self-Sufficient", "مُفْتَقِرٌ / فَانٍ", "dependent, fleeting"),
    "صوب": _rel("حَقٌّ / صِحَّةٌ", "what is right/true", "خَطَأٌ / بَاطِلٌ", "error, falsehood"),
    "صور": _rel("بُوقٌ / هَيْئَةٌ", "trumpet, shaped form", "سُكُوتٌ / عَدَمٌ", "silence, formless"),
    "صيف": _rel("حَرٌّ / قَيْظٌ", "summer, warmth", "شِتَاءٌ / قُرٌّ", "winter, cold"),
    "ضحك": _rel("بَسَمَ / سُرَّ", "laugh in joy", "بَكَىٰ / عَبَسَ", "weep, frown"),
    "ضحو": _rel("شُرُوقٌ / إِشْرَاقٌ", "morning brightness", "غَسَقٌ / سَجًى", "night darkness"),
    "ضرب": _rel("سَافَرَ / سَعَىٰ", "travel, strike", "أَقَامَ / سَكَنَ", "remain, rest"),
    "ضرر": _rel("أَذًى / سُوءٌ", "harm, injury", "نَفْعٌ / خَيْرٌ", "benefit, good"),
    "ضرع": _rel("شَوْكٌ مُرٌّ", "bitter thorny plant", "رَطْبٌ / رَحِيقٌ", "sweet fruit, nectar"),
    "ضعف": _rel("وَهْنٌ / عَجْزٌ", "weakness, frailty", "قُوَّةٌ / مَتَانَةٌ", "strength, firmness"),
    "ضنن": _rel("بَخِيلٌ / مَانِعٌ", "stingy withholder", "بَاذِلٌ / سَخِيٌّ", "generous giver"),
    "طبق": _rel("مَرَاتِبُ / مَرَاحِلُ", "layers, stages", "مُسْتَوًى وَاحِدٌ", "single flat state"),
    "طحو": _rel("بَسَطَ / دَحَا", "spread out wide", "جَمَعَ / طَوَىٰ", "gather, fold up"),
    "طرق": _rel("نَجْمٌ ثَاقِبٌ / سَبِيلٌ", "night-comer, way", "سَاكِنٌ / سَدٌّ", "stationary, barrier"),
    "طعم": _rel("قُوتٌ / أَكْلٌ", "food, nourishment", "جُوعٌ / حِرْمَانٌ", "hunger, deprivation"),
    "طغي": _rel("تَجَاوَزَ ٱلْحَدَّ / بَغَىٰ", "transgress bounds", "تَوَاضَعَ / اِسْتَقَامَ", "humble oneself, keep straight"),
    "طفف": _rel("بَخَسَ ٱلْكَيْلَ", "cheat on measure", "أَوفَىٰ ٱلْكَيْلَ", "give full measure"),
    "طلع": _rel("شُرُوقٌ / صُعُودٌ", "rising, emerging", "غُرُوبٌ / هُبُوطٌ", "setting, sinking"),
    "طلق": _rel("سَارَ / اِمضِ", "proceed, go forth", "تَوَقَّفَ / رَجَعَ", "halt, turn back"),
    "طمأن": _rel("سَكِنَةٌ / رَاضِيَةٌ", "serene, at peace", "قَلِقَةٌ / هَلُوعَةٌ", "anxious, restless"),
    "طمس": _rel("مُحِيَتْ / أُطْفِئَتْ", "blotted out", "أَشْرَقَتْ / بَرَزَتْ", "lit up, clear"),
    "طمم": _rel("دَاهِيَةٌ عُظْمَىٰ", "overwhelming calamity", "نَجَاةٌ / سَلَامٌ", "safety, peace"),
    "طهر": _rel("نَقِيٌّ / زَكِيٌّ", "pure, clean", "نَجِسٌ / رِجْسٌ", "impure, tainted"),
    "طور": _rel("جَبَلٌ / حَالٌ", "mount, stage", "سَهْلٌ / جُمُودٌ", "low plain, fixed"),
    "طوع": _rel("اِنقَادَ / اِمْتَثَلَ", "obey willingly", "عَصَىٰ / تَمَرَّدَ", "disobey, rebel"),
    "طوف": _rel("جَمَاعَةٌ / دَارَ", "group, circle around", "فَرْدٌ / تَبَاعَدَ", "lone, move away"),
    "طول": _rel("مَدِيدٌ / كَثِيرٌ", "long, extended", "قَصِيرٌ / قَلِيلٌ", "short, brief"),
    "طوي": _rel("وَادٍ مُقَدَّسٌ", "sacred valley Ṭuwā", "أَرْضٌ مُهْمَلَةٌ", "ordinary ground"),
    "طير": _rel("حَلَّقَ / مُنْتَشِرٌ", "fly, widespread", "زَحَفَ / مَحْصُورٌ", "crawl, confined"),
    "ظلل": _rel("فَيْءٌ / سِتْرٌ", "cool shade", "هَجِيرٌ / شَمْسٌ", "harsh glaring heat"),
    "ظنن": _rel("حَسِبَ / تَوَقَّعَ", "think, suppose", "شَكَّ / جَزَمَ", "doubt, verify"),
    "ظهر": _rel("بَانَ / خَلْفٌ", "reveal, back", "أَخْفَىٰ / أَمَامَ", "hide, front"),
    "عبر": _rel("عِظَةٌ / دَرْسٌ", "lesson, moral sign", "غَفْلَةٌ / لَهْوٌ", "heedlessness, jest"),
    "عبس": _rel("قَطَّبَ / جَهِمَ", "frown sternly", "بَسَمَ / تَهَلَّلَ", "smile warmly"),
    "عتد": _rel("هَيَّأَ / جَهَّزَ", "prepare, make ready", "أَهْمَلَ / عَطَّلَ", "neglect, leave unprepared"),
    "عجب": _rel("غَرِيبٌ / مُدْهِشٌ", "wondrous, amazing", "مَأْلُوفٌ / عَادِيٌّ", "ordinary, familiar"),
    "عجز": _rel("فَاتَ / غَلَبَ", "escape, defeat", "قَدَرَ / خَضَعَ", "be able, submit"),
    "عجل": _rel("أَسْرَعَ / دُنيَا", "hasten, fleeting world", "تَأَنَّىٰ / آخِرَةٌ", "be patient, Hereafter"),
    "عدل": _rel("سَوَّىٰ / أَقْسَطَ", "balance, act justly", "ظَلَمَ / جَارَ", "wrong, distort"),
    "عذر": _rel("حُجَّةٌ / مَبَرِّرٌ", "excuse, plea", "إِقْرَارٌ / ذَنْبٌ", "confession, clear guilt"),
    "عرف": _rel("عَلِمَ / مُتَتَابِعٌ", "recognize, consecutive", "أَنكَرَ / جَهِلَ", "deny, ignore"),
    "عزو": _rel("فِرَقٌ شَتَّىٰ", "separate groups", "صَفٌّ وَاحِدٌ", "one united rank"),
    "عسر": _rel("شِدَّةٌ / ضِيقٌ", "hardship, difficulty", "يُسْرٌ / سَعَةٌ", "ease, relief"),
    "عسعس": _rel("أَدْبَرَ / أَقْبَلَ", "night deepens/departs", "أَسْفَرَ / تَنَفَّسَ", "morning brightens"),
    "عشر": _rel("نُوقٌ حَوَامِلُ / عَشَرَةٌ", "ten, prized camels", "فَرْدٌ / وَاحِدٌ", "one, single"),
    "عشو": _rel("مَسَاءٌ / غُرُوبٌ", "evening, dusk", "ضُحًى / صَبَاحٌ", "morning, forenoon"),
    "عصف": _rel("هَبَّتْ بِقُوَّةٍ / تِبْنٌ", "fierce wind, dry chaff", "سَكَنَتْ / زَرْعٌ حَيٌّ", "calm breeze, live grain"),
    "عصي": _rel("خَالَفَ / تَمَرَّدَ", "disobey, rebel", "أَطَاعَ / اِنقَادَ", "obey, comply"),
    "عطل": _rel("تُرِكَ / أُهْمِلَ", "left untended", "رُعِيَ / حُفِظَ", "cared for, tended"),
    "عطو": _rel("مَنَحَ / هِبَةٌ", "give freely, gift", "مَنَعَ / حِرْمَانٌ", "withhold, denial"),
    "عظم": _rel("أَكْبَرُ / أَجَلُّ", "greater, bones", "أَصْغَرُ / لَحْمٌ", "smaller, soft flesh"),
    "عقب": _rel("طَرِيقٌ وَعْرٌ / نَتِيجَةٌ", "steep path, outcome", "سَهْلٌ / بَدْءٌ", "easy path, start"),
    "عقد": _rel("رَبَطَ / عَهْدٌ", "knot, firm bond", "حَلَّ / نَقَضَ", "untie, break"),
    "عقر": _rel("نَحَرَ / قَتَلَ", "hamstring, slay", "حَمَىٰ / أَبْقَىٰ", "protect, keep alive"),
    "علق": _rel("دَمٌ مُتَعَلِّقٌ", "clinging clot", "مُنفَصِلٌ / يَابِسٌ", "detached, dry"),
    "علن": _rel("جَهَرَ / أَظْهَرَ", "announce openly", "أَسَرَّ / كَتَمَ", "keep secret"),
    "علو": _rel("سَمَا / اِرْتَفَعَ", "exalted, elevated", "سَفَلَ / خَضَعَ", "lowered, humble"),
    "عمد": _rel("أَعْمِدَةٌ / رَكَائِزُ", "pillars, columns", "فَرَاغٌ / هَوَاءٌ", "empty air"),
    "عمي": _rel("ضَرِيرٌ / فَقَدَ ٱلْبَصَرَ", "blind, unseeing", "بَصِيرٌ / مُهْتَدٍ", "seeing, guided"),
    "عنب": _rel("كَرْمٌ / ثِمَارٌ", "grapes, vines", "حَنْظَلٌ / شَوْكٌ", "bitter thorn"),
    "عهد": _rel("مِيثَاقٌ / وَفَاءٌ", "covenant, promise", "نَقْضٌ / خِيَانَةٌ", "betrayal, breaking"),
    "عوذ": _rel("لَجَأَ / اِسْتَجَارَ", "seek refuge", "تَعَرَّضَ / تَكَبَّرَ", "expose oneself, defy"),
    "عيل": _rel("فَقِيرٌ / مُحْتَاجٌ", "needy, poor", "غَنِيٌّ / مُسْتَغْنٍ", "wealthy, self-sufficient"),
    "عين": _rel("نَبْعٌ / بَصَرٌ", "spring, seeing eye", "سَرَابٌ / عَمًى", "mirage, blindness"),
    "غبر": _rel("غُبَارٌ / قَتَامٌ", "dust, gloom", "إِشْرَاقٌ / نَضْرَةٌ", "radiance, clarity"),
    "غثو": _rel("هَشِيمٌ / حُطَامٌ", "dry withered stubble", "رَيَّانُ / نَضِرٌ", "fresh thriving plant"),
    "غدق": _rel("مَطَرٌ غَزِيرٌ", "abundant rain", "جَدْبٌ / قَحْطٌ", "drought, scarcity"),
    "غرب": _rel("مَغِيبُ ٱلشَّمْسِ", "west, sunset", "مَشْرِقٌ / شُرُوقٌ", "east, sunrise"),
    "غرر": _rel("خَدَعَ / فَتَنَ", "deceive, lure", "نَصَحَ / بَصَّرَ", "advise truthfully"),
    "غرق": _rel("غَمَرَ / طَغَىٰ ٱلْمَاءُ", "drown, submerge", "نَجَا / طَفَا", "be saved, float"),
    "غسق": _rel("ظُلْمَةُ ٱللَّيْلِ / صَدِيدٌ", "deep darkness, foul drink", "ضِيَاءٌ / رَحِيقٌ", "bright light, pure drink"),
    "غشو": _rel("غَطَّىٰ / طَامَّةٌ", "cover, overwhelming event", "كَشَفَ / جَلَّىٰ", "uncover, reveal"),
    "غصص": _rel("مَا يَقِفُ فِى ٱلْحَلْقِ", "choking food", "مَرِيءٌ / سَائِغٌ", "smooth easy drink"),
    "غطش": _rel("أَظْلَمَ / سَوَّدَ", "darken deeply", "أَنَارَ / أَضَاءَ", "illuminate, brighten"),
    "غفر": _rel("سَتَرَ / صَفَحَ", "forgive, shield", "عَاقَبَ / آخَذَ", "punish, hold to account"),
    "غلب": _rel("كَثِيفٌ / قَاهِرٌ", "lush thick, prevailing", "مُتَفَرِّقٌ / مَغْلُوبٌ", "sparse, defeated"),
    "غلل": _rel("قُيُودٌ / أَصْفَادٌ", "shackles, collars", "حُرِّيَّةٌ / إِطْلَاقٌ", "release, freedom"),
    "غمز": _rel("أَشَارَ بِٱلْعَيْنِ", "wink mockingly", "وَقَّرَ / صَدَقَ", "respect, be sincere"),
    "غني": _rel("نَفَعَ / اِكْتَفَىٰ", "avail, feel self-sufficient", "ضَرَّ / اِفْتَقَرَ", "harm, feel in need"),
    "فتن": _rel("اِبْتَلَىٰ / مِحْنَةٌ", "test, persecution", "عَافَىٰ / طُمَأْنِينَةٌ", "spare, peace"),
    "فجج": _rel("طُرُقٌ وَاسِعَةٌ", "broad open roads", "شِعَابٌ ضَيِّقَةٌ", "narrow dead paths"),
    "فجر": _rel("عَصَىٰ / فَاسِقٌ", "rebel wickedly", "بَرَّ / تَقِيٌّ", "act righteously"),
    "فدي": _rel("فَكَّ / عَوَّضَ", "ransom, redeem", "سَلَّمَ / خَسِرَ", "surrender, lose"),
    "فرت": _rel("عَذْبٌ / سَائِغٌ", "fresh sweet water", "أُجَاجٌ / مِلْحٌ", "salty bitter water"),
    "فرج": _rel("عِفَّةٌ / فُتِحَتْ", "modesty, cleft open", "فَاحِشَةٌ / أُغْلِقَتْ", "immorality, sealed"),
    "فرر": _rel("هَرَبَ / وَلَّىٰ", "flee, escape", "ثَبَتَ / أَقْبَلَ", "stand firm, approach"),
    "فرغ": _rel("أَتَمَّ / اِنتَهَىٰ", "finish, complete", "بَدَأَ / شَغَلَ", "begin, stay busy"),
    "فرق": _rel("فَصَلَ / مَيَّزَ", "separate, part", "جَمَعَ / وَصَلَ", "join, unite"),
    "فسد": _rel("خَرَابٌ / إِضْرَارٌ", "corruption, ruin", "صَلَاحٌ / إِصْلَاحٌ", "goodness, reform"),
    "فضض": _rel("مَعْدِنٌ أَبْيَضُ / تَفَرَّقَ", "silver, disperse", "تُرَابٌ / اِجْتَمَعَ", "dust, gather"),
    "فضل": _rel("نِعْمَةٌ / إِحْسَانٌ", "bounty, favor", "نَقْصٌ / حِرْمَانٌ", "lack, deprivation"),
    "فطر": _rel("اِنشَقَّ / أَبْدَعَ", "split open, originate", "اِلتَأَمَ / قَلَّدَ", "stay closed, copy"),
    "فعل": _rel("صَنَعَ / أَنجَزَ", "do, fulfill", "تَرَكَ / عَجَزَ", "leave undone"),
    "فقر": _rel("قَاصِمَةٌ / فَاقَةٌ", "backbreaking, poverty", "غِنًى / رَخَاءٌ", "wealth, ease"),
    "فكر": _rel("تَأَمَّلَ / تَدَبَّرَ", "think, reflect", "غَفَلَ / جَهِلَ", "neglect, ignore"),
    "فكك": _rel("تَحْرِيرٌ / تَرْكٌ", "freeing, letting go", "قَيْدٌ / إِصْرَارٌ", "binding, holding on"),
    "فكه": _rel("ثِمَارٌ / سُرُورٌ", "fruits, delight", "حَنْظَلٌ / كَدَرٌ", "bitter food, gloom"),
    "فلح": _rel("فَازَ / نَجَحَ", "succeed, prosper", "خَابَ / خَسِرَ", "fail, lose"),
    "فلق": _rel("صُبْحٌ / اِنشِقَاقٌ", "dawn, breaking forth", "غَسَقٌ / اِنطِبَاقٌ", "deep night, shut"),
    "فوج": _rel("جَمَاعَاتٌ / أَمْوَاجٌ", "crowds, waves", "آحَادٌ / مُتَفَرِّقُونَ", "individuals, alone"),
    "فوز": _rel("نَجَاحٌ / نَجَاةٌ", "triumph, success", "خُسْرَانٌ / خَيْبَةٌ", "loss, ruin"),
    "فوق": _rel("أَعْلَىٰ / عَلَا", "above, over", "تَحْتَ / دُونَ", "beneath, below"),
    "فيل": _rel("دَابَّةٌ عَظِيمَةٌ", "mighty elephant", "طَيْرٌ أَبَابِيلُ", "tiny flocking birds"),
    "قتر": _rel("سَوَادٌ / ظُلْمَةٌ", "darkness, dusky gloom", "نُورٌ / نَضْرَةٌ", "light, radiance"),
    "قتل": _rel("أَهْلَكَ / حَارَبَ", "destroy, fight", "أَحْيَا / سَالَمَ", "give life, make peace"),
    "قحم": _rel("تَحَمَّلَ / جَازَ", "press into, attempt", "أَحْجَمَ / تَرَاجَعَ", "shrink back"),
    "قدد": _rel("مُتَفَرِّقَةٌ / طَرَائِقُ", "diverse paths/sects", "مُوَحَّدَةٌ / صَفٌّ وَاحِدٌ", "united, one path"),
    "قدس": _rel("مُبَارَكٌ / مُطَهَّرٌ", "sacred, hallowed", "دَنِسٌ / نَجِسٌ", "defiled, impure"),
    "قدم": _rel("سَبَقَ / بَعَثَ", "send forth, go ahead", "أَخَّرَ / تَرَاجَعَ", "hold back, retreat"),
    "قرأ": _rel("تَلَا / جَمَعَ", "recite, read", "أَعْرَضَ / كَتَمَ", "ignore, withhold"),
    "قرب": _rel("دَنَا / قَرِيبٌ", "near, close", "بَعُدَ / نَاءٍ", "far, distant"),
    "قرش": _rel("قَبِيلَةُ مَكَّةَ", "tribe of Quraysh", "أُمَمٌ شَتَّىٰ", "other distant peoples"),
    "قرض": _rel("سَلَفٌ / عَارِيَةٌ", "loan, lending", "بُخْلٌ / مَنْعٌ", "withholding, greed"),
    "قسر": _rel("أَسَدٌ / إِكْرَاهٌ", "lion, force", "حَمْلٌ لَطِيفٌ / حُرِّيَّةٌ", "gentle prey, freedom"),
    "قسط": _rel("عَدْلٌ / مُقْسِطٌ", "justice (opposite of قَاسِطٌ)", "ظُلْمٌ / جَوْرٌ", "injustice, oppression"),
    "قسم": _rel("حَلَفَ / وَزَّعَ", "swear oath, divide", "سَكَتَ / أَمسَكَ", "keep silent, hoard"),
    "قصر": _rel("صَرْحٌ / حِصْنٌ", "fortress, palace", "كُوخٌ / هَبَاءٌ", "tiny hut, dust"),
    "قضب": _rel("عُشْبٌ / نَبَاتٌ", "fresh green fodder", "يَبَاسٌ / قَفْرٌ", "dry desert"),
    "قضي": _rel("أَتَمَّ / حَكَمَ", "decree, fulfill", "أَجَّلَ / عَطَّلَ", "defer, undo"),
    "قطف": _rel("ثِمَارُهَا / جَنَاهَا", "clusters of fruit", "شَوْكٌ / بَرٌّ قَفْرٌ", "thorns, barren"),
    "قعد": _rel("جَلَسَ / مَكَانٌ", "sit, station", "قَامَ / رَحَلَ", "rise, depart"),
    "قلب": _rel("فُؤَادٌ / صَدْرٌ", "heart, core", "ظَاهِرٌ / قِشْرٌ", "outer shell"),
    "قلم": _rel("يَرَاعٌ / أَدَاةُ ٱلْكِتَابَةِ", "pen, stylus", "مِحْوٌ / جَهْلٌ", "erasure, ignorance"),
    "قلي": _rel("كَرِهَ / أَبْغَضَ", "displease, forsake", "أَحَبَّ / رَضِيَ", "love, be pleased"),
    "قمر": _rel("بَدْرٌ / هِلَالٌ", "moon", "شَمْسٌ / سِرَاجٌ", "sun"),
    "قمطر": _rel("عَبُوسٌ / عَسِيرٌ", "grim, distressful", "سَهْلٌ / هَنِيءٌ", "easy, pleasant"),
    "قهر": _rel("ظَلَمَ / غَلَبَ", "oppress, overpower", "أَكْرَمَ / رَحِمَ", "honor, show mercy"),
    "قوي": _rel("شِدَّةٌ / قُدْرَةٌ", "power, strength", "ضَعْفٌ / عَجْزٌ", "weakness, inability"),
    "كأس": _rel("قَدَحٌ / كُوبٌ", "cup, goblet", "قِحْفٌ / فَرَاغٌ", "dry emptiness"),
    "كبد": _rel("مَشَقَّةٌ / عَنَاءٌ", "hardship, toil", "رَاحَةٌ / دَعَةٌ", "ease, rest"),
    "كثب": _rel("رَمْلٌ مُجْتَمِعٌ", "heaped sand", "جَبَلٌ صَلْبٌ", "solid mountain"),
    "كثر": _rel("وُفْرَةٌ / تَنَافُسٌ", "abundance, rivalry", "قِلَّةٌ / قَنَاعَةٌ", "scarcity, contentment"),
    "كدح": _rel("جَهْدٌ / كَدٌّ", "strenuous labor", "رَاحَةٌ / كَسَلٌ", "rest, idleness"),
    "كدر": _rel("تَنَاثَرَتْ / خَبَتْ", "dim, scatter", "أَشْرَقَتْ / ثَبَتَتْ", "shine, stay fixed"),
    "كرر": _rel("عَوْدَةٌ / رَجْعَةٌ", "return, repeat", "قَطْعٌ / تَوَقُّفٌ", "cease, final"),
    "كرم": _rel("شَرَفٌ / إِعْزَازٌ", "honor, nobility", "هُونٌ / إِذْلَالٌ", "disgrace, insult"),
    "كسب": _rel("اِكْتَسَبَ / جَنَىٰ", "earn, gain", "أَضَاعَ / خَسِرَ", "lose, forfeit"),
    "كشط": _rel("أُزِيلَتْ / قُلِعَتْ", "stripped away", "ثُبِّتَتْ / غُطِّيَتْ", "kept covered, fixed"),
    "كعب": _rel("أَتْرَابٌ / فَتَيَاتٌ", "splendid companions", "عَجُوزٌ / فَرْدٌ", "aged, alone"),
    "كفأ": _rel("مَثِيلٌ / نِدٌّ", "equal, match", "مُخْتَلِفٌ / مُتَعَالٍ", "unequal, supreme"),
    "كفت": _rel("جَمَعَ / حَوَىٰ", "gather and hold", "فَرَّقَ / بَدَّدَ", "scatter, disperse"),
    "كلم": _rel("نَطَقَ / تَحَدَّثَ", "speak, converse", "صَمَتَ / خَرِسَ", "stay silent, mute"),
    "كنس": _rel("خَافِيَةٌ / غَارِبَةٌ", "hiding, vanishing", "ظَاهِرَةٌ / طَالِعَةٌ", "visible, rising"),
    "كوب": _rel("أَقْدَاحٌ / كُؤُوسٌ", "cups, goblets", "فَرَاغٌ / ظَمَأٌ", "emptiness, thirst"),
    "كود": _rel("قَرُبَ / أَوشَكَ", "almost, nearly", "بَعُدَ / اِمْتَنَعَ", "far from, never"),
    "كور": _rel("لُفَّتْ / طُوِيَتْ", "wrapped, dimmed", "بُسِطَتْ / أَنَارَتْ", "spread, brightened"),
    "كوكب": _rel("نُجُومٌ / دَرَارِيُّ", "stars, luminaries", "ظَلَامٌ / قَاعٌ", "dark void"),
    "كيد": _rel("مَكْرٌ / تَدْبِيرٌ", "plot, scheme", "نُصْحٌ / صَرَاحَةٌ", "honesty, open counsel"),
    "كيف": _rel("بِأَيِّ حَالٍ", "how, in what way", "بِثَبَاتٍ / بِلَا تَسَاؤُلٍ", "without doubt"),
    "كيل": _rel("وَزَنَ / قَدَّرَ", "measure, weigh", "جَازَفَ / بَخَسَ", "guess, shortchange"),
    "لؤلؤ": _rel("دُرٌّ / جَوَاهِرُ", "pearls, gems", "حَصًى / خَزَفٌ", "pebbles, clay"),
    "لبث": _rel("مَكَثَ / بَقِيَ", "remain, linger", "ذَهَبَ / أَسْرَعَ", "leave quickly"),
    "لبد": _rel("مُتَرَاكِمٌ / كَثِيرٌ", "dense mass, abundant", "نَادِرٌ / مُتَفَرِّقٌ", "rare, scattered"),
    "لبس": _rel("غِطَاءٌ / ثَوْبٌ", "covering, garment", "كَشْفٌ / عُرْيٌ", "exposure, bare"),
    "لحد": _rel("مَلْجَأٌ / مَأْوًى", "refuge, shelter", "مَكْشُوفٌ / عَرَاءٌ", "exposed, open"),
    "لسن": _rel("نُطْقٌ / لُغَةٌ", "tongue, speech", "خَرَسٌ / سُكُوتٌ", "silence, muteness"),
    "لظي": _rel("اِشْتَعَلَ / تَوَقَّدَ", "blaze fiercely", "خَمَدَ / بَرَدَ", "die out, cool"),
    "لعب": _rel("لَهْوٌ / مَرَحٌ", "play, amusement", "جِدٌّ / عَمَلٌ", "seriousness, work"),
    "لغو": _rel("بَاطِلٌ / هَذَرٌ", "vain idle talk", "حَقٌّ / حِكْمَةٌ", "truth, wisdom"),
    "لفف": _rel("مُتَشَابِكٌ / كَثِيفٌ", "entwined, dense", "مُنْفَصِلٌ / مَاحِلٌ", "separate, bare"),
    "لمز": _rel("عَيَّابٌ / طَعَّانٌ", "fault-finder", "مَادِحٌ / مُحْسِنٌ", "praising, kind"),
    "لمس": _rel("مَسَّ / اِخْتَبَرَ", "touch, feel", "تَجَنَّبَ / بَعُدَ", "avoid, stay far"),
    "لمم": _rel("جَمْعٌ شَدِيدٌ", "greedy gathering", "بَذْلٌ / إِيثَارٌ", "generous giving"),
    "لهب": _rel("جَمْرٌ / شُعْلَةٌ", "blazing flame", "رَمَادٌ / بَرْدٌ", "ash, coolness"),
    "لهم": _rel("بَيَّنَ / قَذَفَ فِى ٱلْقَلْبِ", "inspire, reveal", "حَجَبَ / أَضَلَّ", "conceal, mislead"),
    "لهو": _rel("شَغَلَ / أَغْفَلَ", "distract, divert", "نَبَّهَ / ذَكَّرَ", "alert, remind"),
    "لوح": _rel("صَحِيفَةٌ / مُحْرِقٌ", "tablet, scorching", "بَارِدٌ / مَمْحُوٌّ", "cool, erased"),
    "لوم": _rel("عَاتَبَ / عَذَلَ", "blame, reproach", "مَدَحَ / شَكَرَ", "praise, commend"),
    "ليس": _rel("مَا كَانَ / نَفْىٌ", "is not", "إِنَّ / كَانَ", "truly is"),
    "ليل": _rel("ظُلْمَةٌ / سَبْتٌ", "night, darkness", "نَهَارٌ / ضُحًى", "daytime, light"),
    "متع": _rel("بَلَاغٌ / اِنْتِفَاعٌ", "provision, enjoyment", "حِرْمَانٌ / كَدَرٌ", "deprivation, gloom"),
    "مثل": _rel("شَبَهٌ / عِبْرَةٌ", "likeness, example", "خِلَافٌ / نَقِيضٌ", "unlike, opposite"),
    "مجد": _rel("عَظِيمٌ / شَرِيفٌ", "glorious, noble", "حَقِيرٌ / وَضِيعٌ", "lowly, humble"),
    "مدد": _rel("أَعَانَ / وَسَّعَ", "extend, aid", "قَطَعَ / ضَيَّقَ", "cut off, limit"),
    "مرأ": _rel("شَخْصٌ / إِنسَانٌ", "person, individual", "جَمْعٌ / أُمَّةٌ", "crowd, nation"),
    "مرر": _rel("عَبَرَ / جَازَ", "pass by", "وَقَفَ / أَقَامَ", "stop, linger"),
    "مرض": _rel("دَاءٌ / سَقَمٌ", "disease, illness", "شِفَاءٌ / صِحَّةٌ", "healing, health"),
    "مزج": _rel("خَلِيطٌ / شَوْبٌ", "mixture, blend", "صِرْفٌ / خَالِصٌ", "unmixed, pure"),
    "مسد": _rel("لِيفٌ مَفْتُولٌ", "twisted palm fiber", "حَرِيرٌ / لَيِّنٌ", "soft silk"),
    "مسس": _rel("لَامَسَ / أَصَابَ", "touch, afflict", "فَارَقَ / سَلِمَ", "miss, stay untouched"),
    "مسك": _rel("طِيبٌ عَطِرٌ", "fragrant musk", "نَتِنٌ / خَبِيثٌ", "foul odor"),
    "مشج": _rel("أَخْلَاطٌ مُمْتَزِجَةٌ", "mingled blend", "مُفْرَدٌ صِرْفٌ", "single pure drop"),
    "مطو": _rel("تَبَخْتَرَ / تَكَبَّرَ", "swagger proudly", "تَوَاضَعَ / خَشَعَ", "walk humbly"),
    "مكر": _rel("كَيْدٌ / حِيلَةٌ", "scheme, plot", "صِدْقٌ / بَسَاطَةٌ", "honesty, plain dealing"),
    "مكن": _rel("حَرِيزٌ / ثَابِتٌ", "secure, firm", "مُعَرَّضٌ / زَائِلٌ", "exposed, shaky"),
    "منع": _rel("أَمْسَكَ / حَرَمَ", "withhold, prevent", "أَعْطَىٰ / سَمَحَ", "give, allow"),
    "منن": _rel("أَنعَمَ / مَقطُوعٌ", "favor, cut short", "جَحَدَ / دَائِمٌ", "deny, unending"),
    "مني": _rel("مَاءٌ دَافِقٌ", "fluid drop", "يَابِسٌ / عَقِيمٌ", "dry, barren"),
    "مهد": _rel("بَسَطَ / يَسَّرَ", "prepare smoothly", "وَعَّرَ / صَعَّبَ", "make rough/hard"),
    "مهل": _rel("نُحَاسٌ ذَائِبٌ / أَنظَرَ", "molten copper, grant respite", "مَاءٌ بَارِدٌ / عَاجَلَ", "cool water, hasten"),
    "مول": _rel("رِزْقٌ / مَتَاعٌ", "wealth, goods", "فَقْرٌ / عَدَمٌ", "poverty, lack"),
    "نبأ": _rel("خَبَرٌ عَظِيمٌ", "great news, report", "سِرٌّ / كِتْمَانٌ", "secret, silence"),
    "نبت": _rel("زَرْعٌ / أَنمَىٰ", "growth, sprout", "جَفَافٌ / هَشِيمٌ", "withering, barren"),
    "نبذ": _rel("طُرِحَ / أُلْقِيَ", "cast, flung away", "حُفِظَ / رُفِعَ", "cherished, raised"),
    "نثر": _rel("مُبَعْثَرٌ / مُفَرَّقٌ", "scattered, dispersed", "مَجْمُوعٌ / مُنَظَّمٌ", "gathered, orderly"),
    "نجد": _rel("طَرِيقَانِ وَاضِحَانِ", "two clear paths", "عَمًى / تِيهٌ", "blindness, confusion"),
    "نجم": _rel("كَوَاكِبُ / شُهُبٌ", "stars, luminaries", "ظَلَامٌ / غَسَقٌ", "pitch darkness"),
    "نجو": _rel("خَلَّصَ / أَنقَذَ", "save, rescue", "أَهْلَكَ / أَغْرَقَ", "destroy, drown"),
    "نحر": _rel("ذَبَحَ لِلَّهِ", "sacrifice earnestly", "بَخِلَ / أَمسَكَ", "withhold greedily"),
    "نخر": _rel("بَالِيَةٌ / مُتَفَتِّتَةٌ", "decayed, crumbled", "سَلِيمَةٌ / حَيَّةٌ", "sound, alive"),
    "نخل": _rel("أَشْجَارُ ٱلتَّمْرِ", "date-palms", "شَوْكٌ / صَحْرَاءُ", "thorns, desert"),
    "ندي": _rel("دَعَا / أَهْلُ مَجْلِسِهِ", "call out, council", "صَمَتَ / وَحْدَةٌ", "stay quiet, alone"),
    "نزع": _rel("اِقْتَلَعَ / جَذَبَ", "extract, pull out", "أَثْبَتَ / غَرَسَ", "plant, fix firmly"),
    "نسر": _rel("صَنَمُ نَسْرٍ", "ancient idol Nasr", "ٱللَّهُ ٱلْوَاحِدُ", "One True God"),
    "نسف": _rel("بُعْثِرَتْ / طُيِّرَتْ", "blown to dust", "رُسِّخَتْ / ثُبِّتَتْ", "anchored firmly"),
    "نشأ": _rel("قِيَامٌ / إِبْدَاعٌ", "rising, first creation", "زَوَالٌ / فَنَاءٌ", "ending, passing"),
    "نشر": _rel("بَسَطَ / بَعَثَ", "spread, resurrect", "طَوَىٰ / دَفَنَ", "fold up, bury"),
    "نشط": _rel("سَلَّ بِرِفْقٍ", "draw out gently", "نَزَعَ بِشِدَّةٍ", "rip out harshly"),
    "نصب": _rel("تَعْبَانَةٌ / هَدَفٌ", "weary, set goal", "مُرْتَاحَةٌ / نَاعِمَةٌ", "rested, blissful"),
    "نصر": _rel("أَعَانَ / أَيَّدَ", "help, victory", "خَذَلَ / عَادَىٰ", "forsake, oppose"),
    "نصف": _rel("شَطْرٌ / جُزْءَانِ", "half, equal share", "كُلٌّ / تَامٌّ", "whole, entire"),
    "نصي": _rel("مُقَدَّمُ ٱلرَّأْسِ", "forelock", "قَفَا / عَقِبٌ", "back of head, heel"),
    "نضر": _rel("بَهْجَةٌ / إِشْرَاقٌ", "radiance, glow", "قَتَامٌ / عُبُوسٌ", "gloom, scowl"),
    "نطف": _rel("مَاءٌ قَلِيلٌ / قَطْرَةٌ", "tiny drop", "خَلْقٌ سَوِيٌّ", "fully formed being"),
    "نطق": _rel("تَكَلَّمَ / بَانَ", "speak clearly", "صَمَتَ / خَرِسَ", "keep silent"),
    "نفث": _rel("نَفَخَ بِرِفْقٍ", "blow softly", "جَذَبَ / صَمَتَ", "inhale, refrain"),
    "نفر": _rel("جَمَاعَةٌ / نَافِرَةٌ", "band, fleeing alarmed", "فَرْدٌ / مُطمَئِنٌّ", "alone, calm"),
    "نقر": _rel("نُفِخَ / بُوقٌ", "trumpet blast", "سُكُوتٌ / صَمْتٌ", "silence"),
    "نقص": _rel("قَلَّلَ / بَخَسَ", "lessen, reduce", "زَادَ / أَتَمَّ", "increase, complete"),
    "نقض": _rel("أَثْقَلَ / كَسَرَ", "weigh down, break", "خَفَّفَ / أَحْكَمَ", "lighten, strengthen"),
    "نكل": _rel("قُيُودٌ / عِقَابٌ رَادِعٌ", "shackles, deterrent", "رَحْمَةٌ / مَغْفِرَةٌ", "mercy, pardon"),
    "نمرق": _rel("وَسَائِدُ / حَشَايَا", "soft cushions", "أَحْجَارٌ / خُشُونَةٌ", "hard stone"),
    "نهر": _rel("ضِيَاءُ ٱلْيَوْمِ / مَجْرًى", "daytime, river", "لَيْلٌ / صَحْرَاءُ", "night, dry desert"),
    "نهي": _rel("مَنَعَ / غَايَةٌ", "restrain, final limit", "أَبَاحَ / بِدَايَةٌ", "permit, start"),
    "نوق": _rel("جَمَلٌ أُنثَىٰ", "she-camel", "قَسْوَرَةٌ / سَبُعٌ", "wild beast"),
    "نوم": _rel("سُبَاتٌ / رُقَادٌ", "sleep, slumber", "يَقَظَةٌ / سَهَرٌ", "wakefulness"),
    "هجر": _rel("تَرَكَ / اِبْتَعَدَ", "part ways, leave", "وَاصلَ / قَرُبَ", "stay close, bond"),
    "هرب": _rel("فِرَارٌ / مَلْجَأٌ", "flight, escape", "مُقَامٌ / ثَبَاتٌ", "standing ground"),
    "هزل": _rel("لَعِبٌ / مَزْحٌ", "jest, amusement", "فَصْلٌ / جِدٌّ", "decisive truth"),
    "هطع": _rel("مُسْرِعِينَ / شَاخِصِينَ", "hurrying wide-eyed", "مُطْمَئِنِّينَ", "calm, unhurried"),
    "هلع": _rel("جَزَعٌ / ضَجَرٌ", "restless anxiety", "صَبْرٌ / سَكِينَةٌ", "calm patience"),
    "همز": _rel("طَعَّانٌ / مُغْتَابٌ", "slanderer, goader", "نَاصِحٌ / مُشَجِّعٌ", "kind advisor"),
    "هنأ": _rel("سَائِغًا / طَيِّبًا", "wholesome, gladly", "غُصَّةً / كَدَرًا", "bitterly, choking"),
    "هون": _rel("أَذَلَّ / خَفَّضَ", "humiliate, lower", "أَكْرَمَ / رَفَعَ", "honor, lift up"),
    "هيل": _rel("مُنهَالٌ / سَائِلٌ", "pouring loose sand", "صَلْبٌ / مَتِينٌ", "solid firm rock"),
    "وأد": _rel("دُفِنَتْ حَيَّةً", "buried alive", "أُكْرِمَتْ / حُفِظَتْ", "cherished, kept alive"),
    "وبل": _rel("شَدِيدٌ / مُهْلِكٌ", "severe, ruinous", "لَطِيفٌ / رَحِيمٌ", "gentle, merciful"),
    "وتد": _rel("دَعَائِمُ / رَكَائِزُ", "tent pegs, anchors", "سَائِبٌ / مُضْطَرِبٌ", "unanchored, loose"),
    "وتر": _rel("فَرْدٌ / وَاحِدٌ", "odd, single", "شَفْعٌ / زَوْجٌ", "even, paired"),
    "وثق": _rel("رَبَطَ / قَيْدٌ", "bind firmly", "أَطْلَقَ / فَكَّ", "untie, release"),
    "وجد": _rel("لَقِيَ / أَدْرَكَ", "find, discover", "فَقَدَ / أَضَاعَ", "lose, miss"),
    "وجف": _rel("خَافِقَةٌ / مُضْطَرِبَةٌ", "pounding, anxious", "مُطْمَئِنَّةٌ / ثَابِتَةٌ", "calm, steady"),
    "وجه": _rel("مُحَيَّا / وِجْهَةٌ", "face, direction", "قَفَا / ظَهْرٌ", "back, behind"),
    "وحد": _rel("فَرْدٌ / مُنْفَرِدٌ", "single, alone", "كَثِيرٌ / مُتَعَدِّدٌ", "many, multiple"),
    "وحش": _rel("دَوَابُّ ٱلْبَرِّ", "wild beasts", "أَنِيسٌ / إِنسَانٌ", "tame, human"),
    "ودد": _rel("تَمَنَّىٰ / مَحَبَّةٌ", "wish fondly, love", "كَرِهَ / بَغَضَ", "dislike, resent"),
    "ودع": _rel("تَرَكَ / هَجَرَ", "forsake, leave", "وَاصلَ / حَفِظَ", "stay near, keep"),
    "ودي": _rel("بَطْنُ ٱلْأَرْضِ / شِعْبٌ", "valley, hollow", "جَبَلٌ / طَوْدٌ", "high mountain"),
    "وذر": _rel("تَرَكَ / أَعْرَضَ", "leave alone", "لَزِمَ / تَمَسَّكَ", "cling to, keep"),
    "ورث": _rel("مِيرَاثٌ / تَرِكَةٌ", "inheritance", "فَقْدٌ / إِنفَاقٌ", "loss, giving away"),
    "وزر": _rel("مَلْجَأٌ / عِبْءٌ", "refuge, heavy burden", "مَكْشُوفٌ / خِفَّةٌ", "no refuge, lightness"),
    "وسق": _rel("جَمَعَ / اِكْتَمَلَ", "envelop, grow full", "نَقَصَ / تَفَرَّقَ", "wane, scatter"),
    "وسوس": _rel("نَفَثَ فِى ٱلصَّدْرِ", "whisper slyly", "أَعْلَنَ / نَصَحَ", "advise plainly"),
    "وصد": _rel("مُطْبَقَةٌ / مُغْلَقَةٌ", "sealed shut", "مَفْتُوحَةٌ / طَلِيقَةٌ", "open, free"),
    "وضع": _rel("جَعَلَ / أَزَالَ", "set in place, remove", "رَفَعَ / أَثْقَلَ", "raise up, burden"),
    "وطأ": _rel("أَثْبَتُ / أَقْوَىٰ", "firm, potent", "أَخَفُّ / مُشَتَّتٌ", "light, distracted"),
    "وعد": _rel("بَشَّرَ / عَهْدٌ", "promise, pledge", "أَخْلَفَ / مَنَعَ", "break promise"),
    "وعي": _rel("حَفِظَ / جَمَعَ", "hoard, keep within", "أَنفَقَ / أَظْهَرَ", "spend, share openly"),
    "وفض": _rel("أَسْرَعَ / رَكَضَ", "rush hastily", "تَأَنَّىٰ / سَكَنَ", "move calmly"),
    "وفق": _rel("مُطَابِقٌ / عَادِلٌ", "fitting, exact match", "مُخَالِفٌ / ظَالِمٌ", "unfair, mismatched"),
    "وقب": _rel("دَخَلَ / أَظْلَمَ", "spread, deepen dark", "اِنجَلَىٰ / أَشْرَقَ", "clear away, dawn"),
    "وقت": _rel("مِيعَادٌ / أَجَلٌ", "appointed time", "فَجْأَةٌ / بِلَا أَجَلٍ", "unscheduled"),
    "وقد": _rel("حَطَبٌ / مُشْتَعِلَةٌ", "fuel, kindled", "مُطفَأٌ / بَارِدٌ", "extinguished, cool"),
    "وقر": _rel("عَظَمَةٌ / هَيْبَةٌ", "grandeur, reverence", "اِسْتِخْفَافٌ / ذُلٌّ", "scorn, lightness"),
    "وقع": _rel("حَدَثَ / كَائِنٌ", "bound to happen", "اِمتَنَعَ / زَالَ", "prevented, averted"),
    "وقي": _rel("حَذِرَ / خَشِيَ", "guard oneself, revere", "غَفَلَ / جَرُؤَ", "be careless, bold"),
    "وكأ": _rel("اِسْتَنَدَ / جَلَسَ", "recline in comfort", "نَصَبَ / تَعِبَ", "stand weary"),
    "ولد": _rel("أَنجَبَ / ذُرِّيَّةٌ", "beget, offspring", "عَقِمَ / وَحِيدٌ", "childless, alone"),
    "وهج": _rel("مُضِيءٌ / مُتَأَجِّجٌ", "brightly blazing", "خَافِتٌ / مُنطَفِئٌ", "dim, extinguished"),
    "يتم": _rel("فَاقِدُ ٱلْأَبِ", "orphan, fatherless", "مَكْفُولٌ / ذُو أَبٍ", "sheltered child"),
    "يدي": _rel("كَفٌّ / قُوَّةٌ", "hand, strength", "عَجْزٌ / قَدَمٌ", "helplessness, foot"),
    "يسر": _rel("سُهُولَةٌ / سَعَةٌ", "ease, relief", "عُسْرٌ / ضِيقٌ", "hardship, tightness"),
    "سيد": _rel("شَرِيفٌ / مُوَقَّرٌ", "noble, master", "وَقِيحٌ / ذَلِيلٌ", "lowly, disgraced"),
    "سير": _rel("سَارَتْ / أُزِيلَتْ", "moved away, traveled", "ثَبَتَتْ / رَسَتْ", "anchored firmly"),
    "سهو": _rel("غَافِلُونَ / لَاهُونَ", "heedless, neglectful", "خَاشِعُونَ / مُتَيَقِّظُونَ", "attentive, humble"),
    "يمن": _rel("بَرَكَةٌ / مَيْمَنَةٌ", "right hand, blessing", "شِمَالٌ / مَشْأَمَةٌ", "left side, woe"),
}


# Curated fused words (exact stripped text -> (synonym, opposite))
_FUSED_EXACT = {
    "عم": _rel("عَنْ أَيِّ شَيْءٍ", "about which thing?", "عَمَّا", "about that which (keeps alif)"),
    "فيم": _rel("فِى أَيِّ شَيْءٍ", "in what thing?", "فِيمَا", "in that which (keeps alif)"),
    "مم": _rel("مِنْ أَيِّ شَيْءٍ", "from what thing?", "مِمَّا", "from that which (keeps alif)"),
    "بم": _rel("بِأَيِّ شَيْءٍ", "by what thing?", "بِمَا", "by that which (keeps alif)"),
    "فبم": _rel("فَبِأَيِّ شَيْءٍ", "then by what?", "فَبِمَا", "then by that which (keeps alif)"),
    "لم": _rel("لِأَيِّ سَبَبٍ", "for what reason?", "لِمَا", "for that which (keeps alif)"),
    "فلم": _rel("فَلِأَيِّ سَبَبٍ", "then why?", "فَلِمَا", "then for what (keeps alif)"),
    "ألن": _rel("بِأَن لَّا", "that never", "أَن سَوْفَ", "that surely will"),
    "ألا": _rel("كَيْ لَا", "so that not", "بِأَنْ", "that indeed"),
    "لئلا": _rel("حَتَّىٰ لَا", "lest, so that not", "لِأَنْ", "in order that"),
    "وألو": _rel("وَأَن إِنْ", "and that if", "وَلَوْلَا", "and were it not"),
    "إنما": _rel("مَا … إِلَّا", "only, none except", "عُمُومًا", "without restriction"),
    "فإنما": _rel("فَمَا … إِلَّا", "then only", "عُمُومًا", "without restriction"),
    "كأنما": _rel("مِثْلَمَا", "as though", "خِلَافًا لِـ", "unlike"),
    "أنما": _rel("حَقًّا مَا", "truly only", "عُمُومًا", "unrestricted"),
    "مما": _rel("مِنَ ٱلَّذِى", "from what / because of", "إِلَىٰ مَا", "toward what"),
    "عما": _rel("عَنِ ٱلَّذِى", "about what / from what", "فِى مَا", "inside what"),
    "ممن": _rel("مِنَ ٱلَّذِينَ", "from those who", "إِلَىٰ مَن", "to those who"),
    "عمن": _rel("عَنِ ٱلَّذِينَ", "from/about those who", "إِلَىٰ مَن", "toward those who"),
    "يومئذ": _rel("فِى ذَٰلِكَ ٱلْيَوْمِ", "on that very Day", "ٱلْيَوْمَ / فِى ٱلدُّنْيَا", "today, in this world"),
    "فيومئذ": _rel("فَفِى ذَٰلِكَ ٱلْيَوْمِ", "so on that Day", "ٱلْيَوْمَ", "today"),
    "حينئذ": _rel("فِى ذَٰلِكَ ٱلْوَقْتِ", "at that moment", "قَبْلَ ذَٰلِكَ", "before that"),
    "كلما": _rel("فِى كُلِّ مَرَّةٍ", "every time that", "مَرَّةً وَاحِدَةً", "only once"),
    "فمال": _rel("فَمَا شَأْنُ", "so what is with…?", "فَلَا غَرَابَةَ", "so no wonder"),
    "إما": _rel("أَوْ / سَوَاءٌ", "either, whether", "جَمِيعًا", "both together"),
    "وإما": _rel("وَأَوْ", "and whether", "جَمِيعًا", "both at once"),
    "أما": _rel("بِٱلنِّسْبَةِ إِلَىٰ", "as for", "إِجْمَالًا", "as a whole"),
    "وأما": _rel("وَبِٱلنِّسْبَةِ إِلَىٰ", "and as for", "إِجْمَالًا", "as a whole"),
    "فأما": _rel("فَبِٱلنِّسْبَةِ إِلَىٰ", "then as for", "إِجْمَالًا", "as a whole"),
}

_PROPER_NAME_RELATIONS = {
    "الله": _rel("ٱلرَّحْمَـٰنُ / ٱلْخَالِقُ", "The Most Merciful Creator", "مَخْلُوقٌ", "created being"),
    "نوح": _rel("رَسُولٌ / نَبِىٌّ", "messenger, prophet", "طَاغٍ / مُكَذِّبٌ", "tyrant, denier"),
    "موسى": _rel("كَلِيمُ ٱللَّهِ / رَسُولٌ", "messenger spoken to by God", "فِرْعَوْنُ", "tyrant Pharaoh"),
    "إبراهيم": _rel("خَلِيلُ ٱللَّهِ / حَنِيفٌ", "upright friend of God", "مُشْرِكٌ", "idolater"),
    "فرعون": _rel("طَاغِيَةٌ / مُسْتَكْبِرٌ", "arrogant tyrant", "مُؤْمِنٌ / نَبِىٌّ", "believer, prophet"),
    "ثمود": _rel("أُمَّةٌ مُكَذِّبَةٌ", "rebellious past nation", "نَبِىٌّ / صَالِحٌ", "prophet, righteous"),
    "عاد": _rel("أُمَّةٌ مُسْتَكْبِرَةٌ", "arrogant ancient nation", "شَاكِرُونَ", "grateful believers"),
    "قريش": _rel("قَبِيلَةُ مَكَّةَ", "tribe of Makkah", "غُرَبَاءُ", "outsiders"),
    "جهنم": _rel("ٱلنَّارُ / ٱلسَّعِيرُ", "the blazing Fire", "ٱلْجَنَّةُ / ٱلنَّعِيمُ", "Garden of Bliss"),
    "لظى": _rel("سَعِيرٌ / جَحِيمٌ", "blazing flame of Hell", "جَنَّةٌ / سَلَامٌ", "Garden of peace"),
    "سقر": _rel("ٱلنَّارُ ٱلْمُوقَدَةُ", "scorching Fire", "نَعِيمٌ / رَوْحٌ", "bliss, relief"),
    "سجين": _rel("دِيوَانُ ٱلْفُجَّارِ", "register of the wicked", "عِلِّيُّونَ", "register of the righteous"),
    "عليين": _rel("كِتَابُ ٱلْأَبْرَارِ", "high register of righteous", "سِجِّينٌ", "low register of wicked"),
    "تسنيم": _rel("عَيْنٌ فِى ٱلْجَنَّةِ", "lofty spring of Paradise", "حَمِيمٌ", "boiling spring of Hell"),
    "سلسبيل": _rel("شَرَابٌ سَائِغٌ", "smooth spring of Paradise", "غَسَّاقٌ", "foul drink of Hell"),
    "القرآن": _rel("ٱلْكِتَابُ / ٱلذِّكْرُ", "the Book, Reminder", "هَزْلٌ / أَسَاطِيرُ", "idle jest, myth"),
    "مكة": _rel("ٱلْبَلَدُ ٱلْأَمِينُ", "the Secure City", "قَفْرٌ", "barren waste"),
    "إرم": _rel("بَلَدُ عَادٍ", "ancient city of ʿĀd", "أَرْضٌ مُبَارَكَةٌ", "blessed land"),
    "طوى": _rel("وَادٍ مُقَدَّسٌ", "sacred valley", "قَفْرٌ", "ordinary desert"),
    "ود": _rel("صَنَمٌ مَعْبُودٌ", "false idol", "ٱللَّهُ ٱلْأَحَدُ", "One True God"),
    "سواع": _rel("صَنَمٌ مَعْبُودٌ", "false idol", "ٱللَّهُ ٱلْأَحَدُ", "One True God"),
    "يغوث": _rel("صَنَمٌ مَعْبُودٌ", "false idol", "ٱللَّهُ ٱلْأَحَدُ", "One True God"),
    "يعوق": _rel("صَنَمٌ مَعْبُودٌ", "false idol", "ٱللَّهُ ٱلْأَحَدُ", "One True God"),
    "نسر": _rel("صَنَمٌ مَعْبُودٌ", "false idol", "ٱللَّهُ ٱلْأَحَدُ", "One True God"),
    "لهب": _rel("شُعْلَةٌ / نَارٌ", "blazing flame", "بَرْدٌ / نَعِيمٌ", "coolness, bliss"),
    "سبأ": _rel("أُمَّةٌ قَدِيمَةٌ", "ancient nation", "آلُ إِبْرَاهِيمَ", "faithful lineage"),
    "داود": _rel("نَبِىٌّ وَمَلِكٌ", "prophet and king", "جَالُوتُ / بَاغٍ", "tyrant, aggressor"),
    "سليمان": _rel("نَبِىٌّ شَاكِرٌ", "grateful prophet-king", "طَاغٍ / كَفُورٌ", "ungrateful tyrant"),
    "عيسى": _rel("رَسُولُ ٱللَّهِ / مَسِيحٌ", "Messiah, messenger", "مُكَذِّبٌ", "denier"),
    "مريم": _rel("صِدِّيقَةٌ قَانِتَةٌ", "devout, truthful woman", "غَافِلَةٌ", "heedless woman"),
    "آدم": _rel("أَبُو ٱلْبَشَرِ", "father of mankind", "إِبْلِيسُ", "Iblīs"),
    "إبليس": _rel("شَيْطَانٌ رَجِيمٌ", "outcast devil", "مَلَكٌ مُطِيعٌ", "obedient angel"),
    "جبريل": _rel("رُوحُ ٱلْقُدُسِ", "angel of revelation", "شَيْطَانٌ", "devil"),
    "محمد": _rel("خَاتَمُ ٱلنَّبِيِّينَ", "final Messenger", "مُكَذِّبٌ", "denier"),
    "هارون": _rel("نَبِىٌّ وَزِيرٌ", "prophet, helper", "سَامِرِيٌّ", "misleader"),
    "يوسف": _rel("صِدِّيقٌ كَرِيمٌ", "truthful, noble prophet", "حَاسِدٌ", "envier"),
    "يعقوب": _rel("نَبِىٌّ صَابِرٌ", "patient prophet", "جَازِعٌ", "impatient"),
    "إسحاق": _rel("نَبِىٌّ مُبَارَكٌ", "blessed prophet", "كُفْرٌ", "rejection"),
    "إسماعيل": _rel("صَادِقُ ٱلْوَعْدِ", "true to promise", "نَاكِثٌ", "promise-breaker"),
    "لوط": _rel("رَسُولٌ مُصْلِحٌ", "righteous messenger", "فَاسِقٌ", "transgressor"),
    "شعيب": _rel("خَطِيبُ ٱلْأَنبِيَاءِ", "prophet of fair measure", "مُطَفِّفٌ", "cheater"),
    "هود": _rel("رَسُولُ عَادٍ", "messenger to ʿĀd", "مُسْتَكْبِرٌ", "arrogant"),
    "صالح": _rel("رَسُولُ ثَمُودَ", "messenger to Thamūd", "عَاقِرٌ", "wrongdoer"),
    "يونس": _rel("ذُو ٱلنُّونِ / مُسَبِّحٌ", "prophet who glorified", "مُسْتَعْجِلٌ", "impatient"),
    "أيوب": _rel("عَبْدٌ أَوَّابٌ", "patient, returning servant", "قَانِطٌ", "despairing"),
    "زكريا": _rel("نَبِىٌّ دَاعٍ", "praying prophet", "غَافِلٌ", "heedless"),
    "يحيى": _rel("سَيِّدٌ حَصُورٌ", "chaste, noble prophet", "عَاصٍ", "rebellious"),
    "موسى": _rel("كَلِيمُ ٱللَّهِ", "messenger spoken to by God", "فِرْعَوْنُ", "Pharaoh"),
    "سينين": _rel("طُورُ سِينَاءَ", "Mount Sinai", "وَادٍ مُظْلِمٌ", "barren valley"),
    "سيناء": _rel("طُورٌ مُبَارَكٌ", "blessed Mount Sinai", "قَفْرٌ", "empty waste"),
    "ذو": _rel("صَاحِبُ / مَالِكُ", "owner, possessor", "فَاقِدٌ", "lacking"),
    "ذي": _rel("صَاحِبِ / مَالِكِ", "owner, possessor of", "فَاقِدٍ", "lacking"),
    "ذا": _rel("صَاحِبَ / ذَٰلِكَ", "possessor of / that", "فَاقِدًا", "lacking"),
    "ذات": _rel("صَاحِبَةِ", "possessor of (f.)", "خَالِيَةٍ", "devoid of"),
    "أولي": _rel("أَصْحَابِ / أَهْلِ", "possessors of", "فَاقِدِى", "lacking"),
    "أولو": _rel("أَصْحَابُ / أَهْلُ", "people of", "خُلُوٌّ", "without"),
    "أولوا": _rel("أَصْحَابُ / أَهْلُ", "people of", "خُلُوٌّ", "without"),
    "ويل": _rel("هَلَاكٌ / ثُبُورٌ", "woe, ruin", "بُشْرَىٰ / سَلَامٌ", "glad tidings, peace"),
    "زنجبيل": _rel("شَرَابٌ طَيِّبٌ", "fragrant ginger drink", "غَسَّاقٌ / حَمِيمٌ", "scalding bitter drink"),
    "سندس": _rel("حَرِيرٌ رَقِيقٌ", "fine green silk", "ثِيَابُ قَطِرَانٍ", "harsh dark garments"),
    "إستبرق": _rel("دِيبَاجٌ غَلِيظٌ", "rich thick brocade", "ثِيَابُ نَارٍ", "garments of fire"),
    "عدن": _rel("جَنَّاتُ إِقَامَةٍ", "Gardens of lasting stay", "جَهَنَّمُ", "Hellfire"),
    "إبرهيم": _rel("خَلِيلُ ٱللَّهِ / حَنِيفٌ", "upright friend of God", "مُشْرِكٌ", "idolater"),
    "نوحا": _rel("رَسُولٌ / نَبِىٌّ", "messenger, prophet", "طَاغٍ / مُكَذِّبٌ", "tyrant, denier"),
}

_PREPOSITION_RELATIONS = {
    "من": _rel("عَنْ / بَعْضٌ", "from / out of", "إِلَىٰ", "to / toward"),
    "إلى": _rel("نَحْوَ / حَتَّىٰ", "toward / to", "مِنْ / عَنْ", "from / away from"),
    "فى": _rel("دَاخِلَ / بِـ", "inside / within", "خَارِجَ", "outside"),
    "على": _rel("فَوْقَ", "on / upon", "تَحْتَ", "under / beneath"),
    "عن": _rel("مِنْ جَانِبِ", "about / away from", "إِلَىٰ / نَحْوَ", "toward"),
    "ب": _rel("مَعَ / بِسَبَبِ", "with / by means of", "بِدُونِ", "without"),
    "ل": _rel("لِأَجْلِ", "for / belonging to", "عَلَىٰ / ضِدَّ", "against / owed by"),
    "ك": _rel("مِثْلَ", "like / as", "خِلَافَ", "unlike"),
    "حتى": _rel("إِلَىٰ أَنْ", "until / up to", "قَبْلَ أَنْ", "before"),
    "و": _rel("أُقْسِمُ بِـ", "I swear by (oath)", "بِغَيْرِ قَسَمٍ", "plain statement"),
    "ت": _rel("أُقْسِمُ بِـ", "I swear by (oath)", "بِغَيْرِ قَسَمٍ", "plain statement"),
}

_PRONOUN_RELATIONS = {
    "هو": _rel("هُوَ ذَاتُهُ", "he / himself", "غَيْرُهُ", "someone else"),
    "هي": _rel("هِيَ ذَاتُهَا", "she / it itself", "غَيْرُهَا", "another"),
    "هم": _rel("أُولَـٰئِكَ", "they (group)", "نَحْنُ / غَيْرُهُمْ", "we / others"),
    "هن": _rel("أُولَـٰئِكَ (إِنَاث)", "they (fem.)", "غَيْرُهُنَّ", "others"),
    "هما": _rel("ٱلِاثْنَانِ", "they both", "وَحِيدٌ", "one alone"),
    "أنت": _rel("إِيَّاكَ / مُخَاطَبٌ", "you (sg.)", "أَنَا / هُوَ", "I / he"),
    "أنتم": _rel("جَمِيعُكُمْ", "you all", "نَحْنُ / هُمْ", "we / they"),
    "أنتن": _rel("إِيَّاكُنَّ", "you (fem. pl.)", "نَحْنُ", "we"),
    "أنتما": _rel("كِلَاكُمَا", "you both", "وَحْدَهُ", "one alone"),
    "أنا": _rel("نَفْسِى / ذَاتِى", "I / myself", "غَيْرِى", "another"),
    "نحن": _rel("إِنَّا / مَعًا", "we (together/majesty)", "وَحْدَهُ / هُمْ", "alone / they"),
}

_PARTICLE_EXACT = {
    "ثم": _rel("بَعْدَ ذَٰلِكَ", "then, afterwards", "قَبْلَ ذَٰلِكَ", "before that"),
    "أو": _rel("إِمَّا", "either, or", "وَ / مَعًا", "and both"),
    "أم": _rel("أَوْ", "or (in question)", "وَ", "and"),
    "بل": _rel("بَلَىٰ / وَٱلْحَقُّ", "rather, in truth", "كَذَٰلِكَ", "likewise"),
    "كلا": _rel("حَقًّا لَا", "no indeed!", "نَعَمْ", "yes, quite so"),
    "بلى": _rel("نَعَمْ حَقًّا", "yes indeed!", "كَلَّا", "by no means"),
    "نعم": _rel("بَلَىٰ", "yes", "لَا", "no"),
    "لم": _rel("مَا", "did not", "قَدْ", "indeed did"),
    "لن": _rel("لَا أَبَدًا", "never will", "سَوْفَ", "surely will"),
    "لما": _rel("حَتَّىٰ ٱلْآنَ لَا", "not yet / when", "قَدْ", "already"),
    "قد": _rel("حَقًّا / تَأْكِيدٌ", "truly, already", "لَمَّا", "not yet"),
    "لقد": _rel("حَقًّا وَقَسَمًا", "surely indeed", "مَا", "did not"),
    "سوف": _rel("عَمَّا قَرِيبٍ", "soon, hereafter", "ٱلْآنَ / مَضَىٰ", "now / already past"),
    "هل": _rel("أَ (اِسْتِفْهَامٌ)", "has / is it…?", "إِنَّ", "certain statement"),
    "إن": _rel("حَقًّا / إِذَا", "indeed / if", "لَعَلَّ / قَطْعًا", "perhaps / unconditionally"),
    "أن": _rel("بِأَنْ", "that / to", "قَطْعٌ", "separate clause"),
    "لو": _rel("إِنْ", "if / had it been", "قَطْعًا", "in reality"),
    "لولا": _rel("إِن لَّمْ", "if not for", "لَوْ", "if it were"),
    "لكن": _rel("غَيْرَ أَنَّ", "yet, however", "وَكَذَٰلِكَ", "and likewise"),
    "إذن": _rel("حِينَئِذٍ", "then, in that case", "وَلَا", "otherwise"),
    "ألا": _rel("هَلَّا / حَقًّا", "is it not / behold", "كَلَّا", "no indeed"),
    "إلا": _rel("غَيْرَ / سِوَىٰ", "except, other than", "جَمِيعًا", "all without exception"),
    "لعلك": _rel("عَسَىٰ", "perhaps you", "لَا", "not"),
    "لعل": _rel("عَسَىٰ", "perhaps, so that", "قَطْعًا", "certainly not"),
    "كأن": _rel("مِثْلُ", "as if, like", "خِلَافُ", "unlike"),
}


def resolve_word_relations(word_obj, root_str, s_feats, segments, harvested_root_rel, is_surah_70_plus=False):
    """Return (synonym_dict, opposite_dict, used_fallback) for any Quranic word."""
    u_word = word_obj.get("text_uthmani", "")
    # Remove leading pause/waqf marks for matching, and normalize alef wasla + hamza forms
    bare = _strip(u_word).replace("ٱ", "ا").replace("ى", "ي").replace("ؤ", "و").replace("ئ", "ئ")
    bare_std = _strip(u_word).replace("ٱ", "ا")
    bare_nopref = bare_std
    # Strip single leading وَ / فَ when looking up fused/particle keys
    has_pref = any(sg.get("role") == "prefix" and sg.get("tag") in ("CONJ", "REM", "SUP", "EMPH", "INTG", "P", "DET") for sg in segments)
    if has_pref:
        for sg in segments:
            if sg.get("role") != "prefix":
                bare_nopref = _strip(sg.get("text", "")).replace("ٱ", "ا")
                break

    # 1. Exact fused token match (e.g., عَمَّ, فِيمَ, مِمَّ, يَوْمَئِذٍ, أَلَّن, إِنَّمَا, فَمَالِ)
    fused_key = bare_std if bare_std in _FUSED_EXACT else (bare_nopref if bare_nopref in _FUSED_EXACT else None)
    # Guard against bare `لم` (did not) colliding with `لِمَ` (why?)
    if fused_key == "لم":
        if any(sg.get("tag") == "INTG" for sg in segments):
            syn, opp = _FUSED_EXACT["لم"]
            return syn, opp, False
        fused_key = None
    # Guard against `ألا` (to notice / if not) vs `أَلَّا` (that not)
    if fused_key == "ألا" and not any(sg.get("tag") == "NEG" for sg in segments):
        fused_key = None
    if fused_key:
        syn, opp = _FUSED_EXACT[fused_key]
        return syn, opp, False
    # Check multi-stem `مِمَّا` / `عَمَّا` / `مِمَّن` / `عَمَّن` / `لِمَن`
    if bare_std.startswith(("فيم", "عم", "مم", "فبم", "بم")) and any(sg.get("tag") == "INTG" for sg in segments):
        if bare_std.endswith("م") and "ما" not in bare_std:
            for k in ("فبم", "فيم", "عم", "مم", "بم"):
                if bare_std.startswith(k):
                    syn, opp = _FUSED_EXACT[k]
                    return syn, opp, False

    # 2. Proper names (PN) and unrooted special nouns (ذِى / أُو۟لِى / وَيْلٌ / زَنجَبِيلًا / سَلسَبِيلًا)
    pn_norm = bare_nopref.replace("ى", "ي").replace("\u06df", "").replace("أبو", "أبي").replace("أبا", "أبي")
    if pn_norm.startswith("ال"):
        pn_norm_noal = pn_norm[2:]
    else:
        pn_norm_noal = pn_norm
    pn_no_tanwin_alif = pn_norm[:-1] if pn_norm.endswith("ا") and len(pn_norm) > 2 else pn_norm
    pn_orig_alif = bare_nopref.replace("\u06df", "").replace("أبو", "أبي").replace("أبا", "أبي")
    for cand in (pn_orig_alif, pn_norm, pn_norm_noal, pn_no_tanwin_alif, pn_norm_noal[:-1] if pn_norm_noal.endswith("ا") and len(pn_norm_noal) > 2 else pn_norm_noal):
        if cand in _PROPER_NAME_RELATIONS:
            syn, opp = _PROPER_NAME_RELATIONS[cand]
            return syn, opp, False
    if s_feats.get("PN"):
        if "قرءان" in bare_std or "قرآن" in bare_std:
            syn, opp = _PROPER_NAME_RELATIONS["القرآن"]
            return syn, opp, False
        if "لهب" in bare_std:
            syn, opp = _PROPER_NAME_RELATIONS["لهب"]
            return syn, opp, False
        if "عمران" in bare_std:
            return _rel("آلٌ مُبَارَكٌ", "blessed household", "جَاحِدُونَ", "deniers") + (False,)

    # 3. Curated root lookup (prefer our curated lexicon, then harvested preserved-surah pairs)
    if root_str:
        if root_str in ROOT_RELATIONS:
            syn, opp = ROOT_RELATIONS[root_str]
            return syn, opp, False
        if root_str in harvested_root_rel:
            syn, opp = harvested_root_rel[root_str]
            return syn, opp, False

    # 4. Fixed words, particles, pronouns, demonstratives, relatives, question & time/place words
    primary_cat = word_obj.get("primary_category")
    stem_seg = next((sg for sg in segments if sg.get("role") == "stem"), segments[-1] if segments else {})
    tag = stem_seg.get("tag", "")
    # For prepositions with pronouns like لَهُۥ / مِنْهُمْ / عَلَيْهِ / إِلَيْكَ
    if tag == "PRON" and primary_cat == "ism":
        if any(sg.get("tag") == "P" for sg in segments):
            p_seg = next(sg for sg in segments if sg.get("tag") == "P")
            pk = _strip(p_seg.get("text", "")).replace("ٱ", "ا").replace("ى", "ي").replace("إ", "إ")
            pk_first = pk[:1]
            if pk.startswith("عل"):
                syn, opp = _PREPOSITION_RELATIONS["على"]
                return syn, opp, False
            if pk.startswith("إل"):
                syn, opp = _PREPOSITION_RELATIONS["إلى"]
                return syn, opp, False
            if pk.startswith("من"):
                syn, opp = _PREPOSITION_RELATIONS["من"]
                return syn, opp, False
            if pk.startswith("في"):
                syn, opp = _PREPOSITION_RELATIONS["فى"]
                return syn, opp, False
            if pk.startswith("عن"):
                syn, opp = _PREPOSITION_RELATIONS["عن"]
                return syn, opp, False
            if pk_first in _PREPOSITION_RELATIONS:
                syn, opp = _PREPOSITION_RELATIONS[pk_first]
                return syn, opp, False
        p_key = bare_nopref.replace("ى", "ي")
        if p_key in _PRONOUN_RELATIONS:
            syn, opp = _PRONOUN_RELATIONS[p_key]
            return syn, opp, False
        return _rel("ضَمِيرُ شَخْصٍ", "stands for a person/thing", "اِسْمٌ ظَاهِرٌ", "explicitly named noun") + (False,)

    if bare_nopref in _PARTICLE_EXACT:
        # Handle لَا as PRO vs NEG
        if bare_nopref == "لا" or tag == "PRO":
            if tag == "PRO":
                return _rel("إِيَّاكَ أَنْ", "do not! (prohibition)", "اِفْعَلْ", "do it! (command)") + (False,)
            return _rel("لَيْسَ / مَا", "not (negation)", "إِنَّ / قَدْ", "truly, indeed") + (False,)
        syn, opp = _PARTICLE_EXACT[bare_nopref]
        return syn, opp, False

    if tag == "PRO":
        return _rel("إِيَّاكَ أَنْ", "beware of doing", "اِفْعَلْ", "do it!") + (False,)
    if tag == "NEG":
        return _rel("لَيْسَ / مَا", "not (negation)", "إِنَّ / قَدْ", "indeed, surely") + (False,)
    if tag == "ACC":
        if "لعل" in bare_nopref:
            return _rel("عَسَىٰ", "perhaps, hopefully", "قَطْعًا", "certainly not") + (False,)
        if "لكن" in bare_nopref:
            return _rel("غَيْرَ أَنَّ", "but, however", "وَكَذَٰلِكَ", "and likewise") + (False,)
        if "كأن" in bare_nopref:
            return _rel("مِثْلَ", "as if, like", "خِلَافَ", "unlike") + (False,)
        return _rel("حَقًّا / يَقِينًا", "truly, indeed", "لَعَلَّ / شَكٌّ", "perhaps, doubt") + (False,)
    if tag == "P":
        pk = _strip(stem_seg.get("text", "")).replace("ٱ", "ا").replace("ى", "ي")
        if pk in ("و", "ت"):
            return _PREPOSITION_RELATIONS["و"] + (False,)
        if pk.startswith("عل"):
            return _PREPOSITION_RELATIONS["على"] + (False,)
        if pk.startswith("إل"):
            return _PREPOSITION_RELATIONS["إلى"] + (False,)
        if pk.startswith("حت"):
            return _PREPOSITION_RELATIONS["حتى"] + (False,)
        if pk.startswith("من"):
            return _PREPOSITION_RELATIONS["من"] + (False,)
        if pk.startswith("في"):
            return _PREPOSITION_RELATIONS["فى"] + (False,)
        if pk.startswith("عن") or pk == "ع":
            return _PREPOSITION_RELATIONS["عن"] + (False,)
        if pk[:1] in _PREPOSITION_RELATIONS:
            return _PREPOSITION_RELATIONS[pk[:1]] + (False,)
        return _rel("حَرْفُ صِلَةٍ", "links words", "قَطْعٌ", "unlinked phrase") + (False,)
    if tag == "REL":
        if "ما" in bare_nopref:
            return _rel("ٱلَّذِى", "that which", "لَا شَيْءَ", "nothing") + (False,)
        if "من" in bare_nopref:
            return _rel("ٱلَّذِى / ٱلَّذِينَ", "the one(s) who", "لَا أَحَدَ", "no one") + (False,)
        if "التي" in bare_nopref or "اللاتي" in bare_nopref or "اللائي" in bare_nopref:
            return _rel("ٱلْمَوْصُولَةُ", "she / those (f.) who", "غَيْرُهَا", "other than her") + (False,)
        return _rel("مَنْ", "who / those who", "غَيْرُهُمْ", "others") + (False,)
    if tag == "DEM":
        if any(k in bare_nopref for k in ("ذلك", "تلك", "أولئك", "ذا")):
            return _rel("ذَاكَ / هُوَ", "that (distant pointer)", "هَـٰذَا", "this (near pointer)") + (False,)
        return _rel("ذَٰلِكَ", "this (near pointer)", "بَعِيدٌ / ذَاكَ", "that (far pointer)") + (False,)
    if tag == "INTG":
        if "كيف" in bare_nopref:
            return _rel("بِأَيِّ طَرِيقَةٍ", "in what way?", "بِوُضُوحٍ", "plainly, without doubt") + (False,)
        if "أين" in bare_nopref:
            return _rel("فِى أَيِّ مَكَانٍ", "in what place?", "هُنَا", "right here") + (False,)
        if "أيان" in bare_nopref or "متى" in bare_nopref:
            return _rel("فِى أَيِّ وَقْتٍ", "at what time?", "ٱلْآنَ", "right now") + (False,)
        if "أنى" in bare_nopref:
            return _rel("كَيْفَ / مِن أَيْنَ", "how / from where?", "يَقِينًا", "certainly") + (False,)
        if "من" in bare_nopref:
            return _rel("أَيُّ شَخْصٍ", "which person?", "لَا أَحَدَ", "no one") + (False,)
        return _rel("أَيُّ شَيْءٍ", "what thing?", "إِنَّ", "certain statement") + (False,)
    if tag == "COND":
        return _rel("إِذَا / مَهْمَا", "if / whoever / whatever", "قَطْعًا", "unconditionally") + (False,)
    if tag == "T":
        if "إذا" in bare_nopref:
            return _rel("حِينَ / عِندَمَا", "when (future)", "قَبْلَ", "before") + (False,)
        if "إذ" in bare_nopref:
            return _rel("حِينَ / لَمَّا", "when (past moment)", "بَعْدَ", "after") + (False,)
        if "أمس" in bare_nopref:
            return _rel("مَضَىٰ", "yesterday", "غَدًا", "tomorrow") + (False,)
        return _rel("زَمَانٌ / وَقْتٌ", "time marker", "فِى كُلِّ حِينٍ", "at all times") + (False,)
    if tag == "LOC":
        if "مع" in bare_nopref:
            return _rel("عِندَ / بِجَانِبِ", "together with", "دُونَ / بَعِيدًا", "without, far from") + (False,)
        if "لدى" in bare_nopref or "لدن" in bare_nopref or "عند" in bare_nopref:
            return _rel("حَضْرَةٌ / مَعَ", "in the presence of", "بَعِيدًا عَنْ", "far from") + (False,)
        if "ثم" in bare_nopref:
            return _rel("هُنَاكَ", "over there", "هُنَا", "right here") + (False,)
        if "هنا" in bare_nopref:
            return _rel("فِى هَـٰذَا ٱلْمَكَانِ", "here", "هُنَاكَ", "there") + (False,)
        return _rel("مَكَانٌ / حَيْثُ", "place marker", "فِى كُلِّ مَكَانٍ", "everywhere") + (False,)
    if tag == "EXP":
        return _rel("غَيْرَ / سِوَىٰ", "except, excluding", "جَمِيعًا", "all included") + (False,)
    if tag == "RES":
        return _rel("فَقَطْ / سِوَىٰ", "only, nothing except", "عُمُومًا", "everything, unrestricted") + (False,)
    if tag == "RET":
        return _rel("بَلْ / وَٱلْحَقُّ", "rather, on the contrary", "كَذَٰلِكَ", "likewise") + (False,)
    if tag == "AVR":
        return _rel("حَقًّا لَا", "no indeed!", "نَعَمْ", "yes, agreed") + (False,)
    if tag == "ANS":
        return _rel("نَعَمْ / حَقًّا", "yes, indeed", "كَلَّا / لَا", "no, never") + (False,)
    if tag == "CERT":
        return _rel("حَقًّا / قَطْعًا", "surely, already", "لَمَّا", "not yet") + (False,)
    if tag == "FUT":
        return _rel("عَمَّا قَرِيبٍ", "soon, will", "مَضَىٰ", "already past") + (False,)
    if tag == "CONJ":
        if "ثم" in bare_nopref:
            return _rel("بَعْدَ ذَٰلِكَ", "then, later", "قَبْلَ ذَٰلِكَ", "before that") + (False,)
        if "أو" in bare_nopref or "أم" in bare_nopref:
            return _rel("إِمَّا", "or, either", "مَعًا", "both together") + (False,)
        if "ف" in bare_nopref:
            return _rel("عَقِبَهُ / إِذًا", "so, right after", "قَبْلَهُ", "before it") + (False,)
        return _rel("مَعًا / كَذَٰلِكَ", "and, alongside", "أَوْ / بَلْ", "or, rather") + (False,)
    if tag == "SUB":
        return _rel("بِأَنْ / كَيْ", "that / in order to", "لَا أَنْ", "not that") + (False,)
    if tag == "EXL":
        return _rel("بِٱلنِّسْبَةِ إِلَىٰ", "as for / namely", "إِجْمَالًا", "as a whole") + (False,)
    if tag == "AMD":
        return _rel("غَيْرَ أَنَّ", "but, however", "وَكَذَٰلِكَ", "and likewise") + (False,)
    if tag == "SUR":
        return _rel("بَغْتَةً", "suddenly, behold!", "تَدْرِيجِيًّا", "gradually") + (False,)
    if tag == "INC":
        return _rel("إِلَىٰ أَنْ / حِينَ", "until / opening call", "قَبْلَ", "before") + (False,)
    if tag == "SUP":
        return _rel("مَزِيدُ بَيَانٍ", "reinforcing link", "حَذْفٌ", "omitted") + (False,)
    if tag == "VOC":
        return _rel("أَيُّهَا / نِدَاءٌ", "O you! (calling)", "غَائِبٌ", "unaddressed") + (False,)
    if tag == "INL":
        return _rel("فَوَاتِحُ ٱلسُّوَرِ", "opening letters", "كَلَامٌ مَأْلُوفٌ", "ordinary speech") + (False,)
    if tag == "NV":
        return _rel("اِسْمُ فِعْلٍ", "fixed verb-like call", "اِسْمٌ عَادِىٌّ", "ordinary noun") + (False,)

    # 5. Clean fallback for rare roots in Surahs 2–69 (Surahs 70–114 assert used_fallback is False!)
    rm = (word_obj.get("sarf") or {}).get("root_meaning") or word_obj.get("translation") or "this meaning"
    short_rm = re.sub(r"\([^)]*\)", "", rm.split(";")[0].split(",")[0]).strip().lower()
    if len(short_rm) > 28:
        short_rm = " ".join(short_rm.split()[:3])
    if not short_rm:
        short_rm = "this meaning"
    if word_obj.get("primary_category") == "fil":
        ar_hint = (word_obj.get("sarf") or {}).get("verb", {}).get("pattern") or u_word
        return _rel(ar_hint, short_rm, f"لَمْ {ar_hint}", f"opposite / refrain from {short_rm}") + (True,)
    if root_str:
        return _rel(u_word, short_rm, f"خِلَافُ {u_word}", f"lack or opposite of {short_rm}") + (True,)
    return _rel("مَعْنًى مُقَارِبٌ", short_rm, "نَقِيضُهُ", "its contrast") + (True,)
