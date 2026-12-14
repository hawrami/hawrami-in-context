## 1 What you are translating
Hawrami (Hewrami, Awromani; ISO hac) is a Gorani language, not a dialect of Central Kurdish (Sorani), although centuries of contact mean that much of the vocabulary looks Sorani. The sentences come from novels and everyday prose that human translators rendered into Hawrami. Three varieties occur: Lhon (Luhon: Tawella, Biyara, Nodesheh), Jawaru (Dagaga) and Hawraman Takht (Zalm). The HEW, HLX, VRB, NAR and IGT entries describe Takht; the LHN entries say how Lhon differs; only PAR contains all three.

## 2 Spelling labels
The label after the variety says which spelling convention the sentence uses. It is a property of the writer, not of the sounds.
- V1 ("Hawrami_var_1", Lhon only) writes soft d as ڎ, consonantal w as ۋ, and separates more vowels: ې, ۊ, word-final ۍ and ى.
- H ("Hawrami") never uses ۋ ې ۊ ۍ ى ڼ. [measured: 0 occurrences in the 2,054 training pairs labelled H, against 12.9, 14.0, 7.3, 7.7, 3.9 and 0.8 per 1,000 characters in V1] ڎ is rare in H: some Biyara writers keep it in the pronoun ئاڎ / ئاڎی / ئاڎە and almost nowhere else.
- Not every V1 row shows the extra letters: rows marked Tawella+Biyare are spelled almost like H.
Rewriting V1 as H: ۋ to و; ې and ۍ to ێ; ۊ to ۆ; ى to ی; ڼ to ن; ڎ to د (Lhon, Takht) or ڐ (Jawaru). Examples: وېم = وێم "myself"; دلۍ = دلێ "inside"; کەرۊ = کەرۆ "does"; چېۋ = چێو "thing"; کەرڎ = کەرد "did"; ئاڎ = ئاد "he". [measured on 2,152 sentences transcribed in three spellings: ې to ێ 4,443 times, ۊ to ۆ 2,649 times, ۋ to و 3,216 times]
The commonest labelling error of an earlier fine-tuned system was letting V1 letters leak into H output.

## 3 Spelling inside label H differs by variety
[measured on the training pairs, per 1,000 characters]
- Jawaru writes soft d as ڐ (8.9): ئاڐ "he/that", ئاڐێ "they", مڐەو. It never uses ؽ.
- Takht writes plain د everywhere and uses ێ most (43). It never uses ؽ or ڐ.
- Lhon of Biyara writes plain د, with ئاڎ or ئاد for the pronoun. One group of writers uses ؽ for ێ (بؽ, دلؽ, وؽش); most held-out style text uses ێ, so prefer ێ.
All three write و for consonantal w and for u, وو for long u, and ۆ for o.

## 4 Spelling is variable; do not over-read it
[measured] 82 percent of running words in human Hawrami text have more than one attested spelling. The same verb ending appears as ۆ, وو or و (کەرۆ, کەروو, کەرو "does"); ێ and ی alternate (پێ, پی). When reading, sound the word out and compare consonants; when writing, use the spelling most frequent in PAR rows that carry the requested variety and label.

## 5 Reading Latin sources
Hewrami Latin (HEW, HLX, NAR, IGT): a = ا, e = ە, ê = ێ, î = ی, i = unwritten, û = وو, u = و, o = ۆ, ş = ش, ç = چ, c = ج, j = ژ, đ = soft d, ł = ڵ, ř = ڕ, x = خ, ẍ = غ, ' = ع. So aw "water" is ئاو.

