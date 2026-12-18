# CATIA Plastic Engineering MCP

**Surface Intelligence** — a local, extensible engineering assistant for automotive injection-molded plastic components.

> v0.1 · Experimental prototype. MCP protocol / numerical unit tests passed on Linux. CATIA COM execution and local language-model routing require validation on a Windows workstation with CATIA V5. This is not a production CAD/CAE or mold-flow system.

## Architecture

```mermaid
flowchart TD
    A[Engineer / natural language] --> B[Optional local Ollama client]
    A --> C[Any compatible local MCP host]
    B --> D[Python MCP server - stdio]
    C --> D
    D --> E[Validated engineering calculations]
    D --> F[CATIA V5 COM bridge]
    F --> G{Local human approval for edits}
    G --> H[Active CATPart / GSD]
    E --> I[Structured JSON results]
    H --> I
```

The language model proposes calls. Python validates parameters and performs calculations. The CATIA kernel performs real geometry operations. Model responses are not treated as geometric measurements. Tool calls are allowlisted and do not execute arbitrary macros or code.

## Tools (15)

| Module | Tool | Status/input |
|---|---|---|
| CATIA | `catia_status` | Actual COM connection check |
| CATIA | `inspect_selection` | Active CATPart selection metadata |
| CATIA | `inspect_geometry_tree` | Geometrical sets and features |
| Surface | `create_surface_offset` | Selected surface, offset and explicit orientation |
| Surface | `extract_surface_boundary` | Selected surface |
| Surface | `join_surfaces` | 2–12 compatible surfaces |
| Surface | `fill_closed_boundary` | Selected closed contour/curves, candidate closing patch |
| Surface | `screen_surface_continuity` | User-supplied matched points and normals, G0/G1 sample check |
| Molding | `screen_draft_angles` | User-supplied normals and pull direction |
| Molding | `screen_wall_thickness` | Supplied thickness samples |
| Molding | `screen_rib_wall` | Supplied wall and rib dimensions |
| Molding | `estimate_clamp_force` | User-supplied process/area assumptions |
| Assembly | `estimate_snap_fit` | Simplified rectangular cantilever calculation |
| Assembly | `screen_assembly_clearance` | Measured signed gap and requirement |
| Structural | `screen_notch_radius` | Supplied radius/thickness and review threshold |

All 7 CATIA tools require a running Windows CATIA V5 instance and compatible Automation APIs; geometry creation requires the relevant license (typically GSD). Four create features, not automatic validation of plastic parts. The eight numerical tools have no CATIA dependency and accept explicitly supplied values. No synthetic CAD results.

## Windows quick start

1. Install Python 3.12 and ensure the Python Launcher (`py`) works.
2. Clone or extract this repository to a personal folder, not a work device.
3. In PowerShell at the repository root:

```powershell
powershell -ExecutionPolicy RemoteSigned -File .\setup.ps1
```

If your system blocks a downloaded script, review its source first; you can always run the commands manually:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

4. Start CATIA V5 and open an original non-confidential test CATPart. Keep a backup and save a working copy manually. Start the client from the same interactive Windows user session.
5. First test read-only without installing Ollama:

```powershell
$env:SI_ENABLE_WRITES = "0"
.\.venv\Scripts\python.exe client.py
```

At the prompt:

```text
/call catia_status {}
/call inspect_selection {}
/call inspect_geometry_tree {}
/call screen_rib_wall {"wall_mm":2.5,"rib_mm":1.9}
```

Confirm each call with `s`. Direct calls never require a language model.

### Natural language with Ollama (optional)

Install Ollama from https://ollama.com/download and start its local runtime. Download a small model once:

```powershell
ollama pull qwen2.5:1.5b
$env:SI_MODEL = "qwen2.5:1.5b"
.\.venv\Scripts\python.exe client.py
```

The client calls the local chat endpoint only, requests structured JSON, proposes one tool, and asks for confirmation before invocation. It is a first-turn command router, not yet a multi-step planning agent. The model may misunderstand technical inputs. Always review arguments, or use `/call` if routing fails. No cloud API key required.

The initial model choice targets constrained hardware (8 GB RAM, GTX 1050 with 3 GB VRAM, four CPU cores). Start with small parts, monitor RAM/VRAM, and reduce competing programs. The client unloads the model after each request to reduce competition with CATIA; this can increase response latency. 4096-token context is an initial setting, not a measured hardware benchmark.

### Enable write operations

Only on a saved test copy, close the previous client and restart:

```powershell
$env:SI_ENABLE_WRITES = "1"
.\.venv\Scripts\python.exe client.py
```

Select a surface feature in CATIA. In the terminal:

```text
/call create_surface_offset {"distance_mm":2.5,"reverse_orientation":false}
```

The terminal shows the proposed call; confirm with `s`. The Windows confirmation dialog displays the active document, selected objects and operation parameters. Inspect it and approve or decline manually. CATIA creates a new geometrical set on success; nothing is automatically saved. Inspect the candidate Class B direction and actual geometry. If CATIA rejects an edit, inspect any partially created geometry and undo manually. The selection must remain unchanged between confirmation and execution.

For other tools, use `/tools`. Use `/report` to export this session's tool results to a local JSON file under `reports/`. Inspect the report before sharing; it can contain part names and references. `/exit` closes the client.

### External MCP host

Use `mcp-config.example.json` as a **configuration pattern**, replacing both absolute paths. Exact configuration structure depends on the host. Local stdio avoids opening a network service. Write operations remain disabled unless explicitly enabled. A host must support MCP stdio. Leave writes disabled if using a remote or non-interactive host.

## Verification

```bash
python -m unittest discover -s tests -v
```

The 11 tests cover deterministic formulas and validation, write-disabled behavior, MCP initialization/listing/invocation over stdio, and a graceful CATIA-unavailable error on non-Windows. There is deliberately no simulated CAD success. See [Windows smoke test](docs/CATIA_VALIDATION.md) for real geometry checks.

## Engineering boundaries and roadmap

- v0.1 (this package): real COM bridge code, local MCP server, deterministic calculators, optional Ollama terminal client.
- v0.2: native CATIA geometry sampling, Class A→B offset diagnostics, Class C between matching boundaries, G2/curvature, closed-shell and solid generation; parameterized snap-fits, ribs, screw bosses.
- v0.3: automated thickness/draft maps, undercut visibility, tolerances, interference, DFM rules by material and process; reports with geometry provenance.
- v0.4: CAE solver integration, stress maps and mesh convergence; non-linear material/contact analysis; injection filling, weld lines, air traps, cooling, warpage and cycle time with validated process data and solver.

Engineering results in this prototype are estimates or sampled checks, not production decisions, certification or validation of mold efficiency. Details: [project roadmap](docs/ROADMAP.md).

## References

- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [CATIA V5 Automation factory signatures (pycatia documentation)](https://pycatia.readthedocs.io/en/0.6.3/api/pycatia/hybrid_shape_interfaces/hybrid_shape_factory.html)
- [CATIA V5 Automation selection reference](https://catiadesign.org/_doc/V5Automation/generated/interfaces/InfInterfaces/interface_SelectedElement_22722.htm)
- [CATIA Join example](https://catiadesign.org/_doc/V5Automation/online/CAAScdGsiUseCases/CAAGsiCreateJoinSurface.htm)
- [Ollama structured output](https://docs.ollama.com/capabilities/structured-outputs)

This independent project is not affiliated with or endorsed by Dassault Systèmes. CATIA is a proprietary product and requires an appropriate license. No proprietary CAD, documents, customer data or company geometry are included.
