# assets/ - Static resources, schemas and diagrams

Machine-readable, static artefacts for the project. Nothing here is executed;
these files are referenced by the engine (validation), the docs (diagrams),
and external consumers (schemas).

## Layout

| Path | Purpose |
|------|---------|
| `schemas/telemetry.schema.json` | JSON-Schema (Draft 7) for telemetry input files. |
| `schemas/report.schema.json` | JSON-Schema (Draft 7) for `HarnessReport` output. |
| `schemas/tools.schema.json` | Parameter/result schemas for the built-in tools. |
| `diagrams/architecture.mmd` | Mermaid system architecture diagram. |
| `diagrams/harness_flow.mmd` | Mermaid harness execution sequence diagram. |

## Validating telemetry against the schema

```python
import json, jsonschema  # pip install jsonschema
schema = json.load(open("assets/schemas/telemetry.schema.json", encoding="utf-8"))
data = json.load(open("tests/fixtures/aimbot.json", encoding="utf-8"))
jsonschema.validate(data, schema)
```

The engine itself ships a dependency-light internal validator
(`gamecheat.skills.validate_against_schema`) for the subset it needs; the
JSON-Schema files here are the canonical, full-fidelity contracts for external
tooling and CI.