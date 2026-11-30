FY = 1.215  # number row below the F-row
RC = 15.21  # right column and arrow cluster offset
AY = 0.21  # arrow cluster drop

# Key centres measured on the photo (pixel-centre coordinates)
POINTS = [
    ((804, 498.3), (2.6, 0.5)), ((2092.5, 498.3), (14.5, 0.5)), ((2223.7, 498.5), (15.71, 0.5)),
    ((576, 629.5), (0.5, 1.715)), ((1117.3, 629.5), (5.5, 1.715)), ((2038, 629.5), (14, 1.715)),
    ((2223.5, 629.5), (15.71, 1.715)), ((603, 738), (0.75, 2.715)), ((2064.7, 738), (14.25, 2.715)),
    ((2223.5, 738), (15.71, 2.715)), ((617, 846.5), (0.875, 3.715)), ((1198.5, 846.5), (6.25, 3.715)),
    ((2023.7, 846.5), (13.875, 3.715)), ((2223.3, 846.5), (15.71, 3.715)), ((643.7, 954.5), (1.125, 4.715)),
    ((1794, 954.5), (11.75, 4.715)), ((1942.5, 954.5), (13.125, 4.715)), ((2114.7, 977.7), (14.71, 4.925)),
    ((590.3, 1062.5), (0.625, 5.715)), ((1266.3, 1062.5), (6.875, 5.715)), ((1848, 1062.5), (12.25, 5.715)),
    ((2006.5, 1085.7), (13.71, 5.925)), ((2222.5, 1085.7), (15.71, 5.925)),
]

# Case outline on the photo: left, top, right, bottom edges and corner radius, in photo px
CASE = (499.2, 396.8, 2300.2, 1180.4, 20.0)


def register(h):
    G = h.G

    def case_mask(arr, keys, x0, y0, ppu):
        """Rounded rect fitted to the measured case edge, evaluated in photo px through the homography.
        Pixels on and just outside the edge take the colour from just inside, so no background or shadow shows."""
        import numpy as np
        from scipy import ndimage as nd
        H = h.homography(POINTS)
        Hh, W = arr.shape[:2]
        ys, xs = np.mgrid[0:Hh, 0:W]
        u, v = x0 + (xs + 0.5) / ppu, y0 + (ys + 0.5) / ppu
        d = H[2, 0] * u + H[2, 1] * v + H[2, 2]
        px = (H[0, 0] * u + H[0, 1] * v + H[0, 2]) / d
        py = (H[1, 0] * u + H[1, 1] * v + H[1, 2]) / d
        L, T, R, B, r = CASE
        qx = np.abs(px - (L + R) / 2) - ((R - L) / 2 - r)
        qy = np.abs(py - (T + B) / 2) - ((B - T) / 2 - r)
        sd = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
        (ax, ay), (bx, by) = h.apply_h(H, (8, 3)), h.apply_h(H, (9, 3))
        scale = ppu / np.hypot(bx - ax, by - ay)
        cover = np.clip(0.5 - sd * scale, 0, 1)
        solid = sd * scale <= -1.5
        _, (iy, ix) = nd.distance_transform_edt(~solid, return_indices=True)
        out = arr.copy()
        fix = ~solid
        out[fix, :3] = arr[iy[fix], ix[fix], :3]
        out[..., 3] = 255
        return cover, out

    def layout():
        keys = h.build_rows([
            (0, ['esc', (G, 1.1), 'f1', 'f2', 'f3', 'f4', (G, .45), 'f5', 'f6', 'f7', 'f8', (G, .45),
                 'f9', 'f10', 'f11', 'f12', (G, RC - 15), 'home']),
            (FY, ['`', *h.NUM, '-', '=', ('bspc', 2), (G, RC - 15), 'pgup']),
            (FY + 1, [('tab', 1.5), *'qwertyuiop', '[', ']', ('\\', 1.5), (G, RC - 15), 'pgdn']),
            (FY + 2, [('capslock', 1.75), *'asdfghjkl', ';', "'", ('enter', 2.25), (G, RC - 15), 'end']),
            (FY + 3, [('lshift', 2.25), *'zxcvbnm', ',', '.', '/', ('rshift', 1.75)]),
            (FY + 3 + AY, ['up'], RC - 1),
            (FY + 4, [('lctrl', 1.25), ('lcmd', 1.25), ('lopt', 1.25), ('space', 6.25), ('rcmd', 1.5), ('rctrl', 1.5)]),
            (FY + 4 + AY, ['left', 'down', 'right'], RC - 2),
        ])
        for k in keys:
            if k['actions'][0] in ('f', 'j'):
                k['homing'] = True
            if k['actions'][0] == 'esc':
                k['x'] = -0.012
        return h.board(keys, h.FN_LAYERS[:1], {'key': '#ecebe6', 'keyTop': '#f6f5f1', 'legend': '#2a2a2a',
                                                'case': '#d6d4cf', 'plate': '#141414'},
                       {'x': -0.21, 'y': -0.44, 'w': 16.63, 'h': 7.24, 'r': 0.18})

    return {
        'id': '32-openkey75', 'name': 'Openkey 75% White', 'layout': layout,
        'skins': [dict(photo='keyboards/32.webp', ppu=110, region=(-0.3, -0.52, 16.52, 6.9),
                       mask=('custom', case_mask), points=POINTS)],
        'caps': ([0.03, 0.03, 0.03, 0.03], 0.1),
    }
