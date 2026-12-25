---
name: BugLens Intelligence Console
colors:
  surface: '#f9f9ff'
  surface-dim: '#cddaf9'
  surface-bright: '#f9f9ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f1f3ff'
  surface-container: '#e8eeff'
  surface-container-high: '#e0e8ff'
  surface-container-highest: '#d7e2ff'
  on-surface: '#0e1b32'
  on-surface-variant: '#434655'
  inverse-surface: '#243048'
  inverse-on-surface: '#ecf0ff'
  outline: '#737686'
  outline-variant: '#c3c6d7'
  surface-tint: '#0053da'
  primary: '#004bc6'
  on-primary: '#ffffff'
  primary-container: '#2463eb'
  on-primary-container: '#eeefff'
  inverse-primary: '#b4c5ff'
  secondary: '#4f5e80'
  on-secondary: '#ffffff'
  secondary-container: '#c7d7fe'
  on-secondary-container: '#4e5d7e'
  tertiary: '#4e5660'
  on-tertiary: '#ffffff'
  tertiary-container: '#666e79'
  on-tertiary-container: '#e9f1fe'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#dbe1ff'
  primary-fixed-dim: '#b4c5ff'
  on-primary-fixed: '#00174b'
  on-primary-fixed-variant: '#003ea7'
  secondary-fixed: '#d8e2ff'
  secondary-fixed-dim: '#b7c6ed'
  on-secondary-fixed: '#091b39'
  on-secondary-fixed-variant: '#374767'
  tertiary-fixed: '#dbe3f0'
  tertiary-fixed-dim: '#bfc7d4'
  on-tertiary-fixed: '#141c25'
  on-tertiary-fixed-variant: '#3f4752'
  background: '#f9f9ff'
  on-background: '#0e1b32'
  surface-variant: '#d7e2ff'
typography:
  headline-xl:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Inter
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 28px
    letterSpacing: -0.015em
  headline-md:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '600'
    lineHeight: 24px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '600'
    lineHeight: 20px
    letterSpacing: -0.005em
  body-lg:
    fontFamily: Inter
    fontSize: 15px
    fontWeight: '400'
    lineHeight: 22px
  body-md:
    fontFamily: Inter
    fontSize: 13px
    fontWeight: '400'
    lineHeight: 18px
  body-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
  code-md:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 18px
  code-sm:
    fontFamily: JetBrains Mono
    fontSize: 11px
    fontWeight: '500'
    lineHeight: 16px
  label-caps:
    fontFamily: Inter
    fontSize: 10px
    fontWeight: '700'
    lineHeight: 14px
    letterSpacing: 0.06em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  gutter: 1rem
  gutter-dense: 0.5rem
  margin: 1.5rem
  margin-sm: 1rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 0.75rem
  space-lg: 1rem
  space-xl: 1.5rem
---

## Brand & Style
The brand targets software engineers, site reliability engineers, and technical leaders who diagnose complex software failures under pressure. The visual narrative balances high-density data utility with optical calm: an engineering command center built for zero cognitive fatigue, rapid triage, and forensic certainty. 

The aesthetic adheres to **Corporate Modern / Precision Density**, combining deep structural containment with razor-sharp structural delineation. Interfaces are unapologetically structured—prioritizing screen real estate, clear demarcation of diagnostic artifacts, and rapid scanning over ornamental whitespace. The emotional payoff is total situational control: deterministic, authoritative, and analytical.

## Colors
The palette is built upon a high-contrast structural shell with a light working canvas:

- **Primary Canvas & Containers**:
  - Main Canvas Ground: `#F4F7FB` (Pale blue-gray base for visual comfort during extended triage sessions).
  - Elevated Working Surfaces & Cards: `#FFFFFF` (Pristine white cards, tables, and inspection panes).
  - Navigation & Command Shell: `#10213F` (Primary deep navy frame) and `#0B1930` (Nested sub-rail, terminal views, and active navigation indicators).

