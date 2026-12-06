"""
Rule-based classifier for ADU building permits.

For each permit it answers the three questions from the labeling guide:
  1. adu       - Does the permit involve an ADU or JADU?          Yes / No
  2. detached  - If yes, is the ADU its own building?             Yes / No / Unsure
  3. new_adu   - If yes, does it build or convert a NEW ADU?      Yes / No / Unsure
and records a short reason so every decision can be checked by hand.

Fields used: PROJECTNAME, DESCRIPTION, TYPE, SUBTYPE.

How it was built: rules come from the labeling guide and the 11/5 abbreviation slide, then were
refined by reading mistakes on one half of the September permits (split by address). The other
half was only used once, at the end, to score the final rules.

Known weak spots (seen on the held-out half, not fixed yet):
  - "under AB 2533" (a state law) is treated like "under <another permit>", so a few real ADUs are missed
  - "not an ADU" style negations are not caught
"""
import re
import pandas as pd

# ---------------------------------------------------------------- 0. clean text
def norm(s):
    """Lowercase, and collapse spelled-out abbreviations: A.D.U. / a d u -> adu, J.A.D.U. -> jadu."""
    s = '' if pd.isna(s) else str(s).lower()
    s = re.sub(r'\b(j\.?\s?)?a\.?\s?d\.?\s?u\b\.?', lambda m: 'jadu' if m.group(1) else 'adu', s)
    s = s.replace('garage2jadu', 'garage to jadu')
    return re.sub(r'\s+', ' ', s)

# ---------------------------------------------------------------- 1. ADU vocabulary
# Every way an ADU shows up in the permits (from the guide, Xi's abbreviation slide, and typos seen in the data).
ADU_TERMS = r'''\b(?:
    adus?\d* | aduu | jadus? | jradus? | dadus? | aadus? | jdu | udu |
    jr\.?\s?adus? | junior\s(?:adu|accessory) |
    acc?ess?[aeo]ry\s(?:dwel+\w*|living\sunit) |
    additional\sdwelling\sunit |
    second(?:ary)?\s(?:dwelling\s)?unit | 2nd\s(?:dwelling\s)?unit | second\sdwelling | 2nd\sdwelling | secondary\sdwelling |
    granny\s(?:flat|unit) | in-?\s?law\s(?:unit|quarters|apartment|suite) |
    guest\s?(?:house|cottage|quarters) | casita
)\b'''
ADU_RE = re.compile(ADU_TERMS, re.X)

# Generic permit-type menus that list ADU as one option among many (guide: "No").
MENU_RE = re.compile(r'''(
    additions\sadu\saccessory\sstructures[^|]* |
    new\sconstruction\sor\sremodel\sor\sadu |
    garage\sconversion\sto\sliving\sspace/adu |
    new\sbuilding\saddition\sadu\s\(not\sa\sgarage\sconversion\)[^|]* |
    \(non\sadu[^)]*\) |
    single[\s-]family\s?/\s?adu\s?/\s?duplex |
    (?:dwelling|dwellings|residence|residential)\s(?:including|incl\.?)\sadus? |
    single\sfamily\smulti\sfamily\smanufactured\sdetached\sadu |
    (?:sfr?|sfd|single[\s-]family|duplex)\s?(?:/|,|\sor)\s?adu\s?(?:/|,|\sor)\s?(?:duplex|sfr?|multi)
)''', re.X)

# Mentions that point AWAY from this permit (ADU is elsewhere, removed, or absent).
NEG_RE = re.compile(r'''(
    \bno\s(?:new\s)?(?:jadu|adu)s?\b |
    (?:remove|removed|delete|deleted|eliminate)\s(?:the\s)?(?:jadu|adu)s?\b |
    without\s(?:an?\s)?(?:jadu|adu) |
    converted\sfrom\s(?:an?\s)?adu |
    (?:adu|jadu|unit|dwelling)[^.;|]{0,40}\b(?:under|per|see|on)\s(?:a\s)?separate\spermit |
    separate\spermit[^.;|]{0,40}(?:adu|unit) |
    (?:adu|jadu|unit)[^.;|]{0,30}\bunder\s\#?\s?[a-z]{1,6}-?\d{2}[\w-]* |
    (?:\bref|reference|related\sto)[:\s][^.;|]{0,40}(?:adu|unit) |
    \bsee\s[a-z]{1,6}-?\d[\w-]*\sfor\s[^.;|]{0,20}(?:adu|unit) |
    shared\splans\swith[^.;|]{0,40}adu\d[\w-]*
)''', re.X)


