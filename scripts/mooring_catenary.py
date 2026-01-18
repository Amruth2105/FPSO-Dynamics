import numpy as np
import re
from pathlib import Path

def generate_mooring():
    # Parameters from Liu et al.
    water_depth = 420.0
    draft = 17.5
    mooring_radius = 1173.0
    deck_height = 26.6
    
    # Anchor depth relative to Keel (Z=0)
    z_anchor = draft - water_depth # 17.5 - 420 = -402.5
    
    # Headings for 3 groups (deg)
    group_headings = [0, 120, 240]
    line_spacings = [-5, 0, 5] # 3 lines per group
    
    # Load fairlead nodes from hull mesh
    mesh_file = Path("calculix_fpso_dynamics/mesh/liuhua119_fpso.inp")
    nodes = {}
    nset_fairleads = []
    
    with open(mesh_file, 'r') as f:
        content = f.read()
        
    # Read nodes
    node_block = re.search(r'\*NODE\n(.*?)\*', content, re.DOTALL)
    if node_block:
        for line in node_block.group(1).strip().split('\n'):
            parts = line.split(',')
            if len(parts) >= 4:
                nodes[int(parts[0])] = [float(parts[1]), float(parts[2]), float(parts[3])]
                
    # Read fairlead nset
    nset_block = re.search(r'\*NSET, NSET=NFAIRLEADS\n(.*?)\n\*', content, re.DOTALL)
    if not nset_block:
        nset_block = re.search(r'\*NSET, NSET=NFAIRLEADS\n(.*?)$', content, re.DOTALL)
        
    if nset_block:
        nset_fairleads = [int(n.strip()) for n in nset_block.group(1).replace('\n', '').split(',') if n.strip()]

    mooring_inc = Path("calculix_fpso_dynamics/mesh/mooring_lines.inc")
    
    # Generate mooring nodes and elements
    curr_node_id = max(nodes.keys()) + 1
    curr_elem_id = 4000 # assume hull elems are few thousands
    
    out_nodes = []
    out_elems = []
    anchor_nodes = []
    
    line_id = 0
    for g_idx, g_head in enumerate(group_headings):
        for l_idx, l_space in enumerate(line_spacings):
            heading_rad = np.radians(g_head + l_space)
            
            # Fairlead node
            fnid = nset_fairleads[line_id]
            fx, fy, fz = nodes[fnid]
            
            # Anchor position
            ax = mooring_radius * np.cos(heading_rad)
            ay = mooring_radius * np.sin(heading_rad)
            az = z_anchor
            
            # Create nodes along the line (simply linear for now, SSD uses linear stiffness)
            # 13 nodes per line (12 segments)
            num_segments = 20
            line_nodes = [fnid]
            for s in range(1, num_segments):
                frac = s / num_segments
                nx = fx + frac * (ax - fx)
                ny = fy + frac * (ay - fy)
                nz = fz + frac * (az - fz)
                out_nodes.append((curr_node_id, nx, ny, nz))
                line_nodes.append(curr_node_id)
                curr_node_id += 1
                
            # Anchor node
            out_nodes.append((curr_node_id, ax, ay, az))
            line_nodes.append(curr_node_id)
            anchor_nodes.append(curr_node_id)
            curr_node_id += 1
            
            # elements
            for i in range(len(line_nodes)-1):
                out_elems.append((curr_elem_id, line_nodes[i], line_nodes[i+1]))
                curr_elem_id += 1
            
            line_id += 1

    with open(mooring_inc, 'w') as f:
        f.write("** Mooring Nodes\n*NODE\n")
        for nid, x, y, z in out_nodes:
            f.write(f"{nid}, {x:.4f}, {y:.4f}, {z:.4f}\n")
            
        f.write("*ELEMENT, TYPE=B31, ELSET=EMOORING\n")
        for eid, n1, n2 in out_elems:
            f.write(f"{eid}, {n1}, {n2}\n")
            
        f.write("*NSET, NSET=NANCHORS\n")
        for i in range(0, len(anchor_nodes), 10):
            f.write(", ".join(map(str, anchor_nodes[i:i+10])) + "\n")

    print(f"Mooring lines generated: {mooring_inc}")

if __name__ == "__main__":
    generate_mooring()
