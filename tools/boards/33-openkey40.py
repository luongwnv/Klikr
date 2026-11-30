# Cell corners where four keycaps meet, photo px -> layout units
POINTS = [
    ((578.8, 1071.1), (1, 1)), ((578.2, 1224.6), (1, 2)), ((577.6, 1378.3), (1, 3)), ((732.4, 1071.1), (2, 1)),
    ((731.8, 1224.6), (2, 2)), ((731.3, 1378.4), (2, 3)), ((885.7, 1071.1), (3, 1)), ((885.4, 1224.6), (3, 2)),
    ((885.1, 1378.4), (3, 3)), ((1039.3, 1071.1), (4, 1)), ((1039.0, 1224.6), (4, 2)), ((1038.7, 1378.4), (4, 3)),
    ((1192.6, 1071.1), (5, 1)), ((1192.3, 1224.6), (5, 2)), ((1192.2, 1378.4), (5, 3)), ((1345.8, 1071.1), (6, 1)),
    ((1345.7, 1224.5), (6, 2)), ((1345.7, 1378.4), (6, 3)), ((1499.4, 1071.1), (7, 1)), ((1499.4, 1224.6), (7, 2)),
    ((1499.4, 1378.4), (7, 3)), ((1652.8, 1071.1), (8, 1)), ((1653.0, 1224.7), (8, 2)), ((1653.2, 1378.4), (8, 3)),
    ((1806.0, 1071.1), (9, 1)), ((1806.3, 1224.6), (9, 2)), ((1806.8, 1378.3), (9, 3)), ((1959.5, 1071.1), (10, 1)),
    ((1959.9, 1224.6), (10, 2)), ((1960.4, 1378.3), (10, 3)), ((2113.0, 1070.9), (11, 1)), ((2113.5, 1224.6), (11, 2)),
    ((2114.1, 1378.3), (11, 3)),
]

# Case outline in photo px (frosted body, then the taller-topped silver block), with corner radii
OUTLINE = [((392.5, 756.5), 6), ((2268.8, 756.5), 2), ((2268.8, 765.0), 0), ((2401.6, 765.0), 4),
           ((2405.7, 1568.5), 6), ((392.5, 1568.5), 8)]
LED_ON = (2333.4, 996.1)
# Keycap skirt insets measured on the warped photo: top/bottom per row, left per top-row key (those caps sit further right)
ROW_TB = [(0.011, 0.012), (0.02, 0.013), (0.022, 0.0155), (0.025, 0.019)]
TOP_LEFT = [0.027, 0.048, 0.049, 0.052, 0.057, 0.055, 0.056, 0.047, 0.043, 0.036, 0.039, 0.037]
LED_OFF = (2333.5, 1072.1)


def rounded(corners, steps=8):
    import numpy as np
    out = []
    n = len(corners)
    for i, (p, r) in enumerate(corners):
        p = np.array(p)
        if not r:
            out.append(tuple(p))
            continue
        a, b = np.array(corners[i - 1][0]), np.array(corners[(i + 1) % n][0])
        da, db = (a - p) / np.linalg.norm(a - p), (b - p) / np.linalg.norm(b - p)
        s, e = p + da * r, p + db * r
        for t in np.linspace(0, 1, steps):
            out.append(tuple((1 - t) ** 2 * s + 2 * (1 - t) * t * p + t ** 2 * e))
    return out


