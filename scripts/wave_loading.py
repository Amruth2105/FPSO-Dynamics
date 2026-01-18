import numpy as np
from pathlib import Path

def generate_wave_loading():
    # Parameters from Liu et al. (Case S1)
    Hs = 6.8
    Tp = 15.6
    gamma = 2.4
    rho = 1025.0
    g = 9.81
    depth = 420.0
    draft = 17.5
    
    # Frequency range for analysis (Hz)
    freqs = np.linspace(0.02, 0.3, 101)
    
    def jonswap(f, Hs, Tp, gamma):
        fp = 1.0 / Tp
        sigma = np.where(f <= fp, 0.07, 0.09)
        alpha = 0.0081 * (g / (2 * np.pi * Hs))**0.5 # rough approx for alpha if not given
        # More standard alpha for Hs:
        alpha = (Hs**2 * (2*np.pi)**4) / (16 * g**2 * Tp**4) * (0.065 * gamma**0.803 + 0.135)
        
        S_pm = (alpha * g**2 / (2 * np.pi)**4) * f**-5 * np.exp(-1.25 * (f / fp)**-4)
        r = np.exp(-(f - fp)**2 / (2 * sigma**2 * fp**2))
        return S_pm * (gamma ** r)

    # Calculate Wave Amplitude (A = sqrt(2 * S * df)) for irregular waves
    # But for RAO, we usually just need the pressure per UNIT wave amplitude.
    # The SSD analysis in CalculiX will sweep frequencies.
    # We provide F(f) = Pressure(f) * Unit_Amp
    
    out_file = Path(__file__).parent.parent / "solver" / "wave_amplitude.inc"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    
    # For RAO, we want the response PER METER wave height.
    # So we use Amplitude = 1.0.
    # But we need to account for depth decay at each frequency.
    # Pressure P = rho * g * 1.0 * cosh(k(z+d))/cosh(kd)
    # At the keel (z=0, but mesh Z=0 is keel, Z=draft is WL)
    # Relative to WL: Keel is at z = -draft.
    
    with open(out_file, 'w') as f:
        f.write("*AMPLITUDE, NAME=WAVE_PRESSURE\n")
        
        for freq in freqs:
            if freq == 0: continue
            omega = 2 * np.pi * freq
            # Dispersion relation: omega^2 = g * k * tanh(k*d)
            # Use approximation for k
            k = omega**2 / g # deep water approx
            for _ in range(5): # Iterative refinement
                k = omega**2 / (g * np.tanh(k * depth))
            
            # Depth decay factor at Keel (z = -draft)
            decay = np.cosh(k * (depth - draft)) / np.cosh(k * depth)
            
            # Magnitude = rho * g * 1.0 * decay
            mag = rho * g * decay
            f.write(f"{freq}, {mag:.4f}, ")
            if (list(freqs).index(freq) + 1) % 4 == 0:
                f.write("\n")
        f.write("\n")

    print(f"Wave amplitude file generated: {out_file}")

if __name__ == "__main__":
    generate_wave_loading()
