from flask import Flask, render_template, request, jsonify, redirect, url_for
from datetime import datetime, date, timedelta
import json, os, uuid

app = Flask(__name__)

WORKSPACE  = os.path.dirname(os.path.abspath(__file__))
DATA_FILE  = os.path.join(WORKSPACE, 'certify_data.json')

# ── Equipment Type Library ────────────────────────────────────────────────────
EQUIPMENT_TYPES = {
    # LOLER 6-month — Lifting Accessories
    "web_sling": {
        "label": "Web Sling",
        "regulation": "LOLER",
        "inspection_interval_months": 6,
        "category": "Lifting Accessories",
        "checklist": [
            "Check for cuts, tears or fraying",
            "Check for chemical damage or discolouration",
            "Check ID tag is legible and WLL is marked",
            "Check stitching is intact throughout",
            "Check thimbles and end fittings for wear",
            "No knots or twists in sling"
        ]
    },
    "round_sling": {
        "label": "Round Sling",
        "regulation": "LOLER",
        "inspection_interval_months": 6,
        "category": "Lifting Accessories",
        "checklist": [
            "Check outer sleeve for damage or cuts",
            "Check colour coding matches WLL label",
            "Check ID tag is present and legible",
            "No kinks or knots present",
            "End loops are undamaged"
        ]
    },
    "chain_sling": {
        "label": "Chain Sling",
        "regulation": "LOLER",
        "inspection_interval_months": 6,
        "category": "Lifting Accessories",
        "checklist": [
            "Check each link for cracks or deformation",
            "Check hooks for deformation and wear",
            "Check safety latches operate correctly",
            "Check ID tag or plate is legible",
            "No bent or stretched links present"
        ]
    },
    "shackle": {
        "label": "Shackle",
        "regulation": "LOLER",
        "inspection_interval_months": 6,
        "category": "Lifting Accessories",
        "checklist": [
            "Check body for cracks or deformation",
            "Check pin for straightness and wear",
            "Check pin retaining method (nut/cotter pin) is secure",
            "Check WLL stamping is legible",
            "No visible damage to the bow"
        ]
    },
    "eyebolt": {
        "label": "Eyebolt",
        "regulation": "LOLER",
        "inspection_interval_months": 6,
        "category": "Lifting Accessories",
        "checklist": [
            "Check thread condition — no damage or stripping",
            "Check eye for cracks or deformation",
            "Check collar/flange if collar eyebolt",
            "WLL marking is legible"
        ]
    },
    # LOLER 6-month — Lifting Equipment
    "mewp": {
        "label": "MEWP / Cherry Picker",
        "regulation": "LOLER",
        "inspection_interval_months": 6,
        "category": "Lifting Equipment",
        "checklist": [
            "Check platform guardrails are secure",
            "Check emergency lowering system works",
            "Check controls are functional and labelled",
            "Check outriggers/stabilisers deploy and lock correctly",
            "Check tyres and wheels condition",
            "Check hydraulic hoses for leaks or damage",
            "Check SWL plate is present and legible",
            "Check emergency stop function",
            "Check battery or fuel level is adequate",
            "Visual check for structural damage to boom and platform"
        ]
    },
    "hoist": {
        "label": "Chain Hoist / Block",
        "regulation": "LOLER",
        "inspection_interval_months": 6,
        "category": "Lifting Equipment",
        "checklist": [
            "Check chain for kinks, damage or wear",
            "Check hooks and safety latches",
            "Check WLL plate is legible",
            "Check hand chain operation is smooth",
            "Check brake holds load securely"
        ]
    },
    "forklift": {
        "label": "Forklift Truck",
        "regulation": "LOLER",
        "inspection_interval_months": 6,
        "category": "Lifting Equipment",
        "checklist": [
            "Check forks for cracks, deformation or wear",
            "Check mast for damage or misalignment",
            "Check tyres condition",
            "Check service brake and parking brake",
            "Check horn is working",
            "Check overhead guard is secure",
            "Check capacity plate is present and legible",
            "Check hydraulic system for leaks",
            "Check seatbelt is functional"
        ]
    },
    "telehandler": {
        "label": "Telehandler",
        "regulation": "LOLER",
        "inspection_interval_months": 6,
        "category": "Lifting Equipment",
        "checklist": [
            "Check boom for damage or cracks",
            "Check attachments are secure and correctly rated",
            "Check tyres condition",
            "Check all controls are functional",
            "Check stabilisers deploy and lock correctly",
            "Check hydraulic hoses for leaks",
            "Check SWL/rating plate is present"
        ]
    },
    # LOLER 12-month — Lifting Equipment
    "tower_crane": {
        "label": "Tower Crane",
        "regulation": "LOLER",
        "inspection_interval_months": 12,
        "category": "Lifting Equipment",
        "checklist": [
            "Check mast, jib and counter-jib for structural damage or deformation",
            "Check all wire ropes for wear, kinks or broken strands",
            "Check hook block and safety latch",
            "Check all limit switches — hoist, derricking and slewing",
            "Check rated capacity limiter / load indicator is operational",
            "Check anti-collision system is operational (if fitted)",
            "Check anemometer / wind speed indicator is reading correctly",
            "Check all tower bolts and pins are secure",
            "Check slewing ring for damage or unusual noise",
            "Check operator cab controls are functional and labelled",
            "Check radius and load chart is in cab and legible",
            "Check emergency stop functions correctly"
        ]
    },
    "construction_hoist": {
        "label": "Construction Hoist / Personnel Hoist",
        "regulation": "LOLER",
        "inspection_interval_months": 6,
        "category": "Lifting Equipment",
        "checklist": [
            "Check cage/platform structure for damage or deformation",
            "Check safety gear and overspeed governor",
            "Check gate and door interlocks operate correctly on all levels",
            "Check top and bottom limit switches",
            "Check guide rails and rack for damage or wear",
            "Check emergency stop functions correctly",
            "Check landing gates at each level are secure and interlocked",
            "Check drive unit and brakes",
            "Check SWL and maximum persons sign is displayed in cage",
            "Check safety device certificate is current and in date"
        ]
    },
    "mast_climber": {
        "label": "Mast Climbing Work Platform (MCWP)",
        "regulation": "LOLER",
        "inspection_interval_months": 6,
        "category": "Lifting Equipment",
        "checklist": [
            "Check mast sections for damage or deformation",
            "Check platform structure and guardrails are secure",
            "Check all bolts and pins securing mast sections",
            "Check drive pinions and rack for wear or damage",
            "Check safety brakes and overspeed device",
            "Check all limit switches — top, bottom and tilt",
            "Check electrical supply connections and controls",
            "Check emergency stop functions correctly",
            "Check outriggers and anchoring to structure are secure",
            "Check SWL and maximum persons sign is displayed",
            "Check wind speed indicator is reading correctly (if fitted)"
        ]
    },
    "crane_mobile": {
        "label": "Mobile Crane",
        "regulation": "LOLER",
        "inspection_interval_months": 12,
        "category": "Lifting Equipment",
        "checklist": [
            "Check structural members for cracks or deformation",
            "Check all wire rope for wear, kinks or broken strands",
            "Check pulleys and sheaves for wear",
            "Check all hooks and safety latches",
            "Check braking systems",
            "Check radius/load chart is in cab and legible",
            "Check outriggers and stabilisers"
        ]
    },
    "overhead_crane": {
        "label": "Overhead / Gantry Crane",
        "regulation": "LOLER",
        "inspection_interval_months": 12,
        "category": "Lifting Equipment",
        "checklist": [
            "Check runway rails and end stops",
            "Check bridge structure for damage",
            "Check wire rope or chain condition",
            "Check hoist mechanism",
            "Check limit switches operate correctly",
            "Check SWL marking is clear and legible"
        ]
    },
    "compressor": {
        "label": "Air Compressor",
        "regulation": "PUWER",
        "inspection_interval_months": 12,
        "category": "Work Equipment",
        "checklist": [
            "Check oil level",
            "Check air filter condition",
            "Check safety relief valve",
            "Check pressure gauge reads correctly",
            "Check all hoses and fittings for leaks or damage",
            "Check drain valve is operational"
        ]
    },
    "excavator": {
        "label": "Excavator / 360",
        "regulation": "PUWER",
        "inspection_interval_months": 12,
        "category": "Work Equipment",
        "checklist": [
            "Check engine oil, hydraulic oil and coolant levels",
            "Check tracks or tyres for wear and damage",
            "Check bucket, arm and boom for cracks",
            "Check cab ROPS/FOPS protection is intact",
            "Check all controls and levers are functional",
            "Check horn and lights are working",
            "Check fire extinguisher is present and in date",
            "Check seatbelt is functional"
        ]
    },
    "dumper": {
        "label": "Dumper / Site Dumper",
        "regulation": "PUWER",
        "inspection_interval_months": 12,
        "category": "Work Equipment",
        "checklist": [
            "Check oil and water levels",
            "Check tyres condition and pressure",
            "Check service brake and handbrake",
            "Check skip tipping mechanism",
            "Check lights and horn",
            "Check seatbelt is functional",
            "Check skip retaining pin"
        ]
    },
    "lighting_tower": {
        "label": "Lighting Tower",
        "regulation": "PUWER",
        "inspection_interval_months": 12,
        "category": "Work Equipment",
        "checklist": [
            "Check fuel level and inspect for leaks",
            "Check engine oil level",
            "Check mast raise and lower operation",
            "Check all lamp heads are secure",
            "Check cable condition — no damage or bare conductors",
            "Check earthing point is secure",
            "Check emergency stop functions correctly"
        ]
    },
    "bess": {
        "label": "BESS / Battery Energy Storage System",
        "regulation": "PUWER",
        "inspection_interval_months": 12,
        "category": "Work Equipment",
        "checklist": [
            "Check housing and enclosure for damage",
            "Check all cable connections are secure and undamaged",
            "Check display/BMS shows no fault or alarm codes",
            "Check cooling vents are clear of obstruction",
            "Check isolation switch is accessible and functional",
            "Check earthing continuity"
        ]
    }
}

