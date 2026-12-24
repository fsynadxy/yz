# -*- coding: utf-8 -*-
"""银星 - comparison sheets: art book beside model, same scale, same framing.   python3 yx_sheets.py [sheet numbers]
Needs the renders of yx_render.py in renders/views and, in YX_REF, the pictures extracted from the art book
(pdfimages -png Yinxing_Art01_Complete.pdf p) plus mannequin.png."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); V = R + "/renders/views/"; OUT = R + "/renders/"; REF = os.environ.get("YX_REF", R + "/_ref/img") + "/"
FONT = os.environ.get("YX_FONT", "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"); BG, INK, SOFT, LINE = (250, 248, 251), (74, 66, 84), (146, 136, 158), (214, 206, 222)
font = lambda s: ImageFont.truetype(FONT, s); view = lambda n: Image.open(V + n + ".png"); K = 1.799e-3                      # metres per pixel of the A sheets


def paper(im):
    """transparent renders and white backgrounds on the sheet colour"""
    im = im.convert("RGBA"); b = Image.new("RGBA", im.size, (255, 255, 255, 255)); return Image.alpha_composite(b, im).convert("RGB")


def fit(im, h): im = paper(im); return im.resize((max(int(round(im.width * h / im.height)), 1), h), Image.LANCZOS)


def ref(name, box=None):
    """picture of the art book; a crop may run over the edge, the outside is paper white"""
    im = Image.open(REF + name + ".png").convert("RGB")
    if not box: return im
    b = [int(round(v)) for v in box]; c = Image.new("RGB", (b[2] - b[0], b[3] - b[1]), (255, 255, 255)); i = (max(b[0], 0), max(b[1], 0), min(b[2], im.width), min(b[3], im.height)); c.paste(im.crop(i), (i[0] - b[0], i[1] - b[1])); return c


def body(name, cx, sole, X, w, z0=-.03, z1=1.77, flip=1):
    """crop of a full body sheet in metres: centre X, width w, height range z0..z1"""
    return ref(name, (cx + (X - w / 2) / K, sole - z1 / K, cx + (X + w / 2) / K, sole - z0 / K))


def sheet(no, title, note, rows, h, gap=26, pad=70):
    """rows: list of lists of (image, caption) or None for a wider gap"""
    lay = [[(fit(i, hh), c) for i, c in r] for r, hh in zip(rows, h if isinstance(h, (list, tuple)) else [h] * len(rows))]; W = max(sum(i.width for i, _ in r) + gap * (len(r) - 1) for r in lay) + 2 * pad; cap = 62; top = 190; H = top + sum(max(i.height for i, _ in r) + cap + gap for r in lay) + pad // 2
    S = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(S); d.text((pad, 46), title, font=font(58), fill=INK); d.text((pad, 122), note, font=font(29), fill=SOFT); d.text((W - pad, 60), f"YINXING  v1   {no:02d}", font=font(29), fill=SOFT, anchor="ra"); d.line([(pad, 172), (W - pad, 172)], fill=LINE, width=2); y = top
    for r in lay:
        x = (W - sum(i.width for i, _ in r) - gap * (len(r) - 1)) // 2; hh = max(i.height for i, _ in r)
        for i, c in r: S.paste(i, (x, y)); d.rectangle([x, y, x + i.width - 1, y + i.height - 1], outline=LINE, width=1); d.text((x + i.width // 2, y + hh + 14), c, font=font(27), fill=INK if c.startswith("模型") else SOFT, anchor="ma"); x += i.width + gap
        y += hh + cap + gap
    return S


def save(S, name): S.save(OUT + name + ".jpg", quality=95, subsampling=0, optimize=True); print(name, S.size, round(os.path.getsize(OUT + name + ".jpg") / 1e6, 1), "MB")


def head_x(im, h, z0=-.03, z1=1.77, band=(1.45, 1.62)):
    """horizontal centre of the head silhouette, metres from the picture centre"""
    a = np.array(paper(im).convert("L").filter(__import__("PIL.ImageFilter", fromlist=["x"]).MedianFilter(5))) < 243; k = (z1 - z0) / a.shape[0]; r = [int((z1 - z) / k) for z in band[::-1]]; q = np.flatnonzero(a[r[0]:r[1]].mean(0) > .25); return ((q.min() + q.max()) / 2 - a.shape[1] / 2) * k


def matched(name, cx, sole, w, cam):
    """crop of the sheet, shifted so that the head sits where it sits in the render"""
    x = 0.0
    for _ in range(3): x += head_x(body(name, cx, sole, x, w), 0) - head_x(view(cam), 0)
    c = body(name, cx, sole, x, w); k = {"CAM_A02_Front34": .055, "CAM_A05_Right": .12}.get(cam, 0)          # hem of the neighbouring figure of the sheet
    if k: c.paste((254, 254, 254), (0, 0, int(c.width * k), c.height))
    return c


def silhouette(im, th=244):
    """outer silhouette: everything that is not connected to the white border"""
    m = Image.fromarray(((np.array(im.convert("L")) >= th) * 255).astype(np.uint8)); w, h = m.size; f = Image.new("L", (w + 2, h + 2), 255); f.paste(m, (1, 1)); ImageDraw.floodfill(f, (0, 0), 128); return np.array(f)[1:-1, 1:-1] != 128


def edge(m, w=2):
    from PIL import ImageFilter
    i = Image.fromarray((m * 255).astype(np.uint8)); return np.array(i.filter(ImageFilter.MaxFilter(2 * w + 1))) != np.array(i.filter(ImageFilter.MinFilter(2 * w + 1)))


def s1():
    A, B = "p-009-000", "p-012-003"; P = [("CAM_A01_Front", A, 306.5, 990, .95, "A01 正面"), ("CAM_A02_Front34", A, 780, 990, 1.0, "A02 左前"), ("CAM_A03_Left", A, 1290, 990, .95, "A03 左侧"), ("CAM_A04_Back", B, 277.5, 1003, .95, "A04 背面"), ("CAM_A05_Right", B, 720, 1003, .95, "A05 右侧"), ("CAM_A06_Back34", B, 1230, 1003, 1.0, "A06 右后")]
    save(sheet(1, "全身六视图对照", "上排原画，下排模型。同一比例，按头部对齐，模型为正交投影的直接渲染，没有后期修饰。", [[(matched(f, cx, so, w, n), "原画 " + t) for n, f, cx, so, w, t in P], [(view(n), "模型 " + t) for n, *_, t in P]], 1500), "01_全身六视图对照")


def s2():
    save(sheet(2, "正面大图对照  A01", "左为原画 A01，右为模型。服装剪裁、金饰位置、头发外轮廓按 A01 的像素坐标还原。", [[(body("p-009-000", 306.5, 990, 0, .95), "原画 A01"), (view("CAM_A01_Front"), "模型")]], 2400), "02_正面大图对照_A01")


def s3():
    save(sheet(3, "头部对照  H01", "左为原画 H01，右为模型。脸型轮廓按 F01 – F03 三个角度对齐，刘海发束按 H01 描点，眼睛按立体后的脸型定大小。服装统一采用 A01。", [[(ref("p-015-006", (0, -48, 1254, 1206)), "原画 H01"), (view("CAM_H01_Face"), "模型")]], 1800), "03_头部对照_H01")


TOP = .055                                                                      # extra paper above the head pictures, share of their width


def headroom(im): c = Image.new("RGB", (im.width, im.height + int(TOP * im.width)), (254, 254, 254)); c.paste(im, (0, c.height - im.height)); return c


def aligned(n, yaw, P, at, w, cam=(420.5, 1554.0)):
    """Head render cropped to w mm so that the point P (head-local mm) lands where the art has it (at = share of the picture)."""
    im = view(n).convert("RGBA"); k = im.width / cam[0]; a = np.radians(yaw); x = (P[0] * np.cos(a) + P[1] * np.sin(a) + cam[0] / 2) * k; y = (cam[1] + cam[0] / 2 - P[2] - 1460.7) * k; W = w * k
    return im.crop([int(round(v)) for v in (x - at[0] * W, y - (at[1] + TOP) * W, x + (1 - at[0]) * W, y + (1 - at[1]) * W)])


def s4():
    a = ref("p-016-007"); W2 = a.width // 2; b = ref("p-019-010"); M, T = (0, -84.5, 29), (0, -94.1, 49)          # mouth, tip of the nose
    save(sheet(4, "头部转面对照", "上排原画，下排模型。3/4 机位由原画五官位置反解（左 32°、右 40°），按口部与鼻尖对齐，同一比例。原画头部略有歪头，模型保持端正。", [[(headroom(a.crop((0, 0, W2, a.height))), "原画 H02"), (headroom(a.crop((W2, 0, a.width, a.height))), "原画 H03"), (headroom(b.crop((W2, 0, b.width, b.height))), "原画 H06")],
        [(aligned("CAM_H02_Face34", 32, M, (.420, .632), 391.4), "模型 3/4 左"), (aligned("CAM_H03_FaceLeft", 90, T, (.259, .560), 392.5), "模型 左侧"), (aligned("CAM_H06_Face34R", -40, M, (.667, .647), 358.8), "模型 3/4 右")]], 1100), "04_头部转面对照")


def s5():
    e = ref("p-015-006", (380, 560, 886, 738)); m = view("eyes"); save(sheet(5, "眉眼对照", "上为原画 H01 局部放大，下为模型同位置。虹膜颜色按 H01 眼内取样；眼睛比原画略大，按立体脸型的比例调整。", [[(e, "原画 H01 局部")], [(m, "模型")]], [900, 900]), "05_眉眼对照")


def s6():
    from PIL import ImageFilter; u = ref("p-046-037"); k = 1.729e-3; c = lambda cx: u.crop([int(round(v)) for v in (cx - .31 / k, 1005 - 1.49 / k, cx + .31 / k, 1005 + .01 / k)]); A = [c(290.4), c(753), c(1246.5)]; M = [view(n) for n in ("inner_front", "inner_right", "inner_back")]; O = []
    for a, m in zip(A, M):
        m = paper(m).resize((620, 1500), Image.LANCZOS); g = np.array(m.convert("L").filter(ImageFilter.GaussianBlur(1.1))).astype(float); e = np.hypot(np.gradient(g, axis=0), np.gradient(g, axis=1)) > 9; q = np.array(a.resize((620, 1500), Image.LANCZOS)).astype(float); q[e] = q[e] * .25 + np.array([225, 20, 60]) * .75; O.append(Image.fromarray(q.astype(np.uint8)))
    N = ("U01 正面", "U02 右侧", "U03 背面"); save(sheet(6, "内层服装与身体对齐  U01 – U03", "移去宽袖、外摆和长发，同一比例。下排红线是模型轮廓：肩、胸、腰、裙摆、腿和靴逐段对齐；手臂外展较大，是为了配合 A01 的宽袖。", [[(a, "原画 " + n) for a, n in zip(A, N)] + [(m, "模型 " + n) for m, n in zip(M, N)], [(o, "叠图 " + n) for o, n in zip(O, N)]], [1500, 1700]), "06_内层服装对照_U01-U03")


def s7():
    m = Image.open(REF + "mannequin.png").convert("RGB"); mm = 2.183e-3; H = 1500; zt, zb = 1.77, -.03; cell = []
    for cx, n, t in ((385.25, "clay_front", "正面"), (914.0, "clay_side", "左侧"), (1508.2, "clay_back", "背面")):
        y0, y1 = 792 - (zt - .065) / mm, 792 - (zb - .065) / mm; box = [int(round(v)) for v in (cx - .31 / mm, y0, cx + .31 / mm, y1)]; c = Image.new("RGB", (box[2] - box[0], box[3] - box[1]), (253, 252, 253)); q = m.crop((max(box[0], 0), max(box[1], 0), min(box[2], m.width), min(box[3], m.height))); c.paste(q, (max(-box[0], 0), max(-box[1], 0))); c = c.resize((int(H * c.width / c.height), H), Image.LANCZOS); v = view(n).resize(c.size, Image.LANCZOS); cl = paper(v)
        a = np.array(cl); e = edge(silhouette(c), 1); a[e] = (201, 96, 120); cell += [(c, "人模参考 " + t), (Image.fromarray(a), "模型底模 " + t + " · 红线为参考轮廓")]
    save(sheet(7, "人体比例对照", "左为提供的人模参考，右为模型底模的素面灰模，无细节光面。红线是人模轮廓：以它为基础，再按 U01 – U03 和 A01 收腰、收臀、收小腿、抬肩线。头部按 F 页，脚为高跟站姿。", [cell], H), "07_人体比例对照")


def s8():
    save(sheet(8, "部件细节", "黑星与缎带 D01、晶花珠链 D02、发顶、手部；胸口翻领 S05、双腰带与蝴蝶结 S09、宽袖 S04；外摆 S06、中筒靴 S07、长发背面 G04。", [[(view(n), t) for n, t in (("star", "黑星与缎带"), ("flower", "晶花与珠链"), ("face34", "面部 3/4"), ("hand", "手部"))], [(view(n), t) for n, t in (("bust", "翻领与胸饰"), ("belt", "双腰带与蝴蝶结"), ("crown", "发顶分缝"))], [(view(n), t) for n, t in (("sleeve", "宽袖与袖层"), ("train", "外摆与尖角罩片"), ("boots", "中筒靴与菱纹"), ("back_hair", "长发背面"))]], [1050, 860, 1250]), "08_部件细节")


def s9():
    save(sheet(9, "布线与发束分层", "上：头部以四边面为主的布线（眼圈、口圈为闭合循环，鼻梁局部加密，含口腔与眼窝），手部与服装布线。下：发束按设定集 L01 – L08 分层着色。", [[(view(n) if n != "wire_hand" else view(n).crop((0, 0, 900, 780)), t) for n, t in (("wire_face", "面部正面"), ("wire_face34", "面部 3/4"), ("wire_hand", "手部"), ("wire_dress", "翻领、袖层与褶裙"))], [(view(n), t) for n, t in (("layers_front", "L01 粉 · L02 橙 · L03 黄 · L06 紫"), ("layers_side", "L04 蓝（内层深蓝）· L05 绿"), ("layers_back", "背面"))]], [1050, 1300]), "09_布线与发束分层")


def s10():
    w = Image.open(os.environ.get("YX_WEB", R + "/_work/web.png")).convert("RGB"); save(sheet(10, "实时版核对", "三角面 328,894，按衣物分成 14 个网格，可逐件开关；glTF 官方校验 0 错误 0 警告。左：网页预览里的实时版，浏览器实际画面（待机动作中的一帧，微笑）。右：Blender 母版。", [[(w, "实时版 GLB · three.js"), (view("CAM_KV_Portrait"), "母版 · Blender")]], 1300), "10_实时版核对")


def s11():
    from PIL import ImageFilter; import numpy as np; A = ref("p-040-031"); S = 1100; k = S / 627; q = .0657 / .3139 * S; art = [A.crop(b).resize((S, S), Image.LANCZOS) for b in ((0, 0, 627, 627), (627, 0, 1254, 627), (0, 627, 627, 1254))]
    def at(n, dx, dy): o = Image.new("RGB", (S, S), (255, 255, 255)); o.paste(paper(view(n)).resize((S, S), Image.LANCZOS), (int(round(dx)), int(round(dy)))); return o
    m = [at("bare_0", 317.5 * k - S / 2, 443 * k - S / 2 - q), at("bare_f02", 0, 0), at("bare_90", 285 * k - S / 2, 415 * k - S / 2 - q)]; o = []
    for a, b in zip(art, m): g = np.array(b.convert("L").filter(ImageFilter.GaussianBlur(1.3))).astype(float); e = np.hypot(np.gradient(g, axis=0), np.gradient(g, axis=1)) > 7; c = np.array(a).astype(float); c[e] = c[e] * .2 + np.array([225, 20, 60]) * .8; o.append(Image.fromarray(c.astype(np.uint8)))
    N = ("F01 正面", "F02 3/4", "F03 侧面"); save(sheet(11, "脸型对齐  F01 – F03", "去掉全部头发和饰品，同一比例、同一机位。F02 的机位由五官位置反解。下排红线是模型轮廓，叠在原画上。", [[(i, "原画 " + n) for i, n in zip(art, N)], [(i, "模型 " + n) for i, n in zip(m, N)], [(i, "叠图 " + n) for i, n in zip(o, N)]], 1000), "11_脸型对齐_F01-F03")


def s12():
    N = ["底模，普通内衣", "加 衣身", "加 短裙与衬裙", "加 双腰带与蝴蝶结", "加 翻领与胸饰", "加 宽袖", "加 外摆与垂片", "加 中筒靴", "加 颈带与十字", "加 头发", "加 发饰，完成"]
    save(sheet(12, "从底模开始逐件穿着", "同一个文件里依次打开各部件集合。底模在衣服下面是完整的，每一步都去掉了其余部件留下的阴影。", [[(view(f"step_{i:02d}"), t) for i, t in enumerate(N[:6])], [(view(f"step_{i + 6:02d}"), t) for i, t in enumerate(N[6:])]], 1300), "12_逐件穿着")


def s13():
    K = [("Bodice", "衣身"), ("Skirt", "短裙与衬裙"), ("Belt", "双腰带与蝴蝶结"), ("Collar", "翻领与胸饰"), ("Sleeve", "宽袖")], [("Train", "外摆与垂片"), ("Boots", "中筒靴"), ("Choker", "颈带与十字"), ("Hair", "头发"), ("HairAcc", "发饰")]
    save(sheet(13, "单件拆解", "每一件单独查看，上为前侧，下为后侧。内层、里布、背面都有完整模型。", [r for k in K for r in ([(view(f"piece_{a}"), "模型 " + t) for a, t in k], [(view(f"pieceb_{a}"), t + " 后侧") for a, t in k])], 640), "13_单件拆解")


def s14():
    N = (("rest", "自然"), ("happy", "微笑"), ("joy", "开心"), ("relaxed", "放松"), ("sad", "难过"), ("angry", "生气"), ("surprised", "惊讶"), ("blink", "闭眼"), ("blinkLeft", "左眼闭"), ("blinkRight", "右眼闭"), ("aa", "口型 啊"), ("ih", "口型 衣"), ("ou", "口型 乌"), ("ee", "口型 诶"), ("oh", "口型 哦")); L = [(view("face_" + k), "模型 " + t) for k, t in N]
    save(sheet(14, "表情与口型", "14 个形态键，命名按 VRM 1.0，「开心」是另加的。睫毛、眉毛、牙齿、舌头一起动，可以互相叠加，强度 0 – 1。最后一排是 3/4 角度。", [L[:5], L[5:10], L[10:], [(view("face34_" + k), "模型 3/4 " + t) for k, t in (("joy", "开心"), ("blink", "闭眼"), ("aa", "啊"))]], 760), "14_表情与口型")


def s15():
    def bones(k): a = paper(view("rig_" + k)); a = Image.blend(a, Image.new("RGB", a.size, (255, 255, 255)), .45).convert("RGBA"); return Image.alpha_composite(a, view("rigb_" + k).convert("RGBA")).convert("RGB")
    M = (("idle", "待机"), ("wave_a", "挥手"), ("wave_b", "挥手"), ("talk_a", "说话"), ("talk_b", "说话"), ("bow", "行礼"), ("bow_side", "行礼 左侧"), ("bow_back", "行礼 背面"))
    save(sheet(15, "骨骼与动作", "骨骼：人形 54 根（红，手指为橙），头发（紫）、衣物（绿）、发饰（粉）由物理驱动。动作里的头发、袖子和裙摆由 XPBD 物理解算，画面为 Blender 直接渲染。", [[(bones(k), "骨骼 " + t) for k, t in (("front", "正面"), ("left", "左侧"), ("back", "背面"))] + [(view("motion_" + k), "模型 " + t) for k, t in M[:1]], [(view("motion_" + k), "模型 " + t) for k, t in M[1:4]] + [(view("motion_talk_b"), "模型 说话")], [(view("motion_" + k), "模型 " + t) for k, t in M[5:]], [(view("motion_turn_" + k), "模型 转身 " + t) for k, t in zip("abcd", "一二三四")]], 1300), "15_骨骼与动作")


if __name__ == "__main__":
    for n in ([int(a) for a in sys.argv[1:]] or range(1, 16)): globals()[f"s{n}"]()
