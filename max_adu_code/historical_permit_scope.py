"""Interpret older dwelling terms in the work described on a permit."""

import re
from typing import NamedTuple


def pattern(text):
    return re.compile(text, re.I)


SECOND = (
    r"\b(?:second|2nd|secondary)\s+"
    r"(?:dwell(?:ing)?(?:\s+units?)?|residence|d\s*\.?\s*u|s\.?\s*f\.?\s*d|unit)\b"
)
TERMS = pattern(
    rf"(?P<second>{SECOND})|(?P<accessory>\b(?:accessory apartments?|granny houses?)\b)"
    r"|(?P<separate>\b(?:separate|detached)\s+dwelling unit\b)"
)
SECOND_CATEGORY = pattern(
    r"(?:c-use(?:\s+[\w-]+)?\s*:\s*|conditional use permit\s+(?:for\s+)?)"
    r"(?:second|2nd)\s+(?:dwelling\s+)?unit"
)
MAIN_HOME = pattern(
    r"\b(?:(?:main|primary)\s+(?:house|home|residence|(?:single[ -]family\s+)?dwelling)"
    r"|single[ -]family\s+(?:house|home|dwelling|residence)"
    r"|s\.?f\.?d\.?|s/f\s+(?:dwelling|residence))\b"
)
BUILDING_CATEGORY = pattern(
    r"\b(?:building|residential|grading|addition|new structure|sf remodel|sfdmisc|plumbing)\b"
)
ACCESSORY_CATEGORY = pattern(r"\bresidential\s+(?:(?:attached|detached)\s+)?accessory\s+(?:structure|building)\b")
SINGLE_FAMILY_CATEGORY = pattern(
    r"\b(?:sf remodel|sfdmisc|single[ -]family\s+(?:dwelling|residence))\b"
)
PLANNING_CATEGORY = pattern(r"\b(?:minor use permit|ceqa|planning division)\b")
MOBILE_HOME = pattern(r"\b(?:m[ /-]?h|mobile\s*home|manufactured\s+home)\b")
MOBILE_CATEGORY = pattern(r"\b(?:manufactured home residential|residential mobile home)\b")
MOBILE_WORK = pattern(
    r"\b(?:install(?:ation)?|inst|replace(?:ment)?|permanent foundation|perm found(?:ation)?"
    r"|low[ -]profile|foundation|site\s+prep(?:aration)?|tiedowns?|awnings?|carport|deck)\b"
)
MOBILE_INSTALL = pattern(r"\b(?:install(?:ation)?|inst|replace(?:ment)?)\b")
MOBILE_LABEL = pattern(r"^\s*[([]\s*(?:mobile\s*home|manufactured\s+home)\b")
MEASURE = r"\d[\d,.]*\s*(?:s\.?\s*f\.?|sq\.?\s*ft\.?|square feet)"
QUALIFIER = rf"(?:{MEASURE}|(?:\d+|one|two|first|second)\s*[- ]?\s*stor(?:y|ey)|detached|attached|det|proposed|new|existing)"
DESCRIBED_WORK = pattern(
    rf"\b(?:add(?:ition)?|construct(?:ion|ing)?|build|install(?:ation)?|new|const|legalize|re[ -]?roof)"
    rf"\s+(?:(?:an?|the|{QUALIFIER})[\s.,-]+)*$"
)
MEASURE_BEFORE = pattern(rf"\b{MEASURE}[\s.,-]+(?:(?:{QUALIFIER})[\s.,-]+)*$")
MEASURE_AFTER = pattern(rf"^\s*(?:[(:,-]\s*)?(?:of\s+)?{MEASURE}\b")
ASSIGNED_SIZE = pattern(r"^\s*(?:\([^()]{1,22}\)\s*)?=\s*\d")
PHYSICAL_ROLE = pattern(r"\b(?:detached|attached|det|att\.?)\s+(?:(?:\d+\s+story|single[ -]story)\s+)?$")
ABOVE_GARAGE = pattern(
    r"^[^.;]{0,35}\b(?:above|over|o/)\s*(?:(?:the|an?|exis(?:t|it)ing|attached|detached)\s+)*garages?\b"
)
SAME_PROPERTY = pattern(r"^[\s,.:()/-]{0,12}on\s+(?:(?:the|this)\s+)?same\s+(?:lot|parcel|property)\b")
EXISTING_FRONT_UNIT = pattern(r"(?:\bexisting|\(e\))\s+front\s+(?:dwelling|home|house|unit)\b")
HOME_AS_UNIT = pattern(r"\b(?:dwlg|dwelling|residence)\b[^.;]{0,38}[-:]\s*$")
ACCESSORY_CONVERSION = pattern(
    r"\b(?:garage|barn|(?:art\s+)?studio|loft|storage(?: room)?|outbuilding)\b[^.;]{0,45}\b(?:to|into|as)"
    r"\s+(?:(?:an?|the|new|another)\s+)*$"
)
BECOMES_UNIT = pattern(
    r"\b(?:to\s+become|converted\s+(?:to|into)|existing\s+will\s+become|"
    r"this\s+(?:is now|should now be considered|permit\s+to))\s+(?:(?:an?|the)\s+)*$"
)
WORK_ON_NAMED_UNIT = pattern(
    r"\b(?:addition\s+to|convert(?:ing|ed)?(?:\b[^.;]{0,65})?\s+(?:to|into)|chang(?:e|ing|ed)\b[^.;]{0,45}"
    r"\s+(?:to|into)|build|construct(?:ion)?|remodel|re[ -]?roof|legalize|renovat(?:e|ion of))"
    r"\s+(?:(?:an?|the|existing|new)\s+)*$"
)
REMOVES_ILLEGAL_CONVERSION = pattern(r"\b(?:remove|demolish)\s+illegal\s+(?:garage\s+)?conversion\s*\(\s*$")
UNIT_EXPANSION = pattern(r"^\s+(?:expansion|addition)\b")
ENFORCEMENT_WORK = pattern(r"\b(?:built|added|install)\b")