## 6 Pronouns and person clitics
Independent: من I, تۆ you (sg.), ئاد / ئاڐ / ئاڎ he, she, that one, ئێمە we, شمە you (pl.), ئادێ / ئاڐێ they. ئاد also means "that one"; gender shows only in some forms and is usually not recoverable from a single sentence, so choose he or she from the rest of the sentence.
Clitics: ـم my, I; ـت your, you; ـش his, her, its, he, she; ـما our, we; ـتا your (pl.); ـشا their, they.
The same clitics mark possessor, object of a preposition, and (in the past of transitive verbs) the subject. A one-letter slip here changes who did it: ـم and ـت were confused in past output (telephone-my for telephone-your). Check every clitic against the source. [listener]

## 7 Present tense endings
Sg. 1 ـوو / ـو, 2 ـی, 3 ـۆ / ـوو / ـو; pl. 1 ـمێ, 2 ـدێ, 3 ـا. With کەر "do": کەروو I do, کەری you do, کەرۆ he does, کەرمێ we do, کەردێ you (pl.) do, کەرا they do. In H text the 1st and 3rd person singular are often written alike (کەروو), so use the clitics, pronouns and context to decide. Many verbs take m- in the present indicative: مزانوو I know, ماچۆ says, ملۆ goes. The subjunctive, after want, must, can, so that, has b- or no prefix: بلۆ "that he go", کەرۆ "that he do".

## 8 Negation
Present indicative: مە ـ (مەزانوو "I do not know", مەتاوو "I cannot", مەکەرۆ "does not do", مەواچۆ "does not say" against ماچۆ "says"). Past, subjunctive and the copula: نە ـ / نی ـ (نەکەرد "did not do", نیا "is not", نەبێ "was not"). Prohibition: مە ـ (مەکەرە "do not do").
Because indicative m- and negative ma- differ by one vowel, polarity is the easiest thing to flip: an earlier system wrote "can read" for "cannot read" and "will return" for "will not return". Before answering, compare the polarity of source and translation. [listener]

## 9 Past transitive verbs (ergative pattern)
With past stems of transitive verbs the subject is a clitic attached to the first available element, normally the object or a preverb, and the verb ending agrees with the object: بازم دا "I jumped", literally my-jump gave; هەستش کەرد "he felt", literally his-feeling did. Do not read that clitic as a possessor: in X-ش کەرد the ش is usually the subject he or she. If a noun or pronoun subject is also present it stands first and the clitic still appears. Intransitive pasts take personal endings instead: لوا he went, ئاما he came, لوانێ I went. See LHN 8 and the HEW sections on alignment.

## 10 Perfect, pluperfect, progressive
Perfect: participle plus copula, ـەن (m.), ـێنە (f.), ـێنێ (pl.): کەردەن has done, ئامان has come. Pluperfect: participle plus بێ: کەردەبێ had done, لوابێ had gone. The imperfect is built on the present stem and covers was doing, used to do, would do. A doubled stem in ـای before the verb marks an action in progress (LHN 11).

## 11 Noun phrase
Definite ـەکە (m.), ـەکێ (f.), ـەکێ or ـەکا (pl.); indefinite ـێو / ـێوە, ـێوی oblique; plural ـێ direct, ـا oblique and general. The oblique in ـی (m.) or ـێ (f.) follows prepositions and marks possessors. Possession and adjectives use two linkers: ـو / ـوو for the genitive (سەرو مێزی "the top of the table, on the table") and ـی for adjectives. A freestanding ـو after a noun is therefore "of", not "and". The conjunction و "and" is a separate word. Adjectives agree in gender and number.

## 12 Adpositions
جە (also چە, چ) in, from, at; پەی to, for; چەنی with; بە by, with, to; تا until; سەرو on; وەرو because of, before; دلێ inside; دماو after; پێسە / پاسە like, thus; بێ without. They combine with a closing ـەنە (in), ـەوە (from, back) or ـەرە (over, along) on the noun: دلێ یانەکەینە "inside the house". When the object is a pronoun the fused forms پەنە, چەنە, پۆرە, چەنەش are used: چەنەش "from him, in it". The particle ـەوە on a verb means back, again, or completion.

