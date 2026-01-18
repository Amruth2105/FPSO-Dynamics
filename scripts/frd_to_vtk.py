"""
FRD to VTK Converter for CalculiX Results
Extracts mesh and displacement data from .frd and writes to .vtk format
"""
import numpy as np
from pathlib import Path

def parse_frd(frd_path):
    """Parse CalculiX .frd file and extract nodes, elements, and displacements."""
    nodes = {}
    elements = []
    displacements = {}
    
    print(f"Scanning {frd_path}...")
    with open(frd_path, 'r', encoding='latin-1') as f:
        line = f.readline()
        while line:
            # Node block
            if line.startswith('    2C'):
                while True:
                    line = f.readline()
                    if not line or line.startswith(' -3') or line.startswith('    3C') or 'DISP' in line:
                        break
                    if line.startswith(' -1'):
                        try:
                            # format: -1{nid:10}{x:12}{y:12}{z:12}
                            nid = int(line[3:13])
                            x = float(line[13:25])
                            y = float(line[25:37])
                            z = float(line[37:49])
                            nodes[nid] = [x, y, z]
                        except: pass

            # Element block
            elif line.startswith('    3C'):
                while True:
                    line = f.readline()
                    if not line or line.startswith(' -3') or line.startswith('    2C') or 'DISP' in line:
                        break
                    if line.startswith(' -1'):
                        try:
                            eid = int(line[3:13])
                            etype = int(line[13:18])
                            line = f.readline()
                            if line.startswith(' -2'):
                                enodes = []
                                node_str = line[3:].strip()
                                for i in range(0, len(node_str), 10):
                                    chunk = node_str[i:i+10].strip()
                                    if chunk: enodes.append(int(chunk))
                                elements.append((eid, etype, enodes))
                        except: pass

            # Displacement block
            elif ' DISP' in line and not displacements: # Only take first one for now
                print("Found displacement block...")
                while True:
                    line = f.readline()
                    if not line or line.startswith(' -3'):
                        break
                    if line.startswith(' -1'):
                        try:
                            nid = int(line[3:13])
                            dx = float(line[13:25])
                            dy = float(line[25:37])
                            dz = float(line[37:49])
                            displacements[nid] = [dx, dy, dz]
                        except: pass
            
            line = f.readline()
                
    return nodes, elements, displacements

def write_vtk(vtk_path, nodes, elements, displacements):
    """Write mesh and displacements to VTK legacy format."""
    # Only keep elements whose nodes exist
    valid_elements = []
    for eid, etype, enodes in elements:
        if all(n in nodes for n in enodes):
            valid_elements.append((eid, etype, enodes))
    
    node_ids = sorted(nodes.keys())
    node_map = {nid: i for i, nid in enumerate(node_ids)}
    
    print(f"Writing {len(node_ids)} nodes and {len(valid_elements)} elements to {vtk_path}...")
    
    with open(vtk_path, 'w') as f:
        f.write("# vtk DataFile Version 3.0\n")
        f.write("CalculiX Results\n")
        f.write("ASCII\n")
        f.write("DATASET UNSTRUCTURED_GRID\n\n")
        
        f.write(f"POINTS {len(node_ids)} float\n")
        for nid in node_ids:
            x, y, z = nodes[nid]
            f.write(f"{x} {y} {z}\n")
        
        cell_size = sum(1 + len(e[2]) for e in valid_elements)
        f.write(f"\nCELLS {len(valid_elements)} {cell_size}\n")
        for eid, etype, enodes in valid_elements:
            mapped = [node_map[n] for n in enodes]
            f.write(f"{len(enodes)} {' '.join(map(str, mapped))}\n")
            
        f.write(f"\nCELL_TYPES {len(valid_elements)}\n")
        for eid, etype, enodes in valid_elements:
            if len(enodes) == 4: f.write("9\n") # QUAD
            elif len(enodes) == 2: f.write("3\n") # LINE
            else: f.write("7\n") # POLYGON
            
        if displacements:
            f.write(f"\nPOINT_DATA {len(node_ids)}\n")
            f.write("VECTORS Displacement float\n")
            for nid in node_ids:
                d = displacements.get(nid, [0, 0, 0])
                f.write(f"{d[0]} {d[1]} {d[2]}\n")

if __name__ == "__main__":
    base = Path(__file__).parent.parent
    frd_path = base / "solver" / "fpso_coupled_analysis.frd"
    vtk_path = base / "results" / "fpso_results.vtk"
    
    nodes, elements, disps = parse_frd(frd_path)
    if nodes:
        write_vtk(vtk_path, nodes, elements, disps)
        print("Done!")
    else:
        print("No nodes found!")
