# List of the pictures. Continues scenes.py, with the same variables.
T = lambda *n: copies(O, *n)
S = lambda *n: [f"{a} ({k})" if k > 1 else a for a, first, a_ in n for k in range(first, a_ + 1)]
V10, V8, V6, V3 = "Thread-forming screw 2.2x10", "Thread-forming screw 2.2x8", "Thread-forming screw 2x6", "Thread-forming screw 3x10"
V_LOW, V_HIGH, V_CHAMBER, V_TOP, V_CONTROL = S((V10, 1, 8)), S((V10, 9, 16)), S((V10, 17, 20)), S((V8, 1, 2)), S((V6, 1, 4))
V_LEFT, V_RIGHT = S((V3, 1, 4)), S((V3, 5, 8))
CAPS, MICFAB, MICGSK = T("Mic cap"), T("Mic fabric"), T("Mic gasket")
DISC = ["Top disc", "Light ring", "Button", *CAPS]
SPEAKER = {s: [f"DMA45-8 speaker{k}", f"Speaker cone{k}"] for s, k in (("left", ""), ("right", " (2)"))}
CHAMBERS = [f"{s} chamber, {g} shell" for s in ("Left", "Right") for g in ("front", "rear")]
DUCTS, GRILLES, DUCTGSK, SPKGSK = ["Left duct", "Right duct"], T("Left grille gasket", "Right grille gasket"), T("Duct gasket"), T("Speaker gasket")
FEET, SUPPORTS, WASHERS, GROMMETS = T("Adhesive foot"), T("Support foam"), T("Foam washer"), ["Left grommet", "Right grommet"]
OUTER = ["Dome", *DISC, "Base", "Bottom", "Lower ring", "Upper ring", *FEET]
FABRICS = ["Dome fabric", *MICFAB]
ALL_SPEAKERS = [*SPEAKER["left"], *SPEAKER["right"]]
AV = Vector((q, q, 0))                                   # in front of the left speaker
NG = Vector((0.640, 0.768, 0))                           # normal of the joint between the two shells, left chamber
offset = lambda v, k: tuple(v * k)

# --- photos
if wanted("closed"):
    put(OUTER + FABRICS)
    photo("closed", 28, 27, 620, (0, 0, 41))
if wanted("back"):
    put(OUTER + FABRICS + ["USB-C cable"])
    photo("back", 158, 12, 560, (0, 0, 38))
if wanted("underside"):
    put(OUTER + FABRICS)
    photo("underside", 20, -52, 620, (0, 0, 20), 80, table=False)
if wanted("without_fabric"):
    put(OUTER + ALL_SPEAKERS + DUCTS)
    photo("without_fabric", 34, 27, 620, (0, 0, 41))