# ── Data helpers ──────────────────────────────────────────────────────────────
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            return json.load(f)
    return {"assets": [], "sessions": [], "inspections": [], "check_templates": []}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def new_id():
    return str(uuid.uuid4())

def now_iso():
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

def today_str():
    return date.today().isoformat()

def days_until(date_str):
    try:
        d = date.fromisoformat(date_str)
        return (d - date.today()).days
    except Exception:
        return None

def relative_time(dt_str):
    if not dt_str:
        return "Never"
    try:
        dt = datetime.fromisoformat(dt_str)
        diff = datetime.now() - dt
        s = int(diff.total_seconds())
        if s < 60:
            return "Just now"
        elif s < 3600:
            return f"{s // 60}m ago"
        elif s < 86400:
            return f"{s // 3600}h ago"
        elif s < 86400 * 2:
            return "Yesterday"
        else:
            return f"{s // 86400}d ago"
    except Exception:
        return dt_str

def calc_runtime(asset_id, sessions):
    """Calculate total runtime hours for an asset from completed sessions."""
    total_seconds = 0
    month_seconds = 0
    now = datetime.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    for s in sessions:
        if s["asset_id"] != asset_id:
            continue
        if s["status"] not in ("completed", "active"):
            continue
        try:
            start = datetime.fromisoformat(s["start_time"])
            end = datetime.fromisoformat(s["end_time"]) if s.get("end_time") else now
            diff = max(0, (end - start).total_seconds())
            total_seconds += diff
            if start >= month_start:
                month_seconds += diff
        except Exception:
            continue

    return {
        "total_hours": round(total_seconds / 3600, 1),
        "month_hours": round(month_seconds / 3600, 1),
        "total_sessions": sum(1 for s in sessions if s["asset_id"] == asset_id and s["status"] in ("completed", "active", "flagged"))
    }

