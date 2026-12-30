from __future__ import annotations
import json, fnmatch, math, posixpath, re, unicodedata
from pathlib import Path
from typing import Any
from urllib.parse import unquote

def load_policy(path): return json.loads(Path(path).read_text())

def _number(value) -> float:
    """A finite number, or ValueError. NaN would pass every limit, because each comparison with it is false."""
    if isinstance(value, bool): raise ValueError('not a number')
    try: number = float(value)
    except (TypeError, OverflowError) as error: raise ValueError('not a number') from error
    if not math.isfinite(number): raise ValueError('not a finite number')
    return number

# Characters that show nothing but are not spaces. Marks (Mn, Me) and format characters (Cf, Cc) are dropped as well.
BLANK = {'\u115f', '\u1160', '\u17b4', '\u17b5', '\u180e', '\u2060', '\u2800', '\u3164', '\ufeff'}
# Letters that look like an ASCII letter but are not named after one. Letters named "... LETTER X" are found automatically.
LOOKS_LIKE = {'\u0251': 'a', '\u0131': 'i', '\u0237': 'j', '\u0261': 'g', '\u0269': 'i', '\u026a': 'i', '\u0280': 'r',
              '\u029f': 'l', '\u0274': 'n', '\u028f': 'y', '\u0299': 'b', '\u0262': 'g', '\u029c': 'h', '\u029e': 'k',
              '\u0279': 'r', '\u0250': 'a', '\u0254': 'c', '\u025b': 'e', '\u028b': 'v', '\u028c': 'v', '\u025c': 'e',
              '\u0283': 's', '\u0282': 's', '\u01ad': 't', '\u0185': 'b', '\u03bf': 'o', '\u03c1': 'p', '\u03c5': 'u',
              '\u0585': 'o', '\u0581': 'g', '\u0578': 'n', '\u057d': 'u', '\u0584': 'f', '\u13a0': 'd', '\u13de': 'l'}
# Cyrillic and Greek letters that look like an ASCII letter, small or capital, although their name does not say so (Cyrillic e is called IE),
# joined letters, and signs that look like - or '. Used for names, not for keys.
TWINS = {'\u0435': 'e', '\u0441': 'c', '\u0440': 'p', '\u0445': 'x', '\u0443': 'y', '\u0455': 's', '\u0458': 'j', '\u0501': 'd', '\u04bb': 'h', '\u04cf': 'l',
         '\u051b': 'q', '\u051d': 'w', '\u0432': 'b', '\u043a': 'k', '\u043c': 'm', '\u043d': 'h', '\u0442': 't',
         '\u03b1': 'a', '\u03b2': 'b', '\u03b5': 'e', '\u03b6': 'z', '\u03b7': 'h', '\u03b9': 'i', '\u03ba': 'k', '\u03bc': 'm', '\u03bd': 'n', '\u03c4': 't', '\u03c7': 'x',
         '\u0275': 'o', '\u00e6': 'ae', '\u0153': 'oe', '\u2212': '-', '\u02d7': '-', '\u2018': "'", '\u2019': "'", '\u201b': "'", '\u02bc': "'", '\u02b9': "'", '\u2032': "'", '`': "'"}

def _letter(c, accents=True):
    """The ASCII letter this character imitates, or the character itself. accents: also a letter with a stroke or hook, such as o with stroke."""
    if accents and c in TWINS: return TWINS[c]
    if accents and unicodedata.category(c) == 'Pd': return '-'
    if c in LOOKS_LIKE: return LOOKS_LIKE[c]
    m = re.search(r'\bLETTER ([A-Z])( WITH .+)?$', unicodedata.name(c, ''))
    return m.group(1).lower() if m and (accents or not m.group(2)) else c

def _keeps(mark, base) -> bool:
    """Vowel signs of Hindi, Thai and similar scripts are letters of the name, not decoration. They stay when they stand on a letter of their own script."""
    script = unicodedata.name(mark, '').split(' ')[0]
    return script not in ('', 'COMBINING', 'VARIATION', 'ARABIC', 'HEBREW') and unicodedata.name(base, '').startswith(script + ' ')

# Cc controls that str.split() treats as whitespace but must be removed, not
# turned into spaces (S18-01: U+001C..U+001F and U+0085).
_CC_SPLIT_WS = frozenset('\x1c\x1d\x1e\x1f\x85')

