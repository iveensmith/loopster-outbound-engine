"""Title matching against brain/context/personas/*.md (single source of truth)."""
import re, pathlib

PERSONAS_DIR = pathlib.Path(__file__).resolve().parents[2] / "brain/context/personas"
ALIASES = {"ciso": "chief information security officer", "cro": "chief revenue officer", "revops": "revenue operations"}
ENGINEER = re.compile(r"\b(engineer\w*|architect\w*|developer|devops|sre|software|detection|appsec|red team|penetration)\b", re.I)
GTM = re.compile(r"\b(gtm|go[- ]to[- ]market|sales|revenue|marketing|partnerships?|customer success)\b", re.I)
BLOCK = re.compile(r"\b(intern|recruit\w*|advisor|adviser|former|ex-|consultant|student|assistant|assistants|chief of staff|coordinator|administrative)\b", re.I)

def norm(s):
    s = s.lower().replace("&", " and ")
    s = re.sub(r"\bsenior vice president\b", "svp", s)
    s = re.sub(r"\bexecutive vice president\b", "evp", s)
    s = re.sub(r"\bgovernance,?\s+risk,?\s+(?:and|&)\s+compliance\b", "grc", s)
    s = re.sub(r"\bvice president\b", "vp", s)
    s = re.sub(r"\bv\.?p\.?\b", "vp", s)
    return re.sub(r"[^a-z0-9 ]+", " ", s).split() and " ".join(re.sub(r"[^a-z0-9 ]+", " ", s).split())

def load_personas(directory=PERSONAS_DIR):
    """Return list of dicts: {file, role (PRIMARY/SECONDARY), titles[list of normalized]} in filename order."""
    out = []
    for f in sorted(pathlib.Path(directory).glob("*.md")):
        text = f.read_text()
        role_line = re.search(r"\*\*Role in deal:\*\*\s*(.+)", text)
        titles_line = re.search(r"\*\*Typical titles:\*\*\s*(.+)", text)
        if not (role_line and titles_line):
            continue
        sig_line = re.search(r"\*\*Best for signals:\*\*\s*(.+)", text)
        sigs = [x.strip() for x in (sig_line.group(1) if sig_line else "").split(",") if re.fullmatch(r"[a-z_]+", x.strip())]
        titles = [norm(t) for t in titles_line.group(1).split(",") if norm(t)]
        titles += [norm(ALIASES[t]) for t in list(titles) if t in ALIASES]
        out.append({"signals": sigs, "file": f.stem, "role": "SECONDARY" if role_line.group(1).strip().lower().startswith("secondary") else "PRIMARY", "titles": titles})
    return out

def match_title(title, personas=None):
    """Return (persona_file, role) or None. PRIMARY personas win over SECONDARY; earlier file wins ties."""
    if not title or BLOCK.search(title):
        return None
    t = norm(title)
    if not t:
        return None
    variants = [t]
    core = re.sub(r"^(?:senior|sr|executive)\s+", "", t)  # "sr director of ..." -> "director of ..."
    if core != t:
        variants.append(core)
    if re.match(r"^(?:svp|evp)\b", core):  # an SVP/EVP is at least a VP
        core = re.sub(r"^(?:svp|evp)\b", "vp", core)
        variants.append(core)
    m = re.match(r"^(head(?: of)?|director(?: of)?|vp(?: of)?|svp(?: of)?|manager(?: of)?|chief)\s+(.+?)\s+and\s+(.+)$", core)
    if m:  # "Head of IT and Security" -> also "head of it", "head of security"; "Director, Risk & Compliance" -> "director risk", "director compliance"
        a, b = m.group(2), m.group(3)
        variants += [f"{m.group(1)} {a}", f"{m.group(1)} {b}"]
        if " " in a:  # "governance risk and compliance": also the last word of the first half ("risk") and the whole phrase
            variants.append(f"{m.group(1)} {a.split()[-1]}")
    def forms(x):  # "director compliance" must match "Director of Compliance"
        return {x, re.sub(r"\s+", " ", re.sub(r"\bof\b", " ", x)).strip()}
    padded = [f" {f} " for v in variants for f in forms(v)]
    hits = []
    for p in personas or load_personas():
        best = max((len(lt) for lt in [f for t0 in p["titles"] for f in forms(t0)] if any(f" {lt} " in pv for pv in padded)), default=0)
        if best:
            hits.append((0 if p["role"] == "PRIMARY" else 1, -best, len(hits), p))  # PRIMARY first, then most specific title, then file order
    if not hits:
        return None
    hits.sort(key=lambda h: h[:3])
    p = hits[0][3]
    if p["file"] in ("ciso-security-leader", "grc-trust-leader", "compliance-officer") and ENGINEER.search(title) and not re.search(r"\b(grc|compliance)\b", title, re.I):
        return None  # "Director, Security Engineering" runs engineers, not the compliance budget
    if p["file"] != "sales-revops-leader" and GTM.search(title):
        return None  # "Head of Compliance GTM" is a go-to-market role, not a compliance buyer
    return p["file"], p["role"]


def preferred_persona(signal_id, personas=None):
    """Persona file (PRIMARY only) whose 'Best for signals' lists this signal id, else None."""
    for p in personas or load_personas():
        if p["role"] == "PRIMARY" and signal_id in p["signals"]:
            return p["file"]
    return None


def fits_signal(persona_file, signal_id, personas=None):
    """A persona that lists 'Best for signals' only fits those signals; one that lists none is generic and fits any."""
    for p in personas or load_personas():
        if p["file"] == persona_file:
            return not p["signals"] or signal_id in p["signals"]
    return True