def compute_status(asset):
    """Recompute overdue status based on today's date."""
    data = load_data()
    # Check if there's an active session
    active = next((s for s in data["sessions"]
                   if s["asset_id"] == asset["id"] and s["status"] == "active"), None)
    if active:
        return "active"
    if asset.get("status") == "flagged":
        return "flagged"
    due = asset.get("next_inspection_due")
    if due and days_until(due) is not None and days_until(due) < 0:
        return "overdue"
    return asset.get("status", "clear")

# ── Routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def dashboard():
    data = load_data()
    assets = data["assets"]
    sessions = data["sessions"]

    # Enrich assets with computed status + helpers
    enriched = []
    for a in assets:
        a = dict(a)
        a["computed_status"] = compute_status(a)
        a["last_check_rel"] = relative_time(a.get("last_check"))
        days = days_until(a.get("next_inspection_due"))
        a["days_until_inspection"] = days
        a["type_info"] = EQUIPMENT_TYPES.get(a["type"], {})
        # Active session operator
        active_sess = next((s for s in sessions
                            if s["asset_id"] == a["id"] and s["status"] == "active"), None)
        a["active_operator"] = active_sess["operator_name"] if active_sess else None
        a["runtime"] = calc_runtime(a["id"], sessions)
        enriched.append(a)

    # Stats
    total = len(enriched)
    active_count = sum(1 for a in enriched if a["computed_status"] == "active")
    flagged_count = sum(1 for a in enriched if a["computed_status"] == "flagged")
    due_count = sum(1 for a in enriched
                    if a.get("days_until_inspection") is not None
                    and 0 <= a["days_until_inspection"] <= 30)

    return render_template("dashboard.html",
                           assets=enriched,
                           total=total,
                           active_count=active_count,
                           flagged_count=flagged_count,
                           due_count=due_count,
                           equipment_types=EQUIPMENT_TYPES)