def _skeleton(value, accents=True) -> str:
    """One spelling for names that look alike: compatibility forms resolved, accents, other marks and invisible characters removed,
    look-alike letters written as the ASCII letter they imitate, case removed.
    It catches the imitations in LOOKS_LIKE and every letter named after an ASCII letter, for example Cyrillic a and e.
    Letters outside the tables, digits (b0b) and letter pairs (rn for m) stay different. Names are not proof of identity."""
    if not isinstance(value, str): return ''
    if accents:
        value = ''.join(c for c in value if c not in _CC_SPLIT_WS)
    text = unicodedata.normalize('NFKD' if accents else 'NFKC', ' '.join(value.split()) if accents else value)      # NFKC would join letter and accent again, and the accent would stay
    kept, base = [], ' '
    for c in text.casefold():
        kind = unicodedata.category(c)
        if kind in ('Cf', 'Cc', 'Cs', 'Co', 'Cn') or c in BLANK: continue
        if kind in ('Mn', 'Me'):
            if not (accents and _keeps(c, base)): continue
        else: base = c
        kept.append(c)
    return ''.join(_letter(c, accents) for c in kept).strip().casefold()

def _mixed(text) -> bool:
    """Latin, Greek or Cyrillic letters mixed inside one word: the usual look-alike trick. A word wholly in another alphabet is not caught."""
    for word in re.split(r'[\W\d_]+', text):
        if len({s for c in word for s in ('LATIN','GREEK','CYRILLIC') if unicodedata.name(c,'').startswith(s)}) > 1: return True
    return False

def _name(value) -> str:
    """One spelling per name: see _skeleton. Two spellings that look the same are one person."""
    return _skeleton(value)

def _approvals(approvals, register=None) -> dict:
    """Name -> roles. One person is one approval; without a name, or with a rejection by the same person, there is none.
    A policy can hold a register of approvers and their roles. Then only they count, with the roles from the policy, not from the request."""
    people, rejected = {}, set()
    for a in approvals if isinstance(approvals, list) else []:
        name = _name(a.get('actor')) if isinstance(a, dict) else ''
        if not name: continue
        if a.get('decision') == 'approve':
            if _mixed(unicodedata.normalize('NFKC', a['actor'])): continue      # the name as written: a wholly Greek or Cyrillic name is fine
            people.setdefault(name, set()).add(a.get('role') if isinstance(a.get('role'), str) else None)
        else: rejected.add(name)
    if register is not None:
        known = {_name(n): set(r) for n, r in register.items()}
        people = {n: known[n] for n in people if n in known}
    return {n: r for n, r in people.items() if n not in rejected}

SLASHES = str.maketrans({'\\': '/', '\u2044': '/', '\u2215': '/', '\u29f8': '/', '\u2216': '/', '\u29f5': '/', '\u29f9': '/'})

MAX_ROUNDS = 8      # honest text needs one or two; without a limit a 4,000-character request took 25 seconds

def _canonical(text) -> str:
    """One spelling for a resource, an action or a pattern: %XX decoded, look-alikes and accents as in names, lower case,
    one kind of slash, no '.', '..', empty parts, leading or closing slash. ValueError if it is encoded again and again."""
    for _ in range(MAX_ROUNDS):      # %252F needs two rounds, and one more shows that nothing changes
        before, text = text, _skeleton(unquote(text)).translate(SLASHES)
        if text == before: break
    else: raise ValueError('percent-encoded too many times')
    text = '/'.join(part.strip() for part in text.split('/'))
    return posixpath.normpath('/' + text).lstrip('/')

def _unnamed(text) -> bool:
    """Empty or with a wildcard: this names no single action or resource."""
    return not text.strip() or any(c in text for c in '*?[')

def _closed_somewhere(rules, action, resource) -> bool:
    """The request leaves open what it is about, and a rule that is not an allow rule could be about it."""
    for rule in rules:
        if rule.get('effect') == 'allow': continue
        a, r = rule['action'], rule['resource']
        open_a, open_r = _unnamed(action) and a != '*', _unnamed(resource) and r != '*'
        if (open_a or open_r) and (open_a or fnmatch.fnmatch(action, a)) and (open_r or fnmatch.fnmatch(resource, r)): return True
    return False

