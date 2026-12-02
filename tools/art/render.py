# KeySwat の立体の絵を Blender で描き出す。共通の部品は同じフォルダの blendkit.py(絵柄を他のゲームとそろえる写し)。
# 使い方: blender --background --factory-startup --python tools/art/render.py -- <出力フォルダ> [game|promo|all]
# 出る物(PNG・背景は透明)。このあと python tools/art/pack.py <出力フォルダ> が assets/art/ と docs/ に置く。
#   cap-clean / cap-bug / cap-nest / cap-jumper.png  キーキャップ(左上と右下の角を切った形、盤の 88 px のキー 1 つ)。
#       刻印・虫の種類の印・巣の白い縁はコードが重ねる(絵には焼き込まない)
#   deep.png  盤の奥の基板(1400×800。舞台 1280×720 より一回り大きく、ゆっくり漂わせる)
#   promo-hero.png / promo-icon.png  README の見出しとアイコンの題材(hero.py が背景と字を敷く)
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import bpy  # noqa: E402
import blendkit as K  # noqa: E402

OUT = K.ARGS[0] if K.ARGS else "."
WHAT = K.ARGS[1] if len(K.ARGS) > 1 else "all"
os.makedirs(OUT, exist_ok=True)

# ui/kit.gd の盤の意味の色と検査室の板
C_KEY = "#172a31"
C_BUG = "#ff4d4d"
C_NEST = "#b3122e"
C_JUMPER = "#e04bd6"
C_ACCENT = "#45e0ee"
CUT = 12.0 / 88.0  # 角の切れ込み(キーの幅に対する割合)


def cut_poly(w, cut, inset=0.0, lift=0.0):
    """左上と右下の角を切った 6 角形(x, z)。左上から時計回り。lift で上へずらす。"""
    h = w / 2.0 - inset
    c = cut * w
    return [(-h + c, h + lift), (h, h + lift), (h, -h + c + lift), (h - c, -h + lift), (-h, -h + lift), (-h, h - c + lift)]


