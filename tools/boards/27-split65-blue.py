D = 1.05

LEFT_POINTS = [((135.5, 552), (0.5, 0.5)), ((488, 552), (5.5, 0.5)), ((154, 623.5), (0.75, 1.5)), ((453, 623.5), (5, 1.5)),
               ((161, 694.5), (0.875, 2.5)), ((468, 694.5), (5.25, 2.5)), ((179, 765), (1.125, 3.5)), ((503, 765), (5.75, 3.5)),
               ((152, 835), (0.75, 4.5)), ((327, 835), (3.25, 4.5))]
RIGHT_POINTS = [((772, 552), (8.5 + D, 0.5)), ((1051.5, 552), (12.5 + D, 0.5)), ((738, 623.5), (8 + D, 1.5)),
                ((1262, 623.5), (15.5 + D, 1.5)), ((755.5, 694.5), (8.25 + D, 2.5)), ((1264.5, 694.5), (15.5 + D, 2.5)),
                ((794.5, 765), (8.75 + D, 3.5)), ((1265, 765), (15.5 + D, 3.5)), ((916.5, 835), (10.5 + D, 4.5)),
                ((1265.5, 835), (15.5 + D, 4.5))]


def alpha_mask(rgba, keys, x0, y0, ppu):
    import numpy as np
    from scipy import ndimage as nd
    a = rgba[..., 3].astype(float)
    fg = nd.gaussian_filter(a, 0.6) > 128
    lab, n = nd.label(fg)
    seeds = set()
    for k in keys:
        cx, cy = k['x'] + k.get('w', 1) / 2 - x0, k['y'] + k.get('h', 1) / 2 - y0
        seeds.add(lab[int(cy * ppu), int(cx * ppu)])
    fg = np.isin(lab, [s for s in seeds if s])
    fg = nd.binary_fill_holes(fg)
    # Edge pixels of the cut-out carry the old white background: give them the colour of the case just inside
    solid = fg & (a > 250)
    solid = nd.binary_erosion(solid, iterations=2)
    _, (iy, ix) = nd.distance_transform_edt(~solid, return_indices=True)
    out = rgba.copy()
    fix = ~solid
    out[fix, :3] = rgba[iy[fix], ix[fix], :3]
    out[..., 3] = 255
    return fg, out


def register(h):
    G = h.G

    def layout():
        left = h.build_rows([
            (0, ['esc', *'123456']),
            (1, [('tab', 1.5), *'qwert']),
            (2, [('capslock', 1.75), *'asdfg']),
            (3, [('lshift', 2.25), *'zxcvb']),
            (4, [('lctrl', 1.5), 'lcmd', ('lopt', 1.5), ('space', 3)]),
        ])
        right = h.build_rows([
            (0, [*'7890', '-', '=', ('bspc', 2)], 7 + D),
            (1, [*'yuiop', '[', ']', ('\\', 1.5), 'del'], 6.5 + D),
            (2, [*'hjkl', ';', "'", ('enter', 2.25), 'pgup'], 6.75 + D),
            (3, [*'nm', ',', '.', '/', ('rshift', 1.75), 'up', 'pgdn'], 7.25 + D),
            (4, [('space', 3), 'ropt', 'mo(1)', 'rcmd', 'left', 'down', 'right'], 7 + D),
        ])
        for k in left:
            k['group'] = 'left'
            k['id'] = 'L' + k['id']
        for k in right:
            k['group'] = 'right'
            k['id'] = 'R' + k['id']
        keys = left + right
        for k in keys:
            if k['actions'][0] in ('f', 'j'):
                k['homing'] = True
        h.label(keys, 'mo(1)', 'Fn')
        h.set_layer(keys, 1, {**{n: f'f{i + 1}' for i, n in enumerate(h.NUM + ['-', '='])}, 'esc': '`',
                              'bspc': 'del', 'del': 'help', 'pgup': 'home', 'pgdn': 'end', 'left': 'home',
                              'right': 'end', 'up': 'pgup', 'down': 'pgdn', '[': 'bright-', ']': 'bright+',
                              ',': 'prev', '.': 'play', '/': 'next'})
        style = {'key': '#4d6178', 'keyTop': '#5b6f86', 'legend': '#1a1f26', 'case': '#1c1c1e', 'plate': '#0e0e0f'}
        return {
            'spacing': {'x': 19.05, 'y': 19.05},
            'layers': h.FN_LAYERS,
            'groups': {'left': {**style, 'splitShift': 0}, 'right': {**style, 'splitShift': 1}},
            'keys': keys,
            'encoders': [{'id': 'K1', 'group': 'right', 'x': 15.705 + D, 'y': 0.333, 'd': 0.92, 'style': 'black',
                          'ccw': 'vol-', 'cw': 'vol+', 'press': 'mute'}],
        }

    return {
        'id': '27-split65-blue', 'name': '65% Split Grey Blue', 'layout': layout,
        'skins': [dict(photo='keyboards/27.webp', group='left', ppu=110, region=(-0.6, -0.7, 7.6, 5.7),
                       mask=('custom', alpha_mask), points=LEFT_POINTS),
                  dict(photo='keyboards/27.webp', group='right', ppu=110, region=(6.3 + D, -0.7, 16.65 + D, 5.7),
                       mask=('custom', alpha_mask), points=RIGHT_POINTS)],
        'caps': ([0.05, 0.04, 0.05, 0.1], 0.1),
    }
