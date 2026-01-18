import numpy as np
import matplotlib.pyplot as plt
from matplotlib import animation
import re
from pathlib import Path

def parse_transient_data(dat_file):
    """Parses CalculiX .dat file for transient response."""
    print(f"Parsing {dat_file}...")
    
    time_steps = []
    heave_hist = []
    pitch_hist = []
    
    current_time = None
    nodes_x = []
    nodes_z = []
    
    # regex for time line
    # " displacements (vx,vy,vz) for set NALL and time  0.1382650E+01"
    time_pattern = re.compile(r'time\s+([0-9\.E\+\-]+)')
    
    with open(dat_file, 'r') as f:
        lines = f.readlines()
        
    chunk_nodes_x = []
    chunk_nodes_z = []
    
    for line in lines:
        if "displacements" in line and "time" in line:
            # Process previous chunk if exists
            if current_time is not None and chunk_nodes_x:
                # Calculate rigid body stats
                z_vals = np.array(chunk_nodes_z)
                x_vals = np.array(chunk_nodes_x)
                
                # Heave is average vertical displacement
                heave = np.mean(z_vals)
                
                # Pitch from regression or simple bow-stern diff
                # Slope dz/dx
                slope, _ = np.polyfit(x_vals, z_vals, 1)
                pitch_deg = np.degrees(np.arctan(-slope)) # Negative slope = bow up?
                # extensive check: if bow (pos X) goes UP, z increases. slope is positive. 
                # Calculating slope dz/dx. If slope > 0, Z increases with X. Bow up.
                # Pitch angle usually defined positive bow up.
                pitch_deg = np.degrees(np.arctan(slope))
                
                time_steps.append(current_time)
                heave_hist.append(heave)
                pitch_hist.append(pitch_deg)
            
            # Start new chunk
            match = time_pattern.search(line)
            if match:
                current_time = float(match.group(1))
            chunk_nodes_x = []
            chunk_nodes_z = []
            
        else:
            # Parse data lines: node_id dx dy dz
            try:
                parts = line.split()
                if len(parts) == 4 and parts[0].isdigit():
                    # We need the original X coordinate to calculate pitch properly
                    # But wait, .dat only gives DISPLACEMENTS (dx, dy, dz)
                    # We need the reference coordinates!
                    # For now, let's assume we read the node coords from the .inp or just assume simple distribution
                    # Actually, the .dat file format I requested was *NODE FILE U, which gives U.
                    # Wait, the log shows: "displacements (vx,vy,vz) for set NALL"
                    # It gives dx, dy, dz.
                    # To calculate pitch, we need to know WHICH node is WHERE.
                    # This parser is naive. It doesn't know X coordinates.
                    # We need to map node_id -> X_coord.
                    
                    pass 
            except:
                pass

    return time_steps, heave_hist, pitch_hist

def get_node_coords(inp_file):
    """Extracts node coordinates from .inp file."""
    coords = {} # id -> (x, y, z)
    with open(inp_file, 'r') as f:
        reading = False
        for line in f:
            if "*NODE" in line:
                reading = True
                continue
            if "*" in line and reading:
                reading = False
            
            if reading:
                parts = line.split(',')
                if len(parts) >= 4:
                    nid = int(parts[0])
                    coords[nid] = (float(parts[1]), float(parts[2]), float(parts[3]))
    return coords

