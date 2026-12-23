"""Itens E e G: S, FWHM, FOM por geometria (campanha) e custo das simulações FDTD."""
import sys, json, glob, re, os
import numpy as np, pandas as pd, h5py
from nanossensor.piloto import metricas_por_simulacao, metricas_por_geometria

raiz, saida = sys.argv[1], sys.argv[2]
df = pd.read_csv(os.path.join(raiz, "dados/dataset_long_campanha_completa.csv"))
df["env_label"] = "campanha"           # as partes (p1, adensamento, p2) formam uma só geometria
ms = metricas_por_simulacao(df)
linhas = []
for sinal in ["ext", "abs", "dT"]:
    g = metricas_por_geometria(ms, sinal=sinal)
    g = g.rename(columns=lambda c: c.replace(f"_{sinal}", "")); g["sinal"] = sinal
    # sensibilidade em nm por ponto percentual de etanol (|dn/dc| ≈ 9e-4 por pp a 20 °C)
    g["S_nm_pp"] = g["S_nm_RIU"].abs() * 9.0e-4
    linhas.append(g)
tab = pd.concat(linhas)
tab.to_csv(os.path.join(saida, "metricas_geometria_campanha.csv"), index=False)
e = tab[tab.sinal == "ext"].sort_values(["radius_nm", "height_nm"])
pd.set_option("display.width", 200)
print(e[["radius_nm", "height_nm", "S_nm_RIU", "R2", "FWHM_nm", "FOM", "S_nm_pp", "troca_modo"]].round(3).to_string(index=False))
print("\nResumo (extinção):", e[["S_nm_RIU", "FWHM_nm", "FOM"]].describe().round(2).to_string())

# ---- G: custo computacional das simulações da campanha
reg = []
for parte in ["campanha_p1", "adensamento", "campanha_p2"]:
    man = pd.read_csv(os.path.join(raiz, "simulacoes", parte, "manifesto.csv"))
    for _, r in man.iterrows():
        arq = os.path.join(raiz, "simulacoes", parte, str(r.arquivo_resultado))
        if not os.path.exists(arq):
            continue
        with h5py.File(arq, "r") as f:
            j = f["JSON_STRING"][()]; log = json.loads(j.decode() if isinstance(j, bytes) else j).get("log") or ""
        def achar(p):
            m = re.search(p, log); return float(m.group(1).rstrip(".")) if m else np.nan
        reg.append({"parte": parte, "tipo": r.tipo, "custo_FC": r.custo_estimado,
                    "solver_s": achar(r"Solver time \(s\):\s+([\d.]+)"),
                    "pontos_malha": achar(r"grid points:\s+([\d.e+]+)"),
                    "passos": achar(r"time steps:\s+([\d.e+]+)")})
c = pd.DataFrame(reg)
c.to_csv(os.path.join(saida, "custo_fdtd_campanha.csv"), index=False)
print("\nCusto FDTD por tipo:\n", c.groupby("tipo")[["solver_s", "pontos_malha", "passos", "custo_FC"]].agg(["count", "mean", "median", "max"]).round(3).to_string())
print("Total solver (h):", round(c.solver_s.sum() / 3600, 2), " total FC:", round(c.custo_FC.sum(), 2))
