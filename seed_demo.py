"""
Certify Demo Site Seeder
Adds: 2x Tower Cranes (Select Plant Hire), 3x Passenger Hoists (RECO),
      1x Goods Hoist (RECO), 20x Mast Climbers (BFT), 50x Lifting Accessories (mixed)
Run on VPS: python3 /var/www/certify/seed_demo.py
"""
import json, os, uuid
from datetime import date, timedelta

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "certify_data.json")

def load():
    with open(DATA_FILE) as f:
        return json.load(f)

def save(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def new_id():
    return str(uuid.uuid4())

def past(days):
    return (date.today() - timedelta(days=days)).isoformat()

def future(days):
    return (date.today() + timedelta(days=days)).isoformat()

def next_due(last_exam_iso, months):
    d = date.fromisoformat(last_exam_iso)
    return (d + timedelta(days=months * 30)).isoformat()

SITE = "Southbank Riverside Development, SE1"

data = load()

# ── Ensure hire companies exist ───────────────────────────────────────────────
hc_map = {h["name"]: h["id"] for h in data.get("hire_companies", [])}

def ensure_hc(name, contact, email, phone):
    if name not in hc_map:
        hc = {
            "id": new_id(),
            "name": name,
            "maintenance_contact": contact,
            "maintenance_email": email,
            "maintenance_phone": phone,
            "created_at": "2026-01-15T09:00:00"
        }
        data.setdefault("hire_companies", []).append(hc)
        hc_map[name] = hc["id"]
        print(f"  + Hire company: {name}")
    else:
        print(f"  ✓ Hire company exists: {name}")
    return hc_map[name]

bft_id    = ensure_hc("BFT Mastclimbing",  "Dave Rawlings",  "dave.rawlings@bftmastclimbing.com",  "01525 853575")
reco_id   = ensure_hc("RECO",              "Sarah Mitchell", "s.mitchell@reco.co.uk",              "0161 764 4433")
select_id = ensure_hc("Select Plant Hire", "James O'Brien",  "jobrien@selectplanthire.co.uk",      "0800 121 4424")

# ── Helper to add asset ───────────────────────────────────────────────────────
def asset(name, eq_type, serial, manufacturer, year, hire_company_id,
          status="clear", last_exam=None, exam_interval=12,
          flagged_items=None, last_check=None, last_op=None):
    nd = next_due(last_exam, exam_interval) if last_exam else None
    a = {
        "id": new_id(),
        "name": name,
        "type": eq_type,
        "serial": serial,
        "manufacturer": manufacturer,
        "year": str(year),
        "site": SITE,
        "hire_company_id": hire_company_id,
        "status": status,
        "last_check": last_check or (past(1) + "T07:15:00" if status in ("active","flagged") else None),
        "last_check_operator": last_op,
        "next_inspection_due": nd,
        "inspection_interval_months": exam_interval,
        "regulation": "LOLER",
        "flagged_items": flagged_items or [],
        "created_at": "2026-01-20T08:00:00"
    }
    data.setdefault("assets", []).append(a)
    return a

print("\n── Tower Cranes (Select Plant Hire) ──────────────────")
asset("Tower Crane TC-01",  "tower_crane", "SPH-TC-001", "Liebherr", 2019, select_id,
      status="active", last_exam=past(60), exam_interval=12,
      last_op="Mike Doolan")
asset("Tower Crane TC-02",  "tower_crane", "SPH-TC-002", "Potain",   2021, select_id,
      status="clear",  last_exam=past(90), exam_interval=12)

print("\n── Passenger Hoists (RECO) ───────────────────────────")
asset("Passenger Hoist North",  "construction_hoist", "RECO-PH-009", "Alimak", 2020, reco_id,
      status="active", last_exam=past(45), exam_interval=6, last_op="Lewis Khan")
asset("Passenger Hoist South",  "construction_hoist", "RECO-PH-014", "Alimak", 2019, reco_id,
      status="clear",  last_exam=past(120), exam_interval=6)
asset("Passenger Hoist Central","construction_hoist", "RECO-PH-022", "Pega",   2022, reco_id,
      status="overdue",last_exam=past(210), exam_interval=6)

print("\n── Goods Hoist (RECO) ────────────────────────────────")
asset("Goods Hoist GH-01", "construction_hoist", "RECO-GH-007", "Geda", 2018, reco_id,
      status="clear", last_exam=past(30), exam_interval=6)

print("\n── Mast Climbers (BFT) ───────────────────────────────")
mc_configs = [
    # (suffix, status, last_exam_days_ago, flagged_items)
    ("MC-01",  "active",   30,  None),
    ("MC-02",  "active",   28,  None),
    ("MC-03",  "active",   30,  None),
    ("MC-04",  "active",   30,  None),
    ("MC-05",  "clear",    35,  None),
    ("MC-06",  "clear",    40,  None),
    ("MC-07",  "clear",    30,  None),
    ("MC-08",  "active",   30,  None),
    ("MC-09",  "clear",    50,  None),
    ("MC-10",  "active",   28,  None),
    ("MC-11",  "flagged",  2,   ["Check the motor brake for any visual signs of burning or wear — look for carbon or burning residue around motor covers"]),
    ("MC-12",  "clear",    33,  None),
    ("MC-13",  "active",   30,  None),
    ("MC-14",  "overdue",  200, None),
    ("MC-15",  "clear",    40,  None),
    ("MC-16",  "active",   29,  None),
    ("MC-17",  "flagged",  1,   ["Check that the safety device is clean and free from debris, and is clear to operate",
                                  "Check the drive unit gearboxes and seals are free of oil leaks"]),
    ("MC-18",  "clear",    45,  None),
    ("MC-19",  "active",   30,  None),
    ("MC-20",  "overdue",  195, None),
]
for sfx, st, exam_days, fi in mc_configs:
    le = past(exam_days)
    a = asset(f"Mast Climber {sfx}", "mast_climber",
              f"BFT-{sfx}-2024", "BFT Mastclimbing", 2024, bft_id,
              status=st, last_exam=le, exam_interval=6,
              flagged_items=fi,
              last_op="Site Operative" if st in ("active","flagged") else None)
print(f"  + 20 mast climbers added")

print("\n── Lifting Accessories (50 mixed) ────────────────────")

# All four hire companies represented in lifting accessories
# Some items expired, some flagged, some clear

accessory_defs = []

# Web Slings x10 — mix of hire companies and statuses
ws_configs = [
    ("WS-001", "clear",   past(20),  None,   "clear"),
    ("WS-002", "clear",   past(45),  None,   "clear"),
    ("WS-003", "overdue", past(200), None,   "overdue"),   # exam 200 days ago, 6mo = 180 days → overdue
    ("WS-004", "flagged", past(5),   ["Check for cuts, tears or fraying", "Check stitching is intact throughout"], "flagged"),
    ("WS-005", "clear",   past(60),  None,   "clear"),
    ("WS-006", "overdue", past(185), None,   "overdue"),
    ("WS-007", "clear",   past(10),  None,   "clear"),
    ("WS-008", "clear",   past(90),  None,   "clear"),
    ("WS-009", "flagged", past(3),   ["Check ID tag is legible and WLL is marked"], "flagged"),
    ("WS-010", "clear",   past(30),  None,   "clear"),
]
hc_cycle = [bft_id, reco_id, select_id, bft_id, reco_id, bft_id, select_id, reco_id, bft_id, select_id]
for i, (ser, st, le, fi, _) in enumerate(ws_configs):
    asset(f"Web Sling {ser}", "web_sling", ser, "SpanSet", 2023,
          hc_cycle[i], status=st, last_exam=le, exam_interval=6, flagged_items=fi)

# Round Slings x10
rs_configs = [
    ("RS-001", "clear",   past(30),  None),
    ("RS-002", "clear",   past(60),  None),
    ("RS-003", "overdue", past(190), None),
    ("RS-004", "clear",   past(15),  None),
    ("RS-005", "flagged", past(2),   ["Check outer sleeve for damage or cuts"]),
    ("RS-006", "clear",   past(50),  None),
    ("RS-007", "overdue", past(200), None),
    ("RS-008", "clear",   past(80),  None),
    ("RS-009", "clear",   past(25),  None),
    ("RS-010", "flagged", past(4),   ["Check colour coding matches WLL label", "No kinks or knots present"]),
]
for i, (ser, st, le, fi) in enumerate(rs_configs):
    asset(f"Round Sling {ser}", "round_sling", ser, "Certex", 2022,
          hc_cycle[i], status=st, last_exam=le, exam_interval=6, flagged_items=fi or [])

# Chain Slings x10
cs_configs = [
    ("CS-001", "clear",   past(20),  None),
    ("CS-002", "overdue", past(195), None),
    ("CS-003", "clear",   past(40),  None),
    ("CS-004", "clear",   past(70),  None),
    ("CS-005", "flagged", past(1),   ["Check hooks for deformation and wear", "Check safety latches operate correctly"]),
    ("CS-006", "clear",   past(55),  None),
    ("CS-007", "clear",   past(30),  None),
    ("CS-008", "overdue", past(210), None),
    ("CS-009", "clear",   past(90),  None),
    ("CS-010", "clear",   past(15),  None),
]
for i, (ser, st, le, fi) in enumerate(cs_configs):
    asset(f"Chain Sling {ser}", "chain_sling", ser, "Pfeifer", 2021,
          hc_cycle[i], status=st, last_exam=le, exam_interval=6, flagged_items=fi or [])

# Shackles x10
sh_configs = [
    ("SH-001", "clear",   past(10),  None),
    ("SH-002", "clear",   past(40),  None),
    ("SH-003", "flagged", past(3),   ["Check pin for straightness and wear", "No visible damage to the bow"]),
    ("SH-004", "clear",   past(60),  None),
    ("SH-005", "overdue", past(192), None),
    ("SH-006", "clear",   past(20),  None),
    ("SH-007", "clear",   past(80),  None),
    ("SH-008", "clear",   past(45),  None),
    ("SH-009", "overdue", past(200), None),
    ("SH-010", "flagged", past(6),   ["Check WLL stamping is legible"]),
]
for i, (ser, st, le, fi) in enumerate(sh_configs):
    asset(f"Shackle {ser}", "shackle", ser, "Crosby", 2022,
          hc_cycle[i], status=st, last_exam=le, exam_interval=6, flagged_items=fi or [])

# Eyebolts x10
eb_configs = [
    ("EB-001", "clear",   past(30),  None),
    ("EB-002", "overdue", past(188), None),
    ("EB-003", "clear",   past(15),  None),
    ("EB-004", "clear",   past(55),  None),
    ("EB-005", "flagged", past(2),   ["Check thread condition — no damage or stripping"]),
    ("EB-006", "clear",   past(70),  None),
    ("EB-007", "clear",   past(25),  None),
    ("EB-008", "overdue", past(200), None),
    ("EB-009", "clear",   past(40),  None),
    ("EB-010", "clear",   past(50),  None),
]
for i, (ser, st, le, fi) in enumerate(eb_configs):
    asset(f"Eyebolt {ser}", "eyebolt", ser, "RUD", 2023,
          hc_cycle[i], status=st, last_exam=le, exam_interval=6, flagged_items=fi or [])

save(data)

# Summary
total_assets = len(data["assets"])
statuses = {}
for a in data["assets"]:
    s = a["status"]
    statuses[s] = statuses.get(s, 0) + 1

print(f"\n✅ Done. Total assets: {total_assets}")
print(f"   Status breakdown: {statuses}")
print(f"   Hire companies: {len(data['hire_companies'])}")