def register(h):
    import numpy as np
    H = h.homography(POINTS)
    Hi = np.linalg.inv(H)

    def to_units(p):
        return h.apply_h(Hi, p)

    def case_mask(rgba, keys, x0, y0, ppu):
        from PIL import Image, ImageDraw
        from scipy import ndimage as nd
        Hh, W = rgba.shape[:2]
        ss = 4
        m = Image.new('L', (W * ss, Hh * ss), 0)
        poly = [((u - x0) * ppu * ss, (v - y0) * ppu * ss) for u, v in map(to_units, rounded(OUTLINE))]
        ImageDraw.Draw(m).polygon(poly, fill=255)
        fg = np.asarray(m.resize((W, Hh), Image.Resampling.BOX)) > 127
        # The photo has the top light lit: paint the unlit middle light over it
        out = rgba.astype(float).copy()
        (ux, uy), (vx, vy) = to_units(LED_ON), to_units(LED_OFF)
        dx, dy = (vx - ux) * ppu, (vy - uy) * ppu
        cx, cy = (ux - x0) * ppu, (uy - y0) * ppu
        r = 0.105 * ppu
        yy, xx = np.mgrid[0:Hh, 0:W]
        d = np.hypot(xx - cx, yy - cy)
        k = np.clip((r + 1.5 - d) / 3, 0, 1)[..., None]
        src = np.stack([nd.shift(out[..., c], (-dy, -dx), order=1, mode='nearest') for c in range(3)], -1)
        out[..., :3] = out[..., :3] * (1 - k) + src * k
        # Wipe the faint layer icons fully before clean_remapped, which leaves a ghost on these pale caps
        for key in keys:
            if not key.get('remap'):
                continue
            ys = slice(int((key['y'] + 0.12 - y0) * ppu), int((key['y'] + 0.66 - y0) * ppu))
            xs = slice(int((key['x'] + 0.24 - x0) * ppu), int((key['x'] + 0.76 - x0) * ppu))
            sub = out[ys, xs, :3]
            lum = sub.mean(axis=2)
            local = nd.median_filter(lum, size=25)
            ink = nd.binary_dilation((lum < local - 4) | (lum > local + 4), iterations=3)
            known = ~ink
            for sigma in (2, 4, 8, 16):
                wgt = nd.gaussian_filter(known.astype(float), sigma)
                est = np.stack([nd.gaussian_filter(sub[..., c] * known, sigma) for c in range(3)], -1)
                est /= np.maximum(wgt, 1e-6)[..., None]
                ok = ink & (wgt > 0.2)
                sub[ok] = est[ok]
                ink &= ~ok
            out[ys, xs, :3] = sub
        out[..., 3] = 255
        return fg, out

    def layout():
        layer_key = {'remap': True}
        keys = h.build_rows([
            (0, ['esc', *'qwertyuiop', 'bspc']),
            (1, ['tab', *'asdfghjkl', ';', "'"]),
            (2, ['lshift', *'zxcvbnm', ',', '.', 'up', 'enter']),
            (3, ['lctrl', 'lcmd', 'lopt', ('mo(1)', 1, layer_key), ('space', 2), ('space', 2), ('mo(2)', 1, layer_key),
                 'left', 'down', 'right']),
        ])
        for k in keys:
            if k['actions'][0] in ('f', 'j'):
                k['homing'] = True
            r, c = k['y'], int(k['x'])
            left = TOP_LEFT[c] if r == 0 else 0.028 if c == 0 else {4: 0.043, 6: 0.037}.get(c, 0.034) if r == 3 else 0.034
            k['cap'] = [left, ROW_TB[r][0], 0.026 if r == 0 else 0.025, ROW_TB[r][1]]
        h.label(keys, 'mo(1)', 'lower')
        h.label(keys, 'mo(2)', 'raise')
        h.set_layer(keys, 1, {
            'esc': '`', **dict(zip('qwertyuiop', h.NUM)), 'bspc': 'del',
            **{c: f'shift+{n}' for c, n in zip('asdfghjkl;', h.NUM)}, "'": '\\',
            'z': '-', 'x': '=', 'c': '[', 'v': ']', 'b': 'shift+-', 'n': 'shift+=', 'm': 'shift+[', ',': 'shift+]',
            '.': '/', 'up': 'vol+', 'left': 'prev', 'down': 'vol-', 'right': 'next', 'space': 'play'})
        h.set_layer(keys, 2, {
            'tab': 'capslock', **{c: f'f{i + 1}' for i, c in enumerate('qwertyuiop')}, 'bspc': 'del',
            'a': 'f11', 's': 'f12', 'h': 'left', 'j': 'down', 'k': 'up', 'l': 'right',
            'z': 'lcmd+z', 'x': 'lcmd+x', 'c': 'lcmd+c', 'v': 'lcmd+v', 'b': 'lcmd+lshift+z',
            'n': 'home', 'm': 'pgdn', ',': 'pgup', '.': 'end',
            'up': 'pgup', 'left': 'home', 'down': 'pgdn', 'right': 'end'})
        style = {'key': '#ecebe6', 'keyTop': '#f5f4f0', 'legend': '#2b2b2b', 'case': '#e2e2e0', 'plate': '#c8662e'}
        data = h.board(keys, [{'name': 'Base', 'short': 'abc'}, {'name': 'Lower', 'short': '123'},
                              {'name': 'Raise', 'short': 'nav'}], style,
                       {'x': -0.22, 'y': -1.05, 'w': 13.13, 'h': 5.29, 'r': 0.05})
        return data

    lx, ly = to_units(LED_ON)
    return {
        'id': '33-openkey40', 'name': 'Openkey 40% Frost', 'layout': layout,
        'skins': [dict(photo='keyboards/33.webp', ppu=120, region=(-0.3, -1.12, 13.0, 4.32),
                       mask=('custom', case_mask), points=POINTS, fit_caps=False)],
        'caps': ([0.034, 0.02, 0.025, 0.015], 0.06),
        'leds': [{'kind': 'caps', 'x': round(lx, 3), 'y': round(ly, 3), 'w': 0.09, 'color': '#ff7a1e'}],
    }
