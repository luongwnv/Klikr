# Exports a Klikr layout as custom panels for macOS's Accessibility Keyboard (open the result with Panel Editor).
# Usage: python3 tools/export_access_panel.py <layout id> [output folder]
# The Accessibility Keyboard is the only on-screen keyboard macOS shows and accepts on the lock screen.
import json, os, plistlib, re, sys, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNIT, GAP = 46, 4

CODES = {
    'a': 0, 's': 1, 'd': 2, 'f': 3, 'h': 4, 'g': 5, 'z': 6, 'x': 7, 'c': 8, 'v': 9, 'b': 11, 'q': 12, 'w': 13, 'e': 14,
    'r': 15, 'y': 16, 't': 17, '1': 18, '2': 19, '3': 20, '4': 21, '6': 22, '5': 23, '=': 24, '9': 25, '7': 26, '-': 27,
    '8': 28, '0': 29, ']': 30, 'o': 31, 'u': 32, '[': 33, 'i': 34, 'p': 35, 'l': 37, 'j': 38, "'": 39, 'k': 40, ';': 41,
    '\\': 42, ',': 43, '/': 44, 'n': 45, 'm': 46, '.': 47, '`': 50, '§': 10,
    'enter': 36, 'return': 36, 'tab': 48, 'space': 49, 'bspc': 51, 'backspace': 51, 'esc': 53, 'capslock': 57,
    'caps': 57, 'del': 117, 'help': 114, 'home': 115, 'end': 119, 'pgup': 116, 'pgdn': 121, 'left': 123,
    'right': 124, 'down': 125, 'up': 126, 'menu': 110, 'f13': 105, 'f14': 107, 'f15': 113,
    'kp0': 82, 'kp1': 83, 'kp2': 84, 'kp3': 85, 'kp4': 86, 'kp5': 87, 'kp6': 88, 'kp7': 89, 'kp8': 91, 'kp9': 92,
    'kp.': 65, 'kp*': 67, 'kp+': 69, 'kp/': 75, 'kp-': 78, 'kp=': 81, 'kpenter': 76, 'numlock': 71,
    'lshift': 56, 'rshift': 60, 'shift': 56, 'lctrl': 59, 'rctrl': 62, 'ctrl': 59, 'lopt': 58, 'ropt': 61, 'opt': 58,
    'alt': 58, 'lcmd': 55, 'rcmd': 54, 'cmd': 55, 'fn': 63,
}
for i, c in enumerate([122, 120, 99, 118, 96, 97, 98, 100, 101, 109, 103, 111]):
    CODES[f'f{i + 1}'] = c

# CGEventFlags for each modifier (generic mask + left device bit); 0x100 marks a non-coalesced event
FLAGS = {'shift': 0x20002, 'ctrl': 0x40001, 'opt': 0x80020, 'alt': 0x80020, 'cmd': 0x100008}
NAMES = {'enter': '↩', 'return': '↩', 'tab': '⇥', 'space': 'space', 'bspc': '⌫', 'esc': 'esc', 'capslock': '⇪',
         'del': '⌦', 'left': '←', 'right': '→', 'up': '↑', 'down': '↓', 'lshift': '⇧', 'rshift': '⇧',
         'lctrl': '⌃', 'rctrl': '⌃', 'lopt': '⌥', 'ropt': '⌥', 'lcmd': '⌘', 'rcmd': '⌘', 'fn': 'fn'}
SHIFTED = dict(zip("1234567890-=[]\\;',./`", '!@#$%^&*()_+{}|:"<>?~'))


def new_id(kind):
    return f'{kind}.{str(uuid.uuid4()).upper()}'


def key_press(code, flags=0):
    return {'ID': new_id('Action'), 'ActionType': 'ActionPerformKeyMacro', 'ActionRecordedOffset': 0,
            'ActionParam': {'Events': [{'ID': new_id('Action'), 'ActionType': 'ActionPressKeyCode', 'ActionRecordedOffset': 0,
                                        'ActionParam': {'UsesMacKeyCode': True, 'MacKeyCode': code, 'Modifiers': flags | 0x100}}]}}


def open_panel(pid):
    return {'ID': new_id('Action'), 'ActionType': 'ActionOpenPanel', 'ActionRecordedOffset': 0, 'ActionParam': {'PanelID': pid}}


def parse(action):
    """(code, flags) for a key action, ('layer', n) for a layer key, None for anything else."""
    if not action or action in ('_', 'trans', 'none'):
        return None
    m = re.fullmatch(r'(mo|tg)\((\d+)\)', action)
    if m:
        return ('layer', int(m.group(2)))
    parts = action.split('+')
    flags = 0
    for mod in parts[:-1]:
        mod = mod.lstrip('lr') if mod not in ('ralt',) else 'alt'
        flags |= FLAGS.get(mod, 0)
    code = CODES.get(parts[-1].lower())
    return None if code is None else (code, flags)