def adu_mentions(proj, desc, typ, sub):
    """Return list of (field, term) ADU mentions after removing menus and pointers elsewhere."""
    found = []
    for field, text in (('project', proj), ('description', desc), ('type', typ), ('subtype', sub)):
        t = MENU_RE.sub(' ', text)
        t = NEG_RE.sub(' ', t)
        found += [(field, m.group(0)) for m in ADU_RE.finditer(t)]
    return found


# ---------------------------------------------------------------- 2. detached?
# Step A trusts wording about the ADU itself ("detached ADU", "attached ADU").
# Step B falls back to weaker clues, but ignores "detached" when it describes the main house.
ADU_W = r'\b(?:adus?|accessory\sdwelling(?:\sunits?)?|second\sunit|2nd\sunit|granny\sflat|guest\s?house)\b'
DET = r'\bd[ae]t\w{0,2}ch?ed\b'        # detached (+ typos dateched / detahced)
# up to 4 words between "detached/attached" and "ADU" ("detached 600 sf 1-story adu"),
# but not another building or a joining word ("attached garage and separate adu" is not an attached ADU)
W = r'(?:(?!(?:garages?|carports?|dwellings?|house|home|residence|sfr|sfd|and|with|plus|to|for|&)\b)[^\s|,;.]+\s){0,4}'

# Step A: wording tied to the ADU itself
DET_ADU = re.compile(
    DET + r'\s' + W + ADU_W + r'|\bdadus?\b|' +
    ADU_W + r'\s?[-:,]?\s?' + DET + r'|' +
    DET + r'\s(?:\w+\s){0,2}(?:garage|structure|building|workshop|studio|barn)\s(?:conversion\s)?(?:to|into)\s(?:an?\s)?(?:new\s)?' + W + ADU_W + r'|' +
    r'(?:convert|conversion)[^|.;]{0,40}' + DET + r'\s(?:\w+\s){0,2}(?:garage|structure|building|workshop|studio|barn)[^|.;]{0,40}(?:to|into)\s(?:an?\s)?(?:new\s)?' + W + ADU_W + r'|' +
    ADU_W + r'\s(?:\w+\s){0,2}attached\sto\s(?:the\s|an\s)?(?:\(e\)\s|existing\s)?' + DET)      # "ADU attached to detached garage"
ATT_ADU = re.compile(
    r'(?<!de)attached\s' + W + ADU_W + r'|\baadus?\b|\batt\s' + ADU_W + r'|' +
    ADU_W + r'\s?[-:,]?\s?(?<!de)attached(?!\sto\s(?:the\s|an\s)?(?:\(e\)\s|existing\s)?det)|' +
    ADU_W + r'[^|.;]{0,40}attached\sto\s(?:the\s)?(?:\w+\s){0,2}(?:house|home|residence|sfr|sfd|dwelling|primary|main)|' +
    r'(?:convert|conversion)[^|.;]{0,40}(?<!de)attached[^|.;]{0,15}garage|(?<!de)attached[^|.;]{0,15}garage[^|.;]{0,25}(?:convert|conversion|to\s(?:an?\s)?adu|into)')

# Step B: weaker clues, used only when the ADU itself isn't described
# "detached" describing the MAIN HOUSE ("1 & 2 family detached dwellings", "detached single family residence") says nothing about the ADU.
MAIN_HOUSE = re.compile(DET + r'\s(?:[\w()-]+\s){0,3}?(?:dwellings?|single[\s-]family|sfr|sfd|house|home|residence)')
CATEGORY_LABEL = re.compile(r'(?:^|\|)\s?adu\s?-\s?jadu\b')    # county category "ADU - JADU" is not a JADU
JADU_NO = re.compile(r'\bjadus?|\bjradu|\bjdu\b|junior|jr\.?\s?adu')
INTERIOR_NO = re.compile(r'''(
    (?:convert|conversion)\w*\s(?:of\s)?(?:the\s)?(?:\(e\)\s|existing\s)?(?:\w+\s){0,2}(?:bedroom|room|den|basement|attic|portion|part|living\sarea|office|master) |
    partial\sconversion | basement | same\sbuilding |
    \b(?:within|inside|interior\sof|in)\s(?:the\s|an\s)?(?:\(e\)\s|existing\s)?(?:main\s)?(?:house|home|residence|dwelling|sfr|sfd|apartment\sbuilding|multi-?\s?family\sbuilding|2-story\smultifamily\sbuilding) |
    \b2nd\s(?:floor|story)\s(?:adu|addition) | second\s(?:floor|story)\sadu
)''', re.X)
INDIRECT_YES = re.compile(r'''(
    free[\s-]?standing | stand[\s-]?alone |
    separate\s(?:\w+\s)?(?:adu|unit|structure|building)s? |
    (?:in|at)\s(?:the\s)?(?:back\s?yard|rear\syard|rear\sof\s(?:the\s)?(?:property|lot)) |
    new\sbuildings?\sthat |
    manufactured | mobile\shome | \bmh\b | tiny\shome | \bthow\b | modular | factory[\s-]built |
    \bbarn\b
)''', re.X)
INDIRECT_ANSWER = 'Yes'    # set to 'Unsure' to be stricter about backyard / barn / manufactured clues