- **Brand & Interaction**:
  - Interactive Blue: `#2463EB` (Primary buttons, key focus states, active breadcrumbs).
  - Interactive Hover Blue: `#3678F6` (Lighter energetic state for hover).
  - Selected Surface & Accents: `#EAF2FF` (Soft selection tints, active table row highlights, multi-select indicators).

- **Typography & Boundaries**:
  - Primary Text: `#17243B` (Dark navy high-contrast reading text, 14.2:1 contrast ratio against white).
  - Secondary / Metadata Text: `#66758D` (Stack traces, timestamps, auxiliary labels).
  - Structural Boundaries: `#E1E7F0` (Hairline 1px borders between panels, card divides, and split panes).

- **Telemetry & Status (Semantic)**:
  - Success / Resolved: `#15966A`
  - Warning / Flaky: `#E7A328`
  - Critical / Regression: `#D94B54`
  - Inactive / Suppressed: `#8792A5`

## Typography
Typography is optimized for strict scanning speed, tabular numeric alignment, and compact diagnostic data. 

- **Primary UI (Inter)**: Handles layout navigation, structural headings, narrative descriptions, and control surface labels. Heading sizes remain conservative (capping at 24px) to avoid displacing diagnostic tools.
- **Data & Forensics (JetBrains Mono)**: Applied systematically across Git commit SHAs, stack traces, log outputs, JSON payload viewers, memory addresses, and evidence IDs. Monospaced elements utilize standard ligatures disabled during diff views to maintain character position fidelity.
- **Micro-Labels**: Section headers in dense data drawers use `label-caps` (`10px`, bold, uppercase, tracked) to create unmistakable segment breaks without adding vertical height.

## Layout & Spacing
The layout leverages a disciplined **8px base grid** with a specialized **4px micro-increment** for tabular rows, status badges, and compact toolbars.

- **Shell Architecture**:
  - **Primary Navigation Rail**: Fixed width 240px (collapsible to 64px icon-only). Dark background (`#10213F`).
  - **Secondary Sub-Nav / Filter Rail**: Fixed width 280px or fluid 20% on ultra-wide screens.
  - **Canvas & Inspection Pane**: Split-view dynamic canvas with resilient drag handles. Split panels collapse on screens `< 1280px` into tabbed stacked sheets.
- **Breakpoints**:
  - `Desktop Wide (>= 1440px)`: Full 3-pane view (Navigation, Issue Queue, Incident Detail/Telemetry Inspector).
  - `Desktop (1024px - 1439px)`: 2-pane view with sliding drawer for Telemetry Inspector.
  - `Tablet / Laptop (< 1024px)`: Collapsed 64px rail, stacked single-column canvas.
- **Rhythm**:
  - Gutter (`gutter`): 16px between cards and major interface columns.
  - Compact Gutter (`gutter-dense`): 8px inside data tables, telemetry log lines, and filter bars.
  - Margin (`margin`): 24px container padding across general views; reduced to 16px (`margin-sm`) in debug and diff modes.

## Elevation & Depth
Depth in the platform is achieved primarily through **crisp 1px planar boundaries** combined with single-source micro-shadows tinted with the platform's navy hue:

- **Level 0 (Flat Ground)**: `#F4F7FB` background canvas with zero shadow.
- **Level 1 (Card / Table Surface)**: `#FFFFFF` surface with `1px solid #E1E7F0` and `box-shadow: 0 1px 3px 0 rgba(16, 33, 63, 0.06)`.
- **Level 2 (Dropdowns, Popovers & Context Menus)**: `#FFFFFF` surface with `1px solid #E1E7F0` and `box-shadow: 0 4px 12px 0 rgba(16, 33, 63, 0.10)`.
- **Level 3 (Modal Dialogs & Command Bar / Quick Find)**: `#FFFFFF` surface with `1px solid #E1E7F0` and `box-shadow: 0 12px 32px -4px rgba(16, 33, 63, 0.16)`.
- **Dark Structural Surfaces**: The vertical sidebar relies purely on internal hairlines (`1px solid rgba(255, 255, 255, 0.08)`) with zero shadow bleed onto the canvas, isolating navigation completely from analytical data.

