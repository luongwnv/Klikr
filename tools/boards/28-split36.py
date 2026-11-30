RX = 5.8  # right half offset in units

LEFT_PTS = {
    (0, 0): (75.1, 148.3), (2, 0): (195.9, 148.3), (4, 0): (315.55, 148.3),
    (0, 1): (74.0, 209.35), (2, 1): (194.9, 209.35), (4, 1): (315.6, 209.35),
    (0, 2): (72.6, 270.4), (2, 2): (194.6, 270.4), (4, 2): (315.5, 270.4),
    (2, 3): (194.85, 331.5), (4, 3): (315.0, 331.5),
}
RIGHT_PTS = {
    (0, 0): (424.7, 145.5), (2, 0): (544.1, 145.3), (4, 0): (664.4, 144.6),
    (0, 1): (425.1, 206.7), (2, 1): (545.55, 206.2), (4, 1): (666.6, 205.25),
    (0, 2): (425.0, 267.9), (2, 2): (546.2, 267.0), (4, 2): (668.2, 265.9),
    (0, 3): (424.8, 329.2), (2, 3): (546.7, 328.0),
}


def points(table, dx):
    return [(p, (dx + c + 0.5, r + 0.5)) for (c, r), p in table.items()]


# Outer keycap edges measured on the warped photo, in units outside (+) or inside (-) the key cell.
# Lines are (side, cell coordinate); KEY_EDGE overrides single keys where the caps lean differently.
EDGE = {
    'left': {('t', 0): -0.042, ('l', 0): -0.042, ('r', 5): 0.008, ('b', 3): -0.022, ('b', 4): -0.036, ('l', 2): -0.035},
    'right': {('t', 0): -0.044, ('l', RX): 0.012, ('r', RX + 5): -0.041, ('b', 3): -0.028, ('b', 4): -0.035,
              ('r', RX + 3): -0.025},
}
KEY_EDGE = {('LT2', 'b'): -0.05, ('LT3', 'b'): -0.032, ('RT0', 'b'): -0.03, ('RT2', 'b'): -0.04, ('R40', 't'): -0.05,
            ('R40', 'r'): -0.035, ('R42', 'r'): -0.047}


def key_outline(rgba, keys, x0, y0, ppu, r=0.07):
    """Union of the key cells with every outer side on the measured keycap edge, convex corners rounded."""
    import numpy as np
    from PIL import Image, ImageDraw
    from scipy import ndimage as nd
    H, W = rgba.shape[:2]
    edge = EDGE[keys[0]['group']]
    edge = {(s, round(c, 2)): v for (s, c), v in edge.items()}
    cells = {(round(k['x'], 2), round(k['y'], 2)) for k in keys}
    ss = 4
    m = Image.new('L', (W * ss, H * ss), 0)
    d = ImageDraw.Draw(m)
    for k in keys:
        kx, ky = k['x'], k['y']
        ext = {}
        for s, dx, dy, c in (('l', -1, 0, kx), ('t', 0, -1, ky), ('r', 1, 0, kx + 1), ('b', 0, 1, ky + 1)):
            if (round(kx + dx, 2), round(ky + dy, 2)) in cells:
                ext[s] = 0.03
            else:
                ext[s] = KEY_EDGE.get((k['id'], s), edge[(s, round(c, 2))])
        d.rectangle([((kx - ext['l'] - x0) * ppu * ss, (ky - ext['t'] - y0) * ppu * ss),
                     ((kx + 1 + ext['r'] - x0) * ppu * ss, (ky + 1 + ext['b'] - y0) * ppu * ss)], fill=255)
    fg = np.asarray(m.resize((W, H), Image.Resampling.BOX)) > 127
    core = nd.distance_transform_edt(fg) > r * ppu
    return (nd.distance_transform_edt(~core) <= r * ppu) & fg


def register(h):
    def layout():
        T = None
        base = {'left': ['qwert', 'asdfg', 'zxcvb'], 'right': ['yuiop', 'hjkl;', 'nm,./']}
        l1 = {'left': [list('12345'), ['shift+1', 'shift+2', 'shift+3', 'shift+4', 'shift+5'],
                       ['esc', 'tab', '`', "'", "shift+'"]],
              'right': [list('67890'), ['shift+6', 'shift+7', 'shift+8', 'shift+9', 'shift+0'],
                        ['-', '=', '[', ']', '\\']]}
        l2 = {'left': [['f1', 'f2', 'f3', 'f4', 'f5'], ['lctrl', 'lopt', 'lcmd', 'lshift', 'capslock'],
                       ['lcmd+z', 'lcmd+x', 'lcmd+c', 'lcmd+v', 'lcmd+lshift+z']],
              'right': [['f6', 'f7', 'f8', 'f9', 'f10'], ['left', 'down', 'up', 'right', "'"],
                        ['home', 'pgdn', 'pgup', 'end', 'del']]}
        thumbs = {'left': [(2, 'lshift', None, None), (3, 'mo(1)', None, None), (4, 'space', '#d7302c', 'space')],
                  'right': [(0, 'enter', '#1f4f7a', '↩'), (1, 'mo(2)', None, None), (2, 'bspc', None, '⌫')]}
        thumb_l2 = {'lshift': 'f11', 'mo(1)': 'f12'}
        keys = []
        for half, dx in (('left', 0.0), ('right', RX)):
            P = half[0].upper()
            for r in range(3):
                for c in range(5):
                    acts = [base[half][r][c], l1[half][r][c], l2[half][r][c]]
                    k = {'id': f'{P}{c}{r}', 'group': half, 'x': dx + c, 'y': r, 'actions': acts}
                    if acts[0] in ('f', 'j'):
                        k['homing'] = True
                    keys.append(k)
            for c, act, col, lab in thumbs[half]:
                k = {'id': f'{P}T{c}', 'group': half, 'x': dx + c, 'y': 3, 'actions': [act]}
                if act in thumb_l2:
                    k['actions'] += [T, thumb_l2[act]]
                k['remap'] = True
                k['blank'] = True
                if col:
                    k['color'] = col
                    k['legend'] = '#ffffff'
                if lab:
                    k['labels'] = [lab]
                keys.append(k)
        style = {'key': '#d9dad8', 'keyTop': '#e9eae8', 'legend': '#2a2c30', 'case': '#2a2a2c', 'plate': '#7a1e22'}
        return {
            'spacing': {'x': 19.05, 'y': 19.05},
            'layers': [{'name': 'Base', 'short': 'abc'}, {'name': 'Number', 'short': '123'},
                       {'name': 'Nav', 'short': 'nav'}],
            'groups': {'left': {**style, 'splitShift': 0}, 'right': {**style, 'splitShift': 1}},
            'keys': keys,
        }
    return {
        'id': '28-split36', 'name': '36-key Split', 'layout': layout,
        'skins': [dict(photo='keyboards/28.jpg', group='left', ppu=110, region=(-0.25, -0.25, 5.25, 4.25),
                       mask=('custom', key_outline), points=points(LEFT_PTS, 0)),
                  dict(photo='keyboards/28.jpg', group='right', ppu=110, region=(RX - 0.25, -0.25, RX + 5.25, 4.25),
                       mask=('custom', key_outline), points=points(RIGHT_PTS, RX))],
        'caps': ([0.04, 0.04, 0.04, 0.06], 0.1),
    }