def label_for(key, layer, action, shifted):
    labels = key.get('labels') or []
    if layer < len(labels) and labels[layer]:
        return labels[layer]
    if action in NAMES:
        return NAMES[action]
    base = action.split('+')[-1]
    if shifted or action.startswith('shift+'):
        return SHIFTED.get(base, base.upper())
    return base.upper() if len(base) == 1 and base.isalpha() else base


def main():
    lid = sys.argv[1]
    out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser('~/Desktop')
    layout = json.load(open(os.path.join(ROOT, 'layouts', f'{lid}.json')))
    keys = layout['keys']
    nlayers = max(len(layout.get('layers', [])), max(len(k.get('actions') or []) for k in keys), 1)
    min_x = min(k['x'] for k in keys)
    min_y = min(k['y'] for k in keys)
    ids = {n: f'USER.{str(uuid.uuid4()).upper()}' for n in range(nlayers)}
    shift_id = f'USER.{str(uuid.uuid4()).upper()}'
    base = ids[0]

    def action_at(k, layer):
        acts = k.get('actions') or []
        for n in range(min(layer, len(acts) - 1), -1, -1):
            if acts[n] not in (None, '_', 'trans'):
                return acts[n]
        return None

    def build(layer, shifted, pid):
        objs = []
        for k in keys:
            action = action_at(k, layer)
            parsed = parse(action)
            if parsed is None:
                continue
            w, h = k.get('w', 1), k.get('h', 1)
            rect = '{{%d, %d}, {%d, %d}}' % (round((k['x'] - min_x) * UNIT), round((k['y'] - min_y) * UNIT),
                                              round(w * UNIT - GAP), round(h * UNIT - GAP))
            if parsed[0] == 'layer':
                actions = [open_panel(base if pid == ids[parsed[1]] else ids.get(parsed[1], base))]
            elif action in ('lshift', 'rshift', 'shift'):
                actions = [open_panel(base if shifted else shift_id)]
            else:
                code, flags = parsed
                if shifted:
                    flags |= FLAGS['shift']
                # Shift and layer panels are one-shot: after a key they return to the base panel
                actions = [key_press(code, flags)] + ([open_panel(base)] if (shifted or layer) else [])
            objs.append({'ID': new_id('Button'), 'PanelObjectType': 'Button', 'Rect': rect, 'FontSize': 15,
                         'DisplayText': label_for(k, layer, action, shifted), 'Actions': actions})
        name = layout['name'] + ('' if layer == 0 and not shifted else
                                 ' - Shift' if shifted else f" - {(layout.get('layers') or [{}] * (layer + 1))[layer].get('name', layer)}")
        return pid, {'ID': pid, 'Name': f'Klikr {name}', 'DisplayOrder': 0, 'ProductSupportType': 'All',
                     'ShowPanelLocationString': 'CustomPanelList', 'HideTitlebar': False, 'HideHome': False,
                     'HideMinimize': False, 'HidePanelAdjustments': False, 'HideSwitchDock': False,
                     'HideSwitchDockContextualButtons': False, 'HasTransientPosition': False, 'UsesPinnedResizing': False,
                     'ScanStyle': 0, 'GlidingLensSize': 5, 'PanelObjects': objs}

    panels = dict(build(n, False, ids[n]) for n in range(nlayers))
    panels.update([build(0, True, shift_id)])
    for i, p in enumerate(panels.values()):
        p['DisplayOrder'] = i

    bundle = os.path.join(out_dir, f"Klikr {layout['name']}.ascconfig")
    res = os.path.join(bundle, 'Contents', 'Resources')
    os.makedirs(res, exist_ok=True)
    info = {'ASCConfigurationDisplayName': f"Klikr {layout['name']}", 'ASCConfigurationIdentifier': str(uuid.uuid4()).upper(),
            'ASCConfigurationProductSupportType': 'VirtualKeyboard', 'ASCConfigurationVersion': '7.1',
            'CFBundleDevelopmentRegion': 'en', 'CFBundleIdentifier': 'com.apple.AssistiveControl.panel.newDoc.defs',
            'CFBundleName': 'Assistive Control Panels', 'CFBundleShortVersionString': '2.0', 'CFBundleVersion': '383'}
    with open(os.path.join(bundle, 'Contents', 'Info.plist'), 'wb') as f:
        plistlib.dump(info, f)
    with open(os.path.join(res, 'PanelDefinitions.plist'), 'wb') as f:
        plistlib.dump({'Panels': panels, 'ToolbarOrdering': {'ToolbarIdentifiersAfterBasePanel': [],
                                                             'ToolbarIdentifiersPriorToBasePanel': []}}, f)
    with open(os.path.join(res, 'AssetIndex.plist'), 'wb') as f:
        plistlib.dump({}, f)
    print(bundle, f'{len(panels)} panels', [len(p['PanelObjects']) for p in panels.values()])


if __name__ == '__main__':
    main()
