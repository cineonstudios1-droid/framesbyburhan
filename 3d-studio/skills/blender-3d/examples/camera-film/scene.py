"""A cinema camera whose lens comes apart. Every part is built here in code, in real-world sizes."""
import math
import bpy

NAVY, ICE, INK = "#08111d", "#9fd3ff", "#e9edf2"
AXIS = .115      # height of the lens centre above the floor


def iris(k, parent, hole=.006, blades=11, R=.033):
    """Overlapping blades. Sliding each one outward opens the hole, like a real aperture."""
    out = []
    tones = [k.mat("plastic", c, rough=.34) for c in ("#5d6875", "#7d8a99", "#6b7784", "#94a1b0")]
    half = math.acos(hole / R)
    pts = [(R*math.cos(a), 0, R*math.sin(a)) for a in (-half + 2*half*i/28 for i in range(29))]
    edge = [(hole + .0016*(1-(z/pts[-1][2])**2)*-1, 0, z) for z in (pts[-1][2]*(1-2*i/14) for i in range(1, 14))]
    for i in range(blades):
        turn = k.group(f"iris turn {i}", rot=(0, 360*i/blades, 0), parent=parent)
        b = k.mesh(f"blade {i}", pts + edge, [tuple(range(len(pts)+len(edge)))], tones[i % 4], smooth=0, rot=(2.2, 0, 0), parent=turn)
        out.append(b)
    return out


def lens(k):
    """Returns the parts front to back as (group, how far it travels when the lens comes apart)."""
    black, dark = k.mat("matte", "#14171c", rough=.5), k.mat("rubber", "#0d0f13")
    steel, line = k.mat("metal", "#aab4c0"), k.mat("glow", ICE, glow=2.2)
    white, ice = k.mat("matte", "#f3f7fb", glow=.0), k.mat("glow", ICE, glow=1.3)
    parts = []

    def part(name, travel):
        g = k.group(name, (0, 0, AXIS)); parts.append((g, travel)); return g

    g = part("rim", 1.0)
    k.tube("rim ring", .056, .0475, -.252, -.238, black, parent=g)
    k.lathe("rim baffle", [(.0475, -.250), (.0462, -.247), (.0470, -.246), (.0455, -.243), (.0463, -.242), (.0447, -.238), (.049, -.238)], dark, parent=g)
    k.text_round("BURHAN  CINE PRIME", .0561, -.245, .0072, white, angle=0, parent=g)
    k.text_round("50mm  T1.5", .0561, -.245, .0072, ice, angle=74, parent=g)

    g = part("front glass", .86)
    k.glass_lens("element 1", .0445, .013, -.004, .006, k.mat("coated-glass", "#ffffff", film=430), loc=(0, -.226, 0), parent=g)
    k.tube("glass ring 1", .0465, .0445, -.231, -.221, steel, parent=g)

    g = part("front barrel", .74)
    k.tube("barrel", .0545, .047, -.237, -.204, black, parent=g)
    k.tube("blue line", .0549, .054, -.2075, -.2055, line, parent=g)

    g = part("second glass", .62)
    k.glass_lens("element 2", .040, .005, .005, .005, k.mat("coated-glass", "#ffffff", film=330), loc=(0, -.202, 0), parent=g)
    k.tube("glass ring 2", .042, .040, -.207, -.197, steel, parent=g)

    g = part("focus ring", .50)
    k.tube("focus gear", .0540, .047, -.203, -.190, black, teeth=(110, .0016), parent=g)
    k.tube("focus scale", .0525, .047, -.190, -.166, black, parent=g)
    for i, n in enumerate(["0.35", "0.4", "0.5", "0.6", "0.8", "1", "1.5", "2", "3", "5", "10", "\u221e"]):
        k.text_round(n, .0526, -.1795, .0068, white, angle=-150 + i*27, parent=g)
        k.text_round("|", .0526, -.1865, .0042, ice, angle=-150 + i*27, parent=g)

    g = part("third glass", .39)
    k.glass_lens("element 3", .036, -.004, .007, .005, k.mat("coated-glass", "#ffffff", film=500), loc=(0, -.170, 0), parent=g)
    k.tube("glass ring 3", .038, .036, -.176, -.164, steel, parent=g)

    g = part("iris", .29)
    k.blades = iris(k, k.group("iris unit", (0, -.150, 0), parent=g))
    k.tube("iris housing", .042, .0335, -.156, -.146, steel, parent=g)

    g = part("iris ring", .20)
    k.tube("iris gear", .0505, .043, -.165, -.150, black, teeth=(100, .0016), parent=g)
    k.tube("iris scale", .049, .043, -.150, -.130, black, parent=g)
    for i, n in enumerate(["1.5", "2", "2.8", "4", "5.6", "8", "11", "16"]):
        k.text_round(n, .0491, -.140, .0062, white, angle=-95 + i*27, parent=g)

    g = part("rear glass", .11)
    k.glass_lens("element 4", .030, .006, .002, .005, k.mat("coated-glass", "#ffffff", film=390), loc=(0, -.122, 0), parent=g)
    k.tube("glass ring 4", .032, .030, -.128, -.116, steel, parent=g)

    g = part("mount", .0)
    k.tube("rear barrel", .0455, .036, -.130, -.098, black, parent=g)
    k.tube("mount flange", .040, .031, -.098, -.085, steel, parent=g)
    return parts


