"""Item G: tempo de treino e de inferência do MLP direto e do SVR inverso na base da campanha."""
import time, numpy as np, pandas as pd
from nanossensor.modelos import modelo_direto, modelo_inverso
P = dict(SEMENTE=42, ARVORES=500, MLP_ITER=500, USAR_GP=False)
S = ["sigma_ext_um2", "sigma_scat_um2", "sigma_abs_um2", "delta_tran_um2", "delta_refl_um2"]
df = pd.read_csv("dados/dataset_long_campanha_completa.csv").sort_values(["sim_id", "lambda_nm"])
X = df[["radius_nm", "height_nm", "n_top", "lambda_nm"]].to_numpy(float); Y = df[S].to_numpy(float)
t = time.perf_counter(); md = modelo_direto("MLP", P).fit(X, Y); tr_d = time.perf_counter() - t
um = X[:200]                       # uma curva completa (200 λ) de uma geometria e um índice
md.predict(um); reps = 200
t = time.perf_counter(); [md.predict(um) for _ in range(reps)]; inf_d = (time.perf_counter() - t) / reps
# inverso: 5 espectros concatenados por simulação
cub = np.stack([g[S].to_numpy(float).T.ravel() for _, g in df.groupby("sim_id", sort=False)])
n = df.groupby("sim_id", sort=False)["n_top"].first().to_numpy()
t = time.perf_counter(); mi = modelo_inverso("SVR", P, cub.shape[1]).fit(cub, n); tr_i = time.perf_counter() - t
mi.predict(cub[:1])
t = time.perf_counter(); [mi.predict(cub[:1]) for _ in range(reps)]; inf_i = (time.perf_counter() - t) / reps
print(f"MLP direto: treino {tr_d:.1f} s; uma curva (5 sinais x 200 λ) {inf_d*1e3:.2f} ms")
print(f"SVR inverso: treino {tr_i*1e3:.0f} ms; uma estimativa {inf_i*1e3:.3f} ms")