def detached_call(desc, other):
    """Detached = Yes / No / Unsure, with the phrase that decided it."""
    # Step A: is the ADU itself described as detached or attached? Description first, since it is most specific.
    # If any ADU on the permit is detached, the answer is Yes.
    for text in (desc, other):
        d = DET_ADU.search(text)
        if d:
            return 'Yes', f'"{d.group(0)}"'
        a = ATT_ADU.search(text)
        if a:
            return 'No', f'"{a.group(0)}"'
    # Step B: weaker clues anywhere, in this order
    text = desc + ' | ' + other
    j = JADU_NO.search(CATEGORY_LABEL.sub(' ', text))
    if j:
        return 'No', f'"{j.group(0)}"'
    rest = MAIN_HOUSE.sub(' ', text)
    m = re.search(DET + r'(?:\s(?:[\w()-]+\s){0,3}?\w+)?', rest)
    if m:                                            # e.g. ADU in/above/next to a detached garage
        return 'Yes', f'"{m.group(0)}"'
    for rx, ans in ((INTERIOR_NO, 'No'), (INDIRECT_YES, INDIRECT_ANSWER)):
        m = rx.search(text)
        if m:
            return ans, f'"{m.group(0)}"'
    return 'Unsure', 'no attached/detached wording'


# ---------------------------------------------------------------- 3. new ADU?
A_ = r'(?:adus?|jadus?|jradu|accessory\sdwell\w*|acc?ess?[aeo]ry\sdwel+\w*|second\sunit|2nd\sunit|second\sdwelling|guest\s?house|dwelling\sunit)'
# existing ADU being legalized / remodeled / repaired / demolished  -> not new
# (fire rebuilds are left to the "new" wording: hand labels mostly call a rebuilt ADU new)
NEW_NO = re.compile(r'''(
    legaliz\w* | amnesty | ab\s?2533 | as[\s-]built | unpermitted | after[\s-]the[\s-]fact |
    (?:\(e\)|existing)\s(?:\w+\s){0,2}''' + A_ + r''' |
    (?:remodel|repair|demoli)\w*\s(?:of\s)?(?:the\s|an?\s)?(?:\(e\)\s|existing\s)?(?:\w+\s){0,2}''' + A_ + r''' |
    ''' + A_ + r'''\s(?:\w+\s){0,1}(?:remodel|repair|demoli)\w*
)''', re.X)
# building a new one or converting space into one -> new
NEW_YES = re.compile(r'''(
    (?:\bnew|\(n\)|proposed?|construct\w*|build|install\w*|add\w*)\s(?:of\s)?(?:an?\s)?(?:new\s)?(?:[\w'-]+\s){0,4}''' + A_ + r''' |
    (?:convert|conversion)[^|.;]{0,60}(?:to|into)\s(?:an?\s)?(?:new\s)?(?:[\w'-]+\s){0,3}''' + A_ + r''' |
    ''' + A_ + r'''\s(?:conversion|addition|new\sconstruction|new) |
    garage\sconversion | \bnew\sconstruction
)''', re.X)


def new_call(text):
    n = NEW_NO.search(text)
    if n:
        return 'No', f'"{n.group(0)}"'
    y = NEW_YES.search(text)
    if y:
        return 'Yes', f'"{y.group(0)}"'
    return 'Unsure', 'no new/existing wording'


# ---------------------------------------------------------------- run on a table
def classify_row(r):
    proj, desc, typ, sub = (norm(r.get(c)) for c in ('PROJECTNAME', 'DESCRIPTION', 'TYPE', 'SUBTYPE'))
    hits = adu_mentions(proj, desc, typ, sub)
    if not hits:
        return 'No', None, None, 'no ADU mention (or only a menu / separate-permit mention)'
    where = sorted({f for f, _ in hits})
    reason = f'ADU in {"+".join(where)} ("{hits[0][1]}")'
    text = ' | '.join((proj, desc, typ, sub))
    clean = lambda t: MENU_RE.sub(' ', t)       # ignore permit-type menus here too
    det, det_why = detached_call(clean(desc), clean(' | '.join((proj, typ, sub))))
    new, new_why = new_call(text)
    return 'Yes', det, new, f'{reason}; detached {det}: {det_why}; new {new}: {new_why}'


def classify(df):
    out = df.apply(classify_row, axis=1, result_type='expand')
    out.columns = ['pred_adu', 'pred_detached', 'pred_new_adu', 'reason']
    return pd.concat([df, out], axis=1)
