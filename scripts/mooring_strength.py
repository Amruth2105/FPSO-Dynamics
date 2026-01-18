"""
Mooring Line Tension Analysis
Extracts mooring element stresses from CalculiX .dat file and calculates safety factors.
Based on Liu et al. (2024) breaking strength values.
"""
import re
from pathlib import Path

# Breaking strengths from Liu et al. (2024) Table 2
# Chain: 19,600 kN, Wire: 11,000 kN
# Using conservative wire value for all segments
BREAKING_STRENGTH_KN = 11000  # kN
CROSS_SECTION_AREA = 0.0084   # m^2 (from beam section)

def parse_mooring_stresses(dat_file):
    """Extract mooring element stresses from the .dat file."""
    mode_data = {} # freq -> {elem_id -> max_stress}
    current_freq = None
    
    # regex to find frequency: "time  0.2000000E-01" (in harmonic, time is freq)
    freq_pattern = re.compile(r"time\s+([\d.E+-]+)")
    
    with open(dat_file, 'r', encoding='latin-1') as f:
        in_mooring_stress = False
        for line in f:
            # Check for frequency update
            freq_match = freq_pattern.search(line)
            if freq_match:
                current_freq = float(freq_match.group(1))
                if current_freq not in mode_data:
                    mode_data[current_freq] = {}
            
            # Look for stress output for mooring elements
            if 'stresses' in line.lower() and 'emooring' in line.lower():
                in_mooring_stress = True
                continue
            
            if in_mooring_stress:
                # Only exit if we hit a NEW stresses block for a DIFFERENT set
                if 'stresses' in line.lower() and 'emooring' not in line.lower():
                    in_mooring_stress = False
                    continue
                if 'total' in line.lower():
                    in_mooring_stress = False
                    continue
                
                parts = line.split()
                if not parts: continue # Skip blank lines
                
                if parts[0].isdigit():
                    try:
                        elem_id = int(parts[0])
                        # Sxx is index 2 for beam stress output (elem, integ, sxx, ...)
                        if len(parts) >= 3:
                            axial_stress = float(parts[2]) # Pa
                        
                        if current_freq is not None:
                            # In harmonic analysis, we calculate magnitude manually later
                            # or just keep the max observed value for now
                            if elem_id not in mode_data[current_freq]:
                                mode_data[current_freq][elem_id] = 0.0
                            
                            # Store magnitude (Real/Imaginary are in separate blocks)
                            # We use a simple max here across blocks for same freq
                            mode_data[current_freq][elem_id] = max(mode_data[current_freq][elem_id], abs(axial_stress))
                    except (ValueError, IndexError):
                        pass
    
    # Consolidate results: find the maximum tension across ALL frequencies
    max_stresses = {}
    for freq in mode_data:
        for elem_id, stress in mode_data[freq].items():
            if elem_id not in max_stresses or stress > max_stresses[elem_id]:
                max_stresses[elem_id] = stress
                
    return list(max_stresses.items())

def calculate_tensions(stresses, area=CROSS_SECTION_AREA):
    """Convert axial stresses to tensions (kN)."""
    tensions = []
    for elem_id, stress in stresses:
        tension_n = abs(stress) * area  # Force in N
        tension_kn = tension_n / 1000   # Convert to kN
        tensions.append((elem_id, tension_kn))
    return tensions

def analyze_safety_factors(tensions, breaking_strength=BREAKING_STRENGTH_KN):
    """Calculate safety factors for each mooring element."""
    print("\n" + "="*60)
    print("MOORING LINE TENSION ANALYSIS")
    print("="*60)
    print(f"Breaking Strength: {breaking_strength:.0f} kN (Wire)")
    print(f"Cross-Section Area: {CROSS_SECTION_AREA:.4f} m²")
    print("-"*60)
    
    if not tensions:
        print("WARNING: No mooring stress data found in results file.")
        print("The simulation may need to be re-run with the updated input.")
        return
    
    max_tension = 0
    critical_element = None
    
    print(f"\n{'Element':>8} {'Tension (kN)':>14} {'Safety Factor':>14} {'Status':>10}")
    print("-"*50)
    
    for elem_id, tension in tensions:
        sf = breaking_strength / tension if tension > 0 else float('inf')
        status = "OK" if sf > 2.0 else ("WARNING" if sf > 1.5 else "DANGER")
        
        if tension > max_tension:
            max_tension = tension
            critical_element = elem_id
            
        # Only print high-tension elements
        if tension > 100:  # kN threshold
            print(f"{elem_id:>8} {tension:>14.1f} {sf:>14.2f} {status:>10}")
    
    print("-"*50)
    print(f"\nMAX TENSION: {max_tension:.1f} kN (Element {critical_element})")
    
    if max_tension > 0:
        overall_sf = breaking_strength / max_tension
        print(f"MINIMUM SAFETY FACTOR: {overall_sf:.2f}")
        
        if overall_sf < 1.5:
            print("\n⚠️  CRITICAL: Mooring lines may fail under these conditions!")
        elif overall_sf < 2.0:
            print("\n⚠️  WARNING: Safety factor below recommended 2.0")
        else:
            print("\n✅ SAFE: All mooring lines within acceptable limits")
    
    # Save summary to file
    summary_file = Path(dat_file).parent.parent / "results" / "mooring_analysis.txt"
    with open(summary_file, 'w') as f:
        f.write(f"Mooring Line Tension Analysis\n")
        f.write(f"Breaking Strength: {breaking_strength} kN\n")
        f.write(f"Max Tension: {max_tension:.1f} kN\n")
        f.write(f"Critical Element: {critical_element}\n")
        f.write(f"Safety Factor: {breaking_strength/max_tension:.2f}\n" if max_tension > 0 else "N/A\n")
    print(f"\nSummary saved to: {summary_file}")

if __name__ == "__main__":
    dat_file = Path(__file__).parent.parent / "solver" / "fpso_coupled_analysis.dat"
    
    print(f"Reading {dat_file}...")
    stresses = parse_mooring_stresses(dat_file)
    print(f"Found {len(stresses)} mooring stress records")
    
    tensions = calculate_tensions(stresses)
    analyze_safety_factors(tensions)