## Shapes
The shape language conveys precision, density, and industrial reliability using a **Soft (`roundedness: 1`)** configuration:

- **Base Radius (`0.25rem` / `4px`)**: Applied to badges, chips, code snippets, buttons, input controls, and table row hover states.
- **Large Radius (`0.5rem` / `8px`)**: Applied to cards, code blocks, inspection windows, and modal surfaces.
- **Extra Large Radius (`0.75rem` / `12px`)**: Applied exclusively to central command overlays (Command-K search palette).
- **Tabular & Code Views**: Stacked code lines and log traces use sharp interior edges (`0px`) with outer container corners rounded to `4px`.

## Components

### Buttons
- **Primary**: Background `#2463EB`, text `#FFFFFF`, border `none`, radius `4px`. Height 32px for compact triage (padding `6px 12px`). Hover: `#3678F6`. Active: `#1D4ED8`. Focus: `0 0 0 2px #FFFFFF, 0 0 0 4px #2463EB`.
- **Secondary**: Background `#FFFFFF`, text `#17243B`, border `1px solid #E1E7F0`, radius `4px`. Hover: `#F4F7FB` surface, border `#66758D`.
- **Ghost / Icon**: Transparent background, text `#66758D`, radius `4px`. Hover: `#EAF2FF`, text `#2463EB`.
- **Destructive**: Background `#D94B54`, text `#FFFFFF`. Hover: `#B93841`.

### Badges & Status Chips
- Height 20px, radius `4px`, padding `0 6px`, font `label-caps`.
- **Error / Critical**: Background `#FDEDED`, text `#D94B54`, border `1px solid #F8C6C9`.
- **Warning / Flaky**: Background `#FEF7EA`, text `#B27B1C`, border `1px solid #F9E2B6`.
- **Success / Passed**: Background `#E8F6F1`, text `#15966A`, border `1px solid #BFE8D9`.
- **Monospace Tag (Commit / Trace ID)**: Background `#F4F7FB`, text `#17243B`, border `1px solid #E1E7F0`, font `code-sm`.

### Form Inputs & Search
- Background `#FFFFFF`, border `1px solid #E1E7F0`, text `#17243B`, radius `4px`. Height 32px.
- Placeholder text `#8792A5`.
- Focus state: border `#2463EB`, shadow `0 0 0 2px rgba(36, 99, 235, 0.15)`.

### Checkboxes & Radios
- Checkbox: 14x14px square, radius `3px`, border `1px solid #8792A5`. Checked: background `#2463EB`, border `#2463EB`, checkmark `#FFFFFF`.
- Indeterminate state: minus glyph in `#2463EB` centered inside `#EAF2FF` base.

### Cards & Telemetry Panels
- Surface `#FFFFFF`, border `1px solid #E1E7F0`, shadow `0 1px 3px rgba(16, 33, 63, 0.06)`, radius `8px`.
- Panel Header: Height 40px, padding `0 12px`, border-bottom `1px solid #E1E7F0`, background `#FFFFFF`. Title uses `headline-sm`.
- Embedded Log Viewer / Terminal: Background `#0B1930`, text `#F4F7FB`, radius `6px`, font `code-md`, padding `12px`.

### Data Tables & Issue Lists
- Row height: 36px (dense) or 44px (default).
- Border: bottom divider `1px solid #E1E7F0`.
- Hover state: background `#F4F7FB`.
- Selected state: background `#EAF2FF`, left border indicator `3px solid #2463EB`.
- Table Header: sticky, background `#F4F7FB`, font `label-caps`, color `#66758D`, border-bottom `1px solid #E1E7F0`.