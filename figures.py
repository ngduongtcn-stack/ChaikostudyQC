"""Inline SVG figures for the theory pages (pure Python, no dependencies).

PLACEMENT ties a figure to a section by the start of its Japanese heading, so
re-importing theory.json does not drop the figures.
"""
import math
from html import escape as e

W = 360
INK, SOFT, GRID, AI, RED = "var(--ink)", "var(--ink-soft)", "var(--grid)", "var(--ai)", "var(--ng)"


def T(lang, ja, vi):
    return vi if lang == "vi" else ja


# ---------- primitives ----------
def svg(h, parts, label):
    return (f'<svg viewBox="0 0 {W} {h}" role="img" aria-label="{e(label)}" '
            f'style="display:block;width:100%;max-width:560px;height:auto">{"".join(parts)}</svg>')


def line(x1, y1, x2, y2, c=SOFT, w=1.2, dash=""):
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'style="stroke:{c};stroke-width:{w};stroke-dasharray:{dash}"/>')


def text(x, y, s, c=INK, size=12, anchor="middle"):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" style="fill:{c};font-size:{size}px">{e(str(s))}</text>'


def path(pts, c=AI, w=1.8, fill="none", op=1, dash=""):
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return f'<path d="{d}" style="stroke:{c};stroke-width:{w};fill:{fill};fill-opacity:{op};stroke-dasharray:{dash}"/>'


def dot(x, y, r=3, c=AI):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" style="fill:{c}"/>'


def rect(x, y, w, h, c=AI, op=1, stroke="none"):
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'style="fill:{c};fill-opacity:{op};stroke:{stroke}"/>')


# ---------- distributions ----------
def npdf(x, m=0.0, s=1.0):
    return math.exp(-((x - m) / s) ** 2 / 2) / (s * math.sqrt(2 * math.pi))


def chi2pdf(x, k):
    if x <= 0:
        return 0.0
    return math.exp((k / 2 - 1) * math.log(x) - x / 2 - (k / 2) * math.log(2) - math.lgamma(k / 2))


def fpdf(x, a, b):
    if x <= 0:
        return 0.0
    lb = math.lgamma(a / 2) + math.lgamma(b / 2) - math.lgamma((a + b) / 2)
    return math.exp((a / 2) * math.log(a / b) + (a / 2 - 1) * math.log(x) - ((a + b) / 2) * math.log(1 + a * x / b) - lb)


def tpdf(x, k):
    c = math.exp(math.lgamma((k + 1) / 2) - math.lgamma(k / 2)) / math.sqrt(k * math.pi)
    return c * (1 + x * x / k) ** (-(k + 1) / 2)


class Axis:
    def __init__(self, lo, hi, base, height, top, left=14, right=14):
        self.lo, self.hi, self.base, self.k, self.l, self.r = lo, hi, base, height / top, left, W - right

    def x(self, v):
        return self.l + (v - self.lo) / (self.hi - self.lo) * (self.r - self.l)

    def y(self, d):
        return self.base - d * self.k

    def curve(self, f, a=None, b=None, n=120):
        a, b = self.lo if a is None else a, self.hi if b is None else b
        return [(self.x(a + (b - a) * i / n), self.y(f(a + (b - a) * i / n))) for i in range(n + 1)]

    def area(self, f, a, b, c=RED, op=.4):
        return path([(self.x(a), self.base)] + self.curve(f, a, b, 60) + [(self.x(b), self.base)], "none", 0, c, op)


def rejection(f, lo, hi, cuts, title, lang, ticks=(), top=None):
    """cuts: [(value, 'left'|'right', label)] -> shaded rejection regions."""
    top = top or max(f(lo + (hi - lo) * i / 200) for i in range(201))
    ax = Axis(lo, hi, 92, 66, top)
    p = [text(8, 14, title, anchor="start", size=13)]
    for v, side, lab in cuts:
        a, b = (lo, v) if side == "left" else (v, hi)
        p += [ax.area(f, a, b), line(ax.x(v), 92, ax.x(v), 40, RED, 1.2, "4 3"), text(ax.x(v), 108, lab, RED)]
        mid = (a + b) / 2
        x = min(max(ax.x(mid), 30), W - 30)
        p.append(text(x, 36, T(lang, "棄却域", "bác bỏ"), RED, 11))
    p += [path(ax.curve(f)), line(14, 92, W - 14, 92)]
    p += [text(ax.x(v), 108, lab, SOFT, 11) for v, lab in ticks]
    return svg(114, p, title)


