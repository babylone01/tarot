"""Une seule balise de chaque niveau (H1…H6) par page, dans l'ordre, avec des textes imposés.
appliquer(html, [(index_du_titre, nouveau_texte), …]) :
- les titres choisis deviennent H1, H2… H6 dans l'ordre de la page ;
- tous les autres titres deviennent des <div> ;
- chaque élément garde l'apparence de son ancien niveau (classe ex-hN + règles CSS dupliquées).
"""
import html as _h
import re

BASE = {1: "2em;margin-block:0.67em", 2: "1.5em;margin-block:0.83em", 3: "1.17em;margin-block:1em",
        4: "1em;margin-block:1.33em", 5: "0.83em;margin-block:1.67em", 6: "0.67em;margin-block:2.33em"}
TITRE = re.compile(r'<h([1-6])\b([^>]*)>(.*?)</h\1>', re.S | re.I)
BLOC = re.compile(r'<script\b.*?</script>|<style\b.*?</style>', re.S | re.I)


def _zones(s):
    """Positions des titres hors <script> et <style>."""
    interdits = [m.span() for m in BLOC.finditer(s)]
    return [m for m in TITRE.finditer(s) if not any(a <= m.start() < b for a, b in interdits)]


def _texte(interieur, nouveau):
    nouveau = _h.escape(nouveau, quote=False)
    a = re.fullmatch(r'\s*(<a\b[^>]*>).*?(</a>)\s*', interieur, re.S)
    return f'{a.group(1)}{nouveau}{a.group(2)}' if a else nouveau


def _classe(attrs, cls):
    if re.search(r'\bclass="', attrs):
        return re.sub(r'\bclass="', f'class="{cls} ', attrs, count=1)
    return f' class="{cls}"' + attrs


def appliquer(s, plan):
    choix = dict(plan)
    assert len(choix) == 6 and sorted(choix) == [i for i, _ in plan], plan
    rang = {i: n for n, i in enumerate(sorted(choix), 1)}
    titres = _zones(s)
    assert max(choix) < len(titres), (max(choix), len(titres))
    morceaux, pos = [], 0
    for i, m in enumerate(titres):
        niv, attrs, inner = int(m.group(1)), m.group(2), m.group(3)
        morceaux.append(s[pos:m.start()]); pos = m.end()
        attrs = re.sub(r'\bex-h[1-6]\s*', '', attrs).replace('class=""', '').replace('class=" ', 'class="')
        orig = int(re.search(r'data-niv="(\d)"', m.group(0)).group(1)) if 'data-niv=' in m.group(0) else niv
        attrs = re.sub(r'\s*data-niv="\d"', '', attrs)
        attrs = _classe(attrs, f'ex-h{orig}') + f' data-niv="{orig}"'
        if i in choix:
            t = f'h{rang[i]}'
            morceaux.append(f'<{t}{attrs}>{_texte(inner, choix[i])}</{t}>')
        else:
            morceaux.append(f'<div{attrs}>{inner}</div>')
    morceaux.append(s[pos:])
    s = ''.join(morceaux)
    return _css(s)


def _css(s):
    if 'TITRES-UNIQUES' in s:
        return s
    def dup(bloc):
        def r(m):
            sel, corps = m.group(1), m.group(2)
            if not re.search(r'(?<![\w.#-])h[1-6]\b', sel) or sel.strip().startswith('@'):
                return m.group(0)
            neuf = re.sub(r'(?<![\w.#-])h([1-6])\b', r'.ex-h\1', sel)
            return m.group(0) + '\n' + neuf.strip() + ' {' + corps + '}'
        return re.sub(r'([^{}]+)\{([^{}]*)\}', r, bloc)
    base = '\n/* TITRES-UNIQUES */\n' + ''.join(
        f'.ex-h{n} {{ display: block; font-weight: bold; font-size: {v}; }}\n' for n, v in BASE.items())
    premier = [True]
    def st(m):
        c = dup(m.group(2))
        if premier[0]:
            c = base + c; premier[0] = False
        return m.group(1) + c + m.group(3)
    s2 = re.sub(r'(<style\b[^>]*>)(.*?)(</style>)', st, s, flags=re.S | re.I)
    if premier[0]:
        s2 = s2.replace('</head>', f'<style>{base}</style>\n</head>', 1)
    return s2
