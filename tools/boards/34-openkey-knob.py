# Key centres measured from the plate gaps: photo row y, then (photo x, layout x) per key.
ROW_PTS = [
    (574.4, [(810.5, 2.5), (963.9, 3.5), (1117.2, 4.5), (1270.5, 5.5), (1423.8, 6.5), (1577.2, 7.5), (1730.5, 8.5),
             (1883.8, 9.5), (2037.2, 10.5), (2190.7, 11.5)]),
    (727.8, [(522.5, 0.625), (694.7, 1.75), (848.4, 2.75), (1001.8, 3.75), (1155.3, 4.75), (1308.7, 5.75),
             (1462.2, 6.75), (1615.7, 7.75), (1769.1, 8.75), (1922.7, 9.75), (2133.4, 11.125)]),
    (881.6, [(560.3, 0.875), (771.1, 2.25), (924.8, 3.25), (1078.3, 4.25), (1231.9, 5.25), (1385.5, 6.25),
             (1539.0, 7.25), (1692.6, 8.25), (1846.2, 9.25), (2000.1, 10.25), (2172.6, 11.375)]),
    (1035.4, [(521.2, 0.625), (693.9, 1.75), (868.2, 2.875), (1136.5, 4.625), (1519.9, 7.125), (1827.4, 9.125),
              (2000.2, 10.25), (2173.0, 11.375)]),
]
POINTS = [((px, py), (ux, r + 0.5)) for r, (py, row) in enumerate(ROW_PTS) for px, ux in row]

# Case outline in photo px: x0, y0, x1, y1 and corner radii TL, TR, BR, BL
CASE = (394.5, 336.5, 2406.0, 1149.3)
CASE_R = (10, 3, 4, 8)
# Caps Lock light (baked lit orange) and the unlit light below it, layout units
LED_ON, LED_OFF = (12.4386, 0.5121), (12.4397, 1.0123)
HELPERS = []


