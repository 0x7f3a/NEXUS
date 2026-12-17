<p align="center">
  <img src="assets/branding/nexus-logo.svg" alt="NEXUS — Attack Path Intelligence Platform" width="320">
</p>

<p align="center">
  Linux-native desktop assessment planning · explainable tool recommendations · MITRE ATT&CK
</p>

# NEXUS

**NEXUS — Attack Path Intelligence Platform** is an open-source Linux desktop application for
authorised security assessment planning. It turns connected assessment stages into a graph, maps
MITRE ATT&CK techniques to those stages, and recommends documented tools with a clear reason for
every match.

- Developer: **0x7f3a**
- Version: **0.1.0-dev** (alpha)
- Platform: **Linux only**
- License: **MIT**
- Interface: **native PySide6 desktop application** — not a web app, not Electron

NEXUS is advisory. It never installs, starts or executes a recommended tool, and it performs no
scanning, exploitation, credential collection or persistence activity.

---

## Why NEXUS exists

Assessment plans are usually scattered across notes, spreadsheets and chat threads. NEXUS makes the
plan explicit: stages are nodes, dependencies are edges, context is recorded per stage, and the tool
choice is justified instead of guessed.

The DONE button is real analysis: it validates the graph, extracts features from each stage, scores
the curated tool catalog, ranks candidates, generates explanations and produces a portable report.

## Screenshots

| Overview | Graph workspace |
| --- | --- |
| ![Overview](docs/screenshots/overview.png) | ![Graph workspace](docs/screenshots/workspace.png) |

| Analysis results | Tool catalog |
| --- | --- |
| ![Analysis results](docs/screenshots/analysis.png) | ![Tool catalog](docs/screenshots/catalog.png) |

| MITRE ATT&CK | Navigation drawer |
| --- | --- |
| ![MITRE ATT&CK](docs/screenshots/mitre.png) | ![Navigation](docs/screenshots/navigation.png) |

