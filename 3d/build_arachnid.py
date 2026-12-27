"""
ARACHNID-1 Real-World Web Shooter — Parametric Blender 4.0 Builder & Renderer
Scale: 1 Blender unit = 100 mm (so 1.48 units = 148 mm real wrist length).
Exports:
  - arachnid_1_web_shooter.blend
  - arachnid_1_web_shooter.glb
  - arachnid_1_chassis.stl
  - render_hero.png (1280x720)
  - render_exploded.png (1280x720)
  - render_side_ortho.png (1280x720)
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Euler

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
ARTIFACT_DIR = os.path.join(os.path.dirname(OUT_DIR), "renders")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(ARTIFACT_DIR, exist_ok=True)

# -------------------- HELPERS --------------------
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def ensure_collection(name, parent=None):
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col

def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj

def make_mat(name, base_color, metallic=0.0, roughness=0.35, coat=0.0,
             transmission=0.0, ior=1.45, emission=None, emission_strength=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    bsdf.inputs["IOR"].default_value = ior
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat

def add_bevel(obj, width=0.012, segments=3):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(28)
    bpy.context.view_layer.objects.active = obj
    for p in obj.data.polygons:
        p.use_smooth = True
    return mod

def create_box(name, size, loc, mat, col, bevel=0.012, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        obj.data.materials.append(mat)
    if bevel > 0:
        add_bevel(obj, width=bevel, segments=3)
    return link_obj(obj, col)

def create_cyl(name, radius, depth, loc, mat, col, verts=48, rot=(0, 0, 0), bevel=0.004):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    if bevel > 0:
        add_bevel(obj, width=bevel, segments=2)
    else:
        for p in obj.data.polygons:
            p.use_smooth = True
    return link_obj(obj, col)

def create_tube(name, points, radius, mat, col, bevel_res=8):
    curve_data = bpy.data.curves.new(name + "_curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 16
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = bevel_res
    spline = curve_data.splines.new("NURBS")
    spline.points.add(len(points) - 1)
    for i, pt in enumerate(points):
        spline.points[i].co = (pt[0], pt[1], pt[2], 1.0)
    spline.use_endpoint_u = True
    obj = bpy.data.objects.new(name, curve_data)
    if mat:
        obj.data.materials.append(mat)
    return link_obj(obj, col)

def add_hex_bolt(name, loc, rot, mat, col, r=0.016, h=0.014):
    head = create_cyl(name, r, h, loc, mat, col, verts=6, rot=rot, bevel=0.002)
    return head

def look_at(obj, target):
    direction = Vector(target) - obj.location
    rot_quat = direction.to_track_quat("-Z", "Y")
    obj.rotation_euler = rot_quat.to_euler()

# -------------------- BUILD MODEL --------------------
def build_scene():
    reset_scene()
    scene = bpy.context.scene

    # Materials (physically calibrated PBR!)
    m_alu_dark = make_mat("Al_7075_Gunmetal", (0.10, 0.11, 0.13), metallic=0.92, roughness=0.28, coat=0.15)
    m_alu_raw  = make_mat("Al_7075_Machined", (0.64, 0.66, 0.70), metallic=0.96, roughness=0.22)
    m_red_anod = make_mat("Anodized_Crimson", (0.62, 0.055, 0.055), metallic=0.88, roughness=0.24, coat=0.35)
    m_steel    = make_mat("Steel_CO2_Brushed", (0.76, 0.78, 0.81), metallic=0.98, roughness=0.19)
    m_ti       = make_mat("Titanium_6Al4V", (0.42, 0.43, 0.46), metallic=0.95, roughness=0.26)
    m_brass    = make_mat("Brass_Valve_Fitting", (0.78, 0.57, 0.21), metallic=0.97, roughness=0.22)
    m_copper   = make_mat("Copper_Coil", (0.78, 0.34, 0.18), metallic=0.95, roughness=0.28)
    m_dyneema  = make_mat("Dyneema_SK99_Braid", (0.88, 0.90, 0.93), metallic=0.05, roughness=0.48)
    m_strap    = make_mat("Kevlar_Strap_Matte", (0.045, 0.048, 0.055), metallic=0.0, roughness=0.86)
    m_rubber   = make_mat("Grip_Elastomer", (0.03, 0.032, 0.036), metallic=0.0, roughness=0.72)
    m_glass    = make_mat("Polycarb_Window", (0.90, 0.96, 1.0), metallic=0.0, roughness=0.02, coat=0.4, transmission=0.92, ior=1.49, alpha=0.20)
    m_led_g    = make_mat("LED_Ready_Green", (0.08, 0.95, 0.42), metallic=0.0, roughness=0.2, emission=(0.08, 0.95, 0.42), emission_strength=9.0)
    m_led_r    = make_mat("LED_Warn_Red", (0.95, 0.12, 0.10), metallic=0.0, roughness=0.2, emission=(0.95, 0.12, 0.10), emission_strength=7.0)
    m_floor    = make_mat("Studio_Cyclorama", (0.035, 0.038, 0.045), metallic=0.08, roughness=0.52)

    # Assembly collections (grouped so Exploded view moves clean subassemblies!)
    c_chassis = ensure_collection("01_Chassis")
    c_co2     = ensure_collection("02_CO2_Cartridge")
    c_valve   = ensure_collection("03_Spool_Valve")
    c_spool   = ensure_collection("04_Dyneema_Spool")
    c_nozzle  = ensure_collection("05_Nozzle_Grapple")
    c_trigger = ensure_collection("06_Palm_Trigger")
    c_straps  = ensure_collection("07_Wrist_Straps")
    c_studio  = ensure_collection("99_Studio")

    # ===== 01. ERGONOMIC CNC CHASSIS (148 x 58 x 38 mm) =====
    # Curved lower wrist cradle plate
    cradle = create_box("Chassis_Base_Cradle", (1.44, 0.62, 0.07), (0.0, 0.0, -0.02), m_alu_dark, c_chassis, bevel=0.018)
    # Recessed polymer comfort liner underneath
    create_box("Chassis_Liner_Pad", (1.30, 0.54, 0.032), (0.0, 0.0, -0.068), m_rubber, c_chassis, bevel=0.012)
    # Upper armor spine housing
    create_box("Chassis_Center_Bridge", (1.06, 0.14, 0.24), (-0.02, 0.0, 0.13), m_alu_dark, c_chassis, bevel=0.018)
    # Rear bulkhead end-plate
    create_box("Chassis_Rear_Bulkhead", (0.12, 0.62, 0.26), (-0.64, 0.0, 0.12), m_alu_dark, c_chassis, bevel=0.018)
    # Front muzzle bulkhead
    create_box("Chassis_Front_Bulkhead", (0.14, 0.60, 0.27), (0.56, 0.0, 0.125), m_alu_dark, c_chassis, bevel=0.018)
    # Signature crimson anodized side rails
    create_box("Rail_Crimson_Left", (1.18, 0.048, 0.065), (-0.03, 0.305, 0.09), m_red_anod, c_chassis, bevel=0.012)
    create_box("Rail_Crimson_Right", (1.18, 0.048, 0.065), (-0.03, -0.305, 0.09), m_red_anod, c_chassis, bevel=0.012)
    # Top spine anodized accent plate + micro spider-chevron ribs
    create_box("Top_Accent_Plate", (0.72, 0.105, 0.032), (-0.06, 0.0, 0.258), m_red_anod, c_chassis, bevel=0.008)
    for i in range(4):
        create_box(f"Top_Cooling_Rib_{i}", (0.035, 0.13, 0.02), (-0.28 + i * 0.13, 0.0, 0.276), m_ti, c_chassis, bevel=0.004)
    # Status OLED bar & micro LEDs on outer left flank
    create_box("Status_Bezel", (0.28, 0.022, 0.055), (0.22, 0.322, 0.14), m_alu_raw, c_chassis, bevel=0.005)
    create_box("LED_Status_Green", (0.11, 0.018, 0.02), (0.27, 0.332, 0.14), m_led_g, c_chassis, bevel=0.003)
    create_box("LED_Status_Red", (0.05, 0.018, 0.02), (0.14, 0.332, 0.14), m_led_r, c_chassis, bevel=0.003)
    # M3 stainless socket bolts
    for x in (-0.64, -0.18, 0.24, 0.56):
        for y in (-0.26, 0.26):
            add_hex_bolt(f"Bolt_Top_{x:.2f}_{y:.2f}", (x, y, 0.256 if abs(x) > 0.4 else 0.025), (0, 0, 0), m_steel, c_chassis, r=0.017, h=0.016)
    for y in (-0.22, 0.22):
        add_hex_bolt(f"Bolt_Front_{y:.2f}", (0.635, y, 0.16), (0, math.pi / 2, 0), m_steel, c_chassis, r=0.016, h=0.015)

    # ===== 02. 12g LIQUID CO2 STEEL CARTRIDGE (Left bay, Y = +0.18) =====
    cy_co2, cz_co2 = 0.18, 0.155
    # Main cylinder body (83 mm total -> ~0.62 barrel + neck + domes)
    create_cyl("CO2_Body", 0.094, 0.58, (-0.18, cy_co2, cz_co2), m_steel, c_co2, verts=64, rot=(0, math.pi / 2, 0), bevel=0.008)
    # Rear rounded hemisphere cap
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.094, location=(-0.47, cy_co2, cz_co2))
    cap = bpy.context.active_object
    cap.name = "CO2_Rear_Dome"
    cap.scale = (0.72, 1.0, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    cap.data.materials.append(m_steel)
    for p in cap.data.polygons: p.use_smooth = True
    link_obj(cap, c_co2)
    # Tapered front shoulder cone
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.094, radius2=0.044, depth=0.14, location=(0.18, cy_co2, cz_co2), rotation=(0, math.pi / 2, 0))
    sh = bpy.context.active_object
    sh.name = "CO2_Shoulder"
    sh.data.materials.append(m_steel)
    add_bevel(sh, 0.005, 2)
    link_obj(sh, c_co2)
    # Anodized crimson identity band on cartridge
    create_cyl("CO2_Stripe_Band", 0.096, 0.055, (-0.28, cy_co2, cz_co2), m_red_anod, c_co2, verts=64, rot=(0, math.pi / 2, 0), bevel=0.003)
    # Knurled brass piercing collar
    create_cyl("CO2_Brass_Collar", 0.068, 0.095, (0.295, cy_co2, cz_co2), m_brass, c_co2, verts=24, rot=(0, math.pi / 2, 0), bevel=0.004)
    # Rear retention cap with hex drive
    create_cyl("CO2_Retainer_Cap", 0.088, 0.048, (-0.565, cy_co2, cz_co2), m_brass, c_co2, verts=6, rot=(0, math.pi / 2, 0), bevel=0.005)
    # Machined clamp cradle rings holding CO2 bottle
    for cx in (-0.38, -0.02):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.101, minor_radius=0.015, major_segments=48, minor_segments=16,
                                         location=(cx, cy_co2, cz_co2), rotation=(0, math.pi / 2, 0))
        ring = bpy.context.active_object
        ring.name = f"CO2_Clamp_Ring_{cx:.2f}"
        ring.data.materials.append(m_ti)
        for p in ring.data.polygons: p.use_smooth = True
        link_obj(ring, c_co2)

    # ===== 03. CNC HIGH-PRESSURE SPOOL VALVE & TRANSFER TUBE =====
    create_box("Valve_Manifold_Block", (0.24, 0.24, 0.20), (0.40, 0.06, 0.145), m_brass, c_valve, bevel=0.014)
    create_cyl("Solenoid_Coil_Cap", 0.062, 0.11, (0.38, 0.08, 0.285), m_red_anod, c_valve, verts=36, bevel=0.006)
    create_cyl("Solenoid_Top_Nut", 0.028, 0.036, (0.38, 0.08, 0.352), m_alu_raw, c_valve, verts=6, bevel=0.003)
    # Copper coil wind band
    create_cyl("Valve_Copper_Band", 0.064, 0.038, (0.38, 0.08, 0.285), m_copper, c_valve, verts=36, bevel=0.002)
    # Pressure relief plug on top
    create_cyl("Valve_Relief_Plug", 0.026, 0.04, (0.46, 0.16, 0.25), m_steel, c_valve, verts=6, bevel=0.003)
    # Transfer pipe curving cleanly from CO2 collar to valve block & onward to barrel
    create_tube("CO2_Transfer_Tube",
                [(0.31, cy_co2, cz_co2), (0.35, 0.18, 0.23), (0.42, 0.12, 0.21), (0.44, 0.06, 0.16)],
                0.017, m_steel, c_valve)
    create_tube("Valve_To_Barrel_Line",
                [(0.50, 0.06, 0.15), (0.55, 0.02, 0.15), (0.61, 0.0, 0.15)],
                0.021, m_brass, c_valve)

    # ===== 04. DUAL MICRO-SPOOL DYNEEMA SK99 DRUM (Right bay, Y = -0.185) =====
    cy_sp, cz_sp = -0.185, 0.145
    # Spool axle
    create_cyl("Spool_Axle", 0.024, 0.78, (-0.08, cy_sp, cz_sp), m_steel, c_spool, verts=32, rot=(0, math.pi / 2, 0), bevel=0.003)
    # Anodized crimson spool flanges
    for fx in (-0.42, -0.06, 0.28):
        create_cyl(f"Spool_Flange_{fx:.2f}", 0.105, 0.028, (fx, cy_sp, cz_sp), m_red_anod, c_spool, verts=48, rot=(0, math.pi / 2, 0), bevel=0.005)
    # Tightly wound UHMWPE Dyneema line ribs (2 compact wound packs)
    for pack_x in (-0.24, 0.11):
        for r_idx in range(11):
            rx = pack_x - 0.13 + r_idx * 0.026
            bpy.ops.mesh.primitive_torus_add(major_radius=0.082, minor_radius=0.0135, major_segments=42, minor_segments=12,
                                             location=(rx, cy_sp, cz_sp), rotation=(0, math.pi / 2, 0))
            strand = bpy.context.active_object
            strand.name = f"Dyneema_Coil_{pack_x:.2f}_{r_idx}"
            strand.data.materials.append(m_dyneema)
            for p in strand.data.polygons: p.use_smooth = True
            link_obj(strand, c_spool)
    # Smoked polycarbonate curved viewing shroud over right bay
    shroud = create_box("Polycarb_Spool_Cover", (0.76, 0.23, 0.018), (-0.07, cy_sp, 0.268), m_glass, c_spool, bevel=0.006, rot=(0.14, 0, 0))
    # Retaining bezel strips
    create_box("Cover_Frame_Front", (0.04, 0.24, 0.028), (0.31, cy_sp, 0.262), m_ti, c_spool, bevel=0.005)
    create_box("Cover_Frame_Rear", (0.04, 0.24, 0.028), (-0.45, cy_sp, 0.262), m_ti, c_spool, bevel=0.005)

    # ===== 05. COAXIAL BARREL & BARBED TI-6AL-4V MICRO-GRAPPLE =====
    bz = 0.145
    create_cyl("Barrel_Main", 0.072, 0.34, (0.74, 0.0, bz), m_ti, c_nozzle, verts=48, rot=(0, math.pi / 2, 0), bevel=0.006)
    create_cyl("Barrel_Flange_Collar", 0.095, 0.055, (0.64, 0.0, bz), m_alu_raw, c_nozzle, verts=32, rot=(0, math.pi / 2, 0), bevel=0.005)
    create_cyl("Barrel_Crimson_Ring", 0.078, 0.042, (0.81, 0.0, bz), m_red_anod, c_nozzle, verts=48, rot=(0, math.pi / 2, 0), bevel=0.004)
    create_cyl("Barrel_Muzzle_Tip", 0.064, 0.08, (0.92, 0.0, bz), m_steel, c_nozzle, verts=48, rot=(0, math.pi / 2, 0), bevel=0.005)
    # Recessed bore illusion
    create_cyl("Barrel_Bore_Dark", 0.040, 0.02, (0.956, 0.0, bz), m_rubber, c_nozzle, verts=32, rot=(0, math.pi / 2, 0), bevel=0.0)
    # Folding 4-prong barbed titanium micro-grapple dart poised at tip!
    create_cyl("Grapple_Shaft", 0.015, 0.26, (1.06, 0.0, bz), m_steel, c_nozzle, verts=24, rot=(0, math.pi / 2, 0), bevel=0.002)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.036, radius2=0.004, depth=0.095, location=(1.21, 0.0, bz), rotation=(0, math.pi / 2, 0))
    tip = bpy.context.active_object
    tip.name = "Grapple_Penetrator_Tip"
    tip.data.materials.append(m_ti)
    add_bevel(tip, 0.002, 1)
    link_obj(tip, c_nozzle)
    for k in range(4):
        ang = k * math.pi / 2 + math.pi / 4
        dy = math.cos(ang) * 0.068
        dz = math.sin(ang) * 0.068
        prong = create_tube(f"Grapple_Barb_{k}",
                            [(1.15, math.cos(ang)*0.014, bz + math.sin(ang)*0.014),
                             (1.09, dy * 0.72, bz + dz * 0.72),
                             (1.01, dy * 1.15, bz + dz * 1.15)],
                            0.011, m_ti, c_nozzle, bevel_res=6)
    # Subtle micro-guide wire connecting spool bay to muzzle barrel
    create_tube("Dyneema_Feed_Line",
                [(0.24, cy_sp, cz_sp + 0.06), (0.48, -0.10, 0.14), (0.72, -0.04, 0.135), (0.98, 0.0, bz)],
                0.0055, m_dyneema, c_nozzle, bevel_res=6)

    # ===== 06. PALM DOUBLE-TAP HALL-EFFECT TRIGGER =====
    create_tube("Trigger_Arm_Left",
                [(0.52, 0.08, -0.03), (0.74, 0.07, -0.08), (1.02, 0.055, -0.095)],
                0.013, m_red_anod, c_trigger)
    create_tube("Trigger_Arm_Right",
                [(0.52, -0.08, -0.03), (0.74, -0.07, -0.08), (1.02, -0.055, -0.095)],
                0.013, m_red_anod, c_trigger)
    # Brushed aluminum hexagonal palm button
    create_cyl("Palm_Trigger_Pad", 0.095, 0.034, (1.06, 0.0, -0.098), m_alu_raw, c_trigger, verts=6, bevel=0.006)
    create_cyl("Palm_Trigger_Inlay", 0.062, 0.014, (1.06, 0.0, -0.080), m_rubber, c_trigger, verts=6, bevel=0.003)
    # LED ready ring around palm button
    bpy.ops.mesh.primitive_torus_add(major_radius=0.076, minor_radius=0.0055, major_segments=36, minor_segments=10, location=(1.06, 0.0, -0.080))
    pled = bpy.context.active_object
    pled.name = "Palm_Trigger_LED"
    pled.data.materials.append(m_led_g)
    link_obj(pled, c_trigger)

    # ===== 07. WOVEN KEVLAR WRIST CUFF STRAPS =====
    for sx in (-0.42, 0.24):
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.295, depth=0.19,
                                            location=(sx, 0.0, -0.22), rotation=(0, math.pi / 2, 0), end_fill_type="NOTHING")
        st = bpy.context.active_object
        st.name = f"Wrist_Strap_{sx:.2f}"
        st.scale = (1.0, 0.94, 0.62) # sleek elliptical forearm fit: wider Y, low-profile Z
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        sol = st.modifiers.new("Solidify", "SOLIDIFY")
        sol.thickness = 0.028
        sol.offset = 1.0
        add_bevel(st, 0.005, 2)
        st.data.materials.append(m_strap)
        for p in st.data.polygons: p.use_smooth = True
        link_obj(st, c_straps)
        # Flush anodized buckle clasp on outer flank
        create_box(f"Strap_Buckle_{sx:.2f}", (0.21, 0.042, 0.085), (sx, 0.285, -0.22), m_ti, c_straps, bevel=0.008)
        create_box(f"Strap_Buckle_R_{sx:.2f}", (0.21, 0.042, 0.085), (sx, -0.285, -0.22), m_ti, c_straps, bevel=0.008)

    # ===== 99. STUDIO FLOOR & THREE-POINT LIGHTING =====
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, -0.495))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    floor.data.materials.append(m_floor)
    link_obj(floor, c_studio)

    # Subtle pedestal plinth resting flush under wrist cuff
    create_cyl("Display_Plinth", 1.58, 0.06, (0.15, 0.0, -0.465), m_alu_dark, c_studio, verts=64, bevel=0.015)

    # World ambient subtle slate
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.025, 0.03, 0.042, 1.0)
    bg.inputs["Strength"].default_value = 0.8

    def add_area_light(name, loc, target, energy, size, color=(1, 1, 1)):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        lobj.location = loc
        look_at(lobj, target)
        link_obj(lobj, c_studio)
        return lobj

    add_area_light("Key_Warm",   (2.6, -2.5, 2.8), (0.15, 0.0, 0.08), 160, 1.8, (1.0, 0.96, 0.91))
    add_area_light("Rim_Cool",   (-2.4, 2.6, 2.0), (0.1, 0.0, 0.1),   140, 1.5, (0.76, 0.86, 1.0))
    add_area_light("Top_Strip",  (0.2, 0.1, 3.6),  (0.15, 0.0, 0.0),   95, 2.4, (0.95, 0.97, 1.0))
    add_area_light("Fill_Side",  (1.8, 2.4, 0.9),  (0.15, 0.0, 0.08),  45, 1.6, (0.90, 0.93, 1.0))

    # Camera
    cam_data = bpy.data.cameras.new("MainCam")
    cam_data.lens = 52
    cam_obj = bpy.data.objects.new("MainCam", cam_data)
    link_obj(cam_obj, c_studio)
    scene.camera = cam_obj

    # Cycles CPU fast high-quality settings
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 96
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = 0.15

    return scene, cam_obj, {
        "chassis": c_chassis, "co2": c_co2, "valve": c_valve,
        "spool": c_spool, "nozzle": c_nozzle, "trigger": c_trigger, "straps": c_straps
    }

def render_to(scene, filename):
    p_out = os.path.join(OUT_DIR, filename)
    p_art = os.path.join(ARTIFACT_DIR, filename)
    scene.render.filepath = p_out
    bpy.ops.render.render(write_still=True)
    # Copy to artifact directory for direct inline viewing
    import shutil
    shutil.copy2(p_out, p_art)
    print(f"RENDERED: {p_out} & copied to artifact dir")

def shift_collection(col, delta):
    dx, dy, dz = delta
    for obj in col.objects:
        obj.location.x += dx
        obj.location.y += dy
        obj.location.z += dz

def main():
    scene, cam, cols = build_scene()

    # Save native Blender file (.blend)
    blend_path = os.path.join(OUT_DIR, "arachnid_1_web_shooter.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"SAVED BLEND: {blend_path}")

    # Export GLB (without studio floor/lights)
    bpy.ops.object.select_all(action="DESELECT")
    for k in ("chassis", "co2", "valve", "spool", "nozzle", "trigger", "straps"):
        for obj in cols[k].objects:
            obj.select_set(True)
    glb_path = os.path.join(OUT_DIR, "arachnid_1_web_shooter.glb")
    try:
        bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", use_selection=True)
        print(f"EXPORTED GLB: {glb_path}")
    except Exception as e:
        print("GLB export warning:", e)

    # Export STL of main printable chassis only
    bpy.ops.object.select_all(action="DESELECT")
    for obj in cols["chassis"].objects:
        if obj.type == "MESH":
            obj.select_set(True)
    stl_path = os.path.join(OUT_DIR, "arachnid_1_chassis.stl")
    try:
        bpy.ops.export_mesh.stl(filepath=stl_path, use_selection=True, global_scale=100.0) # mm!
        print(f"EXPORTED STL: {stl_path}")
    except Exception as e:
        print("STL export warning:", e)

    # === 1. HERO 3/4 STUDIO RENDER (Spool & Grapple Side) ===
    cam.data.type = "PERSP"
    cam.data.lens = 50
    cam.location = (2.15, -1.78, 1.02)
    look_at(cam, (0.18, 0.0, 0.02))
    render_to(scene, "render_hero.png")

    # === 2. CO2 & VALVE 3/4 STUDIO RENDER (Opposite Flank) ===
    cam.data.lens = 50
    cam.location = (2.05, 1.85, 1.05)
    look_at(cam, (0.16, 0.04, 0.06))
    render_to(scene, "render_co2_side.png")

    # === 3. EXPLODED ASSEMBLY VIEW ===
    offsets = {
        "co2":     (-0.18,  0.34,  0.30),
        "valve":   ( 0.08,  0.02,  0.42),
        "spool":   (-0.08, -0.36,  0.26),
        "nozzle":  ( 0.44,  0.00,  0.06),
        "trigger": ( 0.28,  0.00, -0.14),
        "straps":  ( 0.00,  0.00, -0.22)
    }
    for k, d in offsets.items():
        shift_collection(cols[k], d)
    # Lower studio floor & plinth so exploded cuff straps float cleanly above pedestal
    bpy.data.objects["Studio_Floor"].location.z -= 0.30
    bpy.data.objects["Display_Plinth"].location.z -= 0.30

    cam.data.lens = 40
    cam.location = (2.65, -2.48, 1.48)
    look_at(cam, (0.18, 0.0, 0.12))
    render_to(scene, "render_exploded.png")

    # Restore offsets & floor for clean ortho elevation
    bpy.data.objects["Studio_Floor"].location.z += 0.30
    bpy.data.objects["Display_Plinth"].location.z += 0.30
    for k, d in offsets.items():
        shift_collection(cols[k], (-d[0], -d[1], -d[2]))

    # === 4. SIDE ORTHOGRAPHIC ENGINEERING VIEW ===
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.65
    cam.location = (0.22, -3.2, 0.00)
    look_at(cam, (0.22, 0.0, 0.00))
    scene.cycles.samples = 42
    render_to(scene, "render_side_ortho.png")

if __name__ == "__main__":
    main()
