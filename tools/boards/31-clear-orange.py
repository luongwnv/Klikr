# Gaps between caps measured on the photo (px) at their layout positions in units
POINTS = [
    ((490.1, 225.4), (2, 0.5)), ((591.4, 313.6), (4, 0.5)), ((693.5, 402.4), (6, 0.5)), ((796.4, 491.9), (8, 0.5)),
    ((899.9, 581.9), (10, 0.5)), ((1004.4, 672.8), (12, 0.5)), ((542.3, 315.6), (3.5, 1)), ((695.4, 449.1), (6.5, 1)),
    ((850.3, 584.0), (9.5, 1)), ((1007.0, 720.6), (12.5, 1)), ((392.4, 229.3), (1, 1.5)), ((442.8, 273.3), (2, 1.5)),
    ((544.2, 361.9), (4, 1.5)), ((646.3, 451.0), (6, 1.5)), ((749.2, 540.9), (8, 1.5)), ((852.9, 631.5), (10, 1.5)),
    ((957.4, 722.7), (12, 1.5)), ((507.0, 374.4), (3.75, 2)), ((660.3, 508.6), (6.75, 2)), ((815.5, 644.3), (9.75, 2)),
    ((407.0, 331.6), (2.25, 2.5)), ((508.4, 420.6), (4.25, 2.5)), ((610.7, 510.2), (6.25, 2.5)),
    ((713.7, 600.5), (8.25, 2.5)), ((817.5, 691.5), (10.25, 2.5)), ((420.9, 388.9), (3, 3)), ((573.8, 523.3), (6, 3)),
    ((728.6, 659.2), (9, 3)), ((320.8, 346.1), (1.5, 3.5)), ((371.3, 390.5), (2.5, 3.5)), ((472.9, 480.0), (4.5, 3.5)),
    ((575.2, 570.0), (6.5, 3.5)), ((678.5, 660.9), (8.5, 3.5)), ((782.4, 752.3), (10.5, 3.5)),
    ((834.7, 798.4), (11.5, 3.5)), ((887.2, 844.6), (12.5, 3.5)), ((372.4, 437.0), (3, 4)), ((525.5, 571.9), (6, 4)),
    ((680.3, 708.5), (9, 4)), ((298.6, 462.7), (2.5, 5)), ((767.7, 878.0), (11.6, 5)),
]

# Outer edge of the acrylic case in units: left, top, right, bottom, corner radii (tl, tr, br, bl), USB tab
CASE = (-0.415, -0.415, 15.59, 6.64)
RADII = (0.35, 0.35, 0.35, 0.35)
TAB = (7.44, -0.45, 7.78, -0.3)


def case_mask(arr, keys, x0, y0, ppu):
    import math
    import numpy as np
    from PIL import Image, ImageDraw
    H, W = arr.shape[:2]
    ss = 4
    m = Image.new('L', (W * ss, H * ss), 0)
    d = ImageDraw.Draw(m)
    l, t, r, b = CASE

    def px(u, v):
        return ((u - x0) * ppu * ss, (v - y0) * ppu * ss)
    pts = []
    for (cx, cy, rad, a0) in ((l, t, RADII[0], 180), (r, t, RADII[1], 270), (r, b, RADII[2], 0), (l, b, RADII[3], 90)):
        ox = cx + rad if cx == l else cx - rad
        oy = cy + rad if cy == t else cy - rad
        for i in range(31):
            a = math.radians(a0 + 90 * i / 30)
            pts.append(px(ox + rad * math.cos(a), oy + rad * math.sin(a)))
    d.polygon(pts, fill=255)
    d.rectangle([px(TAB[0], TAB[1]), px(TAB[2], TAB[3])], fill=255)
    return np.asarray(m.resize((W, H), Image.Resampling.BOX)) > 127


def register(h):
    WHITE = {'color': '#ececea', 'legend': '#f0602c'}

    def white(act, w=1):
        return (act, w, dict(WHITE))

    def layout():
        keys = h.build_rows([
            (0, [white('esc'), *[f'f{i}' for i in range(1, 13)], white('del', 2)]),
            (1, ['`', *h.NUM, '-', '=', white('bspc', 2)]),
            (2, [white('tab', 1.25), *'qwertyuiop', ('[', 0.925), (']', 0.92), ('\\', 0.925), ('home', 0.98)]),
            (3, [('capslock', 1.5), *'asdfghjkl', ';', "'", ('enter', 2.5)]),
            (4, [white('lshift', 2.11), *'zxcvbnm', ',', '.', '/', ('rshift', 0.965), white('up', 0.965),
                 ('print', 0.96)]),
            (5, [white('lctrl', 1.025), ('mo(1)', 1.005), ('lcmd', 0.995), white('lopt', 1.005), white('space', 6.09),
                 ('ropt', 1.005), ('rctrl', 0.995), white('left', 0.975), white('down', 0.96), white('right', 0.945)]),
        ])
        for k in keys:
            if k['actions'][0] in ('f', 'j'):
                k['homing'] = True
        h.label(keys, 'mo(1)', 'Fn')
        h.label(keys, 'print', 'PrtSc')
        h.fn_row_media(keys)
        h.set_layer(keys, 1, {'up': 'pgup', 'down': 'pgdn', 'left': 'home', 'right': 'end', 'home': 'end',
                              'bspc': 'del'})
        return h.board(keys, h.FN_LAYERS, {'key': '#2b2b2c', 'keyTop': '#333335', 'legend': '#f0602c',
                                           'case': '#d9d9d9', 'plate': '#3a3a3c'},
                       {'x': CASE[0], 'y': CASE[1], 'w': CASE[2] - CASE[0], 'h': CASE[3] - CASE[1], 'r': 0.35})

    return {
        'id': '31-clear-orange', 'name': 'Clear Acrylic Orange', 'layout': layout,
        'skins': [dict(photo='keyboards/31.jpg', ppu=110, region=(-0.5, -0.5, 15.7, 6.75),
                       mask=('custom', case_mask), points=POINTS)],
        'caps': ([0.015, 0.015, 0.015, 0.015], 0.12),
    }
