RX = 9.75

LEFT_POINTS = [
    ((614.6, 1741.5), (0.5, 0.5)), ((646.6, 1652.1), (1.5, 0.5)), ((678.6, 1562.6), (2.5, 0.5)), ((710.8, 1472.6), (3.5, 0.5)),
    ((743.1, 1382.4), (4.5, 0.5)), ((775.3, 1292.1), (5.5, 0.5)), ((807.7, 1201.8), (6.5, 0.5)), ((840.0, 1111.3), (7.5, 0.5)),
    ((703.4, 1766.8), (0.5, 1.5)), ((743.7, 1654.3), (1.75, 1.5)), ((784.1, 1541.7), (3.0, 1.5)), ((816.3, 1451.8), (4.0, 1.5)),
    ((848.1, 1361.7), (5.0, 1.5)), ((880.3, 1271.6), (6.0, 1.5)), ((912.6, 1181.4), (7.0, 1.5)), ((791.8, 1792.0), (0.5, 2.5)),
    ((836.1, 1668.6), (1.875, 2.5)), ((880.4, 1545.0), (3.25, 2.5)), ((912.6, 1455.4), (4.25, 2.5)), ((945.2, 1365.7), (5.25, 2.5)),
    ((977.5, 1275.9), (6.25, 2.5)), ((1009.7, 1185.9), (7.25, 2.5)), ((879.7, 1817.0), (0.5, 3.5)), ((931.8, 1672.1), (2.125, 3.5)),
    ((984.0, 1526.9), (3.75, 3.5)), ((1016.6, 1437.6), (4.75, 3.5)), ((1048.3, 1347.9), (5.75, 3.5)), ((1080.7, 1257.7), (6.75, 3.5)),
    ((1113.2, 1167.5), (7.75, 3.5)), ((967.2, 1841.9), (0.5, 4.5)), ((1003.0, 1742.3), (1.625, 4.5)), ((1043.0, 1631.5), (2.875, 4.5)),
    ((1083.1, 1520.0), (4.125, 4.5)), ((1151.3, 1392.1), (5.625, 4.73)), ((1203.7, 1246.8), (7.25, 4.73)),
]
RIGHT_POINTS = [
    ((898.8, 866.7), (0.5, 0.5)), ((930.7, 774.0), (1.5, 0.5)), ((962.7, 681.3), (2.5, 0.5)), ((994.6, 588.6), (3.5, 0.5)),
    ((1026.6, 495.9), (4.5, 0.5)), ((1058.7, 402.8), (5.5, 0.5)), ((1108.0, 262.8), (7.0, 0.5)), ((1155.3, 122.6), (8.5, 0.5)),
    ((972.9, 942.5), (0.0, 1.5)), ((1005.8, 849.8), (1.0, 1.5)), ((1037.9, 756.9), (2.0, 1.5)), ((1069.8, 664.3), (3.0, 1.5)),
    ((1101.6, 571.8), (4.0, 1.5)), ((1133.7, 478.9), (5.0, 1.5)), ((1165.7, 386.0), (6.0, 1.5)), ((1206.3, 269.5), (7.25, 1.5)),
    ((1246.0, 152.7), (8.5, 1.5)), ((1104.4, 857.9), (1.25, 2.5)), ((1136.3, 765.1), (2.25, 2.5)), ((1168.3, 672.3), (3.25, 2.5)),
    ((1200.4, 579.0), (4.25, 2.5)), ((1232.9, 486.4), (5.25, 2.5)), ((1285.2, 334.5), (6.875, 2.5)), ((1337.7, 182.1), (8.5, 2.5)),
    ((1179.3, 936.1), (0.75, 3.5)), ((1211.4, 843.0), (1.75, 3.5)), ((1243.5, 750.0), (2.75, 3.5)), ((1275.5, 656.9), (3.75, 3.5)),
    ((1307.6, 563.8), (4.75, 3.5)), ((1352.5, 435.0), (6.125, 3.5)), ((1396.9, 306.0), (7.5, 3.5)), ((1429.1, 212.5), (8.5, 3.5)),
    ((1309.7, 928.8), (1.25, 4.73)), ((1362.3, 776.2), (2.875, 4.73)), ((1384.2, 640.6), (4.25, 4.5)), ((1420.5, 535.1), (5.375, 4.5)),
    ((1456.8, 429.6), (6.5, 4.5)), ((1489.1, 335.8), (7.5, 4.5)), ((1521.4, 242.1), (8.5, 4.5)),
]


