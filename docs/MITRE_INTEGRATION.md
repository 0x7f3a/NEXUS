# MITRE ATT&CK integration

NEXUS uses the official MITRE ATT&CK Enterprise knowledge base. It treats ATT&CK as a knowledge
base, not as a mandatory linear attack sequence: techniques are labels attached to stages, and a
stage can carry any number of them.

## Data source

- Official STIX bundle: `mitre-attack/attack-stix-data`, `enterprise-attack/enterprise-attack.json`.
- Bundled snapshot: `nexus/mitre/data/enterprise-attack.json` (706 active techniques, generated
  2026-12-12). It retains identifier, name, tactics, a truncated description, official URL and the
  deprecated flag. Revoked and deprecated objects are excluded.
- Rebuild the snapshot from a downloaded bundle:

```bash
python scripts/build_mitre_snapshot.py /path/to/enterprise-attack.json
```

The script only reads STIX objects of type `attack-pattern` with a `mitre-attack` external
reference. It does not invent identifiers or descriptions.

## Loading order

1. A cached download in `~/.cache/nexus/mitre-enterprise-attack.json`, if it exists and validates.
2. Otherwise the bundled snapshot.
3. A download is only attempted when the user presses **Refresh snapshot** in Settings and network
   access is enabled.

`MitreClient` caches the parsed index in memory. `MitreCache` stores a validated JSON snapshot with
a modification time; the configured lifetime (default 14 days) is informational and drives the
"fresh" indicator, not automatic deletion.

## Refresh

Settings → MITRE ATT&CK → **Refresh snapshot** downloads the official STIX bundle in a worker thread,
parses it with the same parser used for the build script, and writes the cache atomically. Failure
keeps the previous data and reports the error inline. Nothing is downloaded automatically at start-up.

## Offline behaviour

The bundled snapshot is enough for the full workflow. The MITRE screen shows identifiers, names,
tactics, descriptions and official links with no network. The tool catalog's own ATT&CK mappings are
static curated metadata.

## Associations

- Techniques are added from the stage inspector (**Add technique**) or from the MITRE screen
  (**Associate with stage**, for the stage currently selected in the workspace).
- `GraphNode.techniques` stores validated identifiers matching `T####` or `T####.###`.
- Invalid identifiers are dropped by the model; unknown identifiers are reported by graph validation
  as a warning.
- Associations are always user-selected. NEXUS does not infer techniques and does not present
  suggestions as confirmed mappings.
- Removing an association removes the identifier from the node and updates the canvas and inspector.
  The action is undoable.

## Search and browsing

`MitreIndex.search(text, tactic)` matches the identifier, name and description, and filters by exact
tactic short name. The screen shows at most 300 rows at once and tells you when a filter is truncating
the list. Tactic labels come from a fixed map of the fourteen enterprise tactics; unknown tactics are
title-cased rather than invented.

## Limits

- Sub-techniques carry their own identifiers; parent technique relationships are not modelled beyond
  the `T####.###` hierarchy.
- Descriptions are truncated to 700 characters in the snapshot for size.
- ATT&CK data changes upstream; refresh or rebuild the snapshot to update it.
- ATT&CK is a registered trademark of The MITRE Corporation. NEXUS is not affiliated with MITRE and
  does not imply endorsement.