def case_mask(rgba, keys, x0, y0, ppu):
    """Rounded case rectangle traced in photo px; edge pixels repainted from just inside, lit light turned off."""
    import numpy as np
    from scipy import ndimage as nd
    H = HELPERS[0].homography(POINTS)
    Hh, W = rgba.shape[:2]
    gx, gy = np.meshgrid((np.arange(W) + 0.5) / ppu + x0, (np.arange(Hh) + 0.5) / ppu + y0)
    v = H @ np.stack([gx.ravel(), gy.ravel(), np.ones(gx.size)])
    px, py = (v[0] / v[2]).reshape(gx.shape), (v[1] / v[2]).reshape(gx.shape)
    cx0, cy0, cx1, cy1 = CASE
    mx, my = (cx0 + cx1) / 2, (cy0 + cy1) / 2
    r = np.select([(px < mx) & (py < my), (px >= mx) & (py < my), (px >= mx) & (py >= my)], CASE_R[:3], CASE_R[3])
    qx = np.abs(px - mx) - ((cx1 - cx0) / 2 - r)
    qy = np.abs(py - my) - ((cy1 - cy0) / 2 - r)
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    scale = float(np.gradient(px, axis=1)[Hh // 2, W // 2])
    cover = np.clip(0.5 - d / scale, 0, 1)
    out = rgba.copy()
    solid = nd.binary_erosion(cover >= 1, iterations=1)
    _, (iy, ix) = nd.distance_transform_edt(~solid, return_indices=True)
    fix = ~solid
    out[fix, :3] = rgba[iy[fix], ix[fix], :3]
    (ax, ay), (bx, by) = [((u - x0) * ppu, (w - y0) * ppu) for u, w in (LED_ON, LED_OFF)]
    R = int(0.13 * ppu)
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
    wgt = np.clip((0.115 * ppu - np.hypot(xx, yy)) / (0.035 * ppu), 0, 1)[..., None]
    src = rgba[int(round(by)) - R:int(round(by)) + R + 1, int(round(bx)) - R:int(round(bx)) + R + 1, :3].astype(float)
    sl = (slice(int(round(ay)) - R, int(round(ay)) + R + 1), slice(int(round(ax)) - R, int(round(ax)) + R + 1))
    out[sl + (slice(0, 3),)] = (out[sl + (slice(0, 3),)] * (1 - wgt) + src * wgt).astype(np.uint8)
    # Dense art (the stripes) defeats the shared legend wipe: keys marked blank are filled from the cap top here
    rgb = out[..., :3].astype(float)
    for k in keys:
        if not (k.get('remap') and k.get('blank')):
            continue
        kx, ky, kw = k['x'] - x0, k['y'] - y0, k.get('w', 1)
        sy = slice(int((ky + 0.08) * ppu), int((ky + 0.72) * ppu))
        sx = slice(int((kx + 0.15) * ppu), int((kx + kw - 0.15) * ppu))
        sub = rgb[sy, sx].mean(axis=2)
        ys, xs = np.nonzero(sub < np.percentile(sub, 90) - 45)
        m = int(0.03 * ppu)
        fy = slice(sy.start + ys.min() - m, sy.start + ys.max() + m + 1)
        fx = slice(sx.start + xs.min() - m, sx.start + xs.max() + m + 1)
        patch = rgb[fy, fx]
        v = patch.copy()
        v[1:-1, 1:-1] = np.median(np.r_[patch[0], patch[-1], patch[:, 0], patch[:, -1]], axis=0)
        for _ in range(1500):
            v[1:-1, 1:-1] = (v[:-2, 1:-1] + v[2:, 1:-1] + v[1:-1, :-2] + v[1:-1, 2:]) / 4
        patch[:] = v
    out[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    out[..., 3] = 255
    return cover, out


def register(h):
    HELPERS[:] = [h]

    def layout():
        keys = h.build_rows([
            (0, ['esc', *'qwertyuiop', 'bspc']),
            (1, [('tab', 1.25, {'remap': True}), *'asdfghjkl', ('enter', 1.75)]),
            (2, [('lshift', 1.75), *'zxcvbnm', ',', '.', ('rshift', 1.25, {'remap': True, 'blank': True})]),
            (3, [('lctrl', 1.25), ('mo(1)', 1, {'remap': True}), ('lcmd', 1.25), ('space', 2.25), ('space', 2.75),
                 ('ropt', 1.25), ('mo(2)', 1, {'remap': True}), ('rcmd', 1.25)]),
        ])
        for k in keys:
            if k['actions'][0] in ('f', 'j'):
                k['homing'] = True
        h.label(keys, 'mo(1)', '123')
        h.label(keys, 'mo(2)', 'nav')
        h.set_layer(keys, 1, {'esc': '`', **dict(zip('qwertyuiop', h.NUM)), 'bspc': 'del',
                              **{c: f'shift+{n}' for c, n in zip('asdfghjkl', '123456789')},
                              'z': 'shift+0', 'x': '-', 'c': '=', 'v': '[', 'b': ']', 'n': '\\', 'm': ';', ',': "'",
                              '.': '/'})
        h.set_layer(keys, 2, {'esc': '`', **{c: f'f{i + 1}' for i, c in enumerate('qwertyuiop')}, 'bspc': 'del',
                              'tab': 'capslock', 'a': 'f11', 's': 'f12', 'd': 'vol-', 'f': 'vol+', 'g': 'mute',
                              'h': 'left', 'j': 'down', 'k': 'up', 'l': 'right',
                              'z': 'lcmd+z', 'x': 'lcmd+x', 'c': 'lcmd+c', 'v': 'lcmd+v', 'b': 'lcmd+lshift+z',
                              'n': 'home', 'm': 'pgdn', ',': 'pgup', '.': 'end'})
        style = {'key': '#e6e5df', 'keyTop': '#f1f0eb', 'legend': '#2b2b2b', 'case': '#ebeae6', 'plate': '#6f6e69'}
        data = h.board(keys, [{'name': 'Base', 'short': 'abc'}, {'name': 'Number', 'short': '123'},
                              {'name': 'Nav', 'short': 'nav'}], style,
                       {'x': -0.21, 'y': -1.05, 'w': 13.12, 'h': 5.29, 'r': 0.06})
        data['encoders'] = [{'id': 'K1', 'group': 'board', 'x': 0.279, 'y': -0.541, 'd': 0.82, 'style': 'silver',
                             'ccw': 'vol-', 'cw': 'vol+', 'press': 'mute'}]
        return data

    return {
        'id': '34-openkey-knob', 'name': 'Openkey 40% Knob White', 'layout': layout,
        'skins': [dict(photo='keyboards/34.webp', ppu=120, region=(-0.3, -1.13, 13.0, 4.33),
                       mask=('custom', case_mask), points=POINTS)],
        'leds': [{'kind': 'caps', 'x': LED_ON[0], 'y': LED_ON[1], 'w': 0.075, 'h': 0.075, 'color': '#ff8a1c'}],
        'caps': ([0.015, 0.012, 0.015, 0.02], 0.06),
    }
