"""The 3D designer's toolbox: shapes, materials, lights and animation for Blender.
A scene file gets one of these as `k`. Sizes are metres, Z is up, the subject's front faces -Y."""
import json, math, pathlib, random
import bpy
from mathutils import Matrix, Vector

SKILLS = pathlib.Path(__file__).resolve().parents[2]
FONTS = pathlib.Path(__file__).resolve().parents[1] / "fonts"
LIGHTS = json.loads((SKILLS / "photography/data/lights.json").read_text())["lights"]

# Finishes. Any setting can be changed: k.mat("metal", "#c0a060", rough=.4)
FINISH = {
    "matte": dict(rough=.75), "plastic": dict(rough=.35), "gloss": dict(rough=.12, coat=.6), "rubber": dict(rough=.62, bump=.15, grain=900),
    "metal": dict(metal=1, rough=.25), "brushed": dict(metal=1, rough=.38, bump=.06, grain=500), "chrome": dict(metal=1, rough=.04),
    "gold": dict(metal=1, rough=.18), "ceramic": dict(rough=.18, coat=.5), "carpaint": dict(metal=.6, rough=.35, coat=1),
    "glass": dict(glass=1, rough=0, ior=1.5), "frosted": dict(glass=1, rough=.35, ior=1.45), "coated-glass": dict(glass=1, rough=0, ior=1.6, film=420),
    "water": dict(glass=1, rough=0, ior=1.33), "skin": dict(rough=.5, sub=.25), "wax": dict(rough=.4, sub=.6),
    "fabric": dict(rough=.9, sheen=.6, bump=.3, grain=700), "leather": dict(rough=.45, bump=.35, grain=260), "concrete": dict(rough=.85, bump=.4, grain=30),
    "wood": dict(rough=.5, bump=.12, grain=60), "glow": dict(glow=6),
}
EASE = {"linear": lambda t: t, "smooth": lambda t: t*t*(3-2*t), "out": lambda t: 1-(1-t)**4, "in": lambda t: t**3,
        "snap": lambda t: t**4/(t**4+(1-t)**4), "back": lambda t: 1+2.4*(t-1)**3+1.4*(t-1)**2}


def rgb(c):
    """'#9fd3ff' or (r,g,b) as seen on screen -> the linear colour Blender wants."""
    if isinstance(c, str):
        c = tuple(int(c.lstrip("#")[i:i+2], 16) / 255 for i in (0, 2, 4))
        return tuple(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c)
    return tuple(c[:3])