@app.route("/asset/new", methods=["GET", "POST"])
def asset_new():
    if request.method == "POST":
        data = load_data()
        eq_type = request.form.get("type", "generator")
        eq_info = EQUIPMENT_TYPES.get(eq_type, {})
        interval = eq_info.get("inspection_interval_months", 12)
        last_exam = request.form.get("last_exam_date") or None
        if last_exam:
            try:
                exam_dt = date.fromisoformat(last_exam)
                next_due = (exam_dt + timedelta(days=interval * 30)).isoformat()
            except Exception:
                next_due = None
        else:
            next_due = None

        asset = {
            "id": new_id(),
            "name": request.form.get("name", "New Asset"),
            "type": eq_type,
            "serial": request.form.get("serial", ""),
            "manufacturer": request.form.get("manufacturer", ""),
            "year": request.form.get("year", ""),
            "site": request.form.get("site", ""),
            "status": "clear",
            "last_check": None,
            "last_check_operator": None,
            "next_inspection_due": next_due,
            "inspection_interval_months": interval,
            "regulation": eq_info.get("regulation", "PUWER"),
            "created_at": now_iso()
        }
        data["assets"].append(asset)
        save_data(data)
        return redirect(url_for("dashboard"))

    return render_template("asset_new.html", equipment_types=EQUIPMENT_TYPES)

@app.route("/asset/<asset_id>")
def asset_detail(asset_id):
    data = load_data()
    asset = next((a for a in data["assets"] if a["id"] == asset_id), None)
    if not asset:
        return "Asset not found", 404

    asset = dict(asset)
    asset["computed_status"] = compute_status(asset)
    asset["type_info"] = EQUIPMENT_TYPES.get(asset["type"], {})
    days = days_until(asset.get("next_inspection_due"))
    asset["days_until_inspection"] = days

    sessions = [s for s in data["sessions"] if s["asset_id"] == asset_id]
    sessions.sort(key=lambda s: s.get("start_time", ""), reverse=True)
    active_session = next((s for s in sessions if s["status"] == "active"), None)
    runtime = calc_runtime(asset_id, sessions)

    inspections = [i for i in data["inspections"] if i["asset_id"] == asset_id]
    inspections.sort(key=lambda i: i.get("examination_date", ""), reverse=True)

    return render_template("asset.html",
                           asset=asset,
                           sessions=sessions,
                           active_session=active_session,
                           inspections=inspections,
                           runtime=runtime,
                           equipment_types=EQUIPMENT_TYPES)

@app.route("/asset/<asset_id>/delete", methods=["POST"])
def asset_delete(asset_id):
    data = load_data()
    data["assets"] = [a for a in data["assets"] if a["id"] != asset_id]
    save_data(data)
    return redirect(url_for("dashboard"))