def keycap(name, hexcol, loc=(0, 0, 0), w=1.0, rot_z=0.0):
    """キーキャップ: 下の縁(幅 w)から上の面(内へ 0.09・上へ 0.03 ずらす)へ傾いた側面。手前(-Y)が上の面。"""
    m = K.material(name, hexcol, rough=0.42, coat=0.35)
    K.bump(m, scale=40.0, strength=0.05)
    bm = bmesh.new()
    low = [bm.verts.new((x, 0.0, z)) for x, z in cut_poly(w, CUT)]
    top = [bm.verts.new((x, -0.36 * w, z)) for x, z in cut_poly(w, CUT, 0.09 * w, 0.03 * w)]
    bm.faces.new(list(reversed(low)))
    bm.faces.new(top)
    n = len(low)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([low[i], low[j], top[j], top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.035 * w, segments=4, profile=0.5, affect="EDGES")
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(m)
    K.smooth(o, 50)
    o.location = loc
    o.rotation_euler = (0, 0, rot_z)
    return o


def render_caps():
    # 光の強さはキーごと: 上の面の平均が元の色の定数に近くなる値(pack.py が測って出す。暗いキーは空の光だけで足りる)
    for name, col, sun in (("clean", C_KEY, 3.0), ("bug", C_BUG, 6.0), ("nest", C_NEST, 6.0), ("jumper", C_JUMPER, 6.0)):
        sc = K.reset(96)
        K.world(sc, "#4c7480", "#061014", 0.6)
        K.sun_light(sun, (38, 0, -32))
        K.sun_light(1.2, (-15, 0, 0), "#bff6ff")  # 真上から: 上の縁に検査光の照り
        keycap(f"cap-{name}", col)
        K.ortho_cam(sc, 1.0, (176, 176), (0, 0))
        K.render(sc, f"{OUT}/cap-{name}.png")


# ---- 盤の奥の基板(1 単位 = 100 px。14 × 8 単位) ----
def deep():
    sc = K.reset(64)
    K.world(sc, "#4c7480", "#061014", 0.45)
    K.sun_light(2.6, (35, 0, -30), "#e6fbff")
    rnd = random.Random(23)
    pcb = K.material("pcb", "#2a4d55", rough=0.55, coat=0.2)
    K.bump(pcb, scale=60.0, strength=0.04)
    K.rbox("pcb", 14.4, 8.4, 0.2, 0.0, (7.0, 0.1, -4.0), pcb)
    trace = K.material("trace", "#3f6d74", rough=0.4, coat=0.3)
    metal = K.material("metal", "#7f9aa0", rough=0.3, metallic=1.0)
    socket = K.material("socket", "#152a30", rough=0.6)
    stem = K.material("stem", "#3c7d86", rough=0.45, coat=0.3)
    # キーの軸の受け: 0.96 単位の格子に、段ごとにずらして並べる(盤のキーの並びと同じ間隔)
    for row in range(9):
        z = -0.5 - row * 0.96
        x0 = 0.2 + (row % 4) * 0.24
        x = x0
        while x < 14.0:
            K.rbox(f"s{row}_{x:.2f}", 0.56, 0.56, 0.16, 0.06, (x, -0.06, z), socket, seg=2)
            K.rbox(f"a{row}_{x:.2f}", 0.08, 0.26, 0.22, 0.02, (x, -0.1, z), stem, seg=2)
            K.rbox(f"b{row}_{x:.2f}", 0.26, 0.08, 0.22, 0.02, (x, -0.1, z), stem, seg=2)
            for s in (-1, 1):
                K.cyl(f"p{row}_{x:.2f}_{s}", 0.05, 0.08, (x + s * 0.34, -0.03, z - 0.18), (90, 0, 0), metal, verts=12)
            x += 0.96
    # 配線(横と斜めの細い線)
    for k in range(40):
        z = rnd.uniform(-8.0, 0.0)
        x = rnd.uniform(0.0, 13.0)
        ln = rnd.uniform(0.8, 2.4)
        K.rbox(f"t{k}", ln, 0.03, 0.02, 0.01, (x + ln / 2, -0.01, z), trace, seg=1)
    K.ortho_cam(sc, 14.0, (1400, 800), (7.0, -4.0))
    K.render(sc, f"{OUT}/deep.png")


# ---- README とアイコンの題材(blendkit の hero_scene。床 z = 0 の上、原点のまわり) ----
def beetle(loc, s, rot_z=0.0):
    """キーに乗った小さな虫(丸い甲羅・頭・6 本の足)。"""
    shell = K.material("shell", "#1b0d10", rough=0.2, coat=1.0)
    legm = K.material("leg", "#120709", rough=0.5)
    x, y, z = loc
    ca, sa = math.cos(rot_z), math.sin(rot_z)

    def at(dx, dy, dz):
        return (x + dx * ca - dy * sa, y + dx * sa + dy * ca, z + dz)

    K.ball("shell", s, at(0, 0, s * 0.35), (0.8, 1.0, 0.55), shell).rotation_euler = (0, 0, rot_z)
    K.ball("head", s * 0.42, at(0, -s * 0.95, s * 0.28), (1, 1, 0.8), shell)
    for side in (-1, 1):
        for k in range(3):
            a = (k - 1) * 0.6
            K.tube(f"leg{side}{k}", [at(side * s * 0.5, s * (k - 1) * 0.5, s * 0.25), at(side * s * 1.05, s * ((k - 1) * 0.6 + math.sin(a) * 0.3), s * 0.22),
                                    at(side * s * 1.35, s * (k - 1) * 0.85, 0.0)], [s * 0.09, s * 0.07, s * 0.05], legm, res=3)
        K.tube(f"ant{side}", [at(side * s * 0.15, -s * 1.3, s * 0.35), at(side * s * 0.45, -s * 1.75, s * 0.55)], [s * 0.04, s * 0.03], legm, res=3)


def letter(ch, loc, size, mat):
    o = K.text3d(f"L{ch}{loc[0]:.2f}", ch, size, 0.02, loc, mat)
    o.rotation_euler = (0, 0, 0)  # 上の面に寝かせる(上から読める)
    return o


def lying_cap(name, col, loc, w, rot_z=0.0):
    """床に置いたキーキャップ(上の面が +Z)。"""
    o = keycap(name, col, (0, 0, 0), w)
    o.rotation_euler = (math.radians(-90), 0, rot_z)
    o.location = loc
    return o


def promo():
    # 見出し: 床に並べたキー 6 つ(手前 D F G・奥 E R T)。F に虫が乗り、隣の G にも広がった所
    sc = K.hero_scene("hero", accent=C_ACCENT, tilt=40.0, dist=12.5)
    for li in bpy.data.lights:
        li.energy *= 0.7
    ink = K.material("ink", "#d2e5e9", rough=0.5)
    dark = K.material("darkink", "#091317", rough=0.5)
    w = 1.1
    keys = [("E", C_KEY, -0.3, 1.2), ("R", C_KEY, 0.92, 1.2), ("T", C_KEY, 2.14, 1.2),
            ("D", C_KEY, -0.6, 0.0), ("F", C_BUG, 0.62, 0.0), ("G", C_BUG, 1.84, 0.0)]
    for ch, col, x, y in keys:
        lying_cap(f"k{ch}", col, (x, y, 0.0), w)
        letter(ch, (x, y + 0.05, 0.41), 0.5, dark if col == C_BUG else ink)
    # 虫はキーの左上の隅に(刻印は隠さない。ゲームの印も左上)
    beetle((0.28, 0.34, 0.4), 0.19, math.radians(30))
    beetle((1.54, 0.32, 0.4), 0.15, math.radians(-40))
    K.render(sc, f"{OUT}/promo-hero.png")
    # アイコン: 赤いキー 1 つと、乗った虫
    sc = K.hero_scene("icon", accent=C_ACCENT, tilt=38.0)
    for li in bpy.data.lights:
        li.energy *= 0.7
    lying_cap("kicon", C_BUG, (0.0, 0.0, 0.0), 2.4)
    beetle((0.05, 0.0, 0.87), 0.55, math.radians(25))
    K.render(sc, f"{OUT}/promo-icon.png")


if WHAT in ("game", "all"):
    render_caps()
    deep()
if WHAT in ("promo", "all"):
    promo()
