"""Quanto o MAE de concentração cai ao limitar as estimativas à faixa física de 0 a 100 % de etanol (seção 8.2)."""
import numpy as np, pandas as pd
from nanossensor.config import carregar_config
from nanossensor.contexto import Contexto
from nanossensor.combustivel import CalibracaoNita
from nanossensor.etapa_b import inv_calibrado, inv_loo, inv_combinado

ctx = Contexto(carregar_config("config/combustivel_completa_completo.yaml"), nome_rodada="avaliar_limite_0_100")
cal = CalibracaoNita.do_csv(); n_lo, n_hi = float(cal.indice(1.0, 20)), float(cal.indice(0.0, 20))
linhas = []
for rep in ["esp_ext_dT", "esp_5", "esp_ext_abs"]:
    for prot, f in [("calibrado", inv_loo), ("dimensoes_novas", inv_calibrado), ("ambos", inv_combinado)]:
        out = f(ctx, rep, "SVR", secao="8.2")
        d = out[(out.y_true >= n_lo - 1e-9) & (out.y_true <= n_hi + 1e-9)]
        ct = 100 * cal.concentracao(d.y_true.to_numpy(), 20); cp = 100 * cal.concentracao(d.y_pred.to_numpy(), 20)
        e, ec = np.abs(cp - ct), np.abs(np.clip(cp, 0, 100) - ct)
        fora = (cp < 0) | (cp > 100)
        linhas.append({"entrada": rep, "protocolo": prot, "MAE": e.mean(), "MAE_limitado": ec.mean(),
                       "reducao_%": 100 * (1 - ec.mean() / e.mean()), "RMSE": np.sqrt((e ** 2).mean()),
                       "RMSE_limitado": np.sqrt((ec ** 2).mean()), "p95": np.quantile(e, .95), "p95_limitado": np.quantile(ec, .95),
                       "frac_fora_%": 100 * fora.mean(), "n_fora": int(fora.sum()), "n": len(e),
                       "ganho_medio_nos_fora_pp": (e - ec)[fora].mean() if fora.any() else 0.0})
t = pd.DataFrame(linhas)
t.to_csv("docs/artigo/revisao_pnfa/limite_0_100.csv", index=False)
print(t.round(2).to_string(index=False))
