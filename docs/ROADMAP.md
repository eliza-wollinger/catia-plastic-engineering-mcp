# Surface Intelligence — engineering product plan

## Modules
- Natural language: local Ollama, structured commands, explicit engineering inputs, deterministic validation and source tracing, per-edit confirmation. Future: multi-step planning, bounded retries, knowledge base of public/authorized material rules, GUI (PySide6).
- Surface engineering: Class A source, candidate Class B via offset (e.g. 2.5 mm), all boundary loops, Class C closing surfaces, G0/G1/G2 inspection, curvature and deviation, repair diagnostics, validated solid.
- Assembly: parameterized snap-fits, bosses, ribs, screw fasteners, insertion direction, clearances, interference, tolerance stack.
- Structural: geometric notch/radius screening, simplified beam hand calculations, later integration of an FEA solver with mesh, material, load, constraints, contact, validation and convergence. Stress concentration risk is not actual tension.
- Injection: tooling direction and draft, undercut/visibility, wall and ribs, gate options, filling, weld lines, air traps, sink marks, warpage, cooling, clamping force and cycle time. Advanced predictions require material/process data and validated simulations; do not label a heuristic as mold-flow.
- Reporting: document source geometry, tool parameters, measured data versus estimates, validation and limitations; later annotated geometry references and formal HTML/PDF.

## Twenty-day sprint (indicative)
1–2: connect CATIA, test COM methods/version and local RAM/VRAM; establish test geometries.
3–6: offset, boundary, join, closure experiments; independent measurements.
7–9: draft/continuity/thickness sampling research and tests.
10–11: parametric assembly features and preliminary structural/DFM calculations.
12–13: small LLM routing test, confirmation and structured tool results, report.
14–15: demo workflow, validation, benchmarking, documentation and publication assets.
16–19: reserve for remaining Surface Intelligence fixes or Ocean Intelligence prototype.
20: review and publish only demonstrably working functionality; plan future versions.

Scope is deliberately elastic. CATIA version, license, hardware and implementation feasibility may change the schedule. Leave time to rest. Do not use proprietary employer geometry or documents.

## Publication sequence
1. Project goals / architecture; 2. COM connection; 3. MCP integration; 4. lightweight local inference; 5. natural-language routing; 6. selected-surface inspection; 7. boundary extraction; 8. offset / Class B candidate; 9. closing patch / Class C research; 10. G0/G1/G2 study; 11. draft and DFM; 12. snap-fit & stress-screening calculations; 13. error handling; 14. benchmarks on personal hardware; 15. integrated demo.

Each post must distinguish tested functionality from planned work. Primary project: Surface Intelligence; secondary: Ocean Intelligence (geospatial API, scientific data and animated current particles).