def case_mask(arr, keys, x0, y0, ppu):
    """The photo is a cut-out: the case is its alpha. Edge colours come from the nearest solid pixel."""
    import numpy as np
    from scipy import ndimage as nd
    from PIL import Image, ImageFilter
    a = nd.gaussian_filter(arr[..., 3].astype(float), 1.6)
    fg = nd.binary_fill_holes(a > 127)
    lab, n = nd.label(fg)
    ids = set()
    for k in keys:
        cx, cy = (k['x'] + k.get('w', 1) / 2 - x0) * ppu, (k['y'] + k.get('h', 1) / 2 - y0) * ppu
        ids.add(lab[int(cy), int(cx)])
    fg = np.isin(lab, [i for i in ids if i])
    solid = arr[..., 3] >= 200
    _, (iy, ix) = nd.distance_transform_edt(~solid, return_indices=True)
    rgb = Image.fromarray(np.ascontiguousarray(arr[iy, ix, :3]))
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.2, percent=55, threshold=5))
    out = np.dstack([np.asarray(rgb), np.full(fg.shape, 255, np.uint8)])
    return fg, out


def register(h):
    G = h.G

    def half(rows, prefix, group):
        keys = h.build_rows(rows)
        for k in keys:
            k['id'] = prefix + k['id']
            k['group'] = group
        return keys

    def layout():
        thumb = {'y': 4.23, 'remap': True, 'blank': True}
        left = half([
            (0, ['esc', '`', *'123456']),
            (1, ['f1', ('tab', 1.5), *'qwert']),
            (2, ['f2', ('capslock', 1.75), *'asdfg']),
            (3, ['f3', ('lshift', 2.25), *'zxcvb']),
            (4, ['f4', ('lctrl', 1.25), ('lcmd', 1.25), ('lopt', 1.25), (G, .25), ('mo(1)', 1.25, thumb),
                 ('space', 2, thumb)]),
        ], 'L', 'left')
        right = half([
            (0, [*'7890', '-', '=', ('bspc', 2), 'home'], RX),
            (1, [*'yuiop', '[', ']', ('\\', 1.5), 'pgup'], RX - 0.5),
            (2, [*'hjkl', ';', "'", ('enter', 2.25), 'pgdn'], RX - 0.25),
            (3, [*'nm', ',', '.', '/', ('rshift', 1.75), 'up', 'end'], RX + 0.25),
            (4, [('space', 2, thumb), ('mo(1)', 1.25, thumb), (G, .25), 'rcmd', ('ropt', 1.25), 'left', 'down', 'right'],
             RX + 0.25),
        ], 'R', 'right')
        keys = left + right
        h.label(keys, 'mo(1)', 'fn')
        h.set_layer(keys, 1, {**{n: f'f{i + 1}' for i, n in enumerate(h.NUM + ['-', '='])}, 'bspc': 'del'})
        h.fn_row_media(keys)
        style = {'key': '#e8e8e6', 'keyTop': '#f3f3f1', 'legend': '#6a6a6a', 'case': '#d4d4d4', 'plate': '#b9b9b9'}
        return {
            'spacing': {'x': 19.05, 'y': 19.05}, 'layers': h.FN_LAYERS,
            'groups': {'left': {**style, 'splitShift': 0}, 'right': {**style, 'splitShift': 1}},
            'keys': keys,
            'encoders': [
                {'id': 'LE', 'group': 'left', 'x': 0.958, 'y': -0.683, 'd': 0.84, 'style': 'silver',
                 'ccw': 'vol-', 'cw': 'vol+', 'press': 'mute'},
                {'id': 'RE', 'group': 'right', 'x': RX + 8.026, 'y': -0.767, 'd': 0.82, 'style': 'silver',
                 'ccw': 'bright-', 'cw': 'bright+', 'press': 'play'},
            ],
        }

    right_pts = [(p, (u[0] + RX, u[1])) for p, u in RIGHT_POINTS]
    return {
        'id': '29-split-frost', 'name': 'Split Frost White', 'layout': layout,
        'skins': [dict(photo='keyboards/29.webp', group='left', ppu=110, region=(-0.4, -1.65, 8.6, 5.5),
                       mask=('custom', case_mask), points=LEFT_POINTS),
                  dict(photo='keyboards/29.webp', group='right', ppu=110, region=(RX - 0.7, -1.4, RX + 9.4, 5.75),
                       mask=('custom', case_mask), points=right_pts)],
        'caps': ([0.03, 0.025, 0.03, 0.035], 0.12),
    }
