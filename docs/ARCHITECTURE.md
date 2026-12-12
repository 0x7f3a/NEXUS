# NEXUS architecture

NEXUS is a layered desktop application. The GUI depends on application services; domain code never
imports Qt. This keeps the recommendation and persistence logic testable without a display.

## Layer map

```text
nexus.desktop          launcher, theme, context, workers, splash, main window
        |
nexus.gui              navigation, screens, panels, dialogs, graph canvas
        |
nexus.core             Project, GraphNode, GraphEdge, GraphEngine, validation, analysis
        |
nexus.catalog   nexus.mitre   nexus.recommender   nexus.storage   nexus.reporting
        |               |              |                 |              |
     curated data   ATT&CK data   scoring logic       SQLite / JSON     output
```

Dependency direction is downwards only. `nexus.core` imports NetworkX and Pydantic; it does not
import the GUI, the catalog or the recommender. `nexus.core.analysis` is the seam that composes
validation with recommendations, and is imported lazily to avoid a `core` ↔ `catalog` import cycle.

## Startup

`nexus.desktop.launcher:main` is the `nexus` console entry point.

1. Reject non-Linux platforms with the fixed message, exit 1.
2. Resolve XDG paths and load/create the TOML configuration.
3. Configure rotating file logging (`~/.local/share/nexus/nexus.log`).
4. Refuse to continue without `DISPLAY`, `WAYLAND_DISPLAY` or `QT_QPA_PLATFORM`.
5. Create `QApplication`, apply the design system and window icon.
6. Load the tool catalog (fatal error dialog if invalid) and the bundled ATT&CK snapshot.
7. Show the splash, construct the main window, show it, then close the splash after 480 ms.

The launcher never starts a web server and has no subcommands.

## Application context

`nexus.desktop.context.AppContext` owns:

- settings and resolved paths,
- the SQLite database and repositories,
- the loaded catalog and ATT&CK client/index,
- the current project and the last analysis result.

The main window owns screen navigation and project lifecycle. Each screen receives the context and
emits signals; it does not write to the database directly except through the shared context APIs.

## Analysis pipeline (DONE)

`WorkspaceScreen` emits `done_requested`; `MainWindow` starts `AnalysisWorker` (a `QThread`), which
runs a deep copy of the project so GUI edits cannot race with analysis.

```text
validate_project
    structural checks, node metadata, technique existence, graph shape
graph_statistics
    node/edge counts, roots, leaves, isolated stages, depth, cycle flag
RecommendationEngine.recommend_for_node (per stage)
    FeatureExtractor -> FeatureVector -> weights -> score
    -> filter/limit -> reasons, capabilities, techniques, prerequisites, limitations, alternatives
AnalysisResult
    method label, semantic method, validation, statistics, per-stage recommendations
```

The worker emits the result back to the GUI thread; the main window stores it in the context,
switches to the analysis screen and writes an activity entry. No external request is made.

## Graph synchronisation

`Project` (Pydantic) is the single source of truth. `GraphCanvas` renders `NodeItem` and `EdgeItem`
objects built from it, and mutating actions go through the workspace, which:

1. snapshots the project JSON for undo,
2. mutates the model,
3. updates the canvas item,
4. marks the document dirty.

`GraphEngine` rebuilds a NetworkX `DiGraph` for traversal on demand, so the algorithm view is always
derived from the project. Node positions live on the nodes.

## Undo and redo

The workspace keeps bounded lists of serialised project snapshots (80 entries). Every structural
mutation, applied inspector edit, technique change and deletion pushes a snapshot before it runs.
Undo/redo swap snapshots and reload the canvas. Moving a node marks the document dirty but does not
push an undo snapshot.

## Persistence

`nexus.storage.database.Database` opens short-lived SQLite connections per operation with
`row_factory = sqlite3.Row`. `ProjectRepository` stores each project's full JSON plus indexed
metadata columns. `ActivityRepository` records project actions, analyses and report exports.

Portable files are handled by `nexus.storage.project_io`:

- size limit 8 MB,
- JSON object root with an integer `schema_version` ≤ 1,
- Pydantic `extra="forbid"` model validation,
- explicit rejection of dangerous keys (`eval`, `exec`, `__class__`, `__reduce__`),
- atomic replace on save.

Imported data is never evaluated or executed.

## Threading

- GUI work runs on the Qt main thread.
- Analysis runs in `AnalysisWorker` (copy-on-write project).
- ATT&CK refresh runs in `FunctionWorker`; network access is explicit and opt-in.
- Recommendation and ranking inference is CPU-local and short; the worker keeps the UI responsive.

## Security boundary

- No tool execution, installation or configuration.
- No shell or expression evaluation anywhere.
- Documentation URLs must be HTTPS.
- ATT&CK and catalog metadata are treated as untrusted input and validated by Pydantic.
- Reports and logs never include secrets; there is no credential store.
- The app offers no exploitation, evasion, credential collection or persistence features by design.

## Deliberate trade-offs

- **Linear weight ranking instead of LightGBM inference.** The catalog is small (21 tools) and the
  feature set is eight-dimensional. A transparent weight vector keeps inference dependency-free and
  lets the app state exactly which method produced a score. The training script can use any model;
  the exported artifact is inspected and weight-based.
- **Bundled ATT&CK snapshot instead of bundling 55 MB of STIX.** The generated snapshot has 706
  techniques, keeps the app offline-capable and can be refreshed from the official bundle.
- **Snapshot-based undo instead of a command pattern.** Projects are small JSON documents; snapshots
  are simpler and cover every mutation type with less code.
