#!/usr/bin/env python3
"""Gera o gráfico de contribuições em tema Zelda (SVG puro, sem scripts).

O herói caminha pelo calendário de contribuições e coleta uma rupia em cada
dia com atividade. Só biblioteca padrão; os dados vêm da página pública
https://github.com/users/<usuario>/contributions.

Uso: python3 gerar_contribuicoes.py <usuario> <pasta_saida> [--vazio]
"""
import re, sys, datetime, urllib.request, html

CELL, PITCH, T = 10, 12, 42
TOTAL = None
LV_DARK = ["#26364f", "#2fbf71", "#38d6c4", "#f3d34a", "#ff9f43"]
LV_LIGHT = ["#d7e3d0", "#2fa866", "#1fa0b0", "#d9a400", "#e0702a"]

def fetch(user):
    req = urllib.request.Request(f"https://github.com/users/{user}/contributions",
                                 headers={"User-Agent": "readme-zelda-contribs"})
    page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    days, ids = {}, {}
    for tag in re.findall(r"<td[^>]*>", page):
        d = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        l = re.search(r'data-level="(\d)"', tag)
        i = re.search(r'id="(contribution-day-component-[\d-]+)"', tag)
        if d and l:
            day = datetime.date.fromisoformat(d.group(1))
            days[day] = int(l.group(1))
            if i:
                ids[i.group(1)] = day
    # Mesmo número do GitHub: soma das contribuições de cada dia (tooltips da página).
    total = 0
    for tid, text in re.findall(r'<tool-tip[^>]*for="(contribution-day-component-[\d-]+)"[^>]*>([^<]*)</tool-tip>', page):
        m = re.match(r"\s*(\d+) contribution", text)
        if m and tid in ids:
            total += int(m.group(1))
    global TOTAL
    TOTAL = total or None
    return days

def empty():
    end = datetime.date.today()
    return {end - datetime.timedelta(days=i): 0 for i in range(364, -1, -1)}

def build(days, dark, aguardando=False):
    pal = LV_DARK if dark else LV_LIGHT
    bg, txt, gold = ("#0d1117", "#e8f1e0", "#f3d34a") if dark else ("#ffffff", "#1e3a2a", "#8a6500")
    first = min(days)
    start = first - datetime.timedelta(days=(first.weekday() + 1) % 7)  # domingo
    cells = {}
    for d, lv in days.items():
        cells[((d - start).days // 7, (d.weekday() + 1) % 7)] = lv
    ncols = max(c for c, _ in cells) + 1
    gx, gy = 18, 44
    W, H = gx * 2 + ncols * PITCH, 178
    order = []
    for c in range(ncols):
        rows = range(7) if c % 2 == 0 else range(6, -1, -1)
        order += [(c, r) for r in rows if (c, r) in cells]
    n = len(order)
    when = {pos: i for i, pos in enumerate(order)}
    pos_xy = lambda c, r: (gx + c * PITCH, gy + r * PITCH)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Contribuições no GitHub no último ano, em formato de aventura: um herói coleta uma rupia em cada dia com atividade">',
         f'<rect width="{W}" height="{H}" rx="8" fill="{bg}"/>',
         '<style>text{font-family:\'Courier New\',ui-monospace,Menlo,monospace}</style>',
         f'<text x="{gx}" y="24" font-size="13" font-weight="bold" letter-spacing="2" fill="{gold}">RUPIAS DO ÚLTIMO ANO</text>']
    active = sum(1 for v in cells.values() if v > 0)
    if aguardando:
        label = "atualiza todo dia, aguardando a 1ª execução"
    elif TOTAL:
        label = f"{TOTAL} contribuições no último ano"
    else:
        label = f"{active} dias com contribuição"
    o.append(f'<text x="{W-gx}" y="24" text-anchor="end" font-size="12" fill="{txt}">{label}</text>')
    for (c, r), lv in sorted(cells.items(), key=lambda kv: when.get(kv[0], 0)):
        x, y = pos_xy(c, r)
        if lv == 0:
            o.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{pal[0]}"/>')
            continue
        cx, cy, h = x + CELL / 2, y + CELL / 2, CELL / 2
        f = when[(c, r)] / n
        a, b = max(f - 0.002, 0), min(f + 0.004, 0.97)
        o.append(f'<polygon points="{cx},{cy-h} {cx+h-1},{cy} {cx},{cy+h} {cx-h+1},{cy}" fill="{pal[lv]}">'
                 f'<animate attributeName="opacity" dur="{T}s" repeatCount="indefinite" keyTimes="0;{a:.4f};{b:.4f};0.97;1" values="1;1;0.12;0.12;1"/></polygon>')
    # herói (sprite 12x12, 1px por quadradinho)
    pal_h = {'c': '#3fae5a', 's': '#f2c9a0', 't': '#3fae5a', 'b': '#6b4a2b', 'h': '#e0b04a', 'k': '#222'}
    rows = ["....cccc....", "...cccccc...", "..cccccccc..", "..ssssssss..", "..sksssksk..", "..ssssssss..", "...tttttt...", ".sttttttts..", ".sthttthts..", "...tttttt...", "...tt..tt...", "...bb..bb..."]
    sp = "".join(f'<rect x="{q}" y="{r}" width="1" height="1" fill="{pal_h[ch]}"/>' for r, row in enumerate(rows) for q, ch in enumerate(row) if ch != '.')
    pts = [pos_xy(c, r) for c, r in order]
    values = ";".join(f"{x - 1},{y - 2}" for x, y in pts)
    keyt = ";".join(f"{i / (n - 1):.4f}" for i in range(n))
    o.append(f'<g><animateTransform attributeName="transform" type="translate" dur="{T}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{keyt}" values="{values}"/>{sp}</g>')
    # legenda
    ly = gy + 7 * PITCH + 18
    o.append(f'<text x="{gx}" y="{ly+8}" font-size="10" fill="{txt}">menos</text>')
    for i in range(5):
        o.append(f'<rect x="{gx+40+i*14}" y="{ly}" width="10" height="10" rx="2" fill="{pal[i]}"/>')
    o.append(f'<text x="{gx+40+5*14+4}" y="{ly+8}" font-size="10" fill="{txt}">mais</text>')
    o.append('</svg>')
    return "\n".join(o)

if __name__ == "__main__":
    user, out = sys.argv[1], sys.argv[2]
    days = empty() if "--vazio" in sys.argv else fetch(user)
    if len(days) < 300:
        sys.exit("Calendário de contribuições não encontrado; nada foi alterado.")
    for dark, name in ((True, "dark"), (False, "light")):
        open(f"{out}/contribuicoes-{name}.svg", "w", encoding="utf-8").write(build(days, dark, "--vazio" in sys.argv))
    print("ok", len(days), "dias")