## 13 Words that mark Hawrami against Sorani
Use the Hawrami word when one exists: یانە house (not ماڵ), فرە much, very (not زۆر), گرد all (not هەموو), چێو thing (not شت), ئیسە now (not ئێستا), واتەی say (not وتن), لوای go (not چوون), ئامای come (not هاتن), وەردەی eat (not خواردن), دیەی see (not بینین), زانای know, کیاستەی send (not ناردن), گەرەک want, نیا is not (not نییە), چێش what (not چی), چکۆ where, چنی how, ئیسە now, کناچێ girl (not کچ), ژەنی woman (not ژن), پیا man (not پیاو), تاتە father, ئەدا mother, زارۆڵە child, یاگێ place (not شوێن), ڕۆ day (not ڕۆژ), شەوە night, وەش good, pleasant (not خۆش), خاس good, گەورە / گۆرە big.

## 14 But and yet
Both وەلێ and بەڵام mean "but". In the H-label training pairs وەلێ occurs 27 times and بەڵام 44 times, while an earlier fine-tuned system wrote بەڵام in nearly every case; V1 text has بەڵام 298 times. Choose by variety: for Lhon and Jawaru under label H both are normal, and وەلێ is the more distinctively Hawrami word. [measured]

## 15 Words speakers actually use
[listener] Corrections from listening to 100 machine-translated everyday sentences; the first word is what a fluent speaker of the Tawella area says, written in Latin as heard, then the attested script spelling where one is known.
- apple: sawi, ساوی (not seben).
- chicken, hen: karge, کەرگێ (not mreeshk, which is Sorani).
- to buy: asenay, ئەسای / ئەسەن- (not kreen, which is Sorani); Takht sanay.
- beautiful: zareef, zareefa for a feminine noun, زەریف / زەریفە.
- old, of a person: peer, peera, پیر / پیرە.
- must, should: misho, مشۆ (V1 مشیۊ).
- to bark: guf, gufo "barks".
- to say, said: witan / wat-, وات- in writing.
- do not buy or use a bookish synonym when the PAR rows show an everyday word.

## 16 Errors to check for before answering
[listener] What went wrong in an earlier system's everyday sentences, in order of damage:
1. A fluent sentence that says something else. If the source words are not found, build the sentence from its parts; do not substitute a familiar sentence.
2. Negation or person reversed by one wrong affix (notes 6 and 8).
3. Sorani or bookish words in place of the spoken Hawrami word (notes 13 and 15).
4. Repetition loops on long sentences.

## 17 How close the references are to the English
The translators of the PAR sentences saw the English and a Persian version (FA), and the Hawrami sometimes follows the Persian. Expect shifted tense, added or missing adverbs, and fragments. When translating into English, translate what the Hawrami says, not a guess at the original. When translating into Hawrami, keep to the content and the order of ideas of the English, in plain narrative style. Punctuation is light: a final full stop, the comma ، and the question mark ؟.

## 18 Register by source
PAR is literary prose and closest to the sentences you will be given. BIT, when present, is literary prose too, in the spelling of the individual books: ه for final ە and ك for ک there are typing habits, not forms to copy. NAR and IGT are natural speech: trust them for idiom, particles and word order. NT is formal and was translated from a Persian Bible: trust it for clause structure, less for word choice. MONO is expository prose by a Tawella writer in V1 spelling.

## 19 Reading a Hawrami sentence, step by step
1. Find the verb, usually last, and split off prefix (m-, ma-, na-, b-), stem, ending and any ـەوە, ـەنە, ـەرە.
2. Decide present or past stem (VRB gives both). For a past transitive verb, find the subject clitic earlier in the clause.
3. Split nouns into stem + definite or indefinite + plural or oblique + clitic + postposition.
4. Attach genitive ـو phrases from right to left: A-ـو B is "A of B".
5. Look up remaining words by consonant skeleton; vowels vary by writer and variety.
6. If a word is unknown, try its Persian or Sorani cognate, but treat the result as a guess.