# --- exploded
if wanted("exploded"):
    X = lambda r, z, s: (s * r * .87, s * r * -.5 * -1, z)         # point on the flank, to the viewer's right or left
    for i, (names, z, text, p) in enumerate((
            (["Button"], 300, "button", (13, 85)), (["Light ring"], 280, "light ring", (17, 85)), (["Top disc", *MICFAB], 240, "top disc", (49, 83)), (CAPS, 218, "4 mic caps with their fabric", None), (MICGSK, 208, None, None),
            (["Control board"], 190, "control board", (39, 80.5)), (V_CONTROL, 172, "4 screws 2 × 6", None), (["Dome fabric"], 92, "dome fabric", (80, 55)), (["Dome"], 18, "dome", (81, 50)),
            (["Upper ring"], -62, "upper ring", (61, 76)), (V_HIGH, -78, "8 screws 2.2 × 10", None), (["Lower ring"], -66, "lower ring", (80, 34)), (V_LOW, -82, "8 screws 2.2 × 10", None),
            (["Base"], -228, "base", (83, 24)), (["Main board"], -300, "main board", None), (SUPPORTS, -304, None, None), (["Bottom"], -340, "bottom", (70, 2)), (FEET, -354, "4 feet", None))):
        put(names, d=(0, 0, z))
        anchors = {CAPS[0]: (42, 0, 84), V_CONTROL[0]: (-23.3, 23.3, 80), V_HIGH[0]: (41, 41, 74), V_LOW[0]: (71.1, 16.6, 33), FEET[0]: (47, 34.7, -1), "Main board": (31, -20, 11)}
        if text:
            s = 1 if i % 2 else -1
            a = math.radians(30 + 90 * s * .96)
            c = anchors.get(names[0]) or (p[0] * math.sin(a), p[0] * math.cos(a), p[1])
            label(text, (c[0], c[1], c[2] + z))
    for s in (1, -1):
        side = "Left" if s > 0 else "Right"
        a, g, z = Vector((s * q, q, 0)), Vector((s * NG.x, NG.y, 0)), -142
        U = lambda v, k: (v.x * k, v.y * k, z)
        put([f"{side} duct", f"{side} grille gasket"], d=U(a, 74))
        put(DUCTGSK[0 if s > 0 else 1], d=U(a, 58))
        put(SPEAKER[side.lower()], d=U(a, 36))
        put(SPKGSK[0 if s > 0 else 1], d=U(a, 20))
        put(f"{side} chamber, front shell", d=(0, 0, z))
        put(f"{side} chamber, rear shell", d=U(g, -26))
    label("chamber: 2 glued shells", (-45, 0, -76))
    label("speaker", (58 + 25, 24 + 25, -118))
    label("3 mm foam", (-62 - 41, 62 - 34 + 41, -78))
    label("duct", (72 + 48, 30 + 48, -100))
    drawing("exploded", 30, 18, 1700, sideways=.5)

# --- sections
CUT = [k for k in O if k not in ("Sheet", "USB-C cable")]
CUTCOLORS = {"Dome fabric": "red", "Mic fabric": "red", "Dome": "gray2", "Lower ring": "orange", "Upper ring": "orange", "Top disc": "pale", "Mic cap": "orange", "Left duct": "orange2", "Right duct": "orange2"}
if wanted("speaker_section"):
    cutaway(CUT, 45, 0.0, CUTCOLORS | {"Lower ring": "dark", "Upper ring": "dark", "Mic cap": "gray2"})
    P = lambda k, z: (q * k, q * k, z)
    for t, k, z in (("grille", 81, 60), ("duct", 72, 40), ("3 mm foam", 64, 26), ("speaker", 48, 45), ("sealed chamber", 8, 69), ("top disc and control board", 25, 87), ("fabric", -72, 74), ("bayonet bottom", -20, 1.5), ("main board", -14, 11)):
        label(t, P(k, z))
    drawing("speaker_section", 135, 5, target=(0, 0, 43), ortho=236, dim=(1900, 960))
if wanted("dome_lock"):
    az = 112.5
    A = lambda r, z: (r * math.sin(math.radians(az)), r * math.cos(math.radians(az)), z)
    cutaway(["Dome", "Dome fabric", "Lower ring", "Base", *V_LOW], az, 0.0, CUTCOLORS | {"Base": "dark", V10: "metal"})
    for t, r, z in (("dome", 81, 48), ("fabric", 83.6, 38), ("lower ring: pushes and clamps", 79, 33), ("screw 2.2 × 10", 72.9, 40), ("base", 82, 25)):
        label(t, A(r, z))
    drawing("dome_lock", az + 90, 4, target=A(73.5, 37), ortho=54, dim=(1700, 1000))
if wanted("upper_lock"):
    cutaway(["Dome", "Dome fabric", "Upper ring", "Top disc", *V_HIGH], 90, 0.0, CUTCOLORS | {V10: "metal"})
    for t, r, z in (("dome", 63, 81), ("fabric", 50.2, 83), ("upper ring: closes from below", 59, 76), ("screw 2.2 × 10", 58, 81), ("top disc", 45, 87)):
        label(t, (r, 0, z))
    drawing("upper_lock", 180, 4, target=(56, 0, 80), ortho=48, dim=(1700, 1000))

# --- top disc from below
if wanted("disc_underside"):
    put([*DISC, "Control board", *V_CONTROL])
    label("4 screws 2 × 6", (23.3, -23.3, 78.5))
    label("control board", (30, 12, 79.9))
    label("ribbon cable connector", (0, -26, 70.4))
    label("top disc", (-47, 0, 78.7))
    drawing("disc_underside", 160, -48, 1600, sideways=.7)