# ---------- tests and estimation ----------
def test_regions(lang):
    f = npdf
    z = [(0, "0")]
    return [
        rejection(f, -4, 4, [(-1.96, "left", "−1.960"), (1.96, "right", "1.960")], T(lang, "両側検定 H₁：μ ≠ μ₀", "Hai phía  H₁: μ ≠ μ₀"), lang, z),
        rejection(f, -4, 4, [(1.645, "right", "1.645")], T(lang, "右片側検定 H₁：μ ＞ μ₀", "Một phía phải  H₁: μ > μ₀"), lang, z),
        rejection(f, -4, 4, [(-1.645, "left", "−1.645")], T(lang, "左片側検定 H₁：μ ＜ μ₀", "Một phía trái  H₁: μ < μ₀"), lang, z),
    ]


def two_errors(lang):
    ax = Axis(-3.5, 6.5, 120, 86, .4)
    cut, m1 = 1.645, 3.0
    h1 = lambda x: npdf(x, m1)
    p = [ax.area(h1, -.5, cut, AI, .35), ax.area(npdf, cut, 4, RED, .6),
         path(ax.curve(npdf)), path(ax.curve(h1), SOFT, 1.8, dash="5 3"),
         line(14, 120, W - 14, 120), line(ax.x(cut), 120, ax.x(cut), 22, RED, 1.2, "4 3"),
         text(ax.x(0), 24, T(lang, "H₀が正しいとき", "Khi H₀ đúng")),
         text(ax.x(m1) + 10, 24, T(lang, "H₁が正しいとき", "Khi H₁ đúng"), SOFT),
         text(ax.x(cut), 136, T(lang, "境目", "ranh giới"), RED),
         text(ax.x(cut) + 22, 112, "α", INK, 15), text(ax.x(cut) - 16, 112, "β", INK, 15),
         text(ax.x(4.2), 70, "1 − β", SOFT, 13),
         text(8, 154, T(lang, "α：第1種の誤り（差がないのに「ある」と言う）", "α: sai lầm loại 1 (không khác mà bảo là khác)"), size=11, anchor="start"),
         text(8, 170, T(lang, "β：第2種の誤り（差があるのに見逃す）", "β: sai lầm loại 2 (có khác mà bỏ sót)"), size=11, anchor="start"),
         text(8, 186, T(lang, "1 − β：検出力（差を正しく見つける確率）", "1 − β: lực kiểm định (phát hiện đúng khác biệt)"), size=11, anchor="start")]
    return [svg(194, p, T(lang, "2種類の誤り", "Hai loại sai lầm"))]


def chi2_regions(lang):
    f = lambda x: chi2pdf(x, 9)
    return [
        rejection(f, 0, 28, [(2.70, "left", "2.70"), (19.02, "right", "19.02")], T(lang, "両側：σ² ≠ σ₀²", "Hai phía: σ² ≠ σ₀²"), lang, [(9, "φ＝9")]),
        rejection(f, 0, 28, [(16.92, "right", "16.92")], T(lang, "大きくなったか：σ² ＞ σ₀²", "Tăng lên? σ² > σ₀²"), lang, [(9, "φ＝9")]),
        rejection(f, 0, 28, [(3.33, "left", "3.33")], T(lang, "小さくなったか：σ² ＜ σ₀²", "Giảm đi? σ² < σ₀²"), lang, [(9, "φ＝9")]),
    ]


def f_regions(lang):
    f = lambda x: fpdf(x, 9, 9)
    return [
        rejection(f, 0, 7, [(4.03, "right", "4.03")], T(lang, "両側（大きい方を分子に）：上側0.025", "Hai phía (phương sai lớn ở tử): 0.025"), lang, [(1, "1")]),
        rejection(f, 0, 7, [(3.18, "right", "3.18")], T(lang, "片側：上側0.05", "Một phía: 0.05"), lang, [(1, "1")]),
    ]


