"""Peleng's offline role-title matcher, extracted from the local application.

The demo accepts an explicit list of (label, aliases) tuples instead of
loading a saved profile. See README.md for the extraction boundary.
"""
from functools import lru_cache
import re
import unicodedata


def _canon(value):
    s=unicodedata.normalize("NFKC",str(value or "")).casefold().replace("ё","е")
    words=" ".join(re.findall(r"[^\W_]+",s,re.UNICODE))
    return re.sub(r"\b(front|back) end\b",r"\1end",words)

# Hiring channels commonly append the team, product, company, or other roles.
# Do not accept a tool mentioned after those boundaries as the actual vacancy.
_SCOPE=re.compile(r"\s+(?:at|for (?:a|an|the|our)|on (?:the|our)|working (?:with|on)|in (?:the|our)|для (?:отдела|команды)|в (?:команду|компанию)|в отдел)\s+|\s+[|–—]\s+|\s+@\s+|\s*\|\s*|,\s*(?:at|for|supporting)\s+",re.I)
_OTHER=re.compile(r"\b(?:sales|recruit(?:er|ing)|account (?:manager|executive)|talent acquisition|business development (?:representative|manager)|head of marketing|marketing manager|product manager|рекрутер|менеджер по продажам)\b",re.I)
_TOOLS={"capcut","elevenlabs","codetik","phaser","phaser js","godot","n8n","unity","telegram","figma"}
_GENERIC={"ai","ии","remote","удаленно","contract","job","design","designer","developer","engineer","game","games","video","app","web","automation"}
_EXEC=re.compile(r"\b(?:develop\w*|engineer\w*|build\w*|creat\w*|design\w*|produc\w*|editor|edit(?:ing)?|artist|specialist|prototype|automation|разработ\w*|созда\w*|сдела\w*|монтаж\w*|специалист\w*|доработ\w*|собра\w*|програм\w*|дизайн\w*|креатор\w*|izrada|montaž\w*)\b",re.I)
_GENERIC_TITLE=re.compile(r"^(?:hiring|we are hiring|help wanted|job opening|freelance (?:project|job)|проек[тты]+|вакансия|ищем (?:сотрудника|исполнителя)|нужен специалист|заказ|разовая задача|работа)$",re.I)
_HIRE=re.compile(r"^(?:(?:we(?:'re| are)?(?: currently)? (?:hiring|looking for|seeking|need))|(?:looking for|seeking|hiring|need (?:a|an))|(?:ищу|ищем|нужен|нужна|нужно|требуется|задача:)|(?:potreban|potrebna|tražimo))\b[:\s-]*(.{2,140})",re.I)
# Partial matching in the authored filter packs is intentional: «веб-разработ»,
# «монтаж коротких», «game prototyp». Only a bounded final token may expand.
@lru_cache(maxsize=8192)
def _rx(phrase):
    words=phrase.split(); last=words[-1]
    tail=r"[^\W\d_]{0,12}" if len(last)>=4 else ""
    pat=[]
    for w in words[:-1]:
        # Role nouns take case endings inside a phrase: «монтажёр Reels»
        # must also match «ищем монтажёра Reels», without arbitrary infixes.
        flex=r"(?:а|я|у|ю|ы|и|ам|ом|ем|ов|ами)?" if len(w)>=4 and re.fullmatch(r"[а-я]+[бвгджзклмнпрстфхцчшщр]",w) else ""
        pat.append(re.escape(w)+flex)
    pat.append(re.escape(last)+tail)
    return re.compile(r"(?<!\w)"+" ".join(pat)+r"(?!\w)",re.I)
