# AC001 Router Manager — Design System (`Precision Industrial`)

**Product**: AC001 Router Manager (`AC001 Labs`)  
**Dials**: `DESIGN_VARIANCE=3`, `MOTION_INTENSITY=1`, `VISUAL_DENSITY=7`  
**Stack**: Vanilla HTML5, CSS3, ES6 (`0` external CDNs, `0` JS frameworks, `0` telemetry)

---

## 1. Color Tokens

### Dark Theme (Default)
| Token | Hex | Usage |
| :--- | :--- | :--- |
| `--bg` | `#0B0D10` | Application canvas |
| `--sidebar` | `#101317` | Left navigation rail |
| `--surface` | `#15191E` | Flat panels & tables |
| `--border` | `#292E35` | `1px` structural borders |
| `--text` | `#E9ECF0` | Primary text |
| `--muted` | `#9098A3` | Secondary labels & metadata |
| `--accent` | `#5294FF` | Primary actions, active nav, RX series |
| `--ok` | `#32C48D` | Healthy link, TX series |
| `--warn` | `#E5B45B` | Caution / pending state |
| `--err` | `#E56B6F` | Error / offline / drop state |

### Light Theme
`--bg: #F4F6F8`, `--sidebar: #EBEEF2`, `--surface: #FFFFFF`, `--border: #D0D7DE`, `--text: #1A1F24`, `--muted: #57606A`, `--accent: #2563EB`, `--ok: #16A34A`, `--warn: #CA8A04`, `--err: #DC2626`.

---

## 2. Typography & Numerals
- **UI Sans**: `Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif`
- **Technical Mono**: `"JetBrains Mono", ui-monospace, SFMono-Regular, Consolas, monospace`
- **Tabular Numerals**: `font-variant-numeric: tabular-nums` on all live counters, rates, IPs, and tables to prevent layout jitter during 5s polling.

---

## 3. Layout & Components
- **Desktop (`>= 1024px`)**: `220px` fixed sidebar (`#101317`) + `52px` top bar + `20px` content gutters, `4px` corner radii, `1px` borders, no shadows/gradients/glows.
- **Mobile (`< 1024px`, tested down to `390px`)**: Collapsible navigation drawer, horizontal-scroll table wrappers (`overflow-x: auto`), zero horizontal page overflow.
- **Overview**:
  1. Compact 4-column status strip (Uplink, Latency/RSSI, CPU/RAM, Storage/LAN).
  2. Live Canvas **Network Traffic Throughput Chart** (real RX/TX bps deltas from `/proc/net/dev`).
  3. Inline SVG **Network Topology Diagram** (`Upstream Wi-Fi` -> `wlan0-vxd`/`wlan1-vxd` -> `PMG5617-R20B` -> `br0` -> `2.4G / 5G / LAN`).
  4. Interface Status Table + Connected Devices Summary + Recent System Events.
- **Motion**: Zero decorative animations; respects `prefers-reduced-motion: reduce`.