def t_vs_normal(lang):
    ax = Axis(-4.5, 4.5, 150, 90, .4)
    p = [path(ax.curve(npdf)), path(ax.curve(lambda x: tpdf(x, 4)), RED, 1.8, dash="5 3"), line(14, 150, W - 14, 150)]
    for v, c, lab, y in ((1.96, AI, "1.960", 166), (2.776, RED, "2.776", 166)):
        p += [line(ax.x(v), 150, ax.x(v), 112, c, 1.4), text(ax.x(v), y, lab, c)]
    p += [text(8, 20, T(lang, "実線：正規分布（σが既知 → u）", "Nét liền: phân bố chuẩn (biết σ → u)"), AI, 11, "start"),
          text(8, 36, T(lang, "点線：t分布 φ＝4（σが未知 → t）", "Nét đứt: phân bố t, φ = 4 (không biết σ → t)"), RED, 11, "start")]
    return [svg(174, p, T(lang, "正規分布とt分布", "Phân bố chuẩn và phân bố t"))]


def conf_interval(lang):
    centers = [.3, -.5, .9, -.2, .1, -1.1, .6, 0, 2.4, -.7, .4, -.3, 1.2, -.9, .2, .8, -.4, .5, -1.4, -.1]
    x = lambda v: 180 + v * 34
    p = [text(x(0), 14, T(lang, "本当の平均 μ", "Trung bình thật μ")), line(x(0), 20, x(0), 186, INK, 1.2, "4 3")]
    for i, c in enumerate(centers):
        y, col = 28 + i * 8, RED if abs(c) > 1.96 else AI
        p += [line(x(c - 1.96), y, x(c + 1.96), y, col, 2), dot(x(c), y, 2.6, col)]
    p.append(text(180, 202, T(lang, "20本中19本が μ を含む（赤は外れ）", "19/20 khoảng chứa μ (màu đỏ là trượt)"), SOFT, 11))
    return [svg(208, p, T(lang, "95％信頼区間のイメージ", "Minh họa khoảng tin cậy 95%"))]


def two_means(lang):
    out = []
    for gap, title in ((3.2, T(lang, "差がばらつきより大きい → tが大きい → 有意になりやすい", "Lệch lớn so với độ tản → t lớn → dễ có ý nghĩa")),
                       (.8, T(lang, "差がばらつきに埋もれる → tが小さい", "Lệch chìm trong độ tản → t nhỏ"))):
        ax = Axis(-3.5, 6.7, 84, 56, .4)
        p = [text(8, 14, title, size=11, anchor="start"), path(ax.curve(npdf)),
             path(ax.curve(lambda v: npdf(v, gap)), RED, 1.8, dash="5 3"), line(14, 84, W - 14, 84),
             text(ax.x(0), 100, "A", AI), text(ax.x(gap), 100, "B", RED)]
        out.append(svg(106, p, title))
    return out


