from __future__ import annotations
import json, fnmatch, math, re, unicodedata
from pathlib import Path
from typing import Any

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

def _letter(c):
    """The ASCII letter this character imitates, or the character itself."""
    if c in LOOKS_LIKE: return LOOKS_LIKE[c]
    m = re.search(r'\bLETTER ([A-Z])$', unicodedata.name(c, ''))
    return m.group(1).lower() if m else c

def _skeleton(value) -> str:
    """One spelling for names that look alike: compatibility forms joined, invisible characters and marks removed,
    look-alike letters written as the ASCII letter they imitate, case removed.
    It catches the imitations in LOOKS_LIKE and every letter named after an ASCII letter, for example Cyrillic a and e.
    A name written wholly in another script, say Greek, stays a different name. Names are not proof of identity."""
    if not isinstance(value, str): return ''
    text = unicodedata.normalize('NFKC', value)
    kept = [c for c in text if unicodedata.category(c) not in ('Cf', 'Cc', 'Cs', 'Co', 'Cn', 'Mn', 'Me') and c not in BLANK]
    return ''.join(_letter(c) for c in kept).strip().casefold()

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
        if not name or _mixed(name): continue
        if a.get('decision') == 'approve': people.setdefault(name, set()).add(a.get('role') if isinstance(a.get('role'), str) else None)
        else: rejected.add(name)
    if register is not None:
        known = {_name(n): set(r) for n, r in register.items()}
        people = {n: known[n] for n in people if n in known}
    return {n: r for n, r in people.items() if n not in rejected}

def evaluate(policy:dict, request:dict) -> dict:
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