def _best(sample,roles):
    s=_canon(sample[:600]); owner=_OTHER.search(s)
    winner=None
    if not s:return ""
    for i,(name,terms) in enumerate(roles):
        terms=terms if isinstance(terms,list) else []
        for key in [name,*terms[:100]]:
            if not isinstance(key,str):continue
            key=_canon(key[:160])
            if len(key)<3 or key in _GENERIC:continue
            hit=_rx(key).search(s)
            if not hit:continue
            if owner and not _OTHER.search(key):continue
            if key in _TOOLS and not _EXEC.search(s):continue
            rank=(len(key.split()),len(key),-hit.start(),-i)
            if winner is None or rank>winner[0]:winner=(rank,name)
    return winner[1] if winner else ""

# Ignore leading status/location labels only, never company or role clauses.
_LABEL=re.compile(r"^(?:\[(?:remote|fully remote|worldwide|hiring)\]\s*(?:[|–—]\s*)?|(?:remote|fully remote|worldwide|hiring)\s+[|–—]\s*)",re.I)
_RS_SUPPORT=re.compile(r"^(?:(?:senior|junior|bilingual) )?(?:(?:russian speaking|russian language) (?:customer|client|technical|chat) support(?: (?:specialist|agent|representative|associate))?|(?:customer|client|technical|chat) support (?:specialist|agent|representative|associate) (?:russian speaking|russian language))$")
_GAMES_QA=re.compile(r"^(?:(?:junior|senior|associate) )?(?:(?:qa|quality assurance) tester (?:video )?games?|(?:video )?games? quality assurance tester)$")
def _role_header(hdr):
    head=_SCOPE.split(_LABEL.sub("",hdr,count=1),1)[0].strip()
    if _GAMES_QA.fullmatch(_canon(head)):return "game tester"
    if _RS_SUPPORT.fullmatch(_canon(head)):return "russian speaking support"
    return head

def confirmed_role(title, text, roles, company=""):
    """Return the best configured role label, or an empty string to skip."""
    if not roles:return ""
    title=str(title or "").strip()
    # Preserve the role after "looking for a ...", not after "manager for a ...".
    hdr=re.sub(r"^(?:(?:we(?: are|'re)? )?looking for|hiring for)\s+(?:a |an )?", "", title,flags=re.I)
    # Only a publisher-confirmed employer is safe to strip; a preceding job
    # title (e.g. "Sales Manager | Frontend Developer team") is not noise.
    if company and _canon(company):
        parts=re.split(r"\s*[|:]\s*|\s+[—–]\s+",hdr,maxsplit=1)
        if len(parts)==2 and _canon(parts[0])==_canon(company):hdr=parts[1]
    head=_role_header(hdr)
    head=re.sub(r"\b(front[ -]?end|back[ -]?end) software (engineer|developer)\b",r"\1 \2",head,flags=re.I)
    head=re.sub(r"\b(product|game) (engineer|developer|builder|designer)\s*[,:(]\s*ai\b",r"AI \1 \2",head,flags=re.I)
    # First clause of a vacancy is its role. A description is not a role:
    # e.g. a sales vacancy may say "work with our frontend developer".
    head=re.sub(r"\b(?:software )?(engineer|developer)\s*[,:(-]\s*(front[ -]?end|back[ -]?end)\b",r"\2 \1",head,flags=re.I)
    found=_best(head,roles)
    if found:return found
    if not _GENERIC_TITLE.fullmatch(_canon(head)):return ""
    # Permit a vague headline only when a leading, actual hiring/request clause
    # names the work. Ignore later incidental team skills and qualifications.
    lines=[x.strip() for x in re.split(r"[\r\n]+",str(text or "")[:700]) if x.strip()]
    if lines and _canon(lines[0])==_canon(title):lines=lines[1:]
    if not lines:return ""
    clause=re.split(r"[.!?;]|\b(?:who (?:will|can)|to work (?:on|with)|to (?:help|sell|market)|для работы с)\b",lines[0],maxsplit=1,flags=re.I)[0].strip()
    m=_HIRE.match(clause)
    return _best(_SCOPE.split(m.group(1),1)[0],roles) if m else ""
