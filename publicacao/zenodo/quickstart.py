"""Quick start for the gold-nanocylinder FDTD dataset.

Run from the dataset folder:   python examples/quickstart.py
Requires pandas and numpy; scikit-learn and matplotlib are optional (sections 4 and 5).

It shows how to:
  1. load a file and understand its long format (one row = one simulation x one wavelength);
  2. use simulations_index.csv to see what is available;
  3. turn the long format into a matrix of spectra (one row per simulation);
  4. split by geometry (never by row) for machine learning;
  5. locate the extinction peak and plot one geometry at all indices.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SIGNALS = ["sigma_ext_um2", "sigma_scat_um2", "sigma_abs_um2", "delta_tran_um2", "delta_refl_um2"]

# 1. Long format ---------------------------------------------------------------------------------------------------
df = pd.read_csv(DATA / "v2_fuel_campaign.csv")
n_sim = df["sim_id"].nunique()
n_lam = df.groupby("sim_id").size().iloc[0]
print(f"v2_fuel_campaign.csv: {len(df)} rows = {n_sim} simulations x {n_lam} wavelengths; "
      f"the 5 signals are columns: {SIGNALS}")

# 2. Index of simulations ------------------------------------------------------------------------------------------
idx = pd.read_csv(DATA / "simulations_index.csv")
print("\nSimulations per file and configuration:")
print(idx.groupby(["file", "config_version"]).size().to_string())
print("\nFuel campaign: geometries (radius x height, nm) and indices")
camp = idx[idx["file"] == "v2_fuel_campaign.csv"]
print(camp.pivot_table(index="height_nm", columns="radius_nm", values="n_top", aggfunc="count").fillna(0).astype(int))

# 3. Matrix of spectra -----------------------------------------------------------------------------------------------
def spectra(frame: pd.DataFrame, signal: str) -> pd.DataFrame:
    """One row per simulation, one column per wavelength (ascending)."""
    m = frame.pivot_table(index="sim_id", columns="lambda_nm", values=signal)
    return m.reindex(sorted(m.columns), axis=1)

meta = df.drop_duplicates("sim_id").set_index("sim_id")[["radius_nm", "height_nm", "n_top"]]
X = np.hstack([spectra(df, s).loc[meta.index].to_numpy() for s in ("sigma_ext_um2", "sigma_abs_um2")])
y = meta["n_top"].to_numpy()
groups = (meta["radius_nm"].astype(str) + "x" + meta["height_nm"].astype(str)).to_numpy()
print(f"\nExtinction + absorption spectra: X {X.shape}, target n_top {y.shape}, {len(set(groups))} geometries")

# 4. Split by geometry (optional: scikit-learn) ---------------------------------------------------------------------
try:
    from sklearn.model_selection import GroupShuffleSplit
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVR

    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42).split(X, y, groups))
    assert not set(groups[tr]) & set(groups[te])          # no geometry in both sets
    model = make_pipeline(StandardScaler(), SVR(C=100, epsilon=1e-4, gamma="scale")).fit(X[tr], y[tr])
    mae = np.mean(np.abs(model.predict(X[te]) - y[te]))
    print(f"SVR, unseen geometries ({len(set(groups[te]))}): MAE of n_top = {mae:.4f} RIU "
          "(illustrative; no hyper-parameter search)")
except ImportError:
    print("scikit-learn not installed: skipping the machine-learning example")

# 5. Peak position and one geometry at all indices (optional: matplotlib) --------------------------------------------
def peak_nm(lam: np.ndarray, s: np.ndarray) -> float:
    """Peak refined by a parabola in frequency through the maximum and its two neighbours."""
    order = np.argsort(lam); lam, s = lam[order], s[order]
    i = int(np.argmax(s))
    if i in (0, len(s) - 1):
        return float(lam[i])
    f = 1.0 / lam[i - 1:i + 2]
    a, b, _ = np.polyfit(f, s[i - 1:i + 2], 2)
    return float(1.0 / (-b / (2 * a)))

g = df[(df["radius_nm"] == 60) & (df["height_nm"] == 170)]
peaks = {n: peak_nm(x["lambda_nm"].to_numpy(), x["sigma_ext_um2"].to_numpy()) for n, x in g.groupby("n_top")}
slope = np.polyfit(list(peaks), list(peaks.values()), 1)[0]
print("\n60 x 170 nm, extinction peak (nm): " + ", ".join(f"n={n:.2f}: {p:.1f}" for n, p in peaks.items()))
print(f"Sensitivity of the extinction peak: {slope:.0f} nm/RIU")

try:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6, 4))
    for n, x in g.groupby("n_top"):
        x = x.sort_values("lambda_nm")
        ax.plot(x["lambda_nm"], x["sigma_ext_um2"], label=f"n = {n:.2f}")
    ax.set(xlabel="Wavelength (nm)", ylabel="Extinction cross-section (µm²)", title="Au nanocylinder 60 × 170 nm on SiO₂")
    ax.legend(fontsize=8)
    fig.tight_layout()
    out = ROOT / "examples" / "quickstart_extinction.png"
    fig.savefig(out, dpi=150)
    print(f"Figure saved to {out}")
except ImportError:
    print("matplotlib not installed: skipping the figure")
