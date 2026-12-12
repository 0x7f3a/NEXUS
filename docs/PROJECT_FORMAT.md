# Project format

NEXUS stores projects in SQLite for day-to-day use and can export them as portable JSON documents
(`.nexus.json`). The JSON document is the interchange format; the database stores the same JSON plus
indexed metadata columns.

## Schema version

`schema_version` is currently `1`. A document with a higher version is rejected with a clear error.
Unknown fields are rejected by the strict Pydantic models (`extra="forbid"`).

## Example

```json
{
  "schema_version": 1,
  "id": "p-8fd1c2a4b9e0",
  "name": "Perimeter assessment",
  "description": "Authorised external web assessment for the staging estate.",
  "created_at": "2026-12-12T09:00:00+00:00",
  "updated_at": "2026-12-12T09:20:00+00:00",
  "metadata": {},
  "nodes": [
    {
      "id": "n-1a2b3c4d5e6f",
      "name": "External discovery",
      "description": "Map public hosts and open ports on the approved range.",
      "category": "asset_discovery",
      "objectives": "Identify live hosts and exposed services.",
      "operating_system": "linux",
      "environment": "external perimeter",
      "techniques": ["T1595", "T1046"],
      "evidence": "SCOPE-114",
      "notes": "Window agreed with the platform owner.",
      "status": "defined",
      "created_at": "2026-12-12T09:01:00+00:00",
      "updated_at": "2026-12-12T09:02:00+00:00",
      "x": -360.0,
      "y": -150.0
    }
  ],
  "edges": [
    {
      "id": "e-77aa11bb22cc",
      "source": "n-1a2b3c4d5e6f",
      "target": "n-2b3c4d5e6f70",
      "label": "discovered hosts",
      "created_at": "2026-12-12T09:03:00+00:00"
    }
  ]
}
```

## Field reference

### Project

| Field | Type | Notes |
| --- | --- | --- |
| `schema_version` | int | `1`; higher versions rejected |
| `id` | string | `p-` + 12 hex characters, unique in the database |
| `name` | string | max 120 characters; empty names produce a validation error |
| `description` | string | max 4000 characters |
| `created_at`, `updated_at` | ISO 8601 datetime | UTC |
| `nodes`, `edges` | arrays | see below |
| `metadata` | object | reserved for future portable metadata |

### Node

| Field | Type | Notes |
| --- | --- | --- |
| `id` | string | `n-` + 12 hex; unique within the project |
| `name` | string | max 120 characters |
| `description` | string | max 4000 |
| `category` | enum | one of the fourteen stage categories |
| `objectives` | string | max 2000; main driver for recommendations |
| `operating_system` | string | normalised to lower case, default `any` |
| `environment` | string | free text, e.g. `web application` |
| `techniques` | string[] | validated `T####` or `T####.###`, deduplicated |
| `evidence` | string | max 2000 |
| `notes` | string | max 4000 |
| `status` | enum | `draft`, `defined`, `reviewed` |
| timestamps | datetime | UTC |
| `x`, `y` | float | canvas position |

Stage categories: `reconnaissance`, `asset_discovery`, `enumeration`,
`vulnerability_assessment`, `initial_access_assessment`, `privilege_escalation_assessment`,
`persistence_analysis`, `lateral_movement_analysis`, `defense_evasion_analysis`, `collection`,
`impact_assessment`, `detection_validation`, `remediation`, `custom`.

### Edge

| Field | Type | Notes |
| --- | --- | --- |
| `id` | string | `e-` + 12 hex |
| `source`, `target` | string | must reference existing node ids |
| `label` | string | optional, max 80, drawn on the canvas |
| `created_at` | datetime | UTC |

Self-connections and duplicate source→target connections are rejected. Cycles are allowed.

## Import safety

`nexus.storage.project_io` enforces:

- file size ≤ 8 MB,
- valid JSON whose root is an object,
- supported schema version,
- strict field validation, including duplicate node ids and dangling edges,
- rejection of `eval`, `exec`, `__class__` and `__reduce__` keys,
- no code, shell command or expression is ever evaluated.

A rejected file produces a readable error dialog; the previous project is untouched.

## Saving

Database saves upsert on the project id and refresh the `updated_at` timestamp. File exports are
written to a temporary file in the destination directory and atomically replace the target.

## SQLite schema

```sql
projects(id TEXT PRIMARY KEY, name TEXT, description TEXT, created_at TEXT,
         updated_at TEXT, data TEXT);          -- data holds the JSON document
activity(id INTEGER PRIMARY KEY, kind TEXT, detail TEXT, project_id TEXT, created_at TEXT);
reports(id INTEGER PRIMARY KEY, project_id TEXT, format TEXT, path TEXT, created_at TEXT);
```

The database is local to the user account; there is no sync service.

## Reports

Exports are separate from the project document. JSON reports include the project snapshot, graph
statistics, validation issues, recommendations with explanations and the recommendation method.
Markdown reports present the same information for human review. Both state that recommendations are
advisory and that nothing was executed.