Screenshots were captured from the running application with Qt's offscreen backend. See
[Known limitations](#known-limitations).

## Features

- **Native desktop GUI** with an original black, gold and grey design system, a custom geometric
  NEXUS emblem, and a logo-driven collapsible navigation rail.
- **Interactive graph workspace** built on Qt Graphics View and NetworkX: add, select, move, connect
  and delete stages; drag-pan; wheel zoom; fit to view; undo and redo.
- **Stage inspector** with category, status, objectives, description, operating system, environment,
  evidence, notes and ATT&CK associations.
- **MITRE ATT&CK browser** with 706 official enterprise techniques in a bundled offline snapshot,
  search, tactic filter, stage associations and an optional refresh from the official STIX bundle.
- **Curated tool catalog** with 21 documented tools across reconnaissance, web, network, Active
  Directory, DFIR and vulnerability assessment. Metadata only — no execution.
- **Explainable recommendations** that combine category scope, objectives text, capabilities,
  ATT&CK overlap, platform fit, environment and graph context.
- **Local SQLite storage** plus a validated portable JSON project format.
- **JSON and Markdown reports** with method labels, prerequisites, limitations and validation issues.
- **Optional trained ranking model** pipeline (scikit-learn logistic regression → linear weights).
  The deterministic baseline always works without model files.
- **89 automated tests** that never need the network.

## Design philosophy

The visual direction is Japanese-inspired minimalism combined with a premium engineering
instrument: restrained negative space, precise alignment, thin borders and gold used only where it
carries meaning. The interface is almost entirely obsidian black, charcoal and graphite; gold marks
identity, selection and primary actions. The emblem is an original hexagonal convergence frame
around an N made of connected nodes, and it doubles as the navigation toggle.

Read [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md) for tokens, components and layout rules.

## Architecture

```text
nexus/
  desktop/     launcher, theme, splash, main window, context, workers, branding
  gui/         navigation rail, widgets, graph canvas, panels, dialogs, screens
  core/        project models, NetworkX graph engine, validation, DONE analysis
  mitre/       official snapshot, STIX parser, cache, client
  catalog/     curated tool metadata, loader, validator
  recommender/ feature extraction, baseline scoring, semantic backend, ranking, engine
  ml/          seed dataset, training, evaluation, model serialisation
  storage/     SQLite database, repositories, portable JSON project I/O
  reporting/   JSON and Markdown report writers
  config/      TOML settings and XDG paths
assets/branding/  master logo, mark and rendered icons
scripts/          logo rendering, ATT&CK snapshot build, model training and evaluation
docs/             architecture, installation, design, MITRE, recommendation, project format
tests/            pytest suite (offline)
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for layer boundaries and threading.

## Linux support

NEXUS supports Linux only. On other platforms the launcher prints:

```text
NEXUS currently supports Linux only.
```

and exits with status 1. X11 and Wayland are supported through Qt. There are no distribution-specific
paths or commands; state lives under the XDG base directories (`~/.config/nexus`,
`~/.local/share/nexus`, `~/.cache/nexus` by default).

## Installation

Requires Python 3.10 or newer and a graphical session.

```bash
git clone https://github.com/0x7f3a/NEXUS.git
cd NEXUS
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

On Debian/Ubuntu, Qt needs a few system libraries:

```bash
sudo apt install python3-venv libgl1 libegl1 libxkbcommon-x11-0 libdbus-1-3 libxcb-cursor0
```

Optional extras:

```bash
pip install -e ".[ml]"        # scikit-learn, only for training/evaluation
pip install -e ".[semantic]"  # Sentence Transformers, optional semantic backend
pip install -e ".[dev]"       # pytest + scikit-learn
```

Full details and troubleshooting: [docs/INSTALLATION.md](docs/INSTALLATION.md).

## Launching

```bash
nexus
```

There are no subcommands. `nexus` opens the desktop window directly. `nexus --version` and
`nexus --verbose` are optional flags. `python -m nexus` does the same.

## Workflow

1. Run `nexus`.
2. Create a project (Overview or Projects).
3. Add stages in the graph workspace and name them.
4. Set category, objectives, operating system and environment in the inspector.
5. Add ATT&CK techniques from the inspector or the MITRE screen.
6. Connect stages with **Connect** (click a source, then a target).
7. Add evidence references and notes; save the project.
8. Click **DONE**.
9. Read the ranked recommendations, reasons, capabilities, prerequisites and limitations.
10. Export JSON or Markdown from Analysis or Reports.

## Graph editor

- Add stage, connect, delete (Delete), undo (Ctrl+Z), redo (Ctrl+Shift+Z or Ctrl+Y), save (Ctrl+S).
- Drag a stage to move it; drag empty canvas or use the middle mouse button to pan; wheel to zoom.
- Fit keeps the graph inside the canvas without zooming past 100%.
- Node positions are part of the project document.
- Cycles are allowed and reported as information, because feedback loops are legitimate in plans.
- The GUI graph and the NetworkX view are rebuilt from the same project model; they cannot diverge.

## Keyboard shortcuts

Open the full list in the app with **Ctrl+/** or the button on the About screen.

| Keys | Action |
| --- | --- |
| Ctrl+N / Ctrl+O | New project / open the project library |
| Ctrl+S / Ctrl+Shift+S | Save the project / export the project to a file |
| F5 | Run DONE analysis on the open project |
| Ctrl+E / Ctrl+Shift+E | Export the latest analysis as JSON / Markdown |
| Ctrl+Z / Ctrl+Shift+Z / Ctrl+Y | Undo / redo |
| Delete / Esc | Delete the selected item / cancel connect mode (canvas focus) |
| Ctrl+1 … Ctrl+8 | Overview, Projects, Graph workspace, ATT&CK, Catalog, Analysis, Reports, Settings |
| F1 | About NEXUS |
| Ctrl+Q | Quit NEXUS |
| Ctrl+/ | Show this shortcut list |

## MITRE ATT&CK

The bundled snapshot is generated from the official MITRE `attack-stix-data` enterprise bundle and
contains 706 active techniques with identifiers, names, tactics and a short description. It is
offline-capable. Refreshing is explicit, opt-in in Settings, and cached locally. See
[docs/MITRE_INTEGRATION.md](docs/MITRE_INTEGRATION.md).

## Tool catalog

Each entry records category, description, capabilities, platforms, relevant stage categories,
input requirements, dependencies, limitations, official HTTPS documentation and relevant ATT&CK
mappings. NEXUS never assumes a tool is installed and never runs one. The catalog screen
and the recommendation cards show a local install mark: NEXUS looks up the tool's executable
name in PATH only (`shutil.which`, no execution) and shows "independent check" results as
installed, not found in PATH, other systems only or not checked. Extend
`nexus/catalog/data/tools.json`; the loader validates every entry. See the catalog screen in the app.

## Recommendation engine

For every stage, NEXUS builds an inspectable feature vector:

| Feature | Meaning |
| --- | --- |
| `category_match` | Stage category inside the tool's documented scope |
| `platform_match` | Tool is listed for this machine's OS; the stage OS is the target |
| `environment_match` | Stage environment overlaps the tool's environments |
| `technique_overlap` | Fraction of stage ATT&CK techniques listed for the tool |
| `objective_similarity` | Token cosine between objectives/description and tool capabilities |
| `capability_similarity` | Token cosine between all stage text and tool capabilities |
| `neighbour_affinity` | Connected stages also fall in the tool's scope |
| `context_depth` | How much context the stage provides |

The default is a deterministic weighted sum, labelled **Deterministic baseline** in results and
reports. Explanations are generated from the actual feature values. See
[docs/RECOMMENDATION_ENGINE.md](docs/RECOMMENDATION_ENGINE.md).

### Machine learning status

- Training pipeline: `scripts/train_model.py` (scikit-learn logistic regression, balanced classes,
  exported as normalised linear weights).
- Evaluation: `scripts/evaluate_model.py` on the 22-example analyst-labelled seed set.
- Shipped optional artifact: `nexus/recommender/models/ranking-v1.json`. **It is not enabled by
  default.** Select it in Settings to use it; results are then labelled "Trained linear ranker v1".
- Measured on the seed set used for training (not a generalisation estimate): training AUC 0.9701;
  precision@3 0.4697 vs 0.4242 baseline; MRR 0.9545 vs 0.9205; coverage 1.00 vs 0.9545.
- LightGBM and Sentence Transformers are optional and not required. The shipped inference path has
  no ML dependency. No cloud inference is used.

## Project storage

- SQLite database: `~/.local/share/nexus/nexus.sqlite3` (projects, activity, report history).
- Portable JSON project files: `.nexus.json`, validated on import; unknown fields, duplicate node
  ids, dangling edges, newer schema versions and forbidden keys are rejected.
- Atomic file writes for settings, projects and reports; a failed save keeps the previous file.
- Malformed projects never crash the app. An old settings file with the legacy minimum score 0.15
  is upgraded once to 0.30 and the status bar reports the change. After that, any saved value is
  kept. A damaged or invalid settings file is never overwritten.
- Format reference: [docs/PROJECT_FORMAT.md](docs/PROJECT_FORMAT.md).

## Reports

- **JSON**: project metadata, graph statistics, validation, nodes, relationships, recommendations,
  explanations, compatibility, limitations, method labels.
- **Markdown**: readable assessment report with the same content.
- Every report states that results are advisory and that no tool was executed.

## Testing

```bash
pip install -e ".[dev]"
pytest
```

The suite covers platform checks, project models, graph engine, validation, persistence, portable
I/O, MITRE parsing/caching, catalog validation, feature extraction, recommendations, fallback
behaviour, reports, settings, ML dataset/evaluation and a Qt window smoke test (skipped when Qt or a
display backend is unavailable). It does not use the network.

## Known limitations

- NEXUS is alpha software; there is no packaged `.deb`, Flatpak or AppImage yet.
- The GUI was verified in this development environment with Qt's `offscreen` backend and
  screenshots. Interactive behaviour was exercised programmatically; it has not been tested on a
  physical Wayland or X11 desktop here.
- The trained ranker is experimental and trained on a small seed set. The baseline is the default.
- Sentence Transformers is optional and lazy; it is not downloaded automatically.
- ATT&CK sub-technique parent relationships are not modelled beyond the identifier hierarchy.
- LightGBM is not used in the shipped pipeline; linear weights were chosen for dependency-free
  inference and inspectability.
- Screenshots use the DejaVu font fallback available on the build machine; NEXUS prefers Inter,
  Noto Sans or IBM Plex Sans when installed.

## Contributing

Issues and pull requests are welcome at <https://github.com/0x7f3a/NEXUS>. Keep the safety boundary:
advisory planning only, no execution, no exploitation, no evasion. Run `pytest` before a pull
request and keep documentation honest.

## License

MIT License. Copyright © 2026 0x7f3a. See [LICENSE](LICENSE).

MITRE ATT&CK® is a registered trademark of The MITRE Corporation. ATT&CK data is used under its
published terms; NEXUS is not affiliated with or endorsed by MITRE.