# --- chamber
if wanted("chamber_exploded_1"):
    C = "Left chamber,"
    for names, v, k, mat in ((["Left grommet"], NG, -58, None), ([f"{C} rear shell"], NG, -36, None), ([f"{C} front shell"], AV, 0, "orange2"), ([SPKGSK[0]], AV, 20, None), (SPEAKER["left"], AV, 42, None), (V_LEFT, AV, 60, "red"),
                             ([DUCTGSK[0]], AV, 78, None), (["Left duct"], AV, 94, "orange"), (["Left grille gasket"], AV, 112, None)):
        put(names, mat, d=offset(v, k))
    W = lambda p, v, k: tuple(Vector(p) + v * k)
    for t, p, v, k in (("grommet", (21.5, -51, 44), NG, -58), ("rear shell", (30, -20, 69), NG, -36), ("front shell", (36, 24, 72), AV, 0), ("2 mm gasket", (45, 40, 68), AV, 20), ("speaker", (50, 26, 67), AV, 42), ("4 screws 3 × 10", (30, 55, 65.5), AV, 60),
                       ("3 mm foam", (62, 29, 68), AV, 78), ("duct", (60, 40, 70), AV, 94), ("grille foam", (60, 58, 72), AV, 112)):
        label(t, W(p, v, k))
    drawing("chamber_exploded_1", 112, 30, 1900)
if wanted("chamber_exploded_2"):                          # the joint, cut horizontally: seen from above
    bpy.ops.mesh.primitive_cube_add(size=400, location=(0, 0, 245))
    cube = bpy.context.object
    for k, m, d in (("Left chamber, front shell", "orange2", (0, 0, 0)), ("Left chamber, rear shell", "chamber", (0, 0, 0))):
        r = M.boolean(O[k], cube, "DIFFERENCE", "t_" + k)
        r.data.materials.clear()
        r.data.materials.append(MAT[m])
        for p in r.data.polygons:
            p.material_index = 0
            p.use_smooth = p.use_smooth and p.normal.z < .99
        r.hide_render = False
        r.location = d
        SCENE.append(r)
    bpy.data.objects.remove(cube)
    label("front shell, with the groove", (56.9, -1.6, 45))
    label("rear shell, with the V tongue", (55.6, -5.6, 45))
    label("the glue goes here", (57.95, -4.75, 45))
    drawing("chamber_exploded_2", 45, 89.9, target=(57.0, -3.9, 45), ortho=10, dim=(1100, 760))

# --- closing the bottom
if wanted("bottom_lock_1"):
    put("Base", "gray")
    put("Bottom", "orange", d=(0, 0, -34), turn=6.3)
    for a in (22, 104, 256, 338):
        r = 60
        arrow((r * math.sin(math.radians(a)), r * math.cos(math.radians(a)), -24), (0, 0, 20))
    label("teeth of the base", (67 * math.sin(math.radians(256)), 67 * math.cos(math.radians(256)), 5))
    label("6 hooks of the bottom", (68 * math.sin(math.radians(110)), 68 * math.cos(math.radians(110)), -26))
    drawing("bottom_lock_1", 200, 38, sideways=.35, dim2=(1200, 900))
if wanted("bottom_lock_2"):
    put("Base", "gray", FLIP)
    put("Bottom", "orange", FLIP)
    round_arrow(56, -3, 18, -24, FLIP)
    label("snap tongue: clicks at the end of travel", (63 * math.sin(math.radians(72)), 63 * math.cos(math.radians(72)), 0), FLIP)
    label("seen from below, turn clockwise", (56 * math.sin(math.radians(-2)), 56 * math.cos(math.radians(-2)), -3), FLIP)
    drawing("bottom_lock_2", 0, 58, sideways=.35, dim2=(1200, 900))
if wanted("bottom_lock_3"):                               # a hook on its tooth, from inside
    az = 104
    A = lambda r, z, a=az: (r * math.sin(math.radians(a)), r * math.cos(math.radians(a)), z)
    put("Base", "gray")
    put("Bottom", "orange")
    label("hook of the bottom", A(66, 5.6, 104))
    label("tooth of the base", A(72, 9, 102.3))
    drawing("bottom_lock_3", az + 180 + 28, 38, target=A(68, 7, 104), ortho=52, dim=(1200, 900))