def robust_parse(dat_file, node_map):
    time_steps = []
    heave_hist = []
    pitch_hist = []
    
    times = []
    data_chunks = [] # list of {nid: (dx, dy, dz)}
    
    current_chunk = {}
    current_time = None
    
    time_pattern = re.compile(r'time\s+([0-9\.E\+\-]+)')
    
    print("Reading data file...")
    with open(dat_file, 'r') as f:
        for line in f:
            if "displacements" in line and "time" in line:
                if current_time is not None:
                    times.append(current_time)
                    data_chunks.append(current_chunk)
                
                match = time_pattern.search(line)
                if match:
                    current_time = float(match.group(1))
                current_chunk = {}
            else:
                parts = line.split()
                if len(parts) == 4 and parts[0].isdigit():
                    nid = int(parts[0])
                    if nid in node_map:
                        current_chunk[nid] = (float(parts[1]), float(parts[2]), float(parts[3]))
    
    # Last chunk
    if current_time is not None:
        times.append(current_time)
        data_chunks.append(current_chunk)
        
    print(f"Extracted {len(times)} time steps.")
    
    # Process chunks
    for i, chunk in enumerate(data_chunks):
        # Calculate rigid body motion
        # Heave = average dz
        dz_vals = [d[2] for d in chunk.values()]
        heave = np.mean(dz_vals)
        
        # Pitch: fit plane dz = x * theta_y - y * theta_x + heave
        # Simplified: dz = x * tan(pitch) + heave
        # pitch ~ atan( (dz - heave) / x )
        
        # Collect x and dz pairs
        xs = []
        dzs = []
        for nid, (dx, dy, dz) in chunk.items():
            xs.append(node_map[nid][0]) # Original X
            dzs.append(dz)
            
        if len(xs) > 1:
            slope, _ = np.polyfit(xs, dzs, 1) # dz = slope * x + c
            # slope = tan(pitch) approx -sin(pitch) actually because positive pitch (bow up) means neg X goes down? 
            # Rotation about Y axis:
            # z' = -x*sin(theta) + z*cos(theta)
            # dz = z' - z ~ -x*theta
            # So slope = -theta (for small angles in radians)
            # If bow (pos X) goes down, slope is negative.
            # Standard pitch: Bow Up is positive.
            # If Bow Up: Positive X has Positive dz. Slope is positive.
            # So theta = -slope ?? No.
            # If theta > 0 (Bow Up), then at X > 0, Z should increase from rotation.
            # Actually standard pitch: Rot about Y. Right hand rule. Y points to Port (Left).
            # Thumb along +Y. Fingers curl from +Z to +X.
            # Positive pitch = Bow DOWN.
            # Let's stick to "Bow Up = Positive" for visualization sanity.
            
            # Simple geometric:
            # If slope > 0 (Z increases with X), Bow is Up.
            pitch_deg = -np.degrees(np.arctan(slope)) # Standard coordinate system (Right Hand Rule about Y)
        else:
            pitch_deg = 0
            
        heave_hist.append(heave)
        pitch_hist.append(pitch_deg)
        
    return np.array(times), np.array(heave_hist), np.array(pitch_hist)

# === MAIN ===
base_dir = Path("c:/Users/amrut/OneDrive - The University of Manchester/Research/calculix_fpso_dynamics")
dat_file = base_dir / "solver/fpso_transient.dat"
inp_file = base_dir / "mesh/fpso_riser.inp" # Assuming this has the node coords

# 1. Get Node Coordinates
print("Loading node coordinates...")
# Try the mesh file
node_map = {}
if inp_file.exists():
    node_map = get_node_coords(str(inp_file))
else:
    # Fallback or error
    print(f"Warning: {inp_file} not found. Cannot compute pitch accurately.")
    # Hack: assume some nodes
    
# 2. Parse Transient Data
times, heaves, pitches = robust_parse(str(dat_file), node_map)

# 3. Plot Time History
plt.figure(figsize=(10, 6))
plt.subplot(2,1,1)
plt.plot(times, heaves, 'b-', label='Heave')
plt.ylabel('Heave (m)')
plt.grid(True)
plt.title('Transient Response (First 6s)')

plt.subplot(2,1,2)
plt.plot(times, pitches, 'r-', label='Pitch')
plt.ylabel('Pitch (deg)')
plt.xlabel('Time (s)')
plt.grid(True)

plot_file = base_dir / "results/transient_history.png"
plt.savefig(plot_file)
print(f"Saved plot to {plot_file}")

# 4. Generate Animation (Using the previous logic but driven by REAL data)
# We will import the create_animation script logic
import sys
sys.path.append(str(base_dir / "scripts"))
from create_animation import create_fpso_animation

