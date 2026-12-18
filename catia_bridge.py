"""Windows CATIA V5 Automation bridge.

No CAD operation is simulated. Every edit requires local interactive approval.
No save, deletion, arbitrary macro execution, or file/network access.
"""
from contextlib import contextmanager
from threading import RLock
from uuid import uuid4
from math import isfinite
import os
import sys

LOCK = RLock()

class CatiaError(RuntimeError):
    pass

@contextmanager
def session():
    if sys.platform != "win32":
        raise CatiaError("CATIA V5 COM requires Windows with CATIA already running.")
    try:
        import pythoncom
        import win32com.client
    except ImportError as e:
        raise CatiaError("Install pywin32 in the server's Python environment.") from e
    with LOCK:
        pythoncom.CoInitialize()
        try:
            try:
                app = win32com.client.GetActiveObject("CATIA.Application")
            except Exception as e:
                raise CatiaError("Open CATIA V5 and run this server in the same Windows user session.") from e
            try:
                doc = app.ActiveDocument
                part = doc.Part
                selection = doc.Selection
            except Exception as e:
                raise CatiaError("Activate a CATPart document, not a CATProduct or drawing.") from e
            yield app, doc, part, selection
        finally:
            pythoncom.CoUninitialize()

def safe_str(getter, fallback="unavailable"):
    try:
        return str(getter())
    except Exception:
        return fallback

def select_items(selection):
    result = []
    for i in range(1, int(selection.Count2) + 1):
        item = selection.Item2(i)
        ref = item.Reference
        result.append((ref, {
            "index": i,
            "name": safe_str(lambda: item.Value.Name),
            "type": safe_str(lambda: item.Type),
            "reference": safe_str(lambda: ref.DisplayName),
        }))
    return result

def signature(items):
    return [data for _, data in items]

def status():
    with session() as (app, doc, part, sel):
        return {"connected": True, "document": str(doc.Name),
                "part": str(part.Name),
                "selected_count": int(sel.Count2),
                "write_mode": os.getenv("SI_ENABLE_WRITES") == "1",
                "release": safe_str(lambda: app.SystemConfiguration.Release),
                "note": "CATIA connection verified; license and operations not yet tested."}

def inspect_selection():
    with session() as (_, doc, part, sel):
        return {"document": str(doc.Name), "part": str(part.Name),
                "selection": signature(select_items(sel)),
                "source": "CATIA V5 active selection"}

def geometry_tree():
    with session() as (_, doc, part, sel):
        def children(container, depth=0):
            if depth > 5:
                return []
            result = []
            for i in range(1, min(int(container.Count), 100) + 1):
                body = container.Item(i)
                shapes = body.HybridShapes
                result.append({"name": str(body.Name),
                    "feature_count": int(shapes.Count),
                    "features": [str(shapes.Item(j).Name) for j in range(1,min(int(shapes.Count),100)+1)],
                    "children": children(body.HybridBodies, depth+1)})
            return result
        return {"document": str(doc.Name),
                "geometrical_sets": children(part.HybridBodies),
                "note": "Limited to 100 objects per collection and six levels; not a topology scan."}

def confirm_on_windows(title, text):
    import ctypes
    # Yes/No, default No, topmost, foreground. Failure/cancel means no edit.
    flags = 0x4 | 0x30 | 0x100 | 0x40000 | 0x10000
    return ctypes.windll.user32.MessageBoxW(None, text, title, flags) == 6

def numeric(value, lo, hi, label):
    value = float(value)
    if not isfinite(value) or not lo <= value <= hi:
        raise CatiaError(f"{label} must be between {lo} and {hi}.")
    return value

def operation(kind, **params):
    if os.getenv("SI_ENABLE_WRITES") != "1":
        raise CatiaError("Write operations disabled. Start the server with SI_ENABLE_WRITES=1 after saving a test copy.")
    limits = {"offset": (1,1), "boundary": (1,1), "join": (2,12), "fill": (1,12)}
    if kind not in limits:
        raise CatiaError("Unknown operation.")
    if kind == "offset":
        params["distance_mm"] = numeric(params["distance_mm"], .001, 1000, "offset")
    if kind == "join":
        params["tolerance_mm"] = numeric(params["tolerance_mm"], .001, .1, "join deviation")
    with session() as (app, doc, part, sel):
        items = select_items(sel)
        lower, upper = limits[kind]
        if not lower <= len(items) <= upper:
            raise CatiaError(f"Select {lower} to {upper} appropriate element(s) in the active CATPart.")
        # Explicitly refuse ambiguous selection identifiers rather than silently executing on a changed selection.
        identifiers = signature(items)
        if any(d["reference"] == "unavailable" for d in identifiers):
            raise CatiaError("A selected feature has no readable reference. Select a feature in the tree.")
        doc_name = str(doc.Name)
        doc_path = safe_str(lambda: doc.FullName)
        prompt = ("CATPart: " + doc_name + "\nOperation: " + kind + "\nParameters: " + str(params)
                  + "\nSelected: " + "\n".join(d["name"] + " [" + d["type"] + "]" for d in identifiers)
                  + "\n\nCreates a new geometrical set and does not save. Continue only on a test copy.")
        if not confirm_on_windows("Surface Intelligence - Confirm CATIA edit", prompt):
            return {"status": "cancelled", "operation": kind, "modified": False}
        if (str(app.ActiveDocument.Name) != doc_name or safe_str(lambda: app.ActiveDocument.FullName) != doc_path
                or signature(select_items(sel)) != identifiers):
            raise CatiaError("Active document or selection changed. No edit performed.")
        label = "SI_" + kind.upper() + "_" + uuid4().hex[:8]
        created = False
        old_in_work = None
        try:
            old_in_work = part.InWorkObject
            body = part.HybridBodies.Add()
            created = True
            body.Name = label
            part.InWorkObject = body
            refs = [r for r, _ in items]
            factory = part.HybridShapeFactory
            if kind == "offset":
                feature = factory.AddNewOffset(refs[0], params["distance_mm"], params["reverse_orientation"], .01)
            elif kind == "boundary":
                feature = factory.AddNewBoundaryOfSurface(refs[0])
            elif kind == "join":
                feature = factory.AddNewJoin(refs[0], refs[1])
                for ref in refs[2:]:
                    feature.AddElement(ref)
                feature.SetConnex(True)
                feature.SetManifold(True)
                feature.SetDeviation(params["tolerance_mm"])
            else:
                feature = factory.AddNewFill()
                for ref in refs:
                    feature.AddBound(ref)
            body.AppendHybridShape(feature)
            feature.Name = label + "_Result"
            part.InWorkObject = feature
            part.UpdateObject(feature)
            try:
                up_to_date = bool(part.IsUpToDate(feature))
            except Exception:
                up_to_date = None
            return {"status": "updated" if up_to_date is True else "created_review_required",
                    "operation": kind, "document": doc_name, "geometrical_set": label,
                    "feature": str(feature.Name), "parameters": params,
                    "inputs": identifiers, "up_to_date": up_to_date,
                    "saved": False, "note": "Inspect result, orientation and geometry. Update is not DFM or Class B/C certification."}
        except Exception as e:
            raise CatiaError(f"CATIA rejected {kind}: {e}. "
                             + (f"Partial geometry may remain in {label}; inspect and undo manually." if created else "Inspect the document for any partial changes.")) from e
        finally:
            if old_in_work is not None:
                try:
                    part.InWorkObject = old_in_work
                except Exception:
                    pass