def body(k):
    shell, panel = k.mat("matte", "#171b21", rough=.42), k.mat("matte", "#20252d", rough=.5)
    rubber, steel, dark = k.mat("rubber", "#0c0e12"), k.mat("metal", "#98a2ae"), k.mat("matte", "#050608", rough=.9)
    B = k.group("body", (0, 0, AXIS))
    k.box("shell", (.122, .165, .128), shell, bevel=.07, parent=B)
    k.box("front plate", (.100, .008, .106), panel, bevel=.3, loc=(0, -.084, 0), parent=B)
    k.cylinder("mount ring", .043, .006, steel, axis="y", loc=(0, -.0885, 0), parent=B)
    k.box("sensor", (.030, .002, .020), k.mat("gloss", "#1a2a55", metal=.7), bevel=.1, loc=(0, -.0925, 0), parent=B)
    for s in (-1, 1):                                                   # side panels, air slots, screws
        k.box("side panel", (.005, .125, .092), panel, bevel=.35, loc=(s*.0625, .004, .004), parent=B)
        for i in range(9): k.box("slot", (.003, .0045, .040), dark, bevel=.3, loc=(s*.0652, .020+i*.0078, .018), parent=B)
        for y in (-.050, .058):
            for z in (-.034, .042): k.cylinder("screw", .0026, .002, steel, axis="z", rot=(0, 90, 0), loc=(s*.0655, y, z), parent=B)
    k.box("screen", (.002, .048, .030), k.mat("gloss", "#04070c"), bevel=.2, loc=(-.0656, -.030, .018), parent=B)
    k.text("24.000", .0095, k.mat("glow", ICE, glow=3), depth=.02, bevel=0, loc=(-.0670, -.030, .023), rot=(0, 0, -90), parent=B)
    k.text("50mm T1.5", .0056, k.mat("glow", INK, glow=2), depth=.02, bevel=0, font="Archivo-Medium.ttf", loc=(-.0670, -.030, .011), rot=(0, 0, -90), parent=B)
    for i in range(4): k.cylinder("button", .0045, .003, rubber, rot=(0, 90, 0), loc=(-.0660, -.048+i*.0125, -.020), parent=B)
    k.cylinder("record", .0062, .004, k.mat("glow", "#ff3b30", glow=2.5), axis="y", loc=(.040, -.0885, .042), parent=B)
    k.text("BURHAN", .013, k.mat("matte", INK), depth=.03, bevel=0, loc=(0, -.0886, .0575), parent=B)
    k.box("battery", (.100, .050, .108), panel, bevel=.12, loc=(0, .108, -.004), parent=B)                 # back
    k.box("battery line", (.1005, .002, .1085), k.mat("glow", ICE, glow=1.6), bevel=0, loc=(0, .0845, -.004), parent=B)
    for y in (-.052, .052): k.box("handle post", (.022, .018, .034), panel, bevel=.2, loc=(0, y, .080), parent=B)  # top handle
    k.capsule("handle", .0125, .165, rubber, rot=(90, 0, 0), loc=(0, -.004, .103), parent=B)
    for y in (-.076, -.066, .058, .068): k.cylinder("handle ring", .0135, .003, steel, axis="y", loc=(0, y, .103), parent=B)
    k.box("top plate", (.070, .130, .006), steel, bevel=.3, loc=(0, 0, .066), parent=B)
    k.box("base", (.090, .150, .014), panel, bevel=.25, loc=(0, 0, -.071), parent=B)                       # rods underneath
    for s in (-1, 1): k.cylinder("rod", .0075, .33, steel, axis="y", loc=(s*.030, -.060, -.086), parent=B)
    k.box("rod clamp", (.084, .018, .024), panel, bevel=.2, loc=(0, -.150, -.086), parent=B)
    arm = k.group("viewfinder", (-.085, -.045, .072), (0, 0, 0), parent=B)                                 # viewfinder
    k.cylinder("finder", .016, .080, panel, axis="y", parent=arm); k.cylinder("eyecup", .020, .020, rubber, axis="y", loc=(0, .046, 0), parent=arm)
    k.box("finder arm", (.050, .012, .010), steel, bevel=.3, loc=(.030, -.010, 0), parent=arm)
    return B


