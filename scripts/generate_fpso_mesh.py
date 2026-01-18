import numpy as np
from pathlib import Path

def generate_mesh():
    # Liuhua 119 FPSO Parameters
    L = 246.25
    B = 48.90
    D = 26.60
    Draft = 17.50
    Displacement = 127340e3 # kg (127,340 tons)
    
    # Mesh settings
    nx = 50  # Number of segments in X (Length)
    ny = 10  # Number of segments in Y (Breadth)
    nz = 6   # Number of segments in Z (Depth)
    
    xs = np.linspace(-L/2, L/2, nx + 1)
    ys = np.linspace(-B/2, B/2, ny + 1)
    zs = np.linspace(0, D, nz + 1)
    
    out_dir = Path("calculix_fpso_dynamics/mesh")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "liuhua119_fpso.inp"
    
    nodes = []
    node_map = {} # (i, j, k) -> id
    
    # Generate all nodes on the surface of the box
    node_id = 1
    
    # Bottom (z=0)
    for i in range(nx + 1):
        for j in range(ny + 1):
            nodes.append((node_id, xs[i], ys[j], 0.0))
            node_map[('bottom', i, j)] = node_id
            node_id += 1
            
    # Deck (z=D)
    for i in range(nx + 1):
        for j in range(ny + 1):
            nodes.append((node_id, xs[i], ys[j], D))
            node_map[('deck', i, j)] = node_id
            node_id += 1
            
    # Port side (y = -B/2)
    for i in range(nx + 1):
        for k in range(1, nz): # exclude corners covered by bottom/deck
            nodes.append((node_id, xs[i], -B/2, zs[k]))
            node_map[('port', i, k)] = node_id
            node_id += 1
            
    # Starboard side (y = B/2)
    for i in range(nx + 1):
        for k in range(1, nz):
            nodes.append((node_id, xs[i], B/2, zs[k]))
            node_map[('starboard', i, k)] = node_id
            node_id += 1
            
    # Aft (x = -L/2)
    for j in range(1, ny): # exclude corners
        for k in range(1, nz):
            nodes.append((node_id, -L/2, ys[j], zs[k]))
            node_map[('aft', j, k)] = node_id
            node_id += 1
            
    # Fore (x = L/2)
    for j in range(1, ny):
        for k in range(1, nz):
            nodes.append((node_id, L/2, ys[j], zs[k]))
            node_map[('fore', j, k)] = node_id
            node_id += 1

    # Elements
    elements = []
    elem_id = 1
    
    # helper for mapping
    def get_node(face, i, j, k):
        # i: x-index, j: y-index, k: z-index
        if face == 'bottom': return node_map[('bottom', i, j)]
        if face == 'deck': return node_map[('deck', i, j)]
        if face == 'port': # y = 0
            if k == 0: return node_map[('bottom', i, 0)]
            if k == nz: return node_map[('deck', i, 0)]
            return node_map[('port', i, k)]
        if face == 'starboard': # y = ny
            if k == 0: return node_map[('bottom', i, ny)]
            if k == nz: return node_map[('deck', i, ny)]
            return node_map[('starboard', i, k)]
        if face == 'aft': # x = 0
            if k == 0: return node_map[('bottom', 0, j)]
            if k == nz: return node_map[('deck', 0, j)]
            if j == 0: return get_node('port', 0, 0, k)
            if j == ny: return get_node('starboard', 0, ny, k)
            return node_map[('aft', j, k)]
        if face == 'fore': # x = nx
            if k == 0: return node_map[('bottom', nx, j)]
            if k == nz: return node_map[('deck', nx, j)]
            if j == 0: return get_node('port', nx, 0, k)
            if j == ny: return get_node('starboard', nx, ny, k)
            return node_map[('fore', j, k)]
        return None

    # Bottom elements (z=0)
    for i in range(nx):
        for j in range(ny):
            elements.append((elem_id, [get_node('bottom', i, j, 0), get_node('bottom', i+1, j, 0), get_node('bottom', i+1, j+1, 0), get_node('bottom', i, j+1, 0)]))
            elem_id += 1
            
    # Deck elements (z=nz)
    for i in range(nx):
        for j in range(ny):
            elements.append((elem_id, [get_node('deck', i, j, nz), get_node('deck', i+1, j, nz), get_node('deck', i+1, j+1, nz), get_node('deck', i, j+1, nz)]))
            elem_id += 1
            
    # Side elements (Port: y=0)
    for i in range(nx):
        for k in range(nz):
            elements.append((elem_id, [get_node('port', i, 0, k), get_node('port', i+1, 0, k), get_node('port', i+1, 0, k+1), get_node('port', i, 0, k+1)]))
            elem_id += 1
            
    # Side elements (Starboard: y=ny)
    for i in range(nx):
        for k in range(nz):
            elements.append((elem_id, [get_node('starboard', i, ny, k), get_node('starboard', i+1, ny, k), get_node('starboard', i+1, ny, k+1), get_node('starboard', i, ny, k+1)]))
            elem_id += 1
            
    # Aft elements (x=0)
    for j in range(ny):
        for k in range(nz):
            elements.append((elem_id, [get_node('aft', 0, j, k), get_node('aft', 0, j+1, k), get_node('aft', 0, j+1, k+1), get_node('aft', 0, j, k+1)]))
            elem_id += 1
            
    # Fore elements (x=nx)
    for j in range(ny):
        for k in range(nz):
            elements.append((elem_id, [get_node('fore', nx, j, k), get_node('fore', nx, j+1, k), get_node('fore', nx, j+1, k+1), get_node('fore', nx, j, k+1)]))
            elem_id += 1

    # Node Sets
    nkeel = [nid for nid, x, y, z in nodes if z == 0]
    ndeck = [nid for nid, x, y, z in nodes if z == D]
    
    # Fairleads: 3 groups (Aft, Port, Starboard)
    # Group P: Port-Aft
    # Group S: Starboard-Aft
    # Group F: Fore
    # Actually paper says 3 groups at 120 deg.
    # Group 1: 0 (True Fore)
    # Group 2: 120 (Port-Aft)
    # Group 3: 240 (Starboard-Aft)
    nfairleads = []
    # Identify nodes near corners
    def closest_node(tx, ty, tz):
        best_id = -1
        min_dist = 1e9
        for nid, x, y, z in nodes:
            d = (x-tx)**2 + (y-ty)**2 + (z-tz)**2
            if d < min_dist:
                min_dist = d
                best_id = nid
        return best_id

    # Group 1 (Fore): 3 lines near bow
    nfairleads.append(closest_node(L/2, -2, D))
    nfairleads.append(closest_node(L/2, 0, D))
    nfairleads.append(closest_node(L/2, 2, D))
    
    # Group 2 (Port-Aft): 3 lines
    nfairleads.append(closest_node(-L/2, -B/2, D))
    nfairleads.append(closest_node(-L/2 + 5, -B/2, D))
    nfairleads.append(closest_node(-L/2 + 10, -B/2, D))
    
    # Group 3 (Starboard-Aft): 3 lines
    nfairleads.append(closest_node(-L/2, B/2, D))
    nfairleads.append(closest_node(-L/2 + 5, B/2, D))
    nfairleads.append(closest_node(-L/2 + 10, B/2, D))

    # Calculate required density
    thickness = 0.025 # m
    # Total area calculation
    hull_area = L*B + L*B + 2*L*D + 2*B*D # Bottom + Top + 2*Sides + 2*Ends
    # Use a simpler calculation based on actual elements to be precise
    # For now Area approx 2 * (246*49 + 246*27 + 49*27) = 2*(12054 + 6642 + 1323) = 40038 m2
    total_area = (nx*ny * (L/nx * B/ny)) * 2 + (nx*nz * (L/nx * D/nz)) * 2 + (ny*nz * (B/ny * D/nz)) * 2
    volume = total_area * thickness
    added_mass_factor = 1.0 # placeholder for additional inertia
    total_mass_needed = Displacement * (1 + added_mass_factor)
    calc_density = total_mass_needed / volume
    
    print(f"Calculated Density: {calc_density:.2f} kg/m3 for total mass {total_mass_needed:.0f} kg")

    with open(out_file, 'w') as f:
        f.write("*NODE\n")
        for nid, x, y, z in nodes:
            f.write(f"{nid}, {x:.4f}, {y:.4f}, {z:.4f}\n")
            
        f.write("*ELEMENT, TYPE=S4, ELSET=EHULL\n")
        for eid, enodes in elements:
            f.write(f"{eid}, {', '.join(map(str, enodes))}\n")
            
        f.write("*NSET, NSET=NKEEL\n")
        for i in range(0, len(nkeel), 10):
            f.write(", ".join(map(str, nkeel[i:i+10])) + "\n")
            
        f.write("*NSET, NSET=NDECK\n")
        for i in range(0, len(ndeck), 10):
            f.write(", ".join(map(str, ndeck[i:i+10])) + "\n")

        f.write("*NSET, NSET=NFAIRLEADS\n")
        f.write(", ".join(map(str, nfairleads)) + "\n")

    print(f"Mesh generated: {out_file}")

if __name__ == "__main__":
    generate_mesh()