if wanted("bottom_lock_4"):                               # the tongue and the tooth that stops it, from below
    A = lambda r, z, a: (r * math.sin(math.radians(a)), r * math.cos(math.radians(a)), z)
    put("Base", "gray", FLIP)
    put("Bottom", "orange", FLIP)
    label("snap tongue", A(62, 0, 69), FLIP)
    label("slot for the flat screwdriver", A(66.5, 0, 76), FLIP)
    drawing("bottom_lock_4", 300, 62, target=FLIP @ Vector(A(63, 0, 68)), ortho=62, dim=(1200, 900))

# --- test pieces, as they come off the plate
if wanted("bench"):
    pairs = [("top disc snap", "test_upper_ring", "test_disc"), ("base snap", "test_lower_ring", "test_base"), ("bottom hook", "test_base", "test_bottom"), ("lower fabric", "test_dome", "test_lower_ring"),
             ("microphone fabric", "test_mic", "mic_cap_x1"), ("joint to glue", "test_joint_tongue", "test_joint_groove"), ("air tightness", "test_seal_a", "test_seal_b")]
    tints = {"test_dome": "gray2", "test_upper_ring": "dark", "test_lower_ring": "orange", "test_base": "base", "test_bottom": "yellow", "test_disc": "chamber", "test_mic": "chamber", "mic_cap_x1": "gray2",
             "test_joint_tongue": "chamber", "test_joint_groove": "chamber", "test_seal_a": "gray", "test_seal_b": "orange2"}
    places = {}
    for i, n in enumerate(("test_upper_ring", "test_disc", "test_mic", "mic_cap_x1", "test_dome", "test_lower_ring", "test_base", "test_bottom", "test_joint_tongue", "test_joint_groove", "test_seal_a", "test_seal_b")):
        o = M.load(f"{D['tests']}/{n}.stl", n)
        o.data.materials.append(MAT[tints[n]])
        smooth(o)
        lo, hi = M.bbox(o)
        c = (lo + hi) / 2
        turn = Matrix.Rotation(math.radians({"test_dome": 90, "test_lower_ring": 90, "test_base": 90}.get(n, 0)), 4, "Z")
        x, y = (i % 4) * 82 - 123, 78 - (i // 4) * 78
        o.matrix_world = Matrix.Translation((x, y, 0)) @ turn @ Matrix.Translation((-c[0], -c[1], -lo[2]))
        SCENE.append(o)
        label("#" + n, (x, y - 34, 0))
    drawing("bench", 180, 58, 1700, margin=1.2)

# --- assembly, in the verified order
if wanted("m_01"):
    F = FLIP
    for names, z, mat in (("Top disc", 0, "gray"), ("Light ring", -22, "ring"), ("Button", -40, "pale"), (CAPS + MICFAB, -30, None), (MICGSK, -46, None), ("Control board", -62, None), (V_CONTROL, -88, "red")):
        for o in put(names, mat, F, (0, 0, z)):
            if root(o.name).startswith("Mic cap"):
                o.data.materials[0] = MAT["orange"]
    for t, p in (("top disc, face down", (-47, 0, 80)), ("1  light ring", (-16, 6, 62)), ("2  button", (-12, 5, 44)), ("3  mic caps dressed in fabric", (41, 0, 53)), ("4  foam rings", (37, 0, 36.5)), ("5  control board", (-37, 0, 18)), ("6  four screws 2 × 6, crosswise", (23.3, -23.3, -8))):
        label(t, p, F)
    drawing("m_01", 14, 24, 1500, sideways=.5)
if wanted("m_02"):
    C = "Left chamber,"
    for names, v, k, mat in (([f"{C} front shell"], AV, 0, "gray"), ([SPKGSK[0]], AV, 16, None), (SPEAKER["left"], AV, 36, None), (V_LEFT, AV, 54, "red"), ([DUCTGSK[0]], AV, 72, None), ([f"{C} rear shell"], NG, -40, "orange"), (["Left grommet"], NG, -58, None)):
        put(names, mat, d=offset(v, k))
    W = lambda p, v, k: tuple(Vector(p) + v * k)
    for t, p, v, k in (("1  2 mm foam", (45, 40, 68), AV, 16), ("2  speaker with its cable", (50, 26, 67), AV, 36), ("3  four screws 3 × 10", (30, 55, 65.5), AV, 54), ("4  rear shell, glue in the groove", (28, -18, 69.5), NG, -40), ("5  grommet and silicone", (21.5, -51, 44), NG, -58), ("6  3 mm foam frame", (62, 29, 68), AV, 72),
                       ("front shell", (36, 24, 72), AV, 0)):
        label(t, W(p, v, k))
    drawing("m_02", 115, 30, 1900)
if wanted("m_03"):
    put("Sheet", d=(0, 0, 62))
    put("Dome", "gray")
    put("Upper ring", "orange", d=(0, 0, -62))
    put(V_HIGH, "red", d=(0, 0, -84))
    arrow((0, 0, -4), (0, 0, 34))
    for t, p in (("1  upper ring, from below", (61, 0, 14)), ("2  fabric, edge of the hole inside the mouth", (70, 0, 132)), ("dome", (80, 0, 55)), ("3  eight screws 2.2 × 10, crosswise", (58, 0, -10))):
        label(t, p)
    drawing("m_03", 24, 16, 1500, sideways=.5)
if wanted("m_04"):
    put(["Sheet"], None, FLIP)
    put("Dome", "gray", FLIP)
    put("Upper ring", "gray2", FLIP)
    put(V_HIGH, "metal", FLIP)
    put("Left duct", "orange", FLIP)
    put("Left grille gasket", "foam", FLIP)
    put("Right duct", "orange", FLIP, (0, 0, -46))
    put("Right grille gasket", "foam", FLIP, (0, 0, -46))
    arrow((-52, 52, -8), (0, 0, 26), FLIP)
    for t, p in (("left duct glued", (52, 52, 24)), ("right duct", (-46, 46, -23)), ("3 mm foam on the curved edge", (-62, 48, 2)), ("FRONT", (0, 112, 40))):
        label(t, p, FLIP)
    drawing("m_04", 205, 46, 1700, sideways=.55)
if wanted("m_05"):
    put(["Dome fabric"], None, FLIP)
    put("Dome", "gray", FLIP)
    put("Upper ring", "gray2", FLIP)
    put(DUCTS, "gray2", FLIP)
    put("Lower ring", "orange", FLIP, (0, 0, -34))
    put(V_LOW, "red", FLIP, (0, 0, -58))
    arrow((0, -72, -18), (0, 0, 20), FLIP)
    for t, p in (("lower ring: the wide notches go around the ducts", (62, 46, -4)), ("eight screws 2.2 × 10, crosswise", (-67.4, -27.9, -26)), ("fabric turned inside the rim", (83, 0, 32)), ("FRONT", (0, 88, 38))):
        label(t, p, FLIP)
    drawing("m_05", 205, 40, 1700, sideways=.65)
BELOW = lambda F: (put(["Dome fabric"], None, F), put("Dome", "gray", F), put(["Upper ring", "Lower ring", *DUCTS], "gray2", F), put(V_LOW, "metal", F))
if wanted("m_06_1"):
    BELOW(FLIP)
    cs = [k for k in CHAMBERS if "Left" in k]
    put(cs, "orange", FLIP)
    put(SPEAKER["left"], None, FLIP)
    put(V_CHAMBER[:2], "red", FLIP)
    d = (3 * q, -3 * q, -62)
    put([k for k in CHAMBERS if "Right" in k], "orange", FLIP, d)
    put(SPEAKER["right"], None, FLIP, d)
    put(DUCTGSK[1], "foam", FLIP, d)
    put(WASHERS[2:], "foam", FLIP, (3 * q, -3 * q, -48))
    put(V_CHAMBER[2:], "red", FLIP, (3 * q, -3 * q, -76))
    arrow((-30, 0, -34), (0, 0, 24), FLIP)
    for t, p in (("left chamber in place", (30, 0, 22)), ("right chamber: goes up set back 3 mm, then forward", (-40, 0, -42)), ("foam washers on the ears", (-53, 11.5, -19.5)), ("two screws 2.2 × 10 per chamber", (-58, 13.6, -50)), ("FRONT", (0, 88, 38))):
        label(t, p, FLIP)
    drawing("m_06_1", 200, 40, 1300, sideways=.45)
if wanted("m_06_2"):
    BELOW(I)
    put(CHAMBERS, "orange")
    put(V_TOP, "red", d=(0, 0, 16))
    for x in (36, -36):
        arrow((x, 22, 140), (0, 0, -34))
    label("first the two screws 2.2 × 8, from the mouth", (36, 22, 95))
    label("FRONT", (0, 84, 40))
    drawing("m_06_2", 20, 46, 1100, sideways=.45)
HEAD = [*DISC, *MICFAB, "Control board", *V_CONTROL]
if wanted("m_07"):
    BELOW(I)
    put(CHAMBERS, "gray2")
    put(V_TOP, "metal")
    for o in put(HEAD, None, d=(0, 0, 52)):
        if o.name.startswith("Top disc"):
            o.data.materials[0] = MAT["orange"]
    put("Ribbon cable", "blue", d=(0, 0, 26))
    arrow((-66, 0, 134), (0, 0, -36))
    for t, p in (("complete top disc: one way round only", (48, 0, 138)), ("ribbon cable already plugged in, goes down behind the chambers", (9, -28, 100)), ("press on the edge until the 6 tabs click", (-66, 0, 118)), ("FRONT", (0, 84, 40))):
        label(t, p)
    drawing("m_07", 28, 24, 1500, sideways=.5)
if wanted("m_08"):
    BELOW(FLIP)
    put(CHAMBERS, "gray2", FLIP)
    put(ALL_SPEAKERS, None, FLIP)
    put("Base", "orange", FLIP, (0, 0, -52))
    for a in (90, 270):
        arrow((95 * math.sin(math.radians(a)), 0, -30), (0, 0, 34), FLIP)
    B = lambda r, a, z: (r * math.sin(math.radians(a)), r * math.cos(math.radians(a)), z)
    for t, p in (("base: press until the 5 arms click", (83, 0, -30)), ("USB-C recess at the back", (-2, -80, -40)), ("5 windows in the lower ring", B(71, 90, 29.2)), ("FRONT", (0, 88, 38))):
        label(t, p, FLIP)
    drawing("m_08", 200, 34, 1700, sideways=.6)
if wanted("m_09"):
    put("Bottom", "gray")
    put("Main board", d=(0, 0, 26))
    put(SUPPORTS, "orange", d=(0, 0, 14))
    arrow((-40, -38, 34), (0, 0, -18))
    arrow((33, -38, 34), (0, 0, -18))
    for t, p in (("main board", (6, -13, 37.5)), ("1  back edge under the 2 lips", (-20, -65, 12.5)), ("2  press at the front: the 2 side tabs click", (-34.5, -30, 13)), ("3  foam dots", (50, -20, 40.5)), ("USB-C", (-2.4, -65, 39)), ("tongue of the bottom", (60, 19, 3))):
        label(t, p)
    drawing("m_09", 205, 36, 1500, sideways=.5)
if wanted("m_10"):
    put(["Dome fabric"], None, FLIP)
    put("Base", "gray", FLIP)
    put("Bottom", "orange", FLIP, turn=6.3)
    put(FEET, "foot", FLIP, turn=6.3)
    round_arrow(58, -3, 14, -26, FLIP)
    for t, p in (("set the bottom on turned by 6 degrees, then turn clockwise", (58 * math.sin(math.radians(-6)), 58 * math.cos(math.radians(-6)), -4)), ("the tongue clicks: it is closed", (63 * math.sin(math.radians(78)), 63 * math.cos(math.radians(78)), 0)),
                 ("4 feet, last", (-41.4, 34.7, -2.5)), ("USB-C recess", (-2.4, -76, 6)), ("FRONT", (0, 80, 6))):
        label(t, p, FLIP)
    drawing("m_10", 180, 52, 1500, sideways=.5)