def build(k):
    k.studio(NAVY, "matte", .25, wall=False); k.sky("#000000", 0, visible=False)
    body(k); k.parts = lens(k)
    return {"height": .22, "points": {
        "center": (0, -.04, AXIS), "glass": (0, -.232, AXIS), "iris": (0, -.150, AXIS), "scale": (.012, -.180, AXIS+.051),
        "gear": (.0, -.140, AXIS+.049), "lens": (0, -.17, AXIS), "parts": (0, -.36, AXIS), "logo": (0, -.0886, AXIS+.058), "title": (0, -.02, .19)}}


def act(k, shot):
    end, what = k.seconds, shot.get("action")
    if what == "iris":                                       # aperture breathes open
        for b in k.blades: k.animate(b, "location", [(0, (0, 0, 0)), (.35, (0, 0, 0)), (end*.75, (.017, 0, 0))], "smooth")
        k.lamp("glass sheen", (-.30, -.62, .42), (0, -.23, AXIS), .34, .10, .9, (.62, .83, 1))       # what the coated glass reflects
        k.lamp("glass sheen low", (.26, -.66, .02), (0, -.23, AXIS), .10, .26, .7, (1, .72, .5))
        inner = k.lamp("inside", (.03, -.262, AXIS + .03), (0, -.150, AXIS), .03, .03, 1.1, (.8, .92, 1))  # lets us see the blades
        inner.visible_glossy = inner.visible_transmission = False
    else:
        for b in k.blades: b.location.x = .012
    if what == "focus-pull":                                 # focus ring turns
        g = bpy.data.objects["focus ring"]; k.animate(g, "rotation_euler", [(0, (0, math.radians(-26), 0)), (end, (0, math.radians(24), 0))], "smooth")
    if what == "explode":                                    # front parts leave first, then all slam home
        for i, (g, far) in enumerate(k.parts):
            go = .15 + i*.035
            k.animate(g, "location", lambda s, far=far, go=go, i=i: (0, -.35*far*travel(s, go, go+1.2, end-.75+(len(k.parts)-i)*.012, end-.3), AXIS))
        k.lamp("long strip", (-.10, -.36, .62), (0, -.30, AXIS), .10, .75, .9, (.85, .94, 1))           # runs along the parts
        k.lamp("behind", (.55, -.30, .20), (0, -.30, AXIS), .9, .16, 1.6, (.62, .83, 1))
    if what == "title":
        big, small = k.mat("metal", "#cfe6ff", rough=.28), k.mat("glow", ICE, glow=1.4)
        t = k.text("BURHAN", .17, big, depth=.22, loc=(0, .20, .375))
        k.text("FRAMES BY", .036, small, depth=.1, font="Archivo-Medium.ttf", loc=(0, .19, .475))
        k.animate(t, "location", [(0, (0, .20, .31)), (1.3, (0, .20, .375))], "out")
        k.lamp("title key", (-.7, -1.1, .75), (0, .2, .38), .9, .5, .8, (.85, .93, 1))
        k.lamp("camera key", (.35, -.9, .45), (0, -.1, AXIS), .4, .4, .5, (1, .95, .9))


def travel(s, a, b, c, d):
    from kit import EASE
    if s < a: return 0
    if s < b: return EASE["out"]((s-a)/(b-a))
    if s < c: return 1 + .03*(s-b)
    if s < d: return (1 + .03*(c-b)) * (1 - EASE["in"]((s-c)/(d-c)))
    return 0
