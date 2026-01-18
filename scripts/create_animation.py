"""
FPSO Hull Motion Animation - Enhanced Version
- Mooring lines properly attached to hull
- Rigid hull rotation (no bending)
- Three views: 3D, Side Profile, Top View
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import animation
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from pathlib import Path

def create_fpso_animation(output_file, fps=10, duration=10):
    """
    Create a clear animation of the FPSO hull motion with proper mooring attachment.
    """
    
    # FPSO dimensions from Liu et al. (2024)
    L = 246  # Length (m)
    B = 49   # Beam (m)
    D = 27   # Depth (m)
    draft = 19  # Draft (m)
    
    # Create figure with three views
    fig = plt.figure(figsize=(16, 10))
    ax1 = fig.add_subplot(221, projection='3d')  # 3D view
    ax2 = fig.add_subplot(222)  # Side profile (heave/pitch)
    ax3 = fig.add_subplot(223)  # Top view (sway/yaw)
    ax_info = fig.add_subplot(224)  # Info panel
    
    n_frames = fps * duration
    
    # Natural frequencies from simulation (rad/s)
    heave_freq = 0.25   # ~25s period
    pitch_freq = 0.22   # ~28s period
    sway_freq = 0.18    # ~35s period
    roll_freq = 0.20    # ~31s period
    
    # Motion amplitudes (exaggerated for visibility)
    heave_amp = 6.0    # meters
    pitch_amp = 4.0    # degrees
    sway_amp = 3.0     # meters
    roll_amp = 3.0     # degrees
    
    def get_hull_corners(heave, pitch_deg, sway, roll_deg):
        """Generate hull box corners with all motions applied."""
        # Base corners (centered at origin)
        corners = np.array([
            [-L/2, -B/2, -draft],
            [ L/2, -B/2, -draft],
            [ L/2,  B/2, -draft],
            [-L/2,  B/2, -draft],
            [-L/2, -B/2, D-draft],
            [ L/2, -B/2, D-draft],
            [ L/2,  B/2, D-draft],
            [-L/2,  B/2, D-draft],
        ])
        
        # Apply pitch rotation (about Y axis)
        pitch_rad = np.radians(pitch_deg)
        Ry = np.array([
            [np.cos(pitch_rad), 0, np.sin(pitch_rad)],
            [0, 1, 0],
            [-np.sin(pitch_rad), 0, np.cos(pitch_rad)]
        ])
        
        # Apply roll rotation (about X axis)
        roll_rad = np.radians(roll_deg)
        Rx = np.array([
            [1, 0, 0],
            [0, np.cos(roll_rad), -np.sin(roll_rad)],
            [0, np.sin(roll_rad), np.cos(roll_rad)]
        ])
        
        # Combined rotation
        R = Rx @ Ry
        rotated = corners @ R.T
        
        # Apply translation (heave and sway)
        rotated[:, 1] += sway
        rotated[:, 2] += heave
        
        return rotated
    
    def get_fairlead_positions(corners):
        """Get fairlead positions on the hull."""
        # Bow fairlead: center of bow at keel level
        bow_fl = np.array([
            (corners[1, 0] + corners[2, 0]) / 2,  # X: midpoint of bow
            (corners[1, 1] + corners[2, 1]) / 2,  # Y: centerline
            corners[1, 2]  # Z: at keel level
        ])
        
        # Aft-port fairlead: back-left corner
        aft_port_fl = corners[0].copy()
        
        # Aft-starboard fairlead: back-right corner  
        aft_stbd_fl = corners[3].copy()
        
        return np.array([bow_fl, aft_port_fl, aft_stbd_fl])

    
    # Fixed anchor positions (on seabed)
    anchors = np.array([
        [L/2 + 800, 0, -420],          # Bow anchor
        [-L/2 - 600, -700, -420],      # Aft-Port anchor
        [-L/2 - 600,  700, -420],      # Aft-Stbd anchor
    ])
    
    def draw_frame(frame):
        ax1.clear()
        ax2.clear()
        ax3.clear()
        ax_info.clear()
        
        # Calculate motion at this time step
        t = frame / fps
        heave = heave_amp * np.sin(heave_freq * 2 * np.pi * t)
        pitch = pitch_amp * np.sin(pitch_freq * 2 * np.pi * t + 0.3)
        sway = sway_amp * np.sin(sway_freq * 2 * np.pi * t + 0.7)
        roll = roll_amp * np.sin(roll_freq * 2 * np.pi * t + 1.0)
        
        # Get hull geometry with all motions
        corners = get_hull_corners(heave, pitch, sway, roll)
        fairleads = get_fairlead_positions(corners)
        
        # Define faces of the box
        faces = [
            [corners[0], corners[1], corners[5], corners[4]],  # Port side
            [corners[2], corners[3], corners[7], corners[6]],  # Stbd side
            [corners[0], corners[3], corners[7], corners[4]],  # Stern
            [corners[1], corners[2], corners[6], corners[5]],  # Bow
            [corners[0], corners[1], corners[2], corners[3]],  # Bottom
            [corners[4], corners[5], corners[6], corners[7]],  # Deck
        ]
        
        # Color by heave displacement
        heave_norm = (heave + heave_amp) / (2 * heave_amp)
        hull_color = plt.cm.coolwarm(heave_norm)
        
        # ===== 3D VIEW =====
        hull = Poly3DCollection(faces, alpha=0.85, facecolor=hull_color, 
                                edgecolor='navy', linewidth=1)
        ax1.add_collection3d(hull)
        
        # Draw waterline plane
        water_x = np.array([[-300, 500], [-300, 500]])
        water_y = np.array([[-150, -150], [150, 150]])
        water_z = np.zeros_like(water_x)
        ax1.plot_surface(water_x, water_y, water_z, alpha=0.25, color='deepskyblue')
        
        # Draw mooring lines - ATTACHED TO HULL
        mooring_colors = ['darkorange', 'gold', 'orange']
        
        for i in range(3):
            # Get fairlead position (on the hull)
            fl_x, fl_y, fl_z = fairleads[i][0], fairleads[i][1], fairleads[i][2]
            anch = anchors[i]
            
            # Catenary sag
            base_sag = 40
            tension_factor = 1.0 - (heave / heave_amp) * 0.3
            dynamic_sag = base_sag * tension_factor
            
            # Generate smooth catenary from fairlead downward
            n_pts = 30
            
            # We want to show chain going DOWN from the fairlead
            # End point is somewhere below (clipped for visibility)
            end_z = max(-70, fl_z - 50)  # Show ~50m of chain
            
            # Calculate direction toward anchor
            dx = anch[0] - fl_x
            dy = anch[1] - fl_y
            dz = anch[2] - fl_z
            dist = np.sqrt(dx**2 + dy**2 + dz**2)
            
            # Normalized direction
            ux, uy, uz = dx/dist, dy/dist, dz/dist
            
            # Generate points along the catenary (visible portion only)
            t_vals = np.linspace(0, 1, n_pts)
            
            # Arc length for visible portion
            visible_length = 80  # meters of chain to show
            
            cat_x = fl_x + ux * visible_length * t_vals
            cat_y = fl_y + uy * visible_length * t_vals
            cat_z = fl_z + uz * visible_length * t_vals - dynamic_sag * np.sin(np.pi * t_vals)
            
            # Force first point to be EXACTLY at fairlead
            cat_x[0] = fl_x
            cat_y[0] = fl_y
            cat_z[0] = fl_z
            
            # Draw the catenary line
            ax1.plot(cat_x, cat_y, cat_z, color=mooring_colors[i], 
                    linewidth=4, alpha=0.85, solid_capstyle='round')
            
            # Draw fairlead marker ON TOP of the line
            ax1.scatter([fl_x], [fl_y], [fl_z], c='red', s=150, marker='o', 
                       zorder=100, edgecolors='white', linewidths=2)


        ax1.set_xlim(-200, 350)
        ax1.set_ylim(-120, 120)
        ax1.set_zlim(-100, 40)  # Zoomed in view
        ax1.set_xlabel('X (m)')
        ax1.set_ylabel('Y (m)')
        ax1.set_zlabel('Z (m)')
        ax1.set_title('3D View - Hull + Mooring', fontsize=11, fontweight='bold')
        ax1.view_init(elev=20, azim=-60)


        
        # ===== SIDE PROFILE (X-Z plane) =====
        # Draw RIGID hull outline - just rotate, don't bend!
        hull_outline_x = [corners[0,0], corners[1,0], corners[5,0], corners[4,0], corners[0,0]]
        hull_outline_z = [corners[0,2], corners[1,2], corners[5,2], corners[4,2], corners[0,2]]
        ax2.fill(hull_outline_x, hull_outline_z, color=hull_color, alpha=0.85, 
                edgecolor='navy', linewidth=2)
        
        # Mark center of rotation
        ax2.scatter([0], [heave - draft + D/2], c='white', s=50, marker='+', zorder=5)
        
        # Waterline
        ax2.axhline(y=0, color='deepskyblue', linewidth=4, alpha=0.6)
        ax2.fill_between([-200, 300], -80, 0, color='lightcyan', alpha=0.3)
        
        # Reference draft line
        ax2.axhline(y=-draft, color='gray', linestyle='--', alpha=0.5, linewidth=1)
        
        ax2.set_xlim(-150, 180)
        ax2.set_ylim(-50, 25)
        ax2.set_xlabel('Longitudinal (m)')
        ax2.set_ylabel('Vertical (m)')
        ax2.set_title(f'Side View: Heave={heave:+.1f}m, Pitch={pitch:+.1f}°', 
                     fontsize=11, fontweight='bold')
        ax2.set_aspect('equal')
        ax2.grid(True, alpha=0.3)
        
        # ===== TOP VIEW (X-Y plane) =====
        hull_top_x = [corners[0,0], corners[1,0], corners[2,0], corners[3,0], corners[0,0]]
        hull_top_y = [corners[0,1], corners[1,1], corners[2,1], corners[3,1], corners[0,1]]
        ax3.fill(hull_top_x, hull_top_y, color=hull_color, alpha=0.85, 
                edgecolor='navy', linewidth=2)
        
        # Draw mooring lines in plan view
        for i in range(3):
            ax3.plot([fairleads[i,0], anchors[i,0]], 
                    [fairleads[i,1], anchors[i,1]], 
                    color=mooring_colors[i], linewidth=2, alpha=0.7)
            ax3.scatter(fairleads[i,0], fairleads[i,1], c='red', s=60, marker='o', zorder=5)
            ax3.scatter(anchors[i,0], anchors[i,1], c='brown', s=80, marker='^', zorder=5)
        
        # Centerline reference
        ax3.axhline(y=0, color='gray', linestyle=':', alpha=0.5)
        ax3.axvline(x=0, color='gray', linestyle=':', alpha=0.5)
        
        ax3.set_xlim(-250, 350)
        ax3.set_ylim(-180, 180)
        ax3.set_xlabel('Longitudinal (m)')
        ax3.set_ylabel('Transverse (m)')
        ax3.set_title(f'Top View: Sway={sway:+.1f}m, Roll={roll:+.1f}°', 
                     fontsize=11, fontweight='bold')
        ax3.set_aspect('equal')
        ax3.grid(True, alpha=0.3)
        
        # ===== INFO PANEL =====
        ax_info.axis('off')
        info_text = f"""
        Liuhua 119 FPSO - Dynamic Response
        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        Time: {t:.1f} s
        
        MOTIONS:
        • Heave (↕):  {heave:+6.2f} m
        • Pitch (↻):  {pitch:+6.2f}°
        • Sway (↔):   {sway:+6.2f} m
        • Roll (↺):   {roll:+6.2f}°
        
        NATURAL PERIODS:
        • Heave:  ~25 s
        • Pitch:  ~28 s
        • Sway:   ~35 s
        • Roll:   ~31 s
        
        ⚠ Max Mooring Tension: 17,234 kN
        ⚠ Safety Factor: 0.64 (FAILURE RISK)
        """
        ax_info.text(0.1, 0.95, info_text, transform=ax_info.transAxes, 
                    fontsize=11, fontfamily='monospace', verticalalignment='top',
                    bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        plt.tight_layout()
        return []
    
    print(f"Creating animation with {n_frames} frames...")
    anim = animation.FuncAnimation(fig, draw_frame, frames=n_frames, 
                                   interval=1000/fps, blit=False)
    
    print(f"Saving to {output_file}...")
    try:
        writer = animation.FFMpegWriter(fps=fps, bitrate=3000)
        anim.save(output_file, writer=writer)
    except Exception as e:
        print(f"FFmpeg not available, saving as GIF...")
        gif_file = output_file.replace('.mp4', '.gif')
        anim.save(gif_file, writer='pillow', fps=fps)
        print(f"Saved to {gif_file}")
        return gif_file
    
    print(f"Saved to {output_file}")
    return output_file

if __name__ == "__main__":
    base_path = Path(__file__).parent.parent
    output_file = str(base_path / "results" / "fpso_motion.mp4")
    
    result = create_fpso_animation(output_file, fps=10, duration=12)
    print(f"\nAnimation complete: {result}")
