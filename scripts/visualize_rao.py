import numpy as np
import re
import matplotlib.pyplot as plt
from pathlib import Path

def parse_dat_results(dat_file):
    print(f"Parsing {dat_file}...")
    modal_freqs = []
    rao_freqs = []
    rao_disps = []
    
    current_freq = None
    max_mag = 0
    in_modal_table = False
    
    # Process line-by-line to handle 224MB file efficiently
    with open(dat_file, 'r', encoding='latin-1') as f:
        for line in f:
            # 1. Detect Modal Table
            if "MODE NO" in line and "EIGENVALUE" in line:
                in_modal_table = True
                continue
            
            if in_modal_table:
                parts = line.split()
                if len(parts) >= 3 and parts[0].isdigit():
                    try:
                        modal_freqs.append(float(parts[2]))
                    except ValueError: pass
                elif len(parts) == 0:
                    in_modal_table = False
            
            # 2. Detect Harmonic Frequency Blocks
            if "displacements (vx,vy,vz) for set NALL and frequency" in line.lower():
                # Save previous frequency data
                if current_freq is not None:
                    rao_freqs.append(current_freq)
                    rao_disps.append(max_mag)
                
                # Extract new frequency
                try:
                    parts = line.split()
                    current_freq = float(parts[-1])
                    max_mag = 0 
                except (ValueError, IndexError):
                    current_freq = None
                continue
            
            # 3. Calculate magnitudes in the current harmonic block
            if current_freq is not None:
                parts = line.split()
                if len(parts) == 4 and parts[0].isdigit():
                    try:
                        vx, vy, vz = float(parts[1]), float(parts[2]), float(parts[3])
                        mag = np.sqrt(vx**2 + vy**2 + vz**2)
                        if mag > max_mag:
                            max_mag = mag
                    except ValueError: pass
        
        # Save last frequency
        if current_freq is not None:
            rao_freqs.append(current_freq)
            rao_disps.append(max_mag)
            
    return modal_freqs, rao_freqs, rao_disps

def plot_rao(freqs, disps, modal_freqs):
    plt.figure(figsize=(10, 6))
    
    # Convert Hz to rad/s for paper comparison
    omega = np.array(freqs) * 2 * np.pi
    plt.plot(omega, disps, 'b-', linewidth=2, label='Simulation RAO')
    
    # Mark modal frequencies in the range of interest
    for f in modal_freqs:
        w = f * 2 * np.pi
        if 0.1 < w < 2.0:
            plt.axvline(x=w, color='r', linestyle='--', alpha=0.3)
            
    # Paper Benchmarks (Figure 9)
    # Heave peak ~0.55 rad/s, Pitch peak ~0.50 rad/s
    plt.axvline(x=0.55, color='orange', linestyle='-', linewidth=2, label='Paper Heave Peak (~0.55 rad/s)')
    plt.axvline(x=0.50, color='green', linestyle='-', linewidth=2, label='Paper Pitch Peak (~0.50 rad/s)')
    
    plt.title('Liuhua 119 FPSO RAO (Replication of Liu et al. 2024)')
    plt.xlabel('Frequency $\omega$ (rad/s)')
    plt.ylabel('Max Displacement Amplitude (m)')
    plt.grid(True, which='both', linestyle='--', alpha=0.5)
    plt.legend()
    
    save_path = Path(__file__).parent.parent / "results" / "liuhua119_rao.png"
    plt.savefig(save_path, dpi=300)
    print(f"RAO plot saved to {save_path}")

if __name__ == "__main__":
    base_dir = Path(__file__).parent.parent
    dat_path = base_dir / "solver" / "fpso_coupled_analysis.dat"
    print(f"Parsing {dat_path}...")
    modal, harmonic_f, harmonic_d = parse_dat_results(dat_path)
    
    print(f"Extracted {len(modal)} modal frequencies.")
    if modal:
        print(f"First 5 natural frequencies (rad/s): {np.array(modal[:5])*2*np.pi}")
        
    print(f"Extracted {len(harmonic_f)} frequency points for RAO.")
    if harmonic_f:
        plot_rao(harmonic_f, harmonic_d, modal)
