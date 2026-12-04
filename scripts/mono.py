"""Converte as cores de um SVG para tons de cinza (preto e branco).

Uso: python scripts/mono.py profile/stats.svg profile/top-langs.svg
"""
import re, sys

HEX = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")


def gray(m):
    h = m.group(1)
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    if max(r, g, b) - min(r, g, b) < 12:      # já é cinza/preto/branco
        return m.group(0)
    y = int(0.299 * r + 0.587 * g + 0.114 * b)
    y = max(70, min(235, int(y * 1.25)))       # visível sobre fundo preto
    return "#{0:02x}{0:02x}{0:02x}".format(y)


for path in sys.argv[1:]:
    s = open(path, encoding="utf-8").read()
    open(path, "w", encoding="utf-8").write(HEX.sub(gray, s))
    print("mono", path)