class Kit:
    def __init__(self, fps=24, seconds=3.0, folder="."):
        self.fps, self.seconds, self.frames = fps, seconds, max(1, round(fps * seconds))
        self.folder, self.rng, self._mats = pathlib.Path(folder), random.Random(7), {}

    # ------------------------------------------------------------ materials
    def mat(self, finish="plastic", color="#808080", **over):
        key = (finish, str(color), tuple(sorted(over.items())))
        if key in self._mats: return self._mats[key]
        o = {**FINISH[finish], **over}
        m = bpy.data.materials.new(f"{finish} {color}"); m.use_nodes = True
        nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        col = (*rgb(color), 1)
        def put(name, v): b.inputs[name].default_value = v
        put("Base Color", col); put("Metallic", o.get("metal", 0)); put("Roughness", o.get("rough", .5))
        put("Coat Weight", o.get("coat", 0)); put("Coat Roughness", .04); put("Sheen Weight", o.get("sheen", 0))
        put("Transmission Weight", o.get("glass", 0)); put("IOR", o.get("ior", 1.5))
        if o.get("sub"): put("Subsurface Weight", o["sub"]); put("Subsurface Scale", .02)
        if o.get("film"): put("Thin Film Thickness", o["film"]); put("Thin Film IOR", 1.38)
        if o.get("glow"): put("Emission Color", col); put("Emission Strength", o["glow"]); put("Base Color", (0, 0, 0, 1))
        if o.get("bump"):
            n, bp, co = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump"), nt.nodes.new("ShaderNodeTexCoord")
            n.inputs["Scale"].default_value = o.get("grain", 200); n.inputs["Detail"].default_value = 4
            bp.inputs["Strength"].default_value = o["bump"]; bp.inputs["Distance"].default_value = .001
            nt.links.new(co.outputs["Object"], n.inputs["Vector"]); nt.links.new(n.outputs[0], bp.inputs["Height"])
            nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
        if o.get("glass") and o.get("rough", 0) < .1:
            # Let light pass through clear glass onto what is behind it, or everything inside a bottle or lens goes black.
            out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
            mix, tr, lp = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeLightPath")
            tr.inputs[0].default_value = tuple(.92 * c for c in col[:3]) + (1,)
            nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs[0]); nt.links.new(b.outputs[0], mix.inputs[1])
            nt.links.new(tr.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
        self._mats[key] = m
        return m

    # ------------------------------------------------------------ shapes
    def _obj(self, name, data, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
        o = bpy.data.objects.new(name, data); bpy.context.collection.objects.link(o)
        o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
        if mat and data is not None: data.materials.append(mat)
        if parent: o.parent = parent
        return o

    def mesh(self, name, verts, faces, mat=None, smooth=35, **kw):
        me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.validate(); me.update()
        if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth))
        return self._obj(name, me, mat, **kw)

    def group(self, name="group", loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
        return self._obj(name, None, None, loc, rot, parent)

    def box(self, name, size, mat=None, bevel=.1, **kw):
        """size=(x,y,z). bevel = rounded edge as a share of the smallest side."""
        x, y, z = (s / 2 for s in size)
        v = [(a*x, b*y, c*z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        o = self.mesh(name, v, [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)], mat, **kw)
        if bevel:
            b = o.modifiers.new("round", "BEVEL"); b.width = min(size) * bevel; b.segments = 4; b.harden_normals = True
        return o

    def lathe(self, name, profile, mat=None, segs=128, axis="y", closed=False, teeth=None, **kw):
        """Spin a profile [(radius, along), ...] round an axis: bottles, lenses, wheels, cups.
        teeth=(count, depth) turns profile points marked (r, along, 1) into gear teeth or grip ribs."""
        if teeth: segs = teeth[0] * 4
        n, verts = len(profile), []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            for p in profile:
                r = p[0] - (teeth[1] if teeth and len(p) > 2 and p[2] and i % 4 in (2, 3) else 0)
                c, s = r * math.cos(a), r * math.sin(a)
                verts.append((c, p[1], s) if axis == "y" else (c, s, p[1]))
        faces = []
        for i in range(segs):
            j = (i + 1) % segs
            for q in range(n if closed else n - 1):
                w = (q + 1) % n
                f = (i*n+q, i*n+w, j*n+w, j*n+q)
                faces.append(f if axis == "y" else f[::-1])
        o = self.mesh(name, verts, faces, mat, **kw)
        import bmesh
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
        return o

    def cylinder(self, name, r, depth, mat=None, axis="z", edge=.06, **kw):
        e, d = min(r, depth) * edge, depth / 2
        return self.lathe(name, [(0, -d), (r-e, -d), (r-e*.3, -d+e*.3), (r, -d+e), (r, d-e), (r-e*.3, d-e*.3), (r-e, d), (0, d)], mat, axis=axis, **kw)

    def tube(self, name, r_out, r_in, a, b, mat=None, axis="y", teeth=None, **kw):
        """Hollow ring from a to b along the axis, with softened edges."""
        e = min(r_out - r_in, abs(b - a)) * .15
        return self.lathe(name, [(r_in, a), (r_out-e, a), (r_out, a+e, 1), (r_out, b-e, 1), (r_out-e, b), (r_in, b)], mat, axis=axis, closed=True, teeth=teeth, **kw)

    def sphere(self, name, r, mat=None, **kw):
        return self.lathe(name, [(r*math.sin(math.pi*i/48), -r*math.cos(math.pi*i/48)) for i in range(49)], mat, segs=96, axis="z", **kw)

    def capsule(self, name, r, length, mat=None, **kw):
        h = length/2 - r
        pts = [(r*math.sin(a), -h - r*math.cos(a)) for a in (math.pi/2*i/12 for i in range(13))]
        return self.lathe(name, pts + [(x, -y) for x, y in reversed(pts)], mat, segs=48, axis="z", **kw)

    def glass_lens(self, name, r, front, back, thick, mat=None, **kw):
        """A lens element. front/back = how far each face bulges, in metres (minus = hollow)."""
        n = 24
        f = [(r*i/n, -thick/2 - front*(1-(i/n)**2)) for i in range(n+1)]
        b = [(r*i/n, thick/2 + back*(1-(i/n)**2)) for i in range(n, -1, -1)]
        return self.lathe(name, f + b, mat or self.mat("coated-glass", "#ffffff"), segs=96, **kw)

    def plane(self, name, w, d, mat=None, **kw):
        return self.mesh(name, [(-w/2,-d/2,0),(w/2,-d/2,0),(w/2,d/2,0),(-w/2,d/2,0)], [(0,1,2,3)], mat, smooth=0, **kw)

    def text(self, body, size, mat=None, depth=.1, font="Archivo-Wide.ttf", bevel=.012, align="CENTER", name=None, flat=False, **kw):
        """Solid 3D letters standing up and facing -Y. flat=True lays them on the floor."""
        c = bpy.data.curves.new(name or body, "FONT"); c.body = body; c.size = size
        c.extrude, c.bevel_depth, c.bevel_resolution = size*depth/2, size*bevel, 3
        c.align_x, c.align_y = align, "CENTER"
        path = FONTS / font if (FONTS / font).exists() else pathlib.Path(font)
        c.font = bpy.data.fonts.load(str(path), check_existing=True)
        r = kw.pop("rot", (0, 0, 0))
        return self._obj(name or body, c, mat, rot=(r[0] + (0 if flat else 90), r[1], r[2]), **kw)

    def text_round(self, body, r, along, size, mat=None, angle=0, depth=.04, parent=None, font="Archivo-Medium.ttf"):
        """Text printed round a barrel (Y axis). angle 0 = top, positive goes to the camera's right."""
        t = self.text(body, size, mat, depth=depth, bevel=0, font=font, flat=True)
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        for v in me.vertices:
            a = math.radians(angle) + v.co.x / r
            v.co = ((r+v.co.z)*math.sin(a), along + v.co.y, (r+v.co.z)*math.cos(a))
        bpy.data.objects.remove(t)
        return self._obj("print " + body, me, None, parent=parent)

    def path_tube(self, name, points, r, mat=None, **kw):
        """A cable, pipe or ribbon through points."""
        c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 6; c.resolution_u = 24
        s = c.splines.new("BEZIER"); s.bezier_points.add(len(points)-1)
        for p, q in zip(s.bezier_points, points): p.co = q; p.handle_left_type = p.handle_right_type = "AUTO"
        return self._obj(name, c, mat, **kw)

    def person(self, height=1.75, color="#c8d3e0", loc=(0, 0, 0), accent="#9fd3ff"):
        """A simple smooth figure for blocking shots. k.walk(person) makes it walk."""
        u, m, g = height/1.75, self.mat("matte", color), self.group("person", loc)
        torso = self.group("torso", parent=g)
        self.lathe("body", [(p[0]*u, p[1]*u) for p in ((0,.86),(.12,.87),(.155,.95),(.135,1.1),(.17,1.3),(.165,1.4),(.09,1.47),(.05,1.5),(.05,1.55),(0,1.56))], m, axis="z", parent=torso).scale.y = .68
        self.sphere("head", .115*u, m, loc=(0, 0, 1.64*u), parent=torso).scale.z = 1.18
        self.box("visor", (.15*u, .03*u, .045*u), self.mat("gloss", accent), bevel=.4, loc=(0, -.105*u, 1.665*u), parent=torso)
        g["walk"] = True
        for side in (-1, 1):
            hip = self.group(f"leg {side}", (side*.085*u, 0, .9*u), parent=g)
            self.capsule("leg", .062*u, .9*u, m, loc=(0, 0, -.42*u), parent=hip)
            self.box("shoe", (.09*u, .24*u, .07*u), self.mat("rubber", "#22262c"), bevel=.4, loc=(0, -.06*u, -.865*u), parent=hip)
            arm = self.group(f"arm {side}", (side*.205*u, 0, 1.37*u), (0, -side*5, 0), parent=g)
            self.capsule("arm", .042*u, .64*u, m, loc=(0, 0, -.29*u), parent=arm)
        return g

    def import_model(self, path, height=None, loc=(0, 0, 0), rot=(0, 0, 0)):
        """Bring in a .glb .gltf .fbx .obj .stl .usd or .blend, stand it on the floor, scale to height."""
        p = pathlib.Path(path); p = p if p.is_absolute() else self.folder / p
        before, ext = set(bpy.data.objects), p.suffix.lower()
        if ext == ".blend":
            with bpy.data.libraries.load(str(p)) as (src, dst): dst.objects = src.objects
            for o in dst.objects: bpy.context.collection.objects.link(o)
        else:
            {".glb": lambda f: bpy.ops.import_scene.gltf(filepath=f), ".gltf": lambda f: bpy.ops.import_scene.gltf(filepath=f),
             ".fbx": lambda f: bpy.ops.import_scene.fbx(filepath=f), ".obj": lambda f: bpy.ops.wm.obj_import(filepath=f),
             ".stl": lambda f: bpy.ops.wm.stl_import(filepath=f), ".usd": lambda f: bpy.ops.wm.usd_import(filepath=f),
             ".usdz": lambda f: bpy.ops.wm.usd_import(filepath=f)}[ext](str(p))
        new = [o for o in bpy.data.objects if o not in before]
        for o in [o for o in new if o.type in ("CAMERA", "LIGHT")]: new.remove(o); bpy.data.objects.remove(o)
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
        lo, hi = Vector(map(min, zip(*pts))), Vector(map(max, zip(*pts)))
        s = height / (hi.z - lo.z) if height else 1
        holder, inner = self.group(p.stem, loc, rot), self.group("fit")
        inner.parent = holder; inner.scale = (s, s, s)
        inner.location = (-s*(lo.x+hi.x)/2, -s*(lo.y+hi.y)/2, -s*lo.z)
        for o in new:
            if o.parent is None: o.parent = inner
        return holder

    # ------------------------------------------------------------ stage and light
    def studio(self, color="#0a0f18", floor="gloss", size=1.0, wall=True):
        """Floor and curved backdrop. size = subject height. floor: gloss, matte, wet or mirror."""
        m = self.mat("matte", color, rough={"gloss": .22, "matte": .8, "wet": .1, "mirror": .02}[floor], coat=0 if floor == "matte" else .3)
        w, back, r, top = size*40, size*9, size*3, size*22
        if not wall: return self.plane("floor", w*2, w*2, m)
        prof = [(-size*30, 0), (back-r, 0)] + [(back-r+r*math.sin(a), r-r*math.cos(a)) for a in (math.pi/2*i/16 for i in range(1, 17))] + [(back, top)]
        v = [(x, y, z) for y, z in prof for x in (-w, w)]
        return self.mesh("backdrop", v, [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(prof)-1)], m, smooth=60)

    def light(self, setup, target, size, front=0, level=1.0, spin=0):
        """Place a named lighting setup round the subject. spin = degrees the lights travel during the shot."""
        import difflib
        if setup not in LIGHTS:
            raise ValueError(f"Unknown light '{setup}'. Did you mean: {', '.join(difflib.get_close_matches(setup, LIGHTS, cutoff=.3)) or ', '.join(LIGHTS)}?")
        spec, rig = LIGHTS[setup], self.group("lights", target, (0, 0, front))
        for i, L in enumerate(spec["lamps"]):
            az, el, d = math.radians(L["az"]), math.radians(L["el"]), L["d"] * size
            pos = Vector((math.sin(az)*math.cos(el), -math.cos(az)*math.cos(el), math.sin(el))) * d
            self.lamp(f"lamp {i}", pos, (0, 0, 0), L["w"]*size, L["h"]*size, L["level"]*level, L["rgb"], parent=rig, seen=L.get("seen", False))
        if spin: self.animate(rig, "rotation_euler", [(0, (0, 0, math.radians(front - spin/2))), (self.seconds, (0, 0, math.radians(front + spin/2)))], "smooth")
        self.sky(spec["sky"][:3], spec["sky"][3] * level)
        return rig

    def lamp(self, name, loc, aim, w, h, level=1.0, color=(1, 1, 1), parent=None, seen=False):
        """A soft panel light. level 1 = correct exposure at the point it aims at."""
        a = bpy.data.lights.new(name, "AREA"); a.shape, a.size, a.size_y = "RECTANGLE", w, h
        v = Vector(aim) - Vector(loc); a.energy = 9.87 * v.length_squared * level; a.color = rgb(color)
        o = self._obj(name, a, None, loc, parent=parent); o.rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
        o.visible_camera = seen
        return o

    def sky(self, color, strength, visible=None):
        """Colour of the surroundings. visible=False keeps its light but leaves the background black."""
        w = bpy.context.scene.world or bpy.data.worlds.new("sky"); bpy.context.scene.world = w; w.use_nodes = True
        b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
        b.inputs[0].default_value = (*rgb(color), 1); b.inputs[1].default_value = strength
        if visible is not None: w.cycles_visibility.camera = visible

    def hdri(self, path, strength=1.0, turn=0):
        """Light everything from a 360 photo (.hdr or .exr)."""
        self.sky((1, 1, 1), strength); nt = bpy.context.scene.world.node_tree
        e, m, c = (nt.nodes.new(f"ShaderNode{x}") for x in ("TexEnvironment", "Mapping", "TexCoord"))
        e.image = bpy.data.images.load(str(self.folder / path)); m.inputs["Rotation"].default_value[2] = math.radians(turn)
        nt.links.new(c.outputs["Generated"], m.inputs[0]); nt.links.new(m.outputs[0], e.inputs[0])
        nt.links.new(e.outputs[0], next(n for n in nt.nodes if n.type == "BACKGROUND").inputs[0])

    # ------------------------------------------------------------ animation (times in seconds from the shot's start)
    def animate(self, obj, prop, keys, ease="smooth"):
        """keys = [(seconds, value), ...] or a function of seconds. Written on every frame, so what you see is exact."""
        def at(s):
            if callable(keys): return keys(s)
            if s <= keys[0][0]: return keys[0][1]
            for (a, x), (b, y) in zip(keys, keys[1:]):
                if s <= b:
                    t = EASE[ease]((s-a) / max(1e-9, b-a))
                    return tuple(p+(q-p)*t for p, q in zip(x, y)) if hasattr(x, "__len__") else x+(y-x)*t
            return keys[-1][1]
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
        owner, name = obj, prop
        for f in range(-1, self.frames + 2):
            setattr(owner, name, at(f / self.fps)); owner.keyframe_insert(name, frame=f + 1)

    def spin(self, obj, turns=1, axis="z", start=0):
        i = "xyz".index(axis); base = tuple(obj.rotation_euler)
        def r(s):
            v = list(base); v[i] += math.radians(start) + 2*math.pi*turns*s/self.seconds; return v
        self.animate(obj, "rotation_euler", r)

    def walk(self, person, speed=1.3, heading=0):
        """Walk forward. heading 0 = toward -Y. Give the shot "travels": true so the camera goes along."""
        a, base = math.radians(heading), Vector(person.location)
        self.animate(person, "location", lambda s: tuple(base + Vector((math.sin(a), -math.cos(a), 0))*speed*(s - self.seconds/2) + Vector((0, 0, .018*abs(math.cos(s*5.6))))))
        for c in person.children:
            if c.name.split()[0] in ("leg", "arm"):
                k = (1 if " 1" in c.name and "-1" not in c.name else -1) * (1 if c.name.startswith("leg") else -.8)
                rest = tuple(c.rotation_euler)
                self.animate(c, "rotation_euler", lambda s, k=k, rest=rest: (rest[0] + math.radians(26)*k*math.sin(s*5.6), rest[1], rest[2]))