@app.route("/check/<asset_id>")
def check_page(asset_id):
    data = load_data()
    asset = next((a for a in data["assets"] if a["id"] == asset_id), None)
    if not asset:
        return "Asset not found", 404

    asset = dict(asset)
    eq_info = EQUIPMENT_TYPES.get(asset["type"], {})
    asset["type_info"] = eq_info
    days = days_until(asset.get("next_inspection_due"))
    asset["days_until_inspection"] = days
    asset["inspection_overdue"] = days is not None and days < 0

    active_session = next((s for s in data["sessions"]
                           if s["asset_id"] == asset_id and s["status"] == "active"), None)

    checklist = eq_info.get("checklist", [])

    return render_template("check.html",
                           asset=asset,
                           checklist=checklist,
                           active_session=active_session)

@app.route("/check/<asset_id>/start", methods=["POST"])
def check_start(asset_id):
    data = load_data()
    asset = next((a for a in data["assets"] if a["id"] == asset_id), None)
    if not asset:
        return jsonify({"error": "Asset not found"}), 404

    eq_info = EQUIPMENT_TYPES.get(asset["type"], {})
    checklist = eq_info.get("checklist", [])
    operator = request.form.get("operator_name", "").strip()

    results = []
    flagged = []
    all_passed = True
    for i, item in enumerate(checklist):
        result = request.form.get(f"check_{i}", "fail")
        passed = result == "pass"
        if not passed:
            all_passed = False
            flagged.append(item)
        results.append({"item": item, "passed": passed})

    session_id = new_id()
    session = {
        "id": session_id,
        "asset_id": asset_id,
        "operator_name": operator,
        "start_time": now_iso(),
        "end_time": None,
        "pre_check_results": results,
        "flagged_items": flagged,
        "status": "active" if all_passed else "flagged"
    }
    data["sessions"].append(session)

    # Update asset status
    for a in data["assets"]:
        if a["id"] == asset_id:
            a["last_check"] = now_iso()
            a["last_check_operator"] = operator
            if all_passed:
                a["status"] = "active"
            else:
                a["status"] = "flagged"
                a["flagged_items"] = flagged
            break

    save_data(data)

    if all_passed:
        return jsonify({"success": True, "session_id": session_id, "status": "active"})
    else:
        return jsonify({"success": True, "session_id": session_id, "status": "flagged", "flagged_items": flagged})

@app.route("/session/<session_id>/end", methods=["POST"])
def session_end(session_id):
    data = load_data()
    session = next((s for s in data["sessions"] if s["id"] == session_id), None)
    if not session:
        return "Session not found", 404

    session["end_time"] = now_iso()
    session["status"] = "completed"

    # Update asset status to clear
    for a in data["assets"]:
        if a["id"] == session["asset_id"]:
            a["status"] = "clear"
            break

    save_data(data)
    return redirect(url_for("asset_detail", asset_id=session["asset_id"]))

@app.route("/asset/<asset_id>/inspection", methods=["POST"])
def log_inspection(asset_id):
    data = load_data()
    asset = next((a for a in data["assets"] if a["id"] == asset_id), None)
    if not asset:
        return "Asset not found", 404

    exam_date = request.form.get("examination_date", today_str())
    next_due = request.form.get("next_due", "")
    passed = request.form.get("passed", "true") == "true"

    inspection = {
        "id": new_id(),
        "asset_id": asset_id,
        "examiner": request.form.get("examiner", ""),
        "examination_date": exam_date,
        "next_due": next_due,
        "cert_ref": request.form.get("cert_ref", ""),
        "notes": request.form.get("notes", ""),
        "passed": passed,
        "type": asset.get("regulation", "LOLER")
    }
    data["inspections"].append(inspection)

    # Update asset next_inspection_due
    for a in data["assets"]:
        if a["id"] == asset_id:
            if next_due:
                a["next_inspection_due"] = next_due
            if passed and a["status"] == "overdue":
                a["status"] = "clear"
            break

    save_data(data)
    return redirect(url_for("asset_detail", asset_id=asset_id))

# ── API ───────────────────────────────────────────────────────────────────────
@app.route("/api/assets")
def api_assets():
    data = load_data()
    return jsonify(data["assets"])

@app.route("/api/templates")
def api_templates():
    templates = [
        {"type": k, **v} for k, v in EQUIPMENT_TYPES.items()
    ]
    return jsonify(templates)

if __name__ == "__main__":
    app.run(debug=True, port=5003, host="0.0.0.0")