STRICT = {'allow': 0, 'require_approval': 1}      # everything else, such as deny, is stricter

def evaluate(policy:dict, request:dict) -> dict:
    """Decides twice: with action and resource as written, and with both and all patterns in one canonical spelling. The stricter answer counts.
    So another spelling can never open what a rule closes."""
    action, resource = request.get('action',''), request.get('resource','*')
    if not isinstance(action,str) or not isinstance(resource,str):
        return {'decision':'deny','rule_id':None,'reason':'action and resource must be text','approvals_valid':0,'approvals_needed':0}
    if len({_name(n) for n in policy.get('approvers') or {}}) != len(policy.get('approvers') or {}):
        return {'decision':'deny','rule_id':None,'reason':'two approvers in the policy have names that look the same','approvals_valid':0,'approvals_needed':0}
    try:
        _canonical(action), _canonical(resource)
        plain=[{**r, 'action':_canonical(r.get('action','*')), 'resource':_canonical(r.get('resource','*'))} for r in policy.get('rules',[])]
    except ValueError as error: return {'decision':'deny','rule_id':None,'reason':f'action or resource, in the request or a rule, {error}','approvals_valid':0,'approvals_needed':0}
    if _closed_somewhere(plain, _canonical(action), _canonical(request.get('resource',''))):
        return {'decision':'deny','rule_id':None,'reason':'the request must name one action and one resource, without wildcards','approvals_valid':0,'approvals_needed':0}
    written=_decide(policy, request)
    canonical=_decide({**policy,'rules':plain}, {**request,'action':_canonical(action),'resource':_canonical(resource)})
    rank=lambda d: (STRICT.get(d['decision'],2), d['approvals_needed'])
    if rank(canonical) <= rank(written): return written
    return {**canonical, 'reason':canonical['reason']+' (action and resource read in canonical spelling)'}

def _decide(policy:dict, request:dict) -> dict:
    action=request.get('action','')
    resource=request.get('resource','*')
    valid=_approvals(request.get('approvals'), policy.get('approvers'))
    valid.pop(_name(request.get('requester')), None)          # nobody approves their own request
    refused=lambda why: {'decision':'deny','rule_id':None,'reason':why,'approvals_valid':len(valid),'approvals_needed':0}
    try: amount=_number(0 if request.get('amount') in (None,'') else request['amount'])
    except ValueError: return refused('amount is not a finite number')
    for rule in policy.get('rules',[]):
        if not fnmatch.fnmatch(action, rule.get('action','*')): continue
        if not fnmatch.fnmatch(resource, rule.get('resource','*')): continue
        min_amt=rule.get('amount_gte')
        max_amt=rule.get('amount_lte')
        try:
            if min_amt is not None and amount < _number(min_amt): continue
            if max_amt is not None and amount > _number(max_amt): continue
        except ValueError: return refused('a limit in the policy is not a finite number')
        roles=rule.get('roles_any')
        if roles:
            valid={n: r for n, r in valid.items() if r & set(roles)}
        need=rule.get('min_approvals',1)
        if type(need) is not int: return refused('min_approvals is not a whole number')
        if rule.get('effect')=='allow':
            return {'decision':'allow','rule_id':rule.get('id'),'reason':rule.get('reason','allowed by rule'),'approvals_valid':len(valid),'approvals_needed':0}
        if rule.get('effect')=='deny':
            return {'decision':'deny','rule_id':rule.get('id'),'reason':rule.get('reason','denied by rule'),'approvals_valid':len(valid),'approvals_needed':need}
        # require approvals
        if need < 1: return refused('a rule that requires approvals must ask for at least one')
        if len(valid) >= need:
            return {'decision':'allow','rule_id':rule.get('id'),'reason':f"approved ({len(valid)}/{need})",'approvals_valid':len(valid),'approvals_needed':need}
        return {'decision':'require_approval','rule_id':rule.get('id'),'reason':f"needs {need} approval(s), has {len(valid)}",'approvals_valid':len(valid),'approvals_needed':need}
    return {'decision':policy.get('default','deny'),'rule_id':None,'reason':'no matching rule; default applied','approvals_valid':len(valid),'approvals_needed':0}