# We need to Monkey Patch or modify the animation script to accept data arrays
# instead of sin waves.
# EASIER: Just rewrite the draw_frame function here.

L = 246
B = 49
D = 27
draft = 19

fig = plt.figure(figsize=(16, 10))
ax1 = fig.add_subplot(221, projection='3d')
ax2 = fig.add_subplot(222)
ax3 = fig.add_subplot(223)
ax_info = fig.add_subplot(224)

# Geometry helpers (copied from create_animation.py)
def get_hull_corners(heave, pitch_deg, sway, roll_deg):
    corners = np.array([[-L/2, -B/2, -draft], [L/2, -B/2, -draft], [L/2, B/2, -draft], [-L/2, B/2, -draft],
                        [-L/2, -B/2, D-draft], [L/2, -B/2, D-draft], [L/2, B/2, D-draft], [-L/2, B/2, D-draft]])
    pitch_rad = np.radians(pitch_deg)
    Ry = np.array([[np.cos(pitch_rad), 0, np.sin(pitch_rad)], [0, 1, 0], [-np.sin(pitch_rad), 0, np.cos(pitch_rad)]])
    roll_rad = np.radians(roll_deg)
    Rx = np.array([[1, 0, 0], [0, np.cos(roll_rad), -np.sin(roll_rad)], [0, np.sin(roll_rad), np.cos(roll_rad)]])
    rotated = corners @ Rx @ Ry.T
    rotated[:, 1] += sway
    rotated[:, 2] += heave
    return rotated

from mpl_toolkits.mplot3d.art3d import Poly3DCollection

def draw_frame(i):
    ax1.clear(); ax2.clear(); ax3.clear(); ax_info.clear()
    
    # Get interpolated data for smoother animation?
    # No, just use raw steps.
    if i >= len(times): i = len(times) - 1
    
    t = times[i]
    heave = heaves[i]
    pitch = pitches[i]
    sway = 0 # No sway data yet (need dx average)
    roll = 0
    
    # ... Drawing logic (condensed) ...
    corners = get_hull_corners(heave, pitch, sway, roll)
    
    # Hull Faces
    faces = [[corners[0], corners[1], corners[5], corners[4]], [corners[2], corners[3], corners[7], corners[6]],
             [corners[0], corners[3], corners[7], corners[4]], [corners[1], corners[2], corners[6], corners[5]],
             [corners[0], corners[1], corners[2], corners[3]], [corners[4], corners[5], corners[6], corners[7]]]
    
    hull = Poly3DCollection(faces, alpha=0.8, facecolor='royalblue', edgecolor='navy')
    ax1.add_collection3d(hull)
    
    # Axis limits
    ax1.set_xlim(-200, 200)
    ax1.set_ylim(-100, 100)
    ax1.set_zlim(-50, 50)
    ax1.set_title(f"Time: {t:.2f} s")
    
    # Side View
    hull_outline_x = [corners[0,0], corners[1,0], corners[5,0], corners[4,0], corners[0,0]]
    hull_outline_z = [corners[0,2], corners[1,2], corners[5,2], corners[4,2], corners[0,2]]
    ax2.fill(hull_outline_x, hull_outline_z, color='royalblue', alpha=0.8)
    ax2.set_xlim(-200, 200)
    ax2.set_ylim(-50, 50)
    ax2.set_title(f"Pitch: {pitch:.2f} deg")
    ax2.axhline(0, color='cyan')
    
    # Info
    ax_info.text(0.1, 0.5, f"Time: {t:.2f} s\nHeave: {heave:.3f} m\nPitch: {pitch:.3f} deg", fontsize=15)
    ax_info.axis('off')

print(f"Generating animation with {len(times)} frames...")
ani = animation.FuncAnimation(fig, draw_frame, frames=len(times), interval=50) # Speed up playback
out_gif = str(base_dir / "results/transient_anim.gif")
ani.save(out_gif, writer='pillow', fps=20)
print(f"Saved {out_gif}")
