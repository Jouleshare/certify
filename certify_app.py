from flask import Flask, render_template, request, jsonify, redirect, url_for, send_file
from datetime import datetime, date, timedelta
from urllib.parse import quote, unquote
import json, os, uuid, smtplib, base64, io, zipfile, re, threading
import qrcode
from PIL import Image, ImageDraw, ImageFont
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 20 * 1024 * 1024  # 20MB max upload

WORKSPACE  = os.path.dirname(os.path.abspath(__file__))
DATA_FILE  = os.path.join(WORKSPACE, 'certify_data.json')

# ── Email config ─────────────────────────────────────────────────────────────
SMTP_USER = "jarvisbothub@gmail.com"
SMTP_PASS = "aboz kyqc zogc bcjo"

def send_fault_email(to_email, contact_name, asset, flagged_items, operator, site):
    """Send fault notification email to hire company maintenance contact."""
    try:
        asset_name = asset.get("name", "Unknown Asset")
        serial = asset.get("serial", "—")
        timestamp = datetime.now().strftime("%d %b %Y at %H:%M")
        items_html = "".join(f"<li style='color:#f87171;padding:4px 0;'>{item}</li>" for item in flagged_items)

        html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"></head>
<body style="background:#0f172a;font-family:Inter,Arial,sans-serif;margin:0;padding:24px;">
<div style="max-width:580px;margin:0 auto;background:#1e293b;border-radius:12px;overflow:hidden;border:1px solid rgba(255,255,255,0.1);">
  <div style="background:#0f172a;padding:20px 28px;border-bottom:3px solid #f87171;">
    <span style="font-size:20px;font-weight:800;color:#fff;">Certify<span style="color:#38bdf8;">.</span></span>
    <span style="font-size:11px;color:#f87171;margin-left:10px;text-transform:uppercase;letter-spacing:1px;">⚠ Fault Reported</span>
  </div>
  <div style="padding:28px;">
    <p style="color:#e2e8f0;font-size:15px;margin:0 0 18px;">Hi {contact_name},</p>
    <p style="color:#e2e8f0;font-size:15px;margin:0 0 18px;">A pre-use inspection fault has been reported on one of your units. Please review and arrange maintenance.</p>
    <div style="background:#0f172a;border-radius:10px;padding:20px;margin:0 0 20px;border-left:4px solid #f87171;">
      <p style="color:#94a3b8;font-size:11px;text-transform:uppercase;letter-spacing:0.8px;margin:0 0 4px;">Asset</p>
      <p style="color:#fff;font-size:18px;font-weight:700;margin:0 0 4px;">{asset_name}</p>
      <p style="color:#64748b;font-size:13px;margin:0 0 14px;">Serial: {serial}</p>
      <p style="color:#94a3b8;font-size:11px;text-transform:uppercase;letter-spacing:0.8px;margin:0 0 4px;">Site</p>
      <p style="color:#e2e8f0;font-size:14px;margin:0 0 14px;">{site}</p>
      <p style="color:#94a3b8;font-size:11px;text-transform:uppercase;letter-spacing:0.8px;margin:0 0 4px;">Reported By</p>
      <p style="color:#e2e8f0;font-size:14px;margin:0 0 14px;">{operator} · {timestamp}</p>
      <p style="color:#94a3b8;font-size:11px;text-transform:uppercase;letter-spacing:0.8px;margin:0 0 8px;">Failed Checks</p>
      <ul style="margin:0;padding-left:16px;">{items_html}</ul>
    </div>
    <p style="color:#94a3b8;font-size:13px;">The asset has been automatically flagged as <strong style="color:#f87171;">Do Not Use</strong> until the fault is cleared.</p>
  </div>
  <div style="background:#0f172a;padding:14px 28px;border-top:1px solid rgba(255,255,255,0.07);">
    <p style="color:#475569;font-size:12px;margin:0;">Certify. — Plant Inspection & Compliance · getjoule.co.uk</p>
  </div>
