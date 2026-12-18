# Windows validation checklist

Do not perform initial tests on a production component. Use original geometry or a public training model whose license allows use.

| Test | Preparation | Expected observation |
|---|---|---|
| Connection | Open CATIA and a CATPart | Status reports name and selected count |
| Selection | Select an existing GSD surface in tree | Real name, type, reference |
| Offset | Planar test surface; 2.5 mm; user chooses orientation | New SI_OFFSET geometrical set; visually confirm direction; independently measure offset |
| Boundary | Select open planar surface | New SI_BOUNDARY containing actual CATIA boundary; verify all expected loops |
| Join | Select two touching compatible surfaces | New join; inspect update, deviation, seam continuity independently |
| Fill | Select curves forming a single closed loop | New fill; inspect boundary fit and absence of twisted geometry |
| Negative test | Select incompatible feature in copy | Error or cancelled operation; review any partial geometry |
| Approval test | Decline confirmation box | No new geometry set |
| Selection change | Change selection while approval visible | Operation rejected if changed, not silently applied |
| Save | Review document after operation | No automatic save; decide manually |

Use the same Windows login, desktop and privilege level for CATIA and Python. CATIA release, installed workbenches, license, and selected object types can affect COM operations. If methods are unavailable, record exact error, release and geometry type. The project intentionally uses pywin32 direct COM (without a second wrapper dependency).

Do not claim complete Class B/C or mold manufacturability on the basis of a successful factory call. Test curved and trimmed surfaces, multi-boundary components, offsets that self-intersect, gaps, and orientation separately.