def bars(lang, probs, lo, title, curve=None, h=120):
    top = max(probs) * 1.15
    step = (W - 28) / len(probs)
    p = [text(8, 14, title, anchor="start")]
    for i, v in enumerate(probs):
        bh = v / top * (h - 46)
        p.append(rect(14 + i * step + 1, h - 22 - bh, step - 2, bh, AI, .45))
        if (lo + i) % max(1, len(probs) // 10) == 0:
            p.append(text(14 + (i + .5) * step, h - 6, lo + i, SOFT, 10))
    if curve:
        pts = []
        for j in range(121):
            u = lo - .5 + len(probs) * j / 120
            pts.append((14 + (u - lo + .5) * step, h - 22 - curve(u) / top * (h - 46)))
        p.append(path(pts, RED))
    p.append(line(14, h - 22, W - 14, h - 22))
    return svg(h, p, title)


def binom(n, k, q):
    return math.comb(n, k) * q ** k * (1 - q) ** (n - k)


def binom_normal(lang):
    return [bars(lang, [binom(100, k, .1) for k in range(0, 23)], 0,
                 T(lang, "二項分布 n＝100、P＝0.1（赤線は正規分布）", "Nhị thức n = 100, P = 0,1 (đỏ: phân bố chuẩn)"),
                 lambda u: npdf(u, 10, 3), 140)]


def poisson(lang):
    return [bars(lang, [math.exp(-l) * l ** k / math.factorial(k) for k in range(0, 21)], 0,
                 T(lang, f"ポアソン分布 λ＝{l}", f"Poisson λ = {l}"), None) for l in (2, 9)]


def oc_curve(lang):
    pa = lambda q: binom(50, 0, q) + binom(50, 1, q)
    x = lambda q: 44 + q / .12 * 298
    y = lambda v: 140 - v * 112
    p = [line(44, 140, 346, 140), line(44, 140, 44, 20),
         path([(x(i / 1000), y(pa(i / 1000))) for i in range(121)])]
    for v in (0, .5, 1):
        p.append(text(38, y(v) + 4, f"{int(v * 100)}%", SOFT, 10, "end"))
    for q in (0, .02, .04, .06, .08, .10, .12):
        p.append(text(x(q), 154, f"{int(round(q * 100))}%", SOFT, 10))
    for q in (.01, .08):
        p += [line(x(q), 140, x(q), y(pa(q)), RED, 1, "4 3"), dot(x(q), y(pa(q)), 4, RED),
              text(x(q) + 8, y(pa(q)) - 6, f"{pa(q) * 100:.0f}%", RED, 12, "start")]
    p += [text(195, 170, T(lang, "ロットの不適合品率 P", "Tỷ lệ lỗi của lô P"), SOFT, 11),
          text(8, 12, T(lang, "合格する確率（n＝50、c＝1）", "Xác suất chấp nhận (n = 50, c = 1)"), anchor="start")]
    return [svg(178, p, T(lang, "OC曲線", "Đường cong OC"))]


# ---------- level 3 ----------
def normal_areas(lang):
    ax = Axis(-3.8, 3.8, 112, 92, .4)
    p = [ax.area(npdf, -3, 3, AI, .14), ax.area(npdf, -2, 2, AI, .16), ax.area(npdf, -1, 1, AI, .2),
         path(ax.curve(npdf)), line(14, 112, W - 14, 112)]
    for k, lab in ((-3, "μ−3σ"), (-2, "μ−2σ"), (-1, "μ−σ"), (0, "μ"), (1, "μ＋σ"), (2, "μ＋2σ"), (3, "μ＋3σ")):
        p += [line(ax.x(k), 112, ax.x(k), 116), text(ax.x(k), 128, lab, SOFT, 10)]
    for k, pct, y in ((1, "68.3%", 148), (2, "95.4%", 170), (3, "99.7%", 192)):
        p += [line(ax.x(-k), y, ax.x(k), y, AI, 1.5), line(ax.x(-k), y - 4, ax.x(-k), y + 4, AI),
              line(ax.x(k), y - 4, ax.x(k), y + 4, AI), text(180, y - 5, pct, AI, 12)]
    return [svg(200, p, T(lang, "正規分布の面積", "Diện tích dưới đường chuẩn"))]


def capability(lang, cases):
    out = []
    for m, s, title in cases:
        ax = Axis(-6.5, 6.5, 92, 60, npdf(0, 0, .6))
        f = lambda v: npdf(v, m, s)
        p = [text(8, 14, title, anchor="start"), ax.area(f, -6.5, -3), ax.area(f, 3, 6.5),
             path(ax.curve(f)), line(14, 92, W - 14, 92)]
        for v, lab in ((-3, "SL"), (3, "SU")):
            p += [line(ax.x(v), 92, ax.x(v), 24, RED, 1.6), text(ax.x(v), 108, lab, RED)]
        out.append(svg(114, p, title))
    return out


def cp_compare(lang):
    bad = T(lang, "不足", "thiếu")
    return capability(lang, [(0, .6, f"Cp ≒ 1.67（{T(lang, '余裕がある', 'dư dả')}）"), (0, 1.0, f"Cp ＝ 1.00（{T(lang, 'ぎりぎり', 'sát nút')}）"),
                             (0, 1.5, f"Cp ≒ 0.67（{bad}）")])


def cpk_compare(lang):
    return capability(lang, [(0, .75, T(lang, "中心にある：Cp＝Cpk≒1.33", "Đúng tâm: Cp = Cpk ≈ 1,33")),
                             (1.5, .75, T(lang, "右にかたよる：Cp≒1.33、Cpk≒0.67", "Lệch phải: Cp ≈ 1,33, Cpk ≈ 0,67"))])


def scatter(lang):
    xs = [.05, .1, .15, .2, .25, .3, .35, .4, .45, .5, .55, .6, .65, .7, .75, .8, .85, .9, .95]
    noise = [.6, -.8, .1, .9, -.4, -.9, .5, 0, -.6, .8, -.2, .4, -1, .7, .2, -.7, 1, -.3, -.1]
    cases = [(T(lang, "強い正の相関", "Tương quan dương mạnh"), [.1 + .8 * a + .05 * b for a, b in zip(xs, noise)]),
             (T(lang, "強い負の相関", "Tương quan âm mạnh"), [.9 - .8 * a + .05 * b for a, b in zip(xs, noise)]),
             (T(lang, "弱い正の相関", "Tương quan dương yếu"), [.3 + .4 * a + .22 * b for a, b in zip(xs, noise)]),
             (T(lang, "相関がない", "Không tương quan"), [.5 + .38 * b for b in noise]),
             (T(lang, "曲線の関係（rは0に近い）", "Quan hệ cong (r gần 0)"), [.9 - 3.2 * (a - .5) ** 2 + .04 * b for a, b in zip(xs, noise)])]
    p = []
    for i, (title, ys) in enumerate(cases):
        ox, oy = 12 + (i % 2) * 178, 8 + (i // 2) * 120
        p += [text(ox + 80, oy + 10, title, size=11), line(ox, oy + 108, ox + 160, oy + 108), line(ox, oy + 108, ox, oy + 18)]
        p += [dot(ox + 5 + a * 150, oy + 106 - v * 84, 2.8) for a, v in zip(xs, ys)]
    return [svg(366, p, T(lang, "散布図の形", "Các dạng biểu đồ phân tán"))]


def histograms(lang):
    cases = [(T(lang, "一般型", "Dạng chuẩn"), [1, 3, 6, 10, 13, 10, 6, 3, 1]),
             (T(lang, "二山型", "Hai đỉnh"), [2, 7, 12, 7, 3, 7, 12, 7, 2]),
             (T(lang, "離れ小島型", "Đảo tách rời"), [3, 8, 13, 8, 3, 0, 0, 2, 3]),
             (T(lang, "絶壁型", "Vách đứng"), [0, 0, 13, 11, 9, 7, 5, 3, 1]),
             (T(lang, "歯抜け型", "Răng lược"), [2, 7, 4, 12, 6, 13, 4, 8, 2]),
             (T(lang, "高原型", "Cao nguyên"), [3, 8, 11, 11, 11, 11, 11, 8, 3])]
    p = []
    for i, (title, vals) in enumerate(cases):
        ox, oy = 12 + (i % 2) * 178, 6 + (i // 2) * 100
        p += [text(ox + 80, oy + 11, title, size=12), line(ox, oy + 90, ox + 160, oy + 90)]
        p += [rect(ox + 8 + j * 16, oy + 90 - v * 5, 16, v * 5, AI, .45, AI) for j, v in enumerate(vals)]
    return [svg(304, p, T(lang, "ヒストグラムの形", "Các hình dạng histogram"))]


def arrow_diagram(lang):
    nodes = {1: (24, 80), 2: (94, 80), 3: (186, 140), 4: (262, 80), 5: (334, 80)}
    p = []
    for a, b, lab, crit in ((1, 2, "A 4", True), (2, 4, "B 3", False), (2, 3, "C 2", True), (3, 4, "D 4", True), (4, 5, "E 1", True)):
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        d = math.hypot(x2 - x1, y2 - y1)
        ux, uy = (x2 - x1) / d, (y2 - y1) / d
        tx, ty, col = x2 - ux * 14, y2 - uy * 14, RED if crit else SOFT
        p += [line(x1 + ux * 14, y1 + uy * 14, tx, ty, col, 2.4 if crit else 1.4),
              path([(tx - ux * 8 - uy * 4, ty - uy * 8 + ux * 4), (tx, ty), (tx - ux * 8 + uy * 4, ty - uy * 8 - ux * 4)], col, 2)]
        dy = -8 if (a, b) == (2, 4) or y1 == y2 else 18
        p.append(text((x1 + x2) / 2, (y1 + y2) / 2 + dy, lab, col, 13))
    for k, (x, y) in nodes.items():
        p += [f'<circle cx="{x}" cy="{y}" r="13" style="fill:var(--sheet);stroke:{INK}"/>', text(x, y + 4, k)]
    p += [text(180, 24, T(lang, "数字は日数。赤い太線がクリティカルパス（11日）", "Số là số ngày. Đường đỏ đậm: đường găng (11 ngày)"), size=11),
          text(180, 52, T(lang, "Bの余裕 ＝ 3日", "B được phép trễ 3 ngày"), SOFT, 11)]
    return [svg(172, p, T(lang, "アローダイアグラム", "Sơ đồ mũi tên"))]


# ---------- level 4 ----------
def pareto(lang):
    data = [(T(lang, "キズ", "Xước"), 84), (T(lang, "打痕", "Móp"), 56), (T(lang, "寸法", "Kích thước"), 30),
            (T(lang, "汚れ", "Bẩn"), 18), (T(lang, "その他", "Khác"), 12)]
    y = lambda v: 160 - v / 200 * 132
    p = [line(36, 160, 326, 160), line(36, 160, 36, 28), line(326, 160, 326, 28)]
    acc, pts = 0, [(36, y(0))]
    for i, (name, v) in enumerate(data):
        x = 36 + i * 58
        acc += v
        pts.append((x + 58, y(acc)))
        p += [rect(x, y(v), 58, v / 200 * 132, AI, .45, AI), text(x + 29, y(v) + 14 if v > 20 else y(v) - 4, v), text(x + 29, 176, name, SOFT, 11)]
        p.append(text(x + 54, y(acc) - 7, f"{acc * 100 // 200}%", RED, 11, "end"))
    p += [path(pts, RED)] + [dot(a, b, 3, RED) for a, b in pts[1:]]
    for v in (0, 100, 200):
        p += [text(30, y(v) + 4, v, SOFT, 10, "end"), text(332, y(v) + 4, f"{v // 2}%", SOFT, 10, "start")]
    p.append(text(8, 14, T(lang, "棒：件数　折れ線：累積比率", "Cột: số lỗi   Đường: tỷ lệ cộng dồn"), size=11, anchor="start"))
    return [svg(184, p, T(lang, "パレート図", "Biểu đồ Pareto"))]


def fishbone(lang):
    p = [line(20, 100, 266, 100, INK, 2.5), path([(258, 95), (267, 100), (258, 105)], INK, 2.5),
         rect(270, 80, 82, 40, "none", 1, INK), text(311, 104, T(lang, "キズ不良", "Lỗi xước"), size=12)]
    for x, y, name, small in ((100, 28, T(lang, "人", "Người"), T(lang, "持ち方", "cách cầm")),
                              (210, 28, T(lang, "機械", "Máy"), T(lang, "治具の摩耗", "mòn đồ gá")),
                              (100, 172, T(lang, "材料", "Vật liệu"), T(lang, "表面が軟らかい", "bề mặt mềm")),
                              (210, 172, T(lang, "方法", "Phương pháp"), T(lang, "重ね置き", "xếp chồng"))):
        my = (y + 100) / 2
        p += [line(x - 36, y, x, 100, AI, 1.8), text(x - 36, y - 8 if y < 100 else y + 16, name, AI, 13),
              line(x - 78, my, x - 18, my, SOFT), text(x - 50, my - 5, small, SOFT, 10)]
    p.append(text(180, 214, T(lang, "大骨＝4M、小骨＝具体的な要因、右端＝特性", "Xương lớn = 4M, xương nhỏ = yếu tố, đầu = đặc tính"), SOFT, 10))
    return [svg(222, p, T(lang, "特性要因図", "Biểu đồ xương cá"))]


# ---------- control charts ----------
def control_chart(values, mark, label, ucl="UCL", cl="CL", lcl="LCL"):
    x = lambda i: 20 + i * 232 / (len(values) - 1)
    y = lambda v: 75 - v * 16
    p = []
    for v, name, c, dash in ((3, ucl, RED, "6 4"), (0, cl, SOFT, ""), (-3, lcl, RED, "6 4")):
        p += [line(8, y(v), 268, y(v), c, 1.5, dash), text(274, y(v) + 4, name, c, 12, "start")]
    p.append(path([(x(i), y(v)) for i, v in enumerate(values)], AI, 1.5))
    p += [dot(x(i), y(v), 5 if i in mark else 3.5, "var(--shu)" if i in mark else AI) for i, v in enumerate(values)]
    return svg(150, p, label)


STABLE = [0.4, -0.8, 1.2, -0.3, 0.9, -1.4, 0.2, 1.6, -0.6, 0.5, -1.1, 0.7]
SIGNALS = [("① 点が管理限界線の外に出る", "① Có điểm ngoài giới hạn kiểm soát", [0.5, -0.7, 1.0, -0.4, 0.8, -1.2, 3.8, 0.3, -0.9, 0.6, -0.5, 0.9], (6,)),
           ("② 中心線の片側に9点が連続する", "② 9 điểm liên tiếp cùng một phía", [0.6, -0.9, 0.8, 1.4, 0.5, 1.1, 0.7, 1.6, 0.4, 1.2, 0.9, -0.7], tuple(range(2, 11))),
           ("③ 6点が連続して増加する", "③ 6 điểm liên tiếp tăng dần", [0.7, -0.5, 0.4, -1.8, -1.0, -0.2, 0.5, 1.3, 2.1, -0.6, 0.8, -0.9], tuple(range(3, 9)))]


def kanrizu_basic(lang):
    return [control_chart(STABLE, (), T(lang, "管理図の例", "Ví dụ biểu đồ kiểm soát"), "UCL 51.15", "CL 50.0", "LCL 48.85")]


def kanrizu_signals(lang):
    return [f'<p style="margin:12px 0 4px;font-weight:700">{e(T(lang, ja, vi))}</p>' + control_chart(v, m, T(lang, ja, vi))
            for ja, vi, v, m in SIGNALS]


# ---------- captions and placement ----------
CAPTIONS = {
    test_regions: ("赤い部分に検定統計量が入ったら H₀ を棄却します（α＝0.05、u の例）。", "Trị thống kê rơi vào vùng đỏ thì bác bỏ H₀ (ví dụ với u, α = 0,05)."),
    two_errors: ("境目を右へ動かすと α は減りますが、β は増えます。", "Dời ranh giới sang phải thì α giảm nhưng β tăng."),
    chi2_regions: ("χ²分布は左右対称ではないので、左右の値を別々に表から読みます（φ＝9、α＝0.05）。", "Phân bố χ² không đối xứng nên phải tra riêng từng phía (φ = 9, α = 0,05)."),
    conf_interval: ("同じ方法で区間を何度も作ると、約95％が本当の平均を含む、という意味です。", "Lặp lại cách tính này nhiều lần thì khoảng 95% số khoảng chứa trung bình thật."),
    t_vs_normal: ("t分布は裾が広いので、両側5％の境目が外側になります。", "Phân bố t có đuôi rộng hơn nên ranh giới 5% hai phía nằm xa hơn."),
    f_regions: ("F₀ が 1 から大きく離れるほど、ばらつきが違うと考えます（φ₁＝φ₂＝9）。", "F₀ càng xa 1 thì càng cho thấy hai độ tản khác nhau (φ₁ = φ₂ = 9)."),
    two_means: ("t は「平均の差」を「ばらつき」と比べた値です。", "t là độ chênh trung bình so với độ tản."),
    binom_normal: ("nP と n(1−P) が大きいと、二項分布は正規分布に近くなります。", "Khi nP và n(1−P) đủ lớn, phân bố nhị thức gần với phân bố chuẩn."),
    poisson: ("λ が大きくなるほど、左右対称に近づきます。", "λ càng lớn thì càng gần đối xứng."),
    oc_curve: ("良いロット（P＝1％）は合格しやすく、悪いロット（P＝8％）は合格しにくいことが読み取れます。", "Lô tốt (P = 1%) dễ được nhận, lô xấu (P = 8%) khó được nhận."),
    normal_areas: ("平均から何σ離れるかで、中に入る割合が決まります。", "Cách trung bình bao nhiêu σ quyết định tỷ lệ nằm bên trong."),
    cp_compare: ("赤い部分が規格外れです。ばらつきが大きいほど Cp は小さくなります。", "Phần đỏ là ngoài quy cách. Độ tản càng lớn thì Cp càng nhỏ."),
    cpk_compare: ("ばらつきが同じでも、中心がずれると Cpk は下がります。", "Độ tản như nhau nhưng tâm lệch thì Cpk giảm."),
    scatter: ("点の並び方で相関の向きと強さを読みます。", "Nhìn cách các điểm phân bố để đọc chiều và độ mạnh."),
    histograms: ("形を見て、工程で何が起きているかを考えます。", "Nhìn hình dạng để suy đoán công đoạn đang có chuyện gì."),
    arrow_diagram: ("結合点4は、BとDの両方が終わってから先へ進みます。", "Tại nút 4 phải xong cả B và D mới đi tiếp."),
    pareto: ("左の2項目だけで全体の70％を占めるので、ここから改善します。", "Hai mục đầu đã chiếm 70%, nên cải tiến từ đó."),
    fishbone: ("要因の書き方の例です。", "Ví dụ cách ghi các yếu tố."),
    kanrizu_basic: ("下の例題の管理限界線を使ったイメージです。すべての点が線の中でばらばらに並んでいれば「安定」です。", "Minh họa dùng giới hạn trong ví dụ bên dưới. Các điểm nằm trong giới hạn, không theo quy luật là “ổn định”."),
    kanrizu_signals: ("赤い点が異常のサインです。ほかに「14点が交互に増減する」というルールもあります。", "Điểm đỏ là dấu hiệu bất thường. Còn có quy tắc 14 điểm liên tiếp tăng giảm xen kẽ."),
}

# (theory key, start of the Japanese section heading, figure)
PLACEMENT = [
    ("2:b5", "B5.1 検定・推定の考え方 ―", test_regions),
    ("2:b5", "B5.1 検定・推定の考え方 ―", two_errors),
    ("2:b5", "B5.2 1つの母分散の検定と推定 ―", chi2_regions),
    ("2:b5", "B5.3 1つの母平均の検定と推定（続き）―", conf_interval),
    ("2:b5", "B5.3 1つの母平均の検定と推定（続き）―", t_vs_normal),
    ("2:b5", "B5.4 2つの母分散の比の検定と推定 ―", f_regions),
    ("2:b5", "B5.5 2つの母平均の差の検定と推定 ―", two_means),
    ("2:b6", "B6.1 母不適合品率の検定と推定（1）", binom_normal),
    ("2:b6", "B6.3 母不適合数の検定と推定（1）", poisson),
    ("2:b9", "B9.1 抜取検査の考え方・OC 曲線（1）", oc_curve),
    ("3:toukei", "正規分布の性質", normal_areas),
    ("3:kouteinouryoku", "両側規格の工程能力指数", cp_compare),
    ("3:kouteinouryoku", "かたよりを考慮した", cpk_compare),
    ("3:soukan", "r の読み方", scatter),
    ("3:7tools3", "ヒストグラムの形と原因", histograms),
    ("3:shin7", "例題で確かめる", arrow_diagram),
    ("4:7tools", "例題で確かめる", pareto),
    ("4:7tools", "特性要因図", fishbone),
    ("3:kanrizu", "管理図とは？", kanrizu_basic),
    ("3:kanrizu", "異常の判定ルール", kanrizu_signals),
]


def _matches(key, sec, k, start):
    return key == k and sec["h"]["ja"].startswith(start)


def check(theory):
    """Every placement must hit exactly one section."""
    errors = []
    for key, start, fn in PLACEMENT:
        n = sum(_matches(key, s, key, start) for s in theory.get(key, {}).get("sections", []))
        if n != 1:
            errors.append(f"figures.py: {key}「{start}」が {n} 件（{fn.__name__}）")
    return errors


def for_section(key, sec, lang):
    out = []
    for k, start, fn in PLACEMENT:
        if _matches(key, sec, k, start):
            cap = T(lang, *CAPTIONS[fn])
            out.append('<figure style="margin:16px 0;padding:12px;background:var(--sheet);border:1px solid var(--grid);border-radius:8px">'
                       + "".join(fn(lang)) + f'<figcaption style="margin-top:8px;font-size:.9rem;color:var(--ink-soft)">{e(cap)}</figcaption></figure>')
    return "".join(out)
