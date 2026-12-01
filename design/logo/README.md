# NEMO logo (2e · Satélite)

NEMO is OMEN reversed. The O is the network cell and the orbiting dot is the connected UE, the only brand colour.

- `assets/`: standalone SVGs. Each comes in `dark` (for dark backgrounds) and `light` (for light backgrounds): `nemo-wordmark`, `nemotel-lockup`, `nemo-symbol`, `nemo-app-icon`, and `nemo-app-icon-*-small` (reinforced stroke for ≤32px).
- `react/`: `NemoWordmark`, `NemotelLockup`, `NemoSymbol`, `NemoAppIcon`. Props: `theme="dark"|"light"`, `size` (px width).

Palette: ink `#e9e9ed` / `#161826`, accent `#9184d9` (dark) / `#6a5bc4` (light), tile `#1a1d30` / `#eceaf2`.
The NEMOTEL text is live text (Inter, 500, letter-spacing .55em), so the font must be loaded. Convert it to outlines if the SVG must render without Inter.
