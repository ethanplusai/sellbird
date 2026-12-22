"""Writes scene.json: a seed-pod still life. Run: python build_scene.py"""
import json, math
from pathlib import Path

def smooth(pts, n=8):
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i-1, 0)], pts[i], pts[i+1], pts[min(i+2, len(pts)-1)]
        for k in range(n):
            t = k / n
            out.append([round(0.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3), 5)
                        for a, b, c, d in zip(p0, p1, p2, p3)])
    return out + [list(pts[-1])]

def lerp(a, b, t): return [x+(y-x)*t for x, y in zip(a, b)]

VASE, DISH = [-0.5, 0, 0], [1.08, 0, -.25]
outer = smooth([[.30, 0], [.43, .07], [.57, .33], [.59, .58], [.48, .88], [.27, 1.14], [.185, 1.3], [.19, 1.4], [.25, 1.48]])
inner = smooth([[.215, 1.475], [.15, 1.38], [.145, 1.3], [.23, 1.14], [.43, .88], [.53, .58], [.5, .33], [.36, .1], [.2, .06]])
vase = [[0, 0]] + outer + inner + [[0, .06]]
dish = [[0, 0], [.16, 0]] + smooth([[.17, .03], [.34, .07], [.46, .16], [.50, .25]]) + smooth([[.475, .25], [.43, .17], [.32, .1], [.15, .065]]) + [[0, .06]]

M = {
  "glaze": {"base_color": [.035, .16, .15], "specular_roughness": .38, "coat_weight": .8, "coat_roughness": .08},
  "brass": {"base_color": [.86, .58, .25], "base_metalness": 1, "specular_roughness": .24},
  "stem": {"base_color": [.23, .15, .07], "specular_roughness": .5},
  "pod": {"base_color": [.86, .78, .62], "subsurface_weight": .85, "subsurface_color": [.93, .82, .62], "subsurface_radius": .05,
          "geometry_thin_walled": True, "specular_roughness": .3},
  "glass": {"base_color": [1, 1, 1], "transmission_weight": 1, "transmission_color": [.98, .62, .28], "transmission_depth": .5,
            "specular_roughness": 0, "specular_ior": 1.5},
  "berry": {"base_color": [.30, .012, .012], "specular_roughness": .3, "coat_weight": .4},
  "table": {"base_color": [.20, .115, .065], "specular_roughness": .42},
  "wall": {"base_color": [.50, .43, .37], "specular_roughness": .8},
}
nodes = []
def mesh(name, geo, mat, t=(0, 0, 0), **kw):
    nodes.append({"type": "mesh", "name": name, "geometry": geo, "materials": [mat], "translation": list(t), **kw})

mesh("table", {"std": "rounded_box", "size": [7, .3, 5.8], "radius": .04}, "table", (0, -.15, 1.0))
mesh("wall", {"std": "box", "size": [16, 10, .1]}, "wall", (0, 2, -1.9))
mesh("vase", {"std": "revolve", "profile": vase, "segments": 128}, "glaze", VASE)
mesh("dish", {"std": "revolve", "profile": dish, "segments": 128}, "brass", DISH, scale=[.85]*3)
for i, (x, y, z, r) in enumerate([(.84, .20, -.18, .14), (1.08, .215, -.28, .13), (1.02, .20, -.04, .115)]):
    mesh(f"berry{i}", {"std": "sphere", "radius": r*.85, "segments": 64, "rings": 32}, "berry", [DISH[0]+(x-.95)*.85, y*.85, DISH[2]+(z+.2)*.85])
mesh("marble", {"std": "sphere", "radius": .22, "segments": 128, "rings": 64}, "glass", (.32, .22, .95))

