import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import numpy as np

def read_vtk_mesh(vtk_file):
    nodes = []
    displacements = []
    
    with open(vtk_file, 'r') as f:
        lines = f.readlines()
        
    reading_points = False
    reading_vectors = False
    
    for line in lines:
        if line.startswith('POINTS'):
            reading_points = True
            continue
        if line.startswith('CELLS'):
            reading_points = False
            continue
        if line.startswith('VECTORS'):
            reading_vectors = True
            reading_points = False
            continue
            
        if reading_points and line.strip():
            try:
                parts = line.split()
                nodes.append([float(parts[0]), float(parts[1]), float(parts[2])])
            except: pass
            
        if reading_vectors and line.strip():
            try:
                parts = line.split()
                displacements.append([float(parts[0]), float(parts[1]), float(parts[2])])
            except: pass
            
    return np.array(nodes), np.array(displacements)

def plot_mode_shape(nodes, disps, scale=50):
    fig = plt.figure(figsize=(12, 8))
    ax = fig.add_subplot(111, projection='3d')
    
    # Plot original mesh (gray dots, subsampled for speed)
    skip = 10
    ax.scatter(nodes[::skip,0], nodes[::skip,1], nodes[::skip,2], 
              c='lightgray', s=1, alpha=0.5, label='Undisformed')
    
    # Plot deformed mesh (red dots)
    if len(disps) == len(nodes):
        deformed = nodes + disps * scale
        ax.scatter(deformed[::skip,0], deformed[::skip,1], deformed[::skip,2], 
                  c='b', s=2, label=f'Deformed (x{scale})')
                  
    ax.set_title("FPSO Hull Mode Shape (Heave/Pitch)")
    ax.set_xlabel('Length (m)')
    ax.set_ylabel('Beam (m)')
    ax.set_zlabel('Depth (m)')
    
    # Set equal aspect ratio
    max_range = np.array([nodes[:,0].max()-nodes[:,0].min(), 
                         nodes[:,1].max()-nodes[:,1].min(), 
                         nodes[:,2].max()-nodes[:,2].min()]).max() / 2.0
    mid_x = (nodes[:,0].max()+nodes[:,0].min()) * 0.5
    mid_y = (nodes[:,1].max()+nodes[:,1].min()) * 0.5
    mid_z = (nodes[:,2].max()+nodes[:,2].min()) * 0.5
    
    ax.set_xlim(mid_x - max_range, mid_x + max_range)
    ax.set_ylim(mid_y - max_range, mid_y + max_range)
    ax.set_zlim(mid_z - max_range, mid_z + max_range)
    
    plt.legend()
    plt.tight_layout()
    plt.savefig('results/fpso_mode_plot.png', dpi=150)
    print("Plot saved to results/fpso_mode_plot.png")

if __name__ == "__main__":
    vtk_file = "results/fpso_results.vtk"
    print(f"Reading {vtk_file}...")
    nodes, disps = read_vtk_mesh(vtk_file)
    print(f"Plotting {len(nodes)} nodes...")
    plot_mode_shape(nodes, disps, scale=100)
