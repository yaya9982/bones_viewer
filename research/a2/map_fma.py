# Map the 287 Blender object names to BodyParts3D English names + FMA IDs. Writes fma_map.json; prints misses.
import json, re
B = "C:/Users/USER/Desktop/coding/claude_code_project/blender/"
fma = {}
for f in ["testing_25_11_2026_7_lower/refs/a2/bp3d4/partof_parts_list_e.txt",
          "testing_25_11_2026_8_skull/refs/a3/isa_parts_list_e.txt"]:
    for line in open(B + f, encoding="utf-8").read().splitlines()[1:]:
        c, _, en = line.split("\t")
        fma.setdefault(en.strip().lower(), c)

ORD = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth".split()
SIDE = {"L": "left", "R": "right"}
WHOLE = {"Frontal": "frontal bone", "Occipital": "occipital bone", "Sphenoid": "sphenoid bone", "Ethmoid": "ethmoid",
         "Vomer": "vomer", "Mandible": "mandible", "Hyoid": "hyoid bone", "Sacrum": "sacrum", "Coccyx": "coccyx",
         "Manubrium": "manubrium of sternum", "SternumBody": "body of sternum", "Xiphoid": "xiphoid process",
         "PubicSymphysis": "pubic symphysis"}
PAIR = {"Parietal": "parietal bone", "Temporal": "temporal bone", "Maxilla": "maxilla", "Zygomatic": "zygomatic bone",
        "Nasal": "nasal bone", "Lacrimal": "lacrimal bone", "Palatine": "palatine bone", "InfConcha": "inferior nasal concha",
        "Malleus": "malleus", "Incus": "incus", "Stapes": "stapes", "Clavicle": "clavicle", "Scapula": "scapula",
        "Humerus": "humerus", "Radius": "radius", "Ulna": "ulna", "HipBone": "hip bone", "Femur": "femur",
        "Patella": "patella", "Tibia": "tibia", "Fibula": "fibula", "Talus": "talus", "Calcaneus": "calcaneus",
        "Navicular": "navicular bone of SIDE foot", "Cuboid": "cuboid bone", "MedCuneiform": "medial cuneiform bone",
        "IntCuneiform": "intermediate cuneiform bone", "LatCuneiform": "lateral cuneiform bone",
        "Scaphoid": "scaphoid", "Lunate": "lunate", "Triquetrum": "triquetral", "Pisiform": "pisiform",
        "Trapezium": "trapezium", "Trapezoid": "trapezoid", "Capitate": "capitate", "Hamate": "hamate"}
PH = {"PP": "proximal phalanx", "MP": "middle phalanx", "DP": "distal phalanx"}
DIG_H = {1: "thumb", 2: "index finger", 3: "middle finger", 4: "ring finger", 5: "little finger"}
DIG_F = {1: "big toe", 2: "second toe", 3: "third toe", 4: "fourth toe", 5: "little toe"}
SPINE = {"C": "cervical", "T": "thoracic", "L": "lumbar"}

def candidates(n):
    m = re.fullmatch(r"(.+?)_([LR])", n); base, side = (m.group(1), SIDE[m.group(2)]) if m else (n, None)
    if n in WHOLE: return [WHOLE[n]]
    if re.fullmatch(r"[CTL]\d+", n):
        k = int(n[1:]); return [f"{ORD[k-1]} {SPINE[n[0]]} vertebra", "atlas" if n == "C1" else "", "axis" if n == "C2" else ""]
    if n.startswith("Tooth_"):
        q, t = int(n[6]), int(n[7]); sd = "right" if q in (1, 4) else "left"; jw = "upper" if q in (1, 2) else "lower"
        kind = ["central secondary incisor", "lateral secondary incisor", "secondary canine", "first secondary premolar",
                "second secondary premolar", "first secondary molar", "second secondary molar"][t-1]
        return [f"{sd} {jw} {kind} tooth"]
    b = base.replace("Hand_", "")
    if b in PAIR: return [f"{side} {PAIR[b]}", f"{side} {PAIR[b]} bone", PAIR[b].replace("SIDE", side)]
    if m := re.fullmatch(r"Rib(\d+)", b): return [f"{side} {ORD[int(m[1])-1]} rib"]
    if m := re.fullmatch(r"MC(\d)", b): return [f"{side} {ORD[int(m[1])-1]} metacarpal bone"]
    if m := re.fullmatch(r"MT(\d)", b): return [f"{side} {ORD[int(m[1])-1]} metatarsal bone"]
    if m := re.fullmatch(r"(PP|MP|DP)(\d)", b):
        d = (DIG_H if base.startswith("Hand_") else DIG_F)[int(m[2])]
        return [f"{PH[m[1]]} of {side} {d}", f"{side} {PH[m[1]]} of {d}"]
    return []

out, miss = {}, []
for o in json.load(open("objects.json")):
    hit = next(((c, fma[c]) for c in candidates(o["name"]) if c and c in fma), None)
    out[o["name"]] = {"bp3d_name": hit[0], "fma": hit[1]} if hit else None
    if not hit: miss.append(o["name"])
json.dump(out, open("fma_map.json", "w"), indent=1)
print("mapped", len(out) - len(miss), "/", len(out)); print("miss:", " ".join(miss))