MULTIFAMILY = r"(?:duplex|triplex|fourplex|two[ -]family dwelling)"
MULTIFAMILY_SCOPE = pattern(
    rf"\b(?:proposed|new|this is|creating|(?:convert(?:ing|ed)?|change)\b[^.;]{{0,75}}"
    rf"\b(?:to|into))\s+(?:(?:an?|the)\s+)?(?:[\w-]+\s+)?{MULTIFAMILY}\b"
)
MULTIFAMILY_UNIT = pattern(
    rf"^[^.;]{{0,45}}\b(?:of|in|within)\s+(?:(?:an?|the|existing|proposed)\s+)*{MULTIFAMILY}\b"
)
SECOND_EQUIPMENT = pattern(
    r"\b(?:furnace|fau|condensers?|coils?|split systems?|heat pumps?|hvac|a/c|meters?|pumps?)"
    r"(?:\s+units?)?\s*[([]\s*$"
)
EXCLUDED_SCOPE = pattern(
    rf"\b(?:remov(?:e|ed|ing)|omit(?:ted|ting)?|exclud(?:e|ed|ing))\b[^.;]{{0,85}}"
    rf"{SECOND}\.?[\s-]+from\s+(?:(?:this|the)\s+)?(?:plan check|scope|permit)\b"
    rf"|\bchang(?:e|ed|ing)\s+from\s+(?:(?:the|an?)\s+)?{SECOND}\s+to\s+"
    r"(?:(?:the|an?)\s+)?(?:guest\s*house|guest quarters|casita|game room|bunkhouse)\b"
    rf"|\bno\s+(?:new\s+)?{SECOND}\b[^.;]{{0,45}}\b(?:instead|decided|game room|storage)\b"
    rf"|\b(?:eliminate|prevent|preclude)\s+(?:the\s+)?(?:possibility|use)\s+of\s+(?:(?:the|an?)\s+)?{SECOND}"
    rf"|\b(?:not\s+part\s+of\s+(?:the\s+)?(?:separate\s+)?permit\s+(?:for|of)|not\s+to\s+be\s+used\s+as"
    rf"|will\s+eventually\s+be\s+converted\s+to|(?:sub'd|submitted)\s+after)\s+(?:(?:the|an?)\s+)?{SECOND}"
    rf"|\b(?:do\s+not|don't)\s+final\b[^.;]{{0,50}}\buntil\s+(?:the\s+)?{SECOND}[^.;]{{0,35}}\bdemolish"
    r"|\bthis\s+(?:p\.?\s*c\.?|plan check|permit)\s+is\s+for\s+(?:the\s+)?main\s+(?:house|dwelling|residence)\b"
    r"|\bto\s+be\s+permitt?ed\s+as\s+(?:the\s+)?main\s+(?:house|dwell\w+|dewlling|residence)\b"
    r"[^;]{0,240}\bplan\s+checked\s+under\b"
    rf"|{SECOND}[^.;]{{0,28}}\bpossible\s+(?:future\s+)?conversion\b"
    rf"|\bno\s+(?:grading|site prep(?:aration)?)\s+(?:is\s+)?(?:required|needed)\s+for\s+(?:(?:the|an?)\s+)?{SECOND}"
    r"|\boption\b[^;]{0,55}\bcasita\b[^;]{0,140}\bissued\s+under\s+a\s+separate\s+(?:building\s+)?permit\b"
    r"|\bproject\s+(?:is\s+)?designated\s+(?:by\s+[^.;]{0,28}?\s+)?as\s+(?:an?\s+)?bunkhouse\b"
    r"|\bremov(?:e[sd]?|ing)\s+(?:the\s+)?kitchen\b[^.;]{0,100}\b(?:to|as)\s+"
    r"(?:(?:an?|the)\s+)?guest\s+(?:living\s+)?quarters\b"
    rf"|{SECOND}\.?\s+will\s+be\s+(?:legalized|permitted)\s+at\s+(?:a\s+)?(?:later|future)\s+date\b"
)
DROP_SECOND = pattern(rf"\b(?:drop|omit)\s+(?:{MEASURE}[\s.,-]+)?{SECOND}\b")
RESTORE_SECOND = pattern(
    rf"\b(?:keep(?:ing)?|retain(?:ing)?|reinstate|restore)\s+(?:the\s+)?(?:{MEASURE}[\s.,-]+)?{SECOND}\b"
    rf"|\badd(?:ed|ing)?\s+(?:the\s+)?kitchen\s+back\b[^;]{{0,90}}\bconvert\s+to\s+(?:(?:the|an?)\s+)?{SECOND}"
)
INVALID_RECORD = pattern(r"\bthis\s+(?:number|permit)\s+was\s+issued\s+in\s+error\b")
NUMBERED_DWELLING_REFERENCE = pattern(
    rf"\b\d{{3,6}}\s*[-:]\s*(?:single[ -]family\s+(?:dwelling|house)|sfd)"
    rf"\s*#\s*\d+\s*[,;/]?\s*\d{{3,6}}\s*[-:]\s*{SECOND}\b"
)