circle = [[.013*math.cos(a), .013*math.sin(a)] for a in (2*math.pi*k/12 for k in range(13))]
circle[-1] = circle[0]
stems = [([.03, .2, 0], [.05, 1.5, .02], [.30, 2.05, .05], [.72, 2.42, .10]),
         ([-.04, .2, 0], [-.04, 1.5, 0], [-.18, 2.1, -.05], [-.22, 2.72, -.08]),
         ([.0, .2, .03], [.0, 1.5, .05], [-.35, 1.95, .16], [-.80, 2.18, .22])]
for s, ctrl in enumerate(stems):
    path = [[a+b for a, b in zip(p, VASE)] for p in smooth(ctrl, 10)]
    mesh(f"stem{s}", {"std": "sweep", "profile": circle, "path": path,
         "scale": [1-.55*i/(len(path)-1) for i in range(len(path))]}, "stem")
    free = path[13:]
    for k in range(5):
        p = free[round(2 + k*(len(free)-3)/4)]
        side = 1 if k % 2 else -1
        r = .15 - .012*k
        off = [side*r*.75, r*.55, side*.05]
        c = [a+b for a, b in zip(p, off)]
        mesh(f"twig{s}_{k}", {"std": "sweep", "profile": circle, "path": [p, lerp(p, c, .5)], "scale": .4}, "stem")
        mesh(f"pod{s}_{k}", {"std": "sphere", "radius": r, "segments": 64, "rings": 32}, "pod", c,
             scale=[.82, 1, .06], rotation={"euler": [.15*side, .5*side + .25*k - .4, -.6*side]})

# --- camera and lights -------------------------------------------------
CAM = {"pos": [.2, 1.55, 9.6], "target": [0, 1.22, 0],
       "inputs": {"lens": 85, "use_dof": True, "aperture_fstop": .6, "aperture_blades": 9}}
AIM, SUN = [0, 1.3, -.5], [-.55, .42, .72]          # window light: aim point, direction to the sun
at = lambda d: [a + d*k for a, k in zip(AIM, SUN)]
LIGHTS = [
  {"shape": "sun", "name": "sun", "translation": at(12), "target": AIM, "energy": 7.5, "temperature": 4300, "angle": .02},
  {"shape": "environment", "name": "sky", "color": [.55, .72, 1], "energy": .2},
  {"shape": "spot", "name": "podlight", "translation": [1.9, 3.8, -.9], "target": [-.5, 2.1, .1], "energy": 160, "radius": .15,
   "spot_size": .75, "spot_blend": .6, "color": [1, .8, .58]},
]
# Off-camera window: a board with 3x3 panes that shapes the sunlight
U, V, BAR = (-.92, 1.45), (-2.75, 1.15), .05
pw, ph = (U[1]-U[0]-2*BAR)/3, (V[1]-V[0]-2*BAR)/3
panes = []
for a in range(3):
    for b in range(3):
        x, y = U[0]+a*(pw+BAR), V[0]+b*(ph+BAR)
        panes.append([[x, y], [x+pw, y], [x+pw, y+ph], [x, y+ph]])
mesh("window", {"std": "extrude", "outline": [[-3.4, -3.2], [3.4, -3.2], [3.4, 3.2], [-3.4, 3.2]], "holes": panes, "depth": .05},
     "wall", at(6), target=AIM, visible_camera=False)
for l in LIGHTS: nodes.append({"type": "light", **l})
nodes.append({"type": "camera", "name": "cam", "translation": CAM["pos"], "target": CAM["target"], "focus_object": "vase",
              "material": {"program": "std/camera", "inputs": CAM["inputs"]}})
scene = {"version": 2, "composition": {"space": "3d", "view": {"program": "std/agx", "inputs": {"look": "medium_high_contrast", "exposure": .15}}}, "materials": {k: {"inputs": v} for k, v in M.items()}, "nodes": nodes,
         "render": {"resolution": [1600, 2000], "duration": 1, "camera": "cam"}}
Path(__file__).with_name("scene.json").write_text(json.dumps(scene, indent=1), encoding="utf-8")
