# NEXUS design system

NEXUS should feel like a precise engineering instrument, not a generic cybersecurity dashboard. The
direction is Japanese-inspired minimalism with a premium technical finish: restraint, alignment and
a small number of deliberate accents.

## Principles

1. **Space is structure.** Generous margins and consistent gaps separate ideas; decoration never
   does.
2. **Gold is meaning.** Gold marks identity, focus, selection and primary action. It is never a
   background wash.
3. **One system.** Every screen uses the same tokens, radii, type scale and component rules.
4. **Hierarchy through contrast.** Three text tones and thin borders do more work than boxes and
   shadows.
5. **Nothing fake.** No invented metrics, charts or confidence values. Empty states tell the truth.

## Colour tokens

Defined once in `nexus/desktop/theme.py` as `Palette` and injected through one application stylesheet.

| Role | Hex | Typical use |
| --- | --- | --- |
| Obsidian black | `#0B0B0C` | Window and canvas background |
| Deep charcoal | `#141416` | Top bar, rail, panels |
| Graphite | `#1B1B1F` | Inputs, buttons, raised chrome |
| Panel alternative | `#16161A` | Cards and list surfaces |
| Dark grey border | `#303034` | Default separators and outlines |
| Strong border | `#3D3D42` | Hover outline |
| Warm off-white | `#E8E6E0` | Primary text |
| Muted grey | `#A09F9A` | Secondary text |
| Dim grey | `#66666A` | Metadata and disabled text |
| Refined gold | `#C5A253` | Identity, primary buttons, focus |
| Muted gold | `#A88A46` | Secondary accents, active markers |
| Pale gold | `#E1C77D` | Highlights, selected text, hover |

Danger uses a desaturated brick (`#B4534B`); success uses muted olive (`#7C8F6A`). No neon, no
rainbow, no large gradients. The only gradient is the thin animated splash indicator.

## Typography

Preferred sans stack: Inter → Noto Sans → IBM Plex Sans → Cantarell → DejaVu Sans.
Preferred mono stack: JetBrains Mono → IBM Plex Mono → DejaVu Sans Mono.
The launcher resolves installed families at start-up and injects the names into the stylesheet.

| Role | Size / treatment |
| --- | --- |
| Wordmark | 17 px, 600, 5 px letter spacing |
| Screen title | 22 px, 600 |
| Section heading | 16 px, 600 |
| Subheading | 13 px, 600 |
| Body | 10 pt application font (~12–13 px) |
| Caption | 11 px, muted |
| Eyebrow | 10 px, 600, 2.2 px letter spacing, gold |
| Metric | 26 px, 600 |
| Mono metadata | 11 px monospace, muted |

Monospace is reserved for identifiers, ATT&CK codes, paths, versions and scores.

## Spacing and geometry

Spacing scale: 4, 8, 12, 16, 24, 32, 48 px. Screen margins are 36 px horizontal and 24–30 px
vertical. Cards use 14–20 px internal padding and 8 px gaps. Radii: 3 px controls, 6 px cards,
10 px chips. Borders are 1 px; focus is a 1 px gold border, never a glow.

## Logo and navigation

`assets/branding/nexus-mark.svg` is the master mark: a thin hexagonal convergence frame, an angular
N drawn as connected strokes, four node squares at the endpoints and a central nexus point. It was
drawn for NEXUS and is not derived from any icon set. `nexus-logo.svg` adds the wordmark; PNG icons
are rendered by `scripts/render_branding.py` with QtSvg.

The same drawing is implemented in `LogoMark` and `LogoButton` with QPainter so it stays crisp at
any scale. The emblem sits at the top of the left rail and is the only navigation toggle. Clicking
it animates the rail from 72 px to 236 px; items show icons when collapsed and icons plus labels when
expanded. The active item has a 2 px gold left marker and a subtle grey background.

Navigation order: Overview, Projects, Graph workspace, MITRE ATT&CK, Tool catalog, Analysis results,
Reports, Settings, About NEXUS. The workspace entry is disabled until a project is open.

## Components

- **Buttons** — `variant=primary` (gold, dark text) for the single main action per view;
  `secondary` for neutral actions; `ghost` for tertiary and icon actions; `danger` for destructive
  text actions; `tool` for compact toolbar toggles. Hover raises the surface slightly; focus is gold.
- **Cards** — graphite surface, 1 px border, 6 px radius, no shadow. They group related content; they
  are not decoration.
- **Inputs** — dark surface, 1 px border, clear label above, gold focus border. Labels are uppercase
  captions. Placeholders are muted.
- **Tables and lists** — alternating dark rows, thin separators, gold selection. No vertical grid
  lines.
- **Metrics** — real counts only, with a caption and a short note.
- **Empty states** — icon, title, one explanation and one useful action.
- **Banners** — inline validation and status messages with a 2 px tone border and a small icon.
- **Score bars** — 4 px track with a gold fill; paired with the numeric score, never used alone.
- **Dialogs** — same surfaces and typography as the main window; destructive confirmations default to
  Cancel.

## Graph visual language

The canvas is the centre of the product: black dotted grid, no panels around it except the inspector.
Stages are 196 × 84 px graphite cards with a gold category eyebrow, the stage name, a status dot and
a monospace ATT&CK count. Selection adds a gold border and corner ticks. Hover adds a thin gold spine.
Connections are smooth single-width curves with a filled arrowhead; labels are small dark chips.
Connect mode uses a dashed pale-gold halo on the pending source. Zoom is limited to 25–260 %.

## Interaction states

Every interactive element has default, hover, pressed, focused, selected and disabled styling.
Destructive actions are confirmed. Dirty documents are marked "Unsaved changes" in gold in the
workspace toolbar and with a suffix in the top-bar project chip. Saving returns it to a dim "Saved".

## What to avoid

- Purple gradients, glassmorphism, neon glows or floating blobs.
- Generic dashboard charts or invented statistics.
- Gold backgrounds, gold body text or gold borders on every card.
- Multiple icon families, emoji as interface icons, or an imported security logo.
- Larger type simply to fill space; use negative space instead.
