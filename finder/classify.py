"""Decide how likely a listing title is to be a Cooper SK100.

Only the title is available from search results, so this is deliberately
conservative about what it throws away: sellers clearing out a garage often
write "old Cooper hockey helmet" with no model number, and those are the
listings worth seeing first.
"""
import re

MATCH = "match"        # title names the SK100
POSSIBLE = "possible"  # Cooper helmet with no model, or an old unbranded hockey helmet -> check the photos
OTHER = "other"        # Cooper helmet naming a different model (sellers mislabel)

SK100 = re.compile(r"\bsk[\s\-_.]?100(?!\d)", re.I)
MODEL = re.compile(r"\b(?:sk|hh|hm|xl)[\s\-_.]?(\d{1,4})", re.I)
HELMET = re.compile(r"helmet|helmut|casque|\bhelm\b|\bcasco\b|hj[aä]lm|kyp[aä]r[aä]|\bkask\b", re.I)
COOPER = re.compile(r"\bcooper\b", re.I)
HURLING = re.compile(r"\bhurl(?:ing|ey|er)\b|\bcamogie\b", re.I)
OLDSTYLE = re.compile(r"old[\s\-]?style|vintage|vtg|retro|antique|\bold\b|ancien|vieux|"
                      r"\b19[6-8]\d\b|\b[6-8]0'?s\b", re.I)
HOCKEY = re.compile(r"hockey", re.I)
# A named rival brand means it is not a Cooper.
RIVAL = re.compile(r"\b(?:ccm|jofa|bauer|koho|northland|itech|nike|easton|warrior|reebok|rbk|"
                   r"mission|sher[\s\-]?wood|winnwell|win[\s\-]?well|spalding|stan\s+mikita|"
                   r"hespeler|tackla|canadien|lange|micron|daoust|louisville|victoriaville|vic)\b", re.I)

# Things that share the words but are not a hockey/hurling helmet.
NOT_IT = re.compile(
    r"mini\s+cooper|alice\s+cooper|\bt[iy]res?\b|\bcards?\b|goalie|goaltender|\bmask\b|"
    r"lacrosse|football|baseball|softball|batting|motorcycle|motorbike|bicycle|\bbike\b|"
    r"poster|print\s+ad|catalog|\bpin\b|\bdecal|sticker|figurine|\bmini\s+helmet", re.I)


def classify(title):
    """Return MATCH, POSSIBLE, OTHER or None (not relevant)."""
    t = title or ""
    if SK100.search(t):
        return None if re.search(r"mini\s+cooper|\bt[iy]res?\b", t, re.I) else MATCH
    if NOT_IT.search(t) or not HELMET.search(t):
        return None
    if COOPER.search(t):
        return OTHER if MODEL.search(t) else POSSIBLE
    if HURLING.search(t) and OLDSTYLE.search(t):
        return POSSIBLE
    if HOCKEY.search(t) and OLDSTYLE.search(t) and not RIVAL.search(t):
        return POSSIBLE  # "vintage hockey helmet": plenty of sellers never mention the brand
    return None