class ScopeCue(NamedTuple):
    unit: re.Match[str]
    reason: str
    evidence: tuple[str, ...]


def scope_exclusion(scope):
    """Find explicit limits on older dwelling evidence in the current scope."""
    if not TERMS.search(scope):
        return None
    if conflict := MULTIFAMILY_SCOPE.search(scope):
        return "Work describes an ordinary multifamily project", conflict.group()
    changes = [*EXCLUDED_SCOPE.finditer(scope), *DROP_SECOND.finditer(scope)]
    if changes:
        last_exclusion = max(changes, key=lambda match: match.start())
        if not RESTORE_SECOND.search(scope, last_exclusion.end()):
            return "Second dwelling is outside the permit's current scope", last_exclusion.group()
    if invalid := INVALID_RECORD.search(scope):
        return "The record states that the permit was issued in error", invalid.group()
    if (reference := NUMBERED_DWELLING_REFERENCE.search(scope)) and not TERMS.search(
        NUMBERED_DWELLING_REFERENCE.sub("", scope)
    ):
        return "The second dwelling is listed in a separate property reference", reference.group()
    return None


def scope_cues(scope, categories):
    """Yield older dwelling mentions with supporting permit context."""
    building = BUILDING_CATEGORY.search(categories)
    accessory = ACCESSORY_CATEGORY.search(categories)
    main_home = MAIN_HOME.search(TERMS.sub(" ", scope))
    mobile = MOBILE_CATEGORY.search(categories)
    planning = PLANNING_CATEGORY.search(categories)
    for unit in TERMS.finditer(scope):
        before, after = scope[:unit.start()], scope[unit.end():]
        if MULTIFAMILY_UNIT.match(after) or SECOND_EQUIPMENT.search(before):
            continue
        generic_unit = unit.group().endswith(" unit") and "dwelling" not in unit.group()
        construction = DESCRIBED_WORK.search(before)
        physical = PHYSICAL_ROLE.search(before) or ABOVE_GARAGE.match(after)

        if unit["accessory"]:
            if work := WORK_ON_NAMED_UNIT.search(before):
                yield ScopeCue(unit, "Work expressly involves an accessory apartment or granny house",
                               (scope[work.start():unit.end()],))
            elif accessory:
                yield ScopeCue(unit, "Accessory apartment named in an accessory-structure permit",
                               (unit.group(), accessory.group()))
            continue
        if unit["separate"]:
            if accessory and (conversion := ACCESSORY_CONVERSION.search(before)):
                yield ScopeCue(unit, "Accessory outbuilding converted into its own dwelling",
                               (scope[conversion.start():unit.end()], accessory.group()))
            continue

        if planning and not generic_unit:
            yield ScopeCue(unit, "Planning or environmental review expressly names the second dwelling",
                           (unit.group(), planning.group()))
        elif ((mobile and MOBILE_WORK.search(scope))
              or (MOBILE_HOME.search(scope) and (MOBILE_INSTALL.search(scope) or MOBILE_LABEL.match(after)))):
            yield ScopeCue(unit, "Manufactured-home work expressly serves a second dwelling",
                           (unit.group(), categories))
        elif location := SAME_PROPERTY.match(after):
            yield ScopeCue(unit, "Second residence is expressly on the same property",
                           (scope[unit.start():unit.end() + location.end()],))
        elif conversion := ACCESSORY_CONVERSION.search(before):
            if not (generic_unit and not building):
                yield ScopeCue(unit, "An existing accessory space is converted to a second dwelling",
                               (scope[conversion.start():unit.end()],))
        elif removal := REMOVES_ILLEGAL_CONVERSION.search(before):
            yield ScopeCue(unit, "Current work removes an existing second-dwelling conversion",
                           (scope[removal.start():unit.end()],))
        elif building and (designation := BECOMES_UNIT.search(before)) and (main_home or not generic_unit):
            yield ScopeCue(unit, "The permit designates a building or addition as the second dwelling",
                           (scope[designation.start():unit.end()],))
        elif main_home and (not generic_unit or physical or construction or EXISTING_FRONT_UNIT.search(after)):
            yield ScopeCue(unit, "The permit describes the main home and a second dwelling",
                           (main_home.group(), unit.group()))
        elif SINGLE_FAMILY_CATEGORY.search(categories) and (construction or UNIT_EXPANSION.match(after)
                                                           or HOME_AS_UNIT.search(before)):
            yield ScopeCue(unit, "Single-family permit directly describes second-unit work",
                           (unit.group(), categories))
        elif not generic_unit and physical and construction:
            yield ScopeCue(unit, "Construction specifies an attached or detached second dwelling",
                           (scope[construction.start():unit.end()],))
        elif building and (physical or not generic_unit) and (
            construction or MEASURE_BEFORE.search(before) or MEASURE_AFTER.match(after)
            or (not generic_unit and ASSIGNED_SIZE.match(after))
        ):
            yield ScopeCue(unit, "Residential project scope explicitly describes a second dwelling",
                           (unit.group(), categories))
        elif not generic_unit and "enforcement" in categories and ENFORCEMENT_WORK.search(before):
            yield ScopeCue(unit, "Enforcement concerns work on the second dwelling", (unit.group(), categories))
        elif not generic_unit and MAIN_HOME.search(before) and HOME_AS_UNIT.search(before):
            yield ScopeCue(unit, "Residential scope is expressly designated the second dwelling", (unit.group(),))
