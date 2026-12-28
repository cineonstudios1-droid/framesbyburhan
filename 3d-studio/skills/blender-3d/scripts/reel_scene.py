"""The little set used for the sample of every camera move."""


def build(k):
    k.plane("floor", 80, 80, k.mat("matte", "#6f8296"))
    line, post = k.mat("matte", "#a9bccd"), k.mat("matte", "#e08a4a")
    for i in range(-10, 11):
        k.plane("line", .05, 60, line, loc=(i*2, 0, .002)); k.plane("line", 60, .05, line, loc=(0, i*2, .002))
    for i in range(-3, 5):
        for x in (-3.4, 3.4): k.box("post", (.35, .35, 2.6 + (i % 3)*.7), post, loc=(x, i*4, 1.3 + (i % 3)*.35))
    for x, y, h in ((-7, 14, 5), (-2, 17, 7), (4, 15, 4), (9, 18, 8), (-11, -4, 5), (11, 3, 6), (-10, 6, 4), (10, -8, 5), (3, -18, 6), (-5, -16, 5)):
        k.box("tower", (2.2, 2.2, h), k.mat("matte", "#8fa5ba"), bevel=.03, loc=(x, y, h/2))
    p = k.person(1.75, "#f2f5f8", accent="#ff5b00"); p.name = "hero"
    return {"height": 1.75, "points": {"chest": (0, 0, .95), "center": (0, 0, .95), "knees": (0, 0, .5)}, "mover": p}


def act(k, shot):
    import bpy
    if shot.get("travels"): k.walk(bpy.data.objects["hero"], 1.3)