</div>
</body></html>"""

        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"⚠ Fault Reported — {asset_name} ({serial})"
        msg["From"] = f"Certify. <{SMTP_USER}>"
        msg["To"] = to_email
        msg.attach(MIMEText(html, "html"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=6) as server:
            server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"Email error: {e}")
        return False


def send_fault_email_async(*args, **kwargs):
    """Fire fault email in a daemon thread — response never waits for SMTP."""
    t = threading.Thread(target=send_fault_email, args=args, kwargs=kwargs, daemon=True)
    t.start()

# ── Equipment Type Library ────────────────────────────────────────────────────
EQUIPMENT_TYPES = {
    # LOLER 6-month — Lifting Accessories
    "web_sling": {
        "label": "Web Sling",
        "regulation": "LOLER",
        "inspection_interval_months": 6,
        "category": "Lifting Accessories",
        "disposable": True,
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
        "disposable": True,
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
        "disposable": False,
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
        "disposable": False,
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
        "disposable": False,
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
        ],
        "weekly_checklist": [
            "Check all mast flange bolts and climbing frame pins are fully torqued and secure",
            "Check jib and counter-jib chord members and lacings for cracks or deformation",
            "Check slewing ring gear teeth and bearing for wear, pitting or unusual play",
            "Check all wire ropes along full length for broken wires, kinks or corrosion",
            "Check all sheaves and pulleys for wear and correct rope seating",
            "Check hook block, swivel and safety latch for wear and freedom of movement",
            "Check hoist drum and rope anchorage",
            "Check all electrical connections, control panel and cab instruments",
            "Check lubrication of slewing ring, wire ropes and all grease points",
            "Check anchorage and tie-in frames to structure are secure and undamaged",
            "Confirm weekly inspection record is signed and filed"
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
        ],
        "weekly_checklist": [
            "Check rack sections along full height for wear, damage or contamination",
            "Check guide shoes and rollers on cage for wear and correct clearance",
            "Check mast section joints and tie brackets to structure are secure",
            "Check safety gear — carry out weekly function test per manufacturer instructions",
            "Check buffer springs or hydraulic buffers at base of travel",
            "Check brake pads and brake mechanism for wear",
            "Check all electrical cables, connections and earthing",
            "Check lubrication of rack, pinion and all designated grease points",
            "Check landing gate hinges, latches and interlocks at every level",
            "Confirm weekly inspection record is signed and filed"
        ]
    },
    "mast_climber": {
        "label": "Mast Climbing Work Platform (MCWP)",
        "regulation": "LOLER",
        "inspection_interval_months": 6,
        "category": "Lifting Equipment",
        "weekly_checklist": [
            "Drive platform to top of mast and check for any unusual noises, vibrations or behaviour",
            "Check each tie assembly's condition and possible movement during travel",
            "Check rack and pinions work well and are well lubricated",
            "Check the condition of all bolt and tie bolt fixings, including any goal post tie arrangements",
            "Carry out an operational check — confirm platform stops promptly, level and without slipping when directional control is released",
            "Check the condition and connections of the chassis, decks, mast sections, drive unit and platform modules for damage",
            "Check the motor brake for any visual signs of burning or wear — look for carbon or burning residue around motor covers",
            "Check that the safety device is clean and free from debris, and is clear to operate",
            "Check that the drive unit gearboxes and seals are free of oil leaks",
            "Confirm equipment is installed correctly and safe to operate"
        ],
        "checklist": [
            "Check brake levers are on machine (2 for twin mast, 1 for single) — drive up to first tie and function test emergency brake release",
            "Check platform and all associated equipment has not been tampered with since last operation — pay particular attention after weekends or holiday periods",
            "Check mast sections and ties are sound and secure — pay particular attention after severe weather conditions",
            "Check goal post tie systems are sound and secure and confirm no unauthorised alterations have been made (if applicable)",
            "Ensure no obstacles are present within the operating pathway or likely to cause hindrance during operation",
            "Check all handrails and guards are in position and secure — complete any adjustments or replacements before operating",
            "Check the area below the platform is suitably fenced off",
            "Clear the platform of all unwanted debris and materials",
            "Ensure all instruction notices including the maximum safe working load sign are in position and legible",
            "Check trailing power cable is undamaged, properly uncoiled and routed to the platform safely — confirm it is looped onto the handrail",
            "Carry out directional check — with main switch on, confirm up/down direction of travel is correct",
            "Carry out operational check — confirm platform stops promptly, level and without slipping when directional control is released",
            "Check condition and operation of all electrical limit switches and their functions, including the levelling system if twin mast platform",
            "Check condition of base frame buffers and the area beneath the base frame including base frame packing",
            "Confirm equipment is installed correctly and is safe to operate"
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
    return {"hire_companies": [], "assets": [], "sessions": [], "inspections": [], "check_templates": []}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def new_id():
    return str(uuid.uuid4())

def now_iso():
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

def today_str():
    return date.today().isoformat()

LIFTING_ACCESSORY_TYPES = {"web_sling", "round_sling", "chain_sling", "shackle", "eyebolt"}

def current_iso_week():
    """Return current ISO year-week string, e.g. '2026-W10'."""
    iso = date.today().isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"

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
    # Off-site statuses take priority — don't recompute
    if asset.get("status") in ("off_hired", "disposed"):
        return asset["status"]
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

# ── QR Code generation ────────────────────────────────────────────────────────
def _get_font(size, bold=False):
    paths = (
        [
            "/System/Library/Fonts/Helvetica.ttc",
            "/Library/Fonts/Arial Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ] if bold else [
            "/System/Library/Fonts/Helvetica.ttc",
            "/Library/Fonts/Arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def generate_qr_card(asset):
    W, H = 600, 800
    TEAL   = (56, 189, 248)
    DARK   = (15, 23, 42)
    GREY   = (100, 116, 139)
    WHITE  = (255, 255, 255)

    img  = Image.new("RGB", (W, H), WHITE)
    draw = ImageDraw.Draw(img)

    # Teal accent strip at top
    draw.rectangle([0, 0, W, 5], fill=TEAL)

    font_name   = _get_font(30, bold=True)
    font_type   = _get_font(17)
    font_serial = _get_font(20)
    font_url    = _get_font(14)
    font_logo   = _get_font(13, bold=True)

    y = 46

    # Asset name (centered, truncate if needed)
    name = asset.get("name", "Asset")
    if len(name) > 30:
        name = name[:28] + "…"
    bbox = draw.textbbox((0, 0), name, font=font_name)
    draw.text(((W - (bbox[2] - bbox[0])) // 2, y), name, fill=DARK, font=font_name)
    y += (bbox[3] - bbox[1]) + 10

    # Equipment type (centered, grey)
    eq_info  = EQUIPMENT_TYPES.get(asset.get("type", ""), {})
    eq_label = eq_info.get("label", asset.get("type", "").replace("_", " ").title())
    bbox = draw.textbbox((0, 0), eq_label, font=font_type)
    draw.text(((W - (bbox[2] - bbox[0])) // 2, y), eq_label, fill=GREY, font=font_type)
    y += (bbox[3] - bbox[1]) + 22

    # QR code (400×400, centered)
    qr_url = f"https://certify.getjoule.co.uk/check/{asset['id']}"
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=2,
    )
    qr.add_data(qr_url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    resample = Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS
    qr_img = qr_img.resize((400, 400), resample)

    qr_x, qr_y = (W - 400) // 2, y
    img.paste(qr_img, (qr_x, qr_y))

    # Teal circle + white tick overlay in centre of QR
    cx = qr_x + 200
    cy = qr_y + 200
    # White outer ring (separates badge from QR dots)
    draw.ellipse([cx - 44, cy - 44, cx + 44, cy + 44], fill=WHITE)
    # Teal filled circle
    draw.ellipse([cx - 38, cy - 38, cx + 38, cy + 38], fill=TEAL)
    # White tick — two thick line segments
    tick_w = 6
    # Short stroke (down-left portion of tick)
    draw.line([(cx - 16, cy + 2), (cx - 4, cy + 14)], fill=WHITE, width=tick_w)
    # Long stroke (up-right portion of tick)
    draw.line([(cx - 4, cy + 14), (cx + 18, cy - 12)], fill=WHITE, width=tick_w)
    # Round the line ends for a polished look
    r = tick_w // 2
    for px, py in [(cx - 16, cy + 2), (cx - 4, cy + 14), (cx + 18, cy - 12)]:
        draw.ellipse([px - r, py - r, px + r, py + r], fill=WHITE)

    y = qr_y + 400 + 26

    # Teal divider
    draw.line([(60, y), (W - 60, y)], fill=TEAL, width=2)
    y += 24

    # Serial
    serial_text = f"Serial: {asset.get('serial') or '—'}"
    bbox = draw.textbbox((0, 0), serial_text, font=font_serial)
    draw.text(((W - (bbox[2] - bbox[0])) // 2, y), serial_text, fill=DARK, font=font_serial)
    y += (bbox[3] - bbox[1]) + 12

    # URL
    url_text = "certify.getjoule.co.uk"
    bbox = draw.textbbox((0, 0), url_text, font=font_url)
    draw.text(((W - (bbox[2] - bbox[0])) // 2, y), url_text, fill=GREY, font=font_url)

    return img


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

    hire_companies = {h["id"]: h for h in data.get("hire_companies", [])}

    on_site      = [a for a in enriched if a["computed_status"] not in ("off_hired", "disposed", "to_bin")]
    depot_assets = [a for a in enriched if a["computed_status"] == "off_hired"]
    skip_assets  = [a for a in enriched if a["computed_status"] in ("disposed", "to_bin")]

    return render_template("dashboard.html",
                           assets=on_site,
                           depot_assets=depot_assets,
                           skip_assets=skip_assets,
                           total=len(on_site),
                           active_count=active_count,
                           flagged_count=flagged_count,
                           due_count=due_count,
                           hire_companies=hire_companies,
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
            "hire_company_id": request.form.get("hire_company_id") or None,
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

    data = load_data()
    return render_template("asset_new.html",
                           equipment_types=EQUIPMENT_TYPES,
                           hire_companies=data.get("hire_companies", []))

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

    hire_company = None
    hc_id = asset.get("hire_company_id")
    if hc_id:
        hire_company = next((h for h in data.get("hire_companies", []) if h["id"] == hc_id), None)

    return render_template("asset.html",
                           asset=asset,
                           sessions=sessions,
                           active_session=active_session,
                           inspections=inspections,
                           runtime=runtime,
                           hire_company=hire_company,
                           today=today_str(),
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
    asset["computed_status"] = compute_status(asset)
    days = days_until(asset.get("next_inspection_due"))
    asset["days_until_inspection"] = days
    asset["inspection_overdue"] = days is not None and days < 0

    # Lifting accessories get a simplified pass/fail flow — no daily session tracking
    if asset["type"] in LIFTING_ACCESSORY_TYPES:
        hire_company = None
        hc_id = asset.get("hire_company_id")
        if hc_id:
            hire_company = next((h for h in data.get("hire_companies", []) if h["id"] == hc_id), None)
        eq_info    = EQUIPMENT_TYPES.get(asset["type"], {})
        disposable = eq_info.get("disposable", False)
        return render_template("check_accessory.html",
                               asset=asset,
                               hire_company=hire_company,
                               disposable=disposable)

    active_session = next((s for s in data["sessions"]
                           if s["asset_id"] == asset_id and s["status"] == "active"), None)

    # Check if the daily inspection has already been completed today
    today = today_str()
    inspection_done_today = any(
        s.get("start_time", "").startswith(today)
        for s in data["sessions"]
        if s["asset_id"] == asset_id and s["status"] in ("completed", "active", "flagged")
    )

    # Resolve daily checklist — hire company override takes priority over standard
    checklist = eq_info.get("checklist", [])
    checklist_source = "Standard LOLER checklist"
    hc_id = asset.get("hire_company_id")
    hire_company = None
    if hc_id:
        hire_company = next((h for h in data.get("hire_companies", []) if h["id"] == hc_id), None)
        if hire_company:
            custom = hire_company.get("custom_checklists", {}).get(asset["type"])
            if custom:
                checklist = custom
                checklist_source = f"{hire_company['name']} daily checklist"

    # Resolve weekly checklist — hire company override takes priority
    weekly_checklist = eq_info.get("weekly_checklist", [])
    weekly_checklist_source = "Standard weekly checklist"
    if hire_company:
        custom_weekly = hire_company.get("custom_weekly_checklists", {}).get(asset["type"])
        if custom_weekly:
            weekly_checklist = custom_weekly
            weekly_checklist_source = f"{hire_company['name']} weekly checklist"

    # Detect if weekly inspection is needed this week
    this_week = current_iso_week()
    weekly_done_this_week = any(
        s.get("iso_week") == this_week
        for s in data["sessions"]
        if s["asset_id"] == asset_id and s.get("weekly_check_done")
    )
    weekly_needed = bool(weekly_checklist) and not weekly_done_this_week

    return render_template("check.html",
                           asset=asset,
                           checklist=checklist,
                           checklist_source=checklist_source,
                           weekly_checklist=weekly_checklist,
                           weekly_checklist_source=weekly_checklist_source,
                           weekly_needed=weekly_needed,
                           active_session=active_session,
                           inspection_done_today=inspection_done_today)

@app.route("/check/<asset_id>/start", methods=["POST"])
def check_start(asset_id):
    data = load_data()
    asset = next((a for a in data["assets"] if a["id"] == asset_id), None)
    if not asset:
        return jsonify({"error": "Asset not found"}), 404

    eq_info = EQUIPMENT_TYPES.get(asset["type"], {})
    checklist = eq_info.get("checklist", [])
    operator = request.form.get("operator_name", "").strip()
    company = request.form.get("company_name", "").strip()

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

    # Handle photo uploads
    upload_dir = os.path.join(WORKSPACE, "static", "uploads")
    os.makedirs(upload_dir, exist_ok=True)
    photo_paths = []
    for f in request.files.getlist("photos"):
        if f and f.filename:
            ext = os.path.splitext(f.filename)[1].lower() or ".jpg"
            fname = f"{new_id()}{ext}"
            f.save(os.path.join(upload_dir, fname))
            photo_paths.append(fname)

    # Handle signature (base64 PNG from canvas)
    signature_data = request.form.get("signature_data", "")
    signature_file = None
    if signature_data and signature_data.startswith("data:image/png;base64,"):
        sig_bytes = base64.b64decode(signature_data.split(",", 1)[1])
        signature_file = f"sig_{new_id()}.png"
        with open(os.path.join(upload_dir, signature_file), "wb") as sf:
            sf.write(sig_bytes)

    operator_notes = request.form.get("operator_notes", "").strip()

    # Handle weekly checklist if submitted
    weekly_results = []
    weekly_flagged = []
    weekly_check_done = False
    if request.form.get("weekly_submitted") == "1":
        weekly_check_done = True
        eq_info_w = EQUIPMENT_TYPES.get(asset["type"], {})
        weekly_items = eq_info_w.get("weekly_checklist", [])
        # Hire company override
        hc_id_w = asset.get("hire_company_id")
        if hc_id_w:
            hc_w = next((h for h in data["hire_companies"] if h["id"] == hc_id_w), None)
            if hc_w:
                custom_w = hc_w.get("custom_weekly_checklists", {}).get(asset["type"])
                if custom_w:
                    weekly_items = custom_w
        for i, item in enumerate(weekly_items):
            result = request.form.get(f"weekly_{i}", "fail")
            passed = result == "pass"
            if not passed:
                all_passed = False
                weekly_flagged.append(item)
                if item not in flagged:
                    flagged.append(item)
            weekly_results.append({"item": item, "passed": passed})

    session_id = new_id()
    session = {
        "id": session_id,
        "asset_id": asset_id,
        "operator_name": operator,
        "company_name": company,
        "start_time": now_iso(),
        "iso_week": current_iso_week(),
        "end_time": None,
        "pre_check_results": results,
        "weekly_check_results": weekly_results,
        "weekly_check_done": weekly_check_done,
        "flagged_items": flagged,
        "operator_notes": operator_notes,
        "photos": photo_paths,
        "signature": signature_file,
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

    # Send fault notification to hire company maintenance contact
    if not all_passed:
        hc_id = asset.get("hire_company_id")
        if hc_id:
            hc = next((h for h in data["hire_companies"] if h["id"] == hc_id), None)
            if hc and hc.get("maintenance_email"):
                send_fault_email_async(
                    to_email=hc["maintenance_email"],
                    contact_name=hc.get("maintenance_contact", "Team"),
                    asset=asset,
                    flagged_items=flagged,
                    operator=operator,
                    site=asset.get("site", "Unknown Site")
                )

    if all_passed:
        return jsonify({"success": True, "session_id": session_id, "status": "active"})
    else:
        return jsonify({"success": True, "session_id": session_id, "status": "flagged", "flagged_items": flagged})

@app.route("/check/<asset_id>/quick-start", methods=["POST"])
def check_quick_start(asset_id):
    """Start a session without re-running the checklist — daily inspection already done today."""
    data = load_data()
    asset = next((a for a in data["assets"] if a["id"] == asset_id), None)
    if not asset:
        return jsonify({"error": "Asset not found"}), 404

    operator = request.form.get("operator_name", "").strip()
    company = request.form.get("company_name", "").strip()
    if not operator:
        return jsonify({"error": "Operator name required"}), 400

    session = {
        "id": new_id(),
        "asset_id": asset_id,
        "operator_name": operator,
        "company_name": company,
        "start_time": now_iso(),
        "iso_week": current_iso_week(),
        "end_time": None,
        "pre_check_results": [],
        "weekly_check_results": [],
        "weekly_check_done": False,
        "flagged_items": [],
        "operator_notes": "Session started — daily inspection already completed.",
        "photos": [],
        "signature": None,
        "status": "active"
    }
    data["sessions"].append(session)

    for a in data["assets"]:
        if a["id"] == asset_id:
            a["status"] = "active"
            break

    save_data(data)
    return jsonify({"success": True, "status": "active", "operator": operator})


@app.route("/check/<asset_id>/to-bin", methods=["POST"])
def to_bin(asset_id):
    """Mark a disposable accessory as 'to_bin' — failed but not yet physically removed."""
    data = load_data()
    for a in data["assets"]:
        if a["id"] == asset_id:
            a["status"] = "to_bin"
            a["last_check"] = now_iso()
            break
    save_data(data)
    return jsonify({"success": True, "status": "to_bin"})


@app.route("/check/<asset_id>/mark-disposed", methods=["POST"])
def mark_disposed(asset_id):
    """Mark a disposable accessory as physically disposed — removes it from the active store."""
    data = load_data()
    for a in data["assets"]:
        if a["id"] == asset_id:
            a["status"] = "disposed"
            a["last_check"] = now_iso()
            break
    save_data(data)
    return jsonify({"success": True, "status": "disposed"})


@app.route("/check/<asset_id>/accessory-check", methods=["POST"])
def check_accessory(asset_id):
    """Simple pass/fail check for lifting accessories — no session or checklist."""
    data = load_data()
    asset = next((a for a in data["assets"] if a["id"] == asset_id), None)
    if not asset:
        return jsonify({"error": "Asset not found"}), 404

    operator = request.form.get("operator_name", "").strip()
    company  = request.form.get("company_name", "").strip()
    result   = request.form.get("result", "pass")  # "pass" or "fail"
    fault    = request.form.get("fault_description", "").strip()

    new_status = "clear" if result == "pass" else "flagged"
    flagged_items = [fault] if result == "fail" and fault else (["Visual inspection failed"] if result == "fail" else [])

    for a in data["assets"]:
        if a["id"] == asset_id:
            a["status"] = new_status
            a["last_check"] = now_iso()
            a["last_check_operator"] = operator
            a["flagged_items"] = flagged_items
            break

    # Minimal audit record
    data["sessions"].append({
        "id": new_id(),
        "asset_id": asset_id,
        "operator_name": operator,
        "company_name": company,
        "start_time": now_iso(),
        "iso_week": current_iso_week(),
        "end_time": now_iso(),
        "pre_check_results": [],
        "weekly_check_results": [],
        "weekly_check_done": False,
        "flagged_items": flagged_items,
        "operator_notes": fault,
        "photos": [],
        "signature": None,
        "status": new_status
    })

    save_data(data)

    # Fault email — reusable items only (chains, shackles, eyebolts)
    # Disposable items (slings) get thrown away — no point notifying hire company
    eq_info    = EQUIPMENT_TYPES.get(asset.get("type", ""), {})
    disposable = eq_info.get("disposable", False)
    if result == "fail" and not disposable:
        hc_id = asset.get("hire_company_id")
        if hc_id:
            hc = next((h for h in data["hire_companies"] if h["id"] == hc_id), None)
            if hc and hc.get("maintenance_email"):
                send_fault_email_async(
                    to_email=hc["maintenance_email"],
                    contact_name=hc.get("maintenance_contact", "Team"),
                    asset=asset,
                    flagged_items=flagged_items,
                    operator=operator,
                    site=asset.get("site", "Unknown Site")
                )

    return jsonify({"success": True, "status": new_status, "operator": operator})


@app.route("/check/<asset_id>/end", methods=["POST"])
def check_end(asset_id):
    """End active session from the operative check page — returns JSON."""
    data = load_data()
    session = next((s for s in data["sessions"]
                    if s["asset_id"] == asset_id and s["status"] == "active"), None)
    if not session:
        return jsonify({"error": "No active session found"}), 404

    session["end_time"] = now_iso()
    session["status"] = "completed"

    for a in data["assets"]:
        if a["id"] == asset_id:
            a["status"] = "clear"
            break

    save_data(data)
    return jsonify({"ok": True, "operator": session.get("operator_name", "Operative")})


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

@app.route("/asset/<asset_id>/remove-from-site", methods=["POST"])
def remove_from_site(asset_id):
    data = load_data()
    reason = request.form.get("reason", "off_hired")  # off_hired | disposed
    removed_by = request.form.get("removed_by", "")
    notes = request.form.get("notes", "")
    removed_date = request.form.get("removed_date", today_str())

    for a in data["assets"]:
        if a["id"] == asset_id:
            a["status"] = reason
            a["removed_by"] = removed_by
            a["removed_date"] = removed_date
            a["removal_notes"] = notes
            a["removal_reason"] = reason
            break

    # End any active sessions for this asset
    for s in data["sessions"]:
        if s["asset_id"] == asset_id and s["status"] == "active":
            s["status"] = "completed"
            s["end_time"] = now_iso()

    save_data(data)
    return redirect(url_for("dashboard"))

@app.route("/asset/<asset_id>/restore", methods=["POST"])
def restore_asset(asset_id):
    """Return an off-hired asset to active — JSON response for dashboard fetch."""
    data = load_data()
    for a in data["assets"]:
        if a["id"] == asset_id:
            a["status"] = "clear"
            a.pop("removed_by", None)
            a.pop("removed_date", None)
            a.pop("removal_notes", None)
            a.pop("removal_reason", None)
            break
    save_data(data)
    return jsonify({"success": True})


@app.route("/asset/<asset_id>/reinstate", methods=["POST"])
def reinstate_asset(asset_id):
    """Bring an asset back on site."""
    data = load_data()
    for a in data["assets"]:
        if a["id"] == asset_id:
            a["status"] = "clear"
            a.pop("removed_by", None)
            a.pop("removed_date", None)
            a.pop("removal_notes", None)
            a.pop("removal_reason", None)
            break
    save_data(data)
    return redirect(url_for("dashboard"))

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

# ── Hire Companies ───────────────────────────────────────────────────────────
@app.route("/hire-companies")
def hire_companies():
    data = load_data()
    companies = data.get("hire_companies", [])
    # Enrich with asset count
    for hc in companies:
        hc["asset_count"] = sum(1 for a in data["assets"] if a.get("hire_company_id") == hc["id"])
    return render_template("hire_companies.html", companies=companies)

@app.route("/hire-companies/new", methods=["GET", "POST"])
def hire_company_new():
    if request.method == "POST":
        data = load_data()
        hc = {
            "id": new_id(),
            "name": request.form.get("name", ""),
            "maintenance_contact": request.form.get("maintenance_contact", ""),
            "maintenance_email": request.form.get("maintenance_email", ""),
            "maintenance_phone": request.form.get("maintenance_phone", ""),
            "created_at": now_iso()
        }
        data.setdefault("hire_companies", []).append(hc)
        save_data(data)
        return redirect(url_for("hire_companies"))
    return render_template("hire_company_form.html", hc=None, action="/hire-companies/new", title="Add Hire Company")

@app.route("/hire-companies/<hc_id>/edit", methods=["GET", "POST"])
def hire_company_edit(hc_id):
    data = load_data()
    hc = next((h for h in data.get("hire_companies", []) if h["id"] == hc_id), None)
    if not hc:
        return "Not found", 404
    if request.method == "POST":
        hc["name"] = request.form.get("name", hc["name"])
        hc["maintenance_contact"] = request.form.get("maintenance_contact", hc["maintenance_contact"])
        hc["maintenance_email"] = request.form.get("maintenance_email", hc["maintenance_email"])
        hc["maintenance_phone"] = request.form.get("maintenance_phone", hc["maintenance_phone"])
        save_data(data)
        return redirect(url_for("hire_companies"))
    return render_template("hire_company_form.html", hc=hc, action=f"/hire-companies/{hc_id}/edit", title="Edit Hire Company")

@app.route("/hire-companies/<hc_id>/merge", methods=["POST"])
def hire_company_merge(hc_id):
    """Merge source hire company into target — reassign all assets, delete source."""
    target_id = request.form.get("target_id", "").strip()
    if not target_id or target_id == hc_id:
        return jsonify({"success": False, "error": "Invalid target"}), 400

    data = load_data()
    source = next((h for h in data.get("hire_companies", []) if h["id"] == hc_id), None)
    target = next((h for h in data.get("hire_companies", []) if h["id"] == target_id), None)
    if not source or not target:
        return jsonify({"success": False, "error": "Company not found"}), 404

    # Reassign all assets from source to target
    reassigned = 0
    for a in data["assets"]:
        if a.get("hire_company_id") == hc_id:
            a["hire_company_id"] = target_id
            reassigned += 1

    # Delete the source company
    data["hire_companies"] = [h for h in data["hire_companies"] if h["id"] != hc_id]
    save_data(data)

    return jsonify({"success": True, "reassigned": reassigned})


@app.route("/hire-companies/<hc_id>/delete", methods=["POST"])
def hire_company_delete(hc_id):
    data = load_data()
    data["hire_companies"] = [h for h in data.get("hire_companies", []) if h["id"] != hc_id]
    save_data(data)
    return redirect(url_for("hire_companies"))

@app.route("/hire-companies/<hc_id>/checklist/<equipment_type>", methods=["GET", "POST"])
def hire_company_checklist_edit(hc_id, equipment_type):
    data = load_data()
    hc = next((h for h in data.get("hire_companies", []) if h["id"] == hc_id), None)
    if not hc:
        return "Not found", 404

    if request.method == "POST":
        raw = request.form.get("checklist_items", "")
        items = [line.strip() for line in raw.strip().splitlines() if line.strip()]
        if "custom_checklists" not in hc:
            hc["custom_checklists"] = {}
        if items:
            hc["custom_checklists"][equipment_type] = items
        else:
            hc["custom_checklists"].pop(equipment_type, None)
        save_data(data)
        return redirect(url_for("hire_company_checklists", hc_id=hc_id))

    existing = hc.get("custom_checklists", {}).get(equipment_type, [])
    eq_info = EQUIPMENT_TYPES.get(equipment_type, {})
    return render_template("hire_company_checklist_edit.html",
                           hc=hc,
                           equipment_type=equipment_type,
                           checklist_kind="daily",
                           eq_label=eq_info.get("label", equipment_type),
                           existing=existing,
                           default_checklist=eq_info.get("checklist", []))

@app.route("/hire-companies/<hc_id>/checklist/<equipment_type>/delete", methods=["POST"])
def hire_company_checklist_delete(hc_id, equipment_type):
    data = load_data()
    hc = next((h for h in data.get("hire_companies", []) if h["id"] == hc_id), None)
    if hc:
        hc.get("custom_checklists", {}).pop(equipment_type, None)
        save_data(data)
    return redirect(url_for("hire_company_checklists", hc_id=hc_id))

@app.route("/hire-companies/<hc_id>/checklists")
def hire_company_checklists(hc_id):
    data = load_data()
    hc = next((h for h in data.get("hire_companies", []) if h["id"] == hc_id), None)
    if not hc:
        return "Not found", 404
    return render_template("hire_company_checklists.html",
                           hc=hc,
                           custom_checklists=hc.get("custom_checklists", {}),
                           custom_weekly_checklists=hc.get("custom_weekly_checklists", {}),
                           equipment_types=EQUIPMENT_TYPES)

@app.route("/hire-companies/<hc_id>/checklist/weekly/<equipment_type>", methods=["GET", "POST"])
def hire_company_weekly_checklist_edit(hc_id, equipment_type):
    data = load_data()
    hc = next((h for h in data.get("hire_companies", []) if h["id"] == hc_id), None)
    if not hc:
        return "Not found", 404
    if request.method == "POST":
        raw = request.form.get("checklist_items", "")
        items = [line.strip() for line in raw.strip().splitlines() if line.strip()]
        if "custom_weekly_checklists" not in hc:
            hc["custom_weekly_checklists"] = {}
        if items:
            hc["custom_weekly_checklists"][equipment_type] = items
        else:
            hc["custom_weekly_checklists"].pop(equipment_type, None)
        save_data(data)
        return redirect(url_for("hire_company_checklists", hc_id=hc_id))
    existing = hc.get("custom_weekly_checklists", {}).get(equipment_type, [])
    eq_info = EQUIPMENT_TYPES.get(equipment_type, {})
    return render_template("hire_company_checklist_edit.html",
                           hc=hc,
                           equipment_type=equipment_type,
                           checklist_kind="weekly",
                           eq_label=eq_info.get("label", equipment_type),
                           existing=existing,
                           default_checklist=eq_info.get("weekly_checklist", []))

@app.route("/hire-companies/<hc_id>/checklist/weekly/<equipment_type>/delete", methods=["POST"])
def hire_company_weekly_checklist_delete(hc_id, equipment_type):
    data = load_data()
    hc = next((h for h in data.get("hire_companies", []) if h["id"] == hc_id), None)
    if hc:
        hc.get("custom_weekly_checklists", {}).pop(equipment_type, None)
        save_data(data)
    return redirect(url_for("hire_company_checklists", hc_id=hc_id))

# ── Lifting Store ─────────────────────────────────────────────────────────────
@app.route("/lifting-stores")
def lifting_stores():
    """Admin page — list all sites that have accessories, with store QR links."""
    data = load_data()
    sites = {}
    for a in data["assets"]:
        if a.get("type") in LIFTING_ACCESSORY_TYPES and a.get("status") not in ("off_hired", "disposed"):
            site = a.get("site", "Unknown Site")
            if site not in sites:
                sites[site] = {"name": site, "slug": quote(site, safe=""), "count": 0,
                               "flagged": 0, "overdue": 0}
            sites[site]["count"] += 1
            st = compute_status(a)
            if st == "flagged":  sites[site]["flagged"] += 1
            if st == "overdue":  sites[site]["overdue"] += 1
    return render_template("lifting_stores.html", sites=list(sites.values()))


@app.route("/lifting-store/<site_slug>")
def lifting_store(site_slug):
    """Mobile-first lifting accessory store page — site specific."""
    site_name = unquote(site_slug)
    data = load_data()
    hcs  = {h["id"]: h for h in data.get("hire_companies", [])}

    accessories = []
    skip_items  = []
    for a in data["assets"]:
        if a.get("type") in LIFTING_ACCESSORY_TYPES and a.get("site") == site_name:
            if a.get("status") == "to_bin":
                a = dict(a)
                a["type_info"] = EQUIPMENT_TYPES.get(a["type"], {})
                skip_items.append(a)
            elif a.get("status") not in ("off_hired", "disposed"):
                a = dict(a)
                a["computed_status"] = compute_status(a)
                a["type_info"] = EQUIPMENT_TYPES.get(a["type"], {})
                a["hire_company"] = hcs.get(a.get("hire_company_id", ""), {})
                accessories.append(a)

    # Group by category label
    by_type = {}
    for a in accessories:
        label = a["type_info"].get("label", a["type"])
        by_type.setdefault(label, []).append(a)

    # Stock request history for this site
    requests = [r for r in data.get("stock_requests", []) if r.get("site") == site_name]
    requests.sort(key=lambda r: r.get("created_at", ""), reverse=True)

    return render_template("lifting_store.html",
                           site_name=site_name,
                           site_slug=site_slug,
                           by_type=by_type,
                           skip_items=skip_items,
                           total=len(accessories),
                           flagged=sum(1 for a in accessories if a["computed_status"] == "flagged"),
                           overdue=sum(1 for a in accessories if a["computed_status"] == "overdue"),
                           equipment_types=EQUIPMENT_TYPES,
                           recent_requests=requests[:5])


@app.route("/lifting-store/<site_slug>/qr")
def lifting_store_qr(site_slug):
    """Printable QR card for a site's lifting store."""
    site_name = unquote(site_slug)
    store_url = f"https://certify.getjoule.co.uk/lifting-store/{site_slug}"

    W, H = 600, 700
    TEAL  = (56, 189, 248)
    DARK  = (15, 23, 42)
    GREY  = (100, 116, 139)
    WHITE = (255, 255, 255)

    img  = Image.new("RGB", (W, H), WHITE)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, W, 5], fill=TEAL)

    font_title  = _get_font(26, bold=True)
    font_sub    = _get_font(18, bold=True)
    font_site   = _get_font(15)
    font_url    = _get_font(13)
    font_inst   = _get_font(14)

    y = 34
    title = "Lifting Accessories Store"
    bbox = draw.textbbox((0,0), title, font=font_title)
    draw.text(((W-(bbox[2]-bbox[0]))//2, y), title, fill=DARK, font=font_title)
    y += (bbox[3]-bbox[1]) + 10

    # Site name (truncate if needed)
    sn = site_name if len(site_name) <= 40 else site_name[:38] + "…"
    bbox = draw.textbbox((0,0), sn, font=font_site)
    draw.text(((W-(bbox[2]-bbox[0]))//2, y), sn, fill=GREY, font=font_site)
    y += (bbox[3]-bbox[1]) + 28

    # QR
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_H,
                       box_size=10, border=2)
    qr.add_data(store_url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    resample = Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS
    qr_img = qr_img.resize((380, 380), resample)
    qr_x, qr_y = (W-380)//2, y
    img.paste(qr_img, (qr_x, qr_y))

    # Teal badge on QR
    cx, cy = qr_x+190, qr_y+190
    draw.ellipse([cx-44,cy-44,cx+44,cy+44], fill=WHITE)
    draw.ellipse([cx-38,cy-38,cx+38,cy+38], fill=TEAL)
    # Store icon — simplified box with arrow
    tick_w = 6
    draw.line([(cx-16, cy+2), (cx-4, cy+14)], fill=WHITE, width=tick_w)
    draw.line([(cx-4, cy+14), (cx+18, cy-12)], fill=WHITE, width=tick_w)
    r = tick_w // 2
    for px, py in [(cx-16,cy+2),(cx-4,cy+14),(cx+18,cy-12)]:
        draw.ellipse([px-r,py-r,px+r,py+r], fill=WHITE)

    y = qr_y + 380 + 22
    draw.line([(60,y),(W-60,y)], fill=TEAL, width=2)
    y += 20

    inst = "Scan to check or report lifting accessories"
    bbox = draw.textbbox((0,0), inst, font=font_inst)
    draw.text(((W-(bbox[2]-bbox[0]))//2, y), inst, fill=GREY, font=font_inst)
    y += (bbox[3]-bbox[1]) + 10

    url_txt = "certify.getjoule.co.uk"
    bbox = draw.textbbox((0,0), url_txt, font=font_url)
    draw.text(((W-(bbox[2]-bbox[0]))//2, y), url_txt, fill=(180,200,220), font=font_url)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    safe = re.sub(r"[^\w\s-]", "", site_name).strip().replace(" ", "-")
    return send_file(buf, mimetype="image/png", as_attachment=False,
                     download_name=f"lifting-store-{safe}.png")


@app.route("/lifting-store/<site_slug>/request-stock", methods=["POST"])
def request_stock(site_slug):
    """Submit a stock purchase request."""
    site_name   = unquote(site_slug)
    data        = load_data()

    eq_type     = request.form.get("equipment_type", "")
    quantity    = request.form.get("quantity", "")
    reason      = request.form.get("reason", "").strip()
    requester   = request.form.get("requester_name", "").strip()
    company     = request.form.get("requester_company", "").strip()
    notify_email = "tom.carter@ampd.energy"  # configurable in future

    eq_label = EQUIPMENT_TYPES.get(eq_type, {}).get("label", eq_type)

    stock_request = {
        "id": new_id(),
        "site": site_name,
        "equipment_type": eq_type,
        "equipment_label": eq_label,
        "quantity": quantity,
        "reason": reason,
        "requester_name": requester,
        "requester_company": company,
        "status": "pending",
        "created_at": now_iso()
    }

    data.setdefault("stock_requests", []).append(stock_request)
    save_data(data)

    # Email notification
    try:
        html = f"""<!DOCTYPE html>
<html><body style="background:#0f172a;font-family:Inter,Arial,sans-serif;margin:0;padding:24px;">
<div style="max-width:540px;margin:0 auto;background:#1e293b;border-radius:12px;overflow:hidden;border:1px solid rgba(255,255,255,0.1);">
  <div style="background:#0f172a;padding:18px 28px;border-bottom:3px solid #38bdf8;">
    <span style="font-size:20px;font-weight:800;color:#fff;">Certify<span style="color:#38bdf8;">.</span></span>
    <span style="font-size:11px;color:#38bdf8;margin-left:10px;text-transform:uppercase;letter-spacing:1px;">📦 Stock Request</span>
  </div>
  <div style="padding:28px;">
    <p style="color:#e2e8f0;font-size:15px;margin:0 0 20px;">A lift supervisor has requested approval to purchase additional lifting accessories.</p>
    <div style="background:#0f172a;border-radius:10px;padding:20px;border-left:4px solid #38bdf8;margin-bottom:20px;">
      <p style="color:#94a3b8;font-size:11px;text-transform:uppercase;letter-spacing:0.8px;margin:0 0 4px;">Site</p>
      <p style="color:#fff;font-size:16px;font-weight:700;margin:0 0 14px;">{site_name}</p>
      <p style="color:#94a3b8;font-size:11px;text-transform:uppercase;letter-spacing:0.8px;margin:0 0 4px;">Item Requested</p>
      <p style="color:#e2e8f0;font-size:14px;margin:0 0 4px;"><strong>{eq_label}</strong> &times; {quantity}</p>
      <p style="color:#94a3b8;font-size:11px;text-transform:uppercase;letter-spacing:0.8px;margin:14px 0 4px;">Reason</p>
      <p style="color:#e2e8f0;font-size:14px;margin:0 0 14px;">{reason or "Not specified"}</p>
      <p style="color:#94a3b8;font-size:11px;text-transform:uppercase;letter-spacing:0.8px;margin:0 0 4px;">Requested By</p>
      <p style="color:#e2e8f0;font-size:14px;margin:0;">{requester}{(" · " + company) if company else ""}</p>
    </div>
    <p style="color:#94a3b8;font-size:13px;">Log in to Certify to approve or action this request.</p>
  </div>
  <div style="background:#0f172a;padding:14px 28px;border-top:1px solid rgba(255,255,255,0.07);">
    <p style="color:#475569;font-size:12px;margin:0;">Certify. — Plant Inspection &amp; Compliance · getjoule.co.uk</p>
  </div>
</div>
</body></html>"""

        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"📦 Stock Request — {eq_label} × {quantity} · {site_name}"
        msg["From"]    = f"Certify. <{SMTP_USER}>"
        msg["To"]      = notify_email
        msg.attach(MIMEText(html, "html"))
        def _send(m):
            try:
                with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=6) as server:
                    server.login(SMTP_USER, SMTP_PASS)
                    server.send_message(m)
            except Exception as ex:
                print(f"Stock email error: {ex}")
        threading.Thread(target=_send, args=(msg,), daemon=True).start()
    except Exception as e:
        print(f"Stock request email build error: {e}")

    return jsonify({"success": True, "request_id": stock_request["id"]})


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

# ── QR Routes ────────────────────────────────────────────────────────────────
@app.route("/asset/<asset_id>/qr")
def asset_qr(asset_id):
    data = load_data()
    asset = next((a for a in data["assets"] if a["id"] == asset_id), None)
    if not asset:
        return "Asset not found", 404
    img = generate_qr_card(asset)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(
        buf,
        mimetype="image/png",
        as_attachment=False,
        download_name=f"certify-{asset_id}.png",
    )


@app.route("/qr-batch")
def qr_batch():
    data = load_data()
    active_assets = [
        a for a in data["assets"]
        if a.get("status") not in ("off_hired", "disposed")
    ]
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for asset in active_assets:
            img = generate_qr_card(asset)
            img_buf = io.BytesIO()
            img.save(img_buf, format="PNG")
            img_buf.seek(0)
            safe_name = re.sub(r"[^\w\s-]", "", asset.get("name", "asset")).strip()
            safe_name = re.sub(r"\s+", "-", safe_name)
            zf.writestr(f"{safe_name}-{asset['id']}.png", img_buf.read())
    zip_buf.seek(0)
    return send_file(
        zip_buf,
        mimetype="application/zip",
        as_attachment=True,
        download_name="certify-qr-codes.zip",
    )


# ── PDF Compliance Report ─────────────────────────────────────────────────────
@app.route("/api/pdf/<asset_id>")
def asset_pdf(asset_id):
    from fpdf import FPDF

    data = load_data()
    asset = next((a for a in data["assets"] if a["id"] == asset_id), None)
    if not asset:
        return "Asset not found", 404

    sessions = sorted(
        [s for s in data["sessions"] if s["asset_id"] == asset_id],
        key=lambda s: s.get("start_time", ""), reverse=True
    )
    inspections = sorted(
        [i for i in data["inspections"] if i["asset_id"] == asset_id],
        key=lambda i: i.get("examination_date", ""), reverse=True
    )
    hire_company = None
    if asset.get("hire_company_id"):
        hire_company = next(
            (h for h in data.get("hire_companies", []) if h["id"] == asset["hire_company_id"]),
            None
        )

    eq_info = EQUIPMENT_TYPES.get(asset.get("type", ""), {})

    # Sanitise text for Helvetica (Latin-1 range only)
    def _p(text):
        """Replace common Unicode punctuation and strip non-Latin-1 for PDF."""
        if not text:
            return ""
        text = str(text)
        replacements = {
            "\u2014": " - ", "\u2013": "-", "\u2019": "'", "\u2018": "'",
            "\u201c": '"', "\u201d": '"', "\u2022": "*", "\u00b7": ".",
            "\u00e9": "e", "\u00e8": "e", "\u00ea": "e",
        }
        for k, v in replacements.items():
            text = text.replace(k, v)
        # Strip anything still outside Latin-1
        return text.encode("latin-1", errors="replace").decode("latin-1")

    # Colour palette
    NAVY  = (15, 23, 42)
    TEAL  = (56, 189, 248)
    WHITE = (255, 255, 255)
    MUTED = (100, 116, 139)
    ALT   = (241, 245, 249)
    DARK2 = (30, 41, 59)

    def draw_page_header(pdf, subtitle):
        pdf.set_fill_color(*NAVY)
        pdf.rect(0, 0, 210, 26, 'F')
        pdf.set_xy(14, 7)
        pdf.set_font("Helvetica", "B", 16)
        pdf.set_text_color(*WHITE)
        pdf.cell(80, 10, "Certify.", new_x="RIGHT", new_y="TOP")
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(*TEAL)
        pdf.set_xy(14, 18)
        pdf.cell(100, 6, _p(subtitle))
        gen_date = datetime.now().strftime("%d %b %Y")
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(*MUTED)
        pdf.set_xy(110, 9)
        pdf.cell(86, 6, _p(f"Generated: {gen_date}"), align="R")

    def teal_divider(pdf):
        y = pdf.get_y()
        pdf.set_draw_color(*TEAL)
        pdf.set_line_width(0.5)
        pdf.line(14, y, 196, y)
        pdf.set_draw_color(0, 0, 0)
        pdf.set_line_width(0.2)
        pdf.ln(8)

    def field_row(pdf, label, value):
        pdf.set_font("Helvetica", "B", 8)
        pdf.set_text_color(*MUTED)
        pdf.cell(52, 6, _p(label.upper()))
        pdf.set_font("Helvetica", "", 11)
        pdf.set_text_color(*NAVY)
        pdf.cell(0, 6, _p(str(value) if value else "-"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    pdf = FPDF()
    pdf.set_margins(14, 14, 14)
    pdf.set_auto_page_break(auto=True, margin=20)

    # ── PAGE 1: COVER ─────────────────────────────────────────────────────────
    pdf.add_page()
    draw_page_header(pdf, "Compliance Report")

    pdf.set_xy(14, 36)
    pdf.set_font("Helvetica", "B", 26)
    pdf.set_text_color(*NAVY)
    pdf.cell(0, 14, "Compliance Report", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    teal_divider(pdf)

    # Asset name
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(*DARK2)
    pdf.cell(0, 11, _p(asset.get("name", "Unknown Asset")), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # Status badge (coloured text)
    computed_status = compute_status(asset)
    STATUS_LABELS = {
        "clear": "Clear", "active": "Active", "flagged": "Flagged",
        "overdue": "Overdue", "off_hired": "Off Hire", "disposed": "Disposed"
    }
    status_label = STATUS_LABELS.get(computed_status, computed_status.replace("_", " ").title())
    status_colors = {
        "clear": (52, 211, 153), "active": (56, 189, 248),
        "flagged": (248, 113, 113), "overdue": (251, 191, 36),
        "off_hired": (148, 163, 184), "disposed": (100, 116, 139)
    }
    sc = status_colors.get(computed_status, MUTED)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(*sc)
    pdf.cell(0, 7, _p(f"Status: {status_label}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    teal_divider(pdf)

    eq_label = eq_info.get("label", asset.get("type", "").replace("_", " ").title())
    field_row(pdf, "Equipment Type", eq_label)
    field_row(pdf, "Regulation", asset.get("regulation", "—"))
    field_row(pdf, "Serial Number", asset.get("serial", "—"))
    field_row(pdf, "Manufacturer", asset.get("manufacturer", "—"))
    field_row(pdf, "Year", asset.get("year", "—"))
    field_row(pdf, "Site", asset.get("site", "—"))
    field_row(pdf, "Hire Company", hire_company["name"] if hire_company else "—")
    field_row(pdf, "Inspection Interval", f"Every {asset.get('inspection_interval_months', '—')} months")

    next_due = asset.get("next_inspection_due", "")
    if next_due:
        d = days_until(next_due)
        if d is not None:
            if d < 0:
                due_str = f"{next_due} ({abs(d)} days overdue)"
            elif d == 0:
                due_str = f"{next_due} (Due today)"
            else:
                due_str = f"{next_due} ({d} days remaining)"
        else:
            due_str = next_due
    else:
        due_str = "Not set"
    field_row(pdf, "Next Exam Due", due_str)

    pdf.ln(4)
    teal_divider(pdf)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(*MUTED)
    pdf.cell(0, 5, "Generated by Certify. - Plant Inspection & Compliance | certify.getjoule.co.uk")

    # ── PAGE 2: INSPECTION LOG ────────────────────────────────────────────────
    pdf.add_page()
    draw_page_header(pdf, "Daily Inspection Log")

    pdf.set_xy(14, 36)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_text_color(*NAVY)
    pdf.cell(0, 10, "Daily Inspection Log", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    teal_divider(pdf)

    if sessions:
        col_w = [36, 44, 22, 80]
        headers = ["Date", "Operator", "Result", "Notes"]

        pdf.set_fill_color(*DARK2)
        pdf.set_text_color(*WHITE)
        pdf.set_font("Helvetica", "B", 9)
        for h, w in zip(headers, col_w):
            pdf.cell(w, 8, h, fill=True)
        pdf.ln()

        for idx, s in enumerate(sessions):
            if idx % 2 == 0:
                pdf.set_fill_color(*WHITE)
            else:
                pdf.set_fill_color(*ALT)

            pdf.set_text_color(*DARK2)
            pdf.set_font("Helvetica", "", 8)

            date_str   = (s.get("start_time", "") or "")[:10]
            operator   = (s.get("operator_name", "") or "—")[:24]
            status_val = s.get("status", "")
            if status_val == "completed":
                result_str = "PASS"
            elif status_val == "flagged":
                result_str = "FAIL"
            elif status_val == "active":
                result_str = "ACTIVE"
            else:
                result_str = status_val.upper() if status_val else "—"

            notes = (s.get("operator_notes", "") or "")
            flagged = s.get("flagged_items", []) or []
            if flagged and not notes:
                notes = flagged[0]
            elif flagged:
                notes = notes + " | " + flagged[0]
            notes = notes[:70]

            row_h = 7
            pdf.cell(col_w[0], row_h, _p(date_str), fill=True)
            pdf.cell(col_w[1], row_h, _p(operator), fill=True)

            if result_str == "PASS":
                pdf.set_text_color(52, 211, 153)
            elif result_str == "FAIL":
                pdf.set_text_color(248, 113, 113)
            else:
                pdf.set_text_color(*MUTED)
            pdf.set_font("Helvetica", "B", 8)
            pdf.cell(col_w[2], row_h, _p(result_str), fill=True)

            pdf.set_font("Helvetica", "", 8)
            pdf.set_text_color(*DARK2)
            pdf.cell(col_w[3], row_h, _p(notes), fill=True)
            pdf.ln()
    else:
        pdf.set_font("Helvetica", "", 11)
        pdf.set_text_color(*MUTED)
        pdf.cell(0, 10, "No inspections recorded.")

    # ── PAGE 3: THOROUGH EXAMINATION LOG ──────────────────────────────────────
    pdf.add_page()
    draw_page_header(pdf, "Thorough Examination Log")

    pdf.set_xy(14, 36)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_text_color(*NAVY)
    pdf.cell(0, 10, "Thorough Examination Log", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    teal_divider(pdf)

    if inspections:
        col_w2 = [36, 54, 42, 50]
        headers2 = ["Date", "Examiner", "Cert Ref", "Next Due"]

        pdf.set_fill_color(*DARK2)
        pdf.set_text_color(*WHITE)
        pdf.set_font("Helvetica", "B", 9)
        for h, w in zip(headers2, col_w2):
            pdf.cell(w, 8, h, fill=True)
        pdf.ln()

        for idx, ins in enumerate(inspections):
            if idx % 2 == 0:
                pdf.set_fill_color(*WHITE)
            else:
                pdf.set_fill_color(*ALT)

            pdf.set_font("Helvetica", "", 8)
            pdf.set_text_color(*DARK2)
            row_h = 7

            pdf.cell(col_w2[0], row_h, _p((ins.get("examination_date", "") or "-")[:10]), fill=True)
            pdf.cell(col_w2[1], row_h, _p((ins.get("examiner", "") or "-")[:30]), fill=True)
            pdf.cell(col_w2[2], row_h, _p((ins.get("cert_ref", "") or "-")[:22]), fill=True)
            pdf.cell(col_w2[3], row_h, _p((ins.get("next_due", "") or "-")[:20]), fill=True)
            pdf.ln()
    else:
        pdf.set_font("Helvetica", "", 11)
        pdf.set_text_color(*MUTED)
        pdf.cell(0, 10, "No thorough examinations recorded.")

    # Stream the PDF
    pdf_bytes = pdf.output()
    buf = io.BytesIO(pdf_bytes)
    buf.seek(0)
    safe = re.sub(r"[^\w\s-]", "", asset.get("name", "asset")).strip().replace(" ", "-")
    return send_file(
        buf,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"certify-report-{safe}.pdf"
    )


# ── Demo Mode ─────────────────────────────────────────────────────────────────
@app.route("/demo")
def demo_dashboard():
    today_d = date.today()

    def days_ago_str(n):
        return (today_d - timedelta(days=n)).isoformat()

    def days_from_now_str(n):
        return (today_d + timedelta(days=n)).isoformat()

    def dt_days_ago(n, hour=8, minute=0):
        d = today_d - timedelta(days=n)
        return f"{d.isoformat()}T{hour:02d}:{minute:02d}:00"

    def dt_end(start_str, duration_hours=9):
        dt = datetime.fromisoformat(start_str)
        dt2 = dt + timedelta(hours=duration_hours)
        return dt2.strftime("%Y-%m-%dT%H:%M:%S")

    hc_id = "demo-hc-lakeside"

    demo_hire_companies = [{
        "id": hc_id,
        "name": "Lakeside Crane Hire",
        "maintenance_contact": "John Mills",
        "maintenance_email": "john.mills@lakesidecrane.co.uk",
        "maintenance_phone": "07700 900123",
        "created_at": dt_days_ago(90),
    }]

    demo_assets_raw = [
        {
            "id": "demo-tc-001",
            "name": "Liebherr 542 Tower Crane",
            "type": "tower_crane",
            "serial": "TC-001",
            "manufacturer": "Liebherr",
            "year": "2022",
            "site": "Lakeside Wharf Phase 2",
            "hire_company_id": hc_id,
            "status": "clear",
            "last_check": dt_days_ago(7),
            "last_check_operator": "D. Hughes",
            "next_inspection_due": days_from_now_str(5),
            "inspection_interval_months": 12,
            "regulation": "LOLER",
            "created_at": dt_days_ago(90),
        },
        {
            "id": "demo-ch-002",
            "name": "Alimak 650 Construction Hoist",
            "type": "construction_hoist",
            "serial": "CH-002",
            "manufacturer": "Alimak",
            "year": "2023",
            "site": "Lakeside Wharf Phase 2",
            "hire_company_id": hc_id,
            "status": "clear",
            "last_check": dt_days_ago(3),
            "last_check_operator": "M. Patel",
            "next_inspection_due": days_from_now_str(27),
            "inspection_interval_months": 6,
            "regulation": "LOLER",
            "created_at": dt_days_ago(85),
        },
        {
            "id": "demo-cs-003",
            "name": "Chain Sling x4",
            "type": "chain_sling",
            "serial": "CS-003",
            "manufacturer": "Generic",
            "year": "2021",
            "site": "Lakeside Wharf Phase 2",
            "hire_company_id": hc_id,
            "status": "flagged",
            "last_check": dt_days_ago(14),
            "last_check_operator": "T. Wells",
            "next_inspection_due": days_ago_str(30),
            "inspection_interval_months": 6,
            "regulation": "LOLER",
            "created_at": dt_days_ago(80),
            "flagged_items": ["Crack noted on link #3 — remove from service"],
        },
        {
            "id": "demo-ex-004",
            "name": "JCB JS220 Excavator",
            "type": "excavator",
            "serial": "EX-004",
            "manufacturer": "JCB",
            "year": "2020",
            "site": "Lakeside Wharf Phase 2",
            "hire_company_id": hc_id,
            "status": "clear",
            "last_check": dt_days_ago(1),
            "last_check_operator": "R. Foster",
            "next_inspection_due": days_from_now_str(45),
            "inspection_interval_months": 12,
            "regulation": "PUWER",
            "created_at": dt_days_ago(75),
        },
    ]

    # Build demo sessions
    demo_sessions = []

    # Tower Crane — 5 sessions
    for i, (n, op, st, notes, flags) in enumerate([
        (7,  "D. Hughes", "completed", "All pre-use checks clear", []),
        (14, "D. Hughes", "completed", "Weekly inspection complete", []),
        (28, "B. Owens",  "completed", "", []),
        (42, "D. Hughes", "flagged",   "Wire rope flagged for inspection", ["Wire rope — kink noted, reported to hire company"]),
        (60, "B. Owens",  "completed", "", []),
    ]):
        s = dt_days_ago(n, hour=7, minute=30)
        demo_sessions.append({
            "id": f"demo-sess-tc-{i+1:03d}", "asset_id": "demo-tc-001",
            "operator_name": op, "company_name": "Lakeside Crane Hire",
            "start_time": s, "end_time": dt_end(s),
            "pre_check_results": [], "weekly_check_results": [],
            "weekly_check_done": False, "flagged_items": flags,
            "operator_notes": notes, "photos": [], "signature": None,
            "status": st, "iso_week": "",
        })

    # Construction Hoist — 4 sessions
    for i, (n, op, st, notes) in enumerate([
        (3,  "M. Patel", "completed", "Gate interlocks tested OK"),
        (10, "M. Patel", "completed", ""),
        (24, "S. Kline", "completed", "Lubrication completed"),
        (45, "M. Patel", "completed", ""),
    ]):
        s = dt_days_ago(n, hour=8, minute=0)
        demo_sessions.append({
            "id": f"demo-sess-ch-{i+1:03d}", "asset_id": "demo-ch-002",
            "operator_name": op, "company_name": "Lakeside Crane Hire",
            "start_time": s, "end_time": dt_end(s),
            "pre_check_results": [], "weekly_check_results": [],
            "weekly_check_done": False, "flagged_items": [],
            "operator_notes": notes, "photos": [], "signature": None,
            "status": st, "iso_week": "",
        })

    # Chain Sling — 3 sessions (last is FAIL)
    for i, (n, op, st, notes, flags) in enumerate([
        (14, "T. Wells", "flagged",   "Crack noted on link #3 — fault email sent to hire co", ["Crack noted on link #3 — remove from service"]),
        (30, "T. Wells", "completed", "", []),
        (75, "T. Wells", "completed", "", []),
    ]):
        s = dt_days_ago(n, hour=9, minute=0)
        demo_sessions.append({
            "id": f"demo-sess-cs-{i+1:03d}", "asset_id": "demo-cs-003",
            "operator_name": op, "company_name": "Lakeside Crane Hire",
            "start_time": s, "end_time": dt_end(s, duration_hours=1),
            "pre_check_results": [], "weekly_check_results": [],
            "weekly_check_done": False, "flagged_items": flags,
            "operator_notes": notes, "photos": [], "signature": None,
            "status": st, "iso_week": "",
        })

    # Excavator — 3 sessions
    for i, (n, op, st, notes) in enumerate([
        (1,  "R. Foster", "completed", "Tracks and bucket arm checked OK"),
        (15, "R. Foster", "completed", ""),
        (55, "J. Clarke", "completed", "Fire extinguisher checked and in date"),
    ]):
        s = dt_days_ago(n, hour=7, minute=0)
        demo_sessions.append({
            "id": f"demo-sess-ex-{i+1:03d}", "asset_id": "demo-ex-004",
            "operator_name": op, "company_name": "Lakeside Crane Hire",
            "start_time": s, "end_time": dt_end(s),
            "pre_check_results": [], "weekly_check_results": [],
            "weekly_check_done": False, "flagged_items": [],
            "operator_notes": notes, "photos": [], "signature": None,
            "status": st, "iso_week": "",
        })

    # Compute status and enrich assets (same logic as dashboard, but using demo data)
    def _compute_status_demo(asset):
        if asset.get("status") in ("off_hired", "disposed"):
            return asset["status"]
        active = next((s for s in demo_sessions
                       if s["asset_id"] == asset["id"] and s["status"] == "active"), None)
        if active:
            return "active"
        if asset.get("status") == "flagged":
            return "flagged"
        due = asset.get("next_inspection_due")
        if due and days_until(due) is not None and days_until(due) < 0:
            return "overdue"
        return asset.get("status", "clear")

    enriched = []
    for a in demo_assets_raw:
        a = dict(a)
        a["computed_status"] = _compute_status_demo(a)
        a["last_check_rel"] = relative_time(a.get("last_check"))
        d = days_until(a.get("next_inspection_due"))
        a["days_until_inspection"] = d
        a["type_info"] = EQUIPMENT_TYPES.get(a["type"], {})
        active_sess = next((s for s in demo_sessions
                            if s["asset_id"] == a["id"] and s["status"] == "active"), None)
        a["active_operator"] = active_sess["operator_name"] if active_sess else None
        a["runtime"] = calc_runtime(a["id"], demo_sessions)
        enriched.append(a)

    active_count  = sum(1 for a in enriched if a["computed_status"] == "active")
    flagged_count = sum(1 for a in enriched if a["computed_status"] == "flagged")
    due_count     = sum(1 for a in enriched
                        if a.get("days_until_inspection") is not None
                        and 0 <= a["days_until_inspection"] <= 30)

    on_site      = [a for a in enriched if a["computed_status"] not in ("off_hired", "disposed", "to_bin")]
    depot_assets = [a for a in enriched if a["computed_status"] == "off_hired"]
    skip_assets  = [a for a in enriched if a["computed_status"] in ("disposed", "to_bin")]

    hire_companies_dict = {h["id"]: h for h in demo_hire_companies}

    return render_template(
        "dashboard.html",
        assets=on_site,
        depot_assets=depot_assets,
        skip_assets=skip_assets,
        total=len(on_site),
        active_count=active_count,
        flagged_count=flagged_count,
        due_count=due_count,
        hire_companies=hire_companies_dict,
        equipment_types=EQUIPMENT_TYPES,
        demo_mode=True,
    )


@app.route('/landing')
def landing():
    from flask import make_response
    resp = make_response(render_template('landing.html'))
    resp.headers['Cache-Control'] = 'no-store'
    return resp


if __name__ == "__main__":
    app.run(debug=True, port=5003, host="0.0.0.0")
