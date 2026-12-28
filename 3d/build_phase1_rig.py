"""
ARACHNID-1 — Phase 1 Benchtop Load-Cell & Low-Pressure Test Rig (Blender 4.0)
Scale: 1 Blender unit = 100 mm (600 mm extrusion rail = 6.0 units).
Exports:
  - 3d/phase1_test_jig.stl (clamping saddle & load-cell bracket)
  - renders/render_phase1_rig.png (1280x720 Cycles studio shot)
"""
import math
import os
import shutil
import bpy
from mathutils import Vector

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
RENDERS_DIR = os.path.join(os.path.dirname(OUT_DIR), "renders")
ARTIFACT_DIR = "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/03b51917-138d-4229-a68d-0c194b2cbe36"
os.makedirs(RENDERS_DIR, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, metallic=0.0, roughness=0.35, coat=0.0,
             transmission=0.0, alpha=1.0, emission=None, em_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
    if "Transmission Weight" in b.inputs:
        b.inputs["Transmission Weight"].default_value = transmission
    if "Alpha" in b.inputs:
        b.inputs["Alpha"].default_value = alpha
    if emission and "Emission Color" in b.inputs:
        b.inputs["Emission Color"].default_value = (*emission, 1.0)
        b.inputs["Emission Strength"].default_value = em_strength
    return m


def add_bevel(obj, w=0.01, segs=2):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = w
    mod.segments = segs
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(30)
    for p in obj.data.polygons:
        p.use_smooth = True


def box(name, size, loc, mat, bevel=0.01, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    if bevel > 0:
        add_bevel(o, bevel, 2)
    return o


def cyl(name, r, h, loc, mat, verts=40, rot=(0, 0, 0), bevel=0.005):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    if bevel > 0:
        add_bevel(o, bevel, 2)
    else:
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def main():
    reset_scene()
    scene = bpy.context.scene

    m_ext     = make_mat("Alu_2020", (0.64, 0.67, 0.72), metallic=0.95, roughness=0.28)
    m_dark    = make_mat("Anod_Gunmetal", (0.09, 0.10, 0.12), metallic=0.90, roughness=0.30, coat=0.15)
    m_red     = make_mat("Anod_Crimson", (0.65, 0.06, 0.06), metallic=0.86, roughness=0.24, coat=0.3)
    m_brass   = make_mat("Brass_Gauge", (0.80, 0.58, 0.22), metallic=0.96, roughness=0.22)
    m_pcb     = make_mat("PCB_Green", (0.06, 0.34, 0.16), metallic=0.1, roughness=0.42)
    m_dyneema = make_mat("Dyneema_Line", (0.92, 0.94, 0.97), metallic=0.0, roughness=0.45)
    m_rubber  = make_mat("Rubber_Foot", (0.03, 0.032, 0.036), metallic=0.0, roughness=0.80)
    m_dial    = make_mat("Gauge_Face", (0.92, 0.92, 0.90), metallic=0.0, roughness=0.35)
    m_glass   = make_mat("Blast_Shield", (0.88, 0.95, 1.0), metallic=0.0, roughness=0.025, coat=0.45, transmission=0.92, alpha=0.18)
    m_led_g   = make_mat("LED_G", (0.10, 0.95, 0.45), emission=(0.10, 0.95, 0.45), em_strength=8.0)
    m_floor   = make_mat("Bench_Floor", (0.035, 0.039, 0.046), metallic=0.08, roughness=0.55)

    # 1. 600mm 2020 T-slot rail frame
    for y in (-0.85, 0.85):
        box(f"Rail_Long_{y:.2f}", (6.0, 0.20, 0.20), (0.0, y, 0.20), m_ext, bevel=0.012)
        for x in (-2.75, 2.75):
            cyl(f"Foot_{x:.2f}_{y:.2f}", 0.13, 0.10, (x, y, 0.05), m_rubber, verts=24, bevel=0.006)
    for x in (-2.6, 0.0, 2.6):
        box(f"Rail_Cross_{x:.2f}", (0.20, 1.50, 0.20), (x, 0.0, 0.20), m_ext, bevel=0.012)
    # Corner gussets
    for x in (-2.42, 2.42):
        for y in (-0.67, 0.67):
            box(f"Gusset_{x:.2f}_{y:.2f}", (0.18, 0.18, 0.18), (x, y, 0.20), m_dark, bevel=0.01)

    # 2. Printable Clamping Jig Saddle (Left end, X = -1.95)
    jig_parts = []
    jig_parts.append(box("Clamp_Saddle_Base", (0.95, 1.05, 0.14), (-1.95, 0.0, 0.37), m_dark, bevel=0.015))
    jig_parts.append(box("Clamp_Post_Rear", (0.16, 0.88, 0.48), (-2.34, 0.0, 0.66), m_dark, bevel=0.015))
    jig_parts.append(box("Clamp_Post_Front", (0.16, 0.88, 0.48), (-1.56, 0.0, 0.66), m_dark, bevel=0.015))
    # Mounted simplified ARACHNID-1 shooter pod inside clamp
    box("Shooter_Pod", (1.28, 0.56, 0.28), (-1.95, 0.0, 0.68), m_dark, bevel=0.02)
    box("Shooter_Rail_L", (1.08, 0.05, 0.06), (-1.95, 0.29, 0.68), m_red, bevel=0.008)
    box("Shooter_Rail_R", (1.08, 0.05, 0.06), (-1.95, -0.29, 0.68), m_red, bevel=0.008)
    cyl("Shooter_Muzzle", 0.085, 0.34, (-1.18, 0.0, 0.68), m_ext, rot=(0, math.pi / 2, 0), bevel=0.008)
    cyl("Shooter_Collar", 0.095, 0.05, (-1.10, 0.0, 0.68), m_red, rot=(0, math.pi / 2, 0), bevel=0.006)
    # Regulated <=8 bar brass air inlet & analog pressure gauge
    cyl("Air_Inlet_Fitting", 0.045, 0.28, (-2.62, 0.14, 0.68), m_brass, rot=(0, math.pi / 2, 0), bevel=0.004)
    cyl("Gauge_Body", 0.20, 0.08, (-2.42, 0.54, 1.02), m_brass, rot=(math.pi / 2, 0, 0), bevel=0.008)
    cyl("Gauge_Face", 0.165, 0.02, (-2.42, 0.495, 1.02), m_dial, rot=(math.pi / 2, 0, 0), bevel=0.0)
    box("Gauge_Needle", (0.015, 0.015, 0.13), (-2.42, 0.482, 1.05), m_red, bevel=0.0, rot=(0, 0.65, 0))
    cyl("Gauge_Stem", 0.032, 0.36, (-2.42, 0.54, 0.72), m_brass, bevel=0.003)

    # 3. Sliding Target Sled + Taut Dyneema Test Line
    box("Target_Sled_Plate", (0.58, 0.78, 0.10), (0.35, 0.0, 0.35), m_ext, bevel=0.01)
    box("Target_Anchor_Block", (0.28, 0.34, 0.42), (0.35, 0.0, 0.61), m_red, bevel=0.014)
    cyl("Line_Left_Span", 0.018, 1.44, (-0.38, 0.0, 0.68), m_dyneema, verts=20, rot=(0, math.pi / 2, 0), bevel=0.0)
    cyl("Line_Right_Span", 0.018, 1.56, (1.28, 0.0, 0.68), m_dyneema, verts=20, rot=(0, math.pi / 2, 0), bevel=0.0)

    # 4. Right Tower + 20 kg HX711 Straight-Bar Load Cell
    jig_parts.append(box("LC_Tower_Base", (0.48, 0.96, 0.14), (2.25, 0.0, 0.37), m_dark, bevel=0.015))
    jig_parts.append(box("LC_Tower_Wall", (0.18, 0.64, 0.74), (2.40, 0.0, 0.78), m_dark, bevel=0.015))
    # Straight-bar load cell beam (real 80 x 12.7 x 12.7 mm proportions!)
    box("Load_Cell_Beam", (0.52, 0.14, 0.14), (2.10, 0.0, 0.68), m_ext, bevel=0.008)
    cyl("LC_Hook_Eye", 0.065, 0.04, (1.92, 0.0, 0.68), m_brass, rot=(math.pi / 2, 0, 0), bevel=0.004)
    # HX711 Green PCB + XIAO MCU controller mounted on right rail
    box("HX711_PCB", (0.46, 0.32, 0.04), (2.18, -0.58, 0.33), m_pcb, bevel=0.005)
    box("XIAO_MCU", (0.28, 0.24, 0.06), (1.58, -0.58, 0.34), m_dark, bevel=0.006)
    box("MCU_LED", (0.06, 0.04, 0.025), (1.58, -0.58, 0.38), m_led_g, bevel=0.003)

    # 5. Clear 4mm Polycarbonate Blast Shield (operator front flank, Y = -0.98)
    box("Shield_Frame_L", (0.08, 0.08, 1.38), (-1.45, -1.00, 0.89), m_dark, bevel=0.008)
    box("Shield_Frame_R", (0.08, 0.08, 1.38), (1.45, -1.00, 0.89), m_dark, bevel=0.008)
    box("Shield_Frame_Top", (2.98, 0.08, 0.06), (0.0, -1.00, 1.56), m_dark, bevel=0.006)
    box("Polycarb_Shield", (2.82, 0.04, 1.24), (0.0, -1.00, 0.90), m_glass, bevel=0.004)

    # Export printable jig STL (clamping saddle + load-cell bracket)
    bpy.ops.object.select_all(action="DESELECT")
    for p in jig_parts:
        p.select_set(True)
    stl_path = os.path.join(OUT_DIR, "phase1_test_jig.stl")
    try:
        bpy.ops.export_mesh.stl(filepath=stl_path, use_selection=True, global_scale=100.0)
        print(f"EXPORTED STL: {stl_path}")
    except Exception as e:
        print("STL warning:", e)

    # Studio floor & lighting
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, 0.0))
    fl = bpy.context.active_object
    fl.data.materials.append(m_floor)

    world = bpy.data.worlds.new("W")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.025, 0.03, 0.042, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    def add_light(name, loc, tgt, energy, size, col=(1, 1, 1)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.size = size
        ld.color = col
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        look_at(lo, tgt)
        scene.collection.objects.link(lo)

    add_light("Key",  (3.2, -5.2, 4.4), (0.0, 0.0, 0.6), 420, 3.0, (1.0, 0.96, 0.91))
    add_light("Rim",  (-4.2, 4.5, 3.6), (0.0, 0.0, 0.6), 340, 2.5, (0.76, 0.87, 1.0))
    add_light("Top",  (0.0, 0.0, 6.2),  (0.0, 0.0, 0.5), 220, 4.0, (0.95, 0.97, 1.0))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 42
    cam = bpy.data.objects.new("Cam", cam_d)
    cam.location = (4.15, -5.55, 2.75)
    look_at(cam, (-0.1, -0.05, 0.68))
    scene.collection.objects.link(cam)
    scene.camera = cam

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = 0.1

    out_png = os.path.join(RENDERS_DIR, "render_phase1_rig.png")
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    if os.path.isdir(ARTIFACT_DIR):
        shutil.copy2(out_png, os.path.join(ARTIFACT_DIR, "render_phase1_rig.png"))
    print(f"RENDERED: {out_png}")


if __name__ == "__main__":
    main()
