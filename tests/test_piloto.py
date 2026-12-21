"""Planejamento e análise do piloto de combustíveis; ingestão de novas simulações."""
import pytest
import numpy as np
import pandas as pd
from nanossensor.sintetica import gerar_base
from nanossensor.piloto import planejar, analisar, N_PILOTO, N_FORA_GRADE, N_PONTE
from nanossensor.ingestao import ingerir, verificar, FLUXOS


def test_planejar(tmp_path):
    base = pd.read_csv(gerar_base(tmp_path / "base.csv"))
    res = planejar(base, tmp_path / "piloto", n_freqs=200)
    esc = res["escolhidas"]
    assert len(esc) == 3 and esc["geometry_id"].nunique() == 3
    n_niveis = len(N_PILOTO) + len(N_FORA_GRADE) + len(N_PONTE)
    assert (res["piloto"]["tipo"] == "completa").sum() == 3 * n_niveis
    assert (res["piloto"]["tipo"] == "background").sum() == n_niveis
    assert (tmp_path / "piloto" / "PROTOCOLO_PILOTO.md").exists()


def test_analisar_piloto(tmp_path):
    niveis = sorted(N_PILOTO + N_FORA_GRADE + N_PONTE)
    base = pd.read_csv(gerar_base(tmp_path / "p.csv", raios=[60, 100, 140], alturas=[120], niveis=niveis))
    base = base[base["radius_nm"].isin([60, 100, 140]) & (base["height_nm"] == 120)]
    res = analisar(base, tmp_path / "analise")
    d = res["decisao"]
    assert len(d) == 3 and {"aprovada", "resolucao_pp_dl_0.5nm", "erro_indice_fora_da_grade"} <= set(d.columns)
    assert d["R2"].min() > 0.99 and d["erro_indice_fora_da_grade"].max() < 0.005
    assert (tmp_path / "analise" / "DECISAO_PILOTO.md").exists()


def test_ingestao_e_verificacao(tmp_path):
    base = pd.read_csv(gerar_base(tmp_path / "b.csv", raios=[60, 80], alturas=[120], niveis=[1.36, 1.40]))
    rng = np.random.default_rng(0)
    bruto = base[["family", "radius_nm", "height_nm", "n_top", "lambda_nm"]].copy()
    for k, (col, sinal) in FLUXOS.items():
        bg = rng.random(len(base)); bruto[f"raw_{k}_bg"] = bg; bruto[f"raw_{k}_full"] = bg + sinal * base[col].to_numpy()
    bruto = bruto.dropna(subset=["radius_nm", "height_nm"])
    bruto.to_csv(tmp_path / "saida_tidy3d.csv", index=False)
    df = ingerir([tmp_path / "saida_tidy3d.csv"])
    ref = base.dropna(subset=["radius_nm", "height_nm"]).reset_index(drop=True)
    assert np.allclose(df["sigma_ext_um2"].to_numpy(), ref["sigma_ext_um2"].to_numpy())
    v = verificar(df)
    assert (v["dif_relativa"] < 1e-9).all()


def test_comparar_ponte(tmp_path):
    from nanossensor.piloto import comparar_ponte
    base = pd.read_csv(gerar_base(tmp_path / "b.csv", raios=[60], alturas=[120], niveis=[1.10]))
    base = base[(base.radius_nm == 60) & (base.height_nm == 120)]
    tab = comparar_ponte(base.copy(), base)
    assert len(tab) == 5 and tab["confere"].all() and np.allclose(tab["dif_pico_nm"], 0)


def test_planejar_manual(tmp_path):
    from nanossensor.piloto import ler_geometrias
    base = pd.read_csv(gerar_base(tmp_path / "base.csv"))
    res = planejar(base, tmp_path / "p", geometrias=ler_geometrias(["140x130", "60x160", "140x100"]))
    esc = res["escolhidas"]
    assert list(zip(esc.radius_nm, esc.height_nm)) == [(140, 130), (60, 160), (140, 100)]
    assert esc["papel"].str.startswith("manual_").all()
    assert set(res["piloto"].loc[res["piloto"].tipo == "completa", "radius_nm"]) == {140, 60}


def test_planejar_uma_geometria(tmp_path):
    from nanossensor.piloto import ler_geometrias
    base = pd.read_csv(gerar_base(tmp_path / "base.csv"))
    res = planejar(base, tmp_path / "p", geometrias=ler_geometrias(["140x100"]))
    assert len(res["escolhidas"]) == 1 and (res["verificacao"]["radius_nm"].dropna() == 140).all()


def test_planejar_campanha_partes(tmp_path):
    from nanossensor.piloto import candidatos_da_base, planejar_campanha, N_CAMPANHA, N_TESTE_CAMPANHA
    cand = candidatos_da_base(pd.read_csv(gerar_base(tmp_path / "base.csv")))
    lim = float((cand["a_ext_nm"] + cand["S_ext_nm_RIU"] * 1.46).quantile(0.6))
    res = planejar_campanha(cand, tmp_path / "c", limite_nm=lim, limite_parte1_nm=lim - 30)
    t, g = res["tarefas"], res["geometrias"]
    assert len(g) > 0 and (g["lambda_prevista_nmax_nm"] <= lim).all()
    comp = t[t.tipo == "completa"]
    assert len(comp) == len(g) * (len(N_CAMPANHA) + len(N_TESTE_CAMPANHA))
    assert set(comp.loc[comp.uso_do_indice == "teste", "parte"]) == {3}
    assert set(comp.loc[comp.parte == 1, "n_top"]) == set(N_CAMPANHA[0::2]) and set(comp.loc[comp.parte == 2, "n_top"]) == set(N_CAMPANHA[1::2])
    assert (t["versao_config"] == "v2").all() and t.loc[t.parte == 1, "envelope_radius_nm"].nunique() == 1
    for parte, d in t.groupby("parte"):   # cada parte tem background para todos os seus índices
        assert set(d.loc[d.tipo == "completa", "n_top"]) == set(d.loc[d.tipo == "background", "n_top"])


def test_analisar_verificacao(tmp_path):
    from nanossensor.piloto import analisar_verificacao
    b = pd.read_csv(gerar_base(tmp_path / "b.csv", raios=[60], alturas=[170], niveis=[1.00, 1.45]))
    b = b[(b.radius_nm == 60) & (b.height_nm == 170)]
    partes = []
    for mal, dom, fator in [(5.0, 1.0, 1.0), (2.5, 1.0, 1.001), (5.0, 1.5, 1.0)]:
        d = b.copy(); d["malha_xy_nm"] = mal; d["fator_dominio"] = dom; d["sim_id"] = d["sim_id"] + f"_{mal}_{dom}"
        for s in ["sigma_ext_um2", "sigma_scat_um2", "sigma_abs_um2", "delta_tran_um2", "delta_refl_um2"]:
            d[s] = d[s] * fator
        partes.append(d)
    tab = analisar_verificacao(pd.concat(partes), tmp_path / "v")
    assert set(tab["variacao"]) == {"malha fina", "domínio maior"} and tab["R2"].min() > 0.99


def test_analisar_convergencia_v2(tmp_path):
    from nanossensor.piloto import analisar_convergencia_v2
    b = pd.read_csv(gerar_base(tmp_path / "b.csv", raios=[60], alturas=[170], niveis=[1.45]))
    b = b[(b.radius_nm == 60) & (b.height_nm == 170)]
    partes = []
    for dl, mp, f in [(1, 200, 1.0), (2, 200, 1.002), (3, 200, 1.01), (2, 400, 1.0)]:
        d = b.copy(); d["versao_config"] = "v2"; d["dl_particula_nm"] = dl; d["margem_pml_nm"] = mp; d["sim_id"] += f"_{dl}_{mp}"
        d["sigma_ext_um2"] *= f; partes.append(d)
    tab = analisar_convergencia_v2(pd.concat(partes))
    assert set(tab["comparada"]) == {"dl=2 nm, margem=200 nm", "dl=3 nm, margem=200 nm", "dl=2 nm, margem=400 nm"}
    assert (tab["referencia"] == "dl=1 nm, margem=200 nm").all()


def test_planejar_adensamento_e_juntar(tmp_path):
    from nanossensor.piloto import planejar_adensamento, juntar_bases
    t = planejar_adensamento([(70, 100), (65, 105)], tmp_path / "a")
    assert (t.tipo == "completa").sum() == 12 and (t.tipo == "background").sum() == 6
    assert (t["envelope_radius_nm"] == 80).all() and (t["versao_config"] == "v2").all()
    with pytest.raises(ValueError, match="envelope"):
        planejar_adensamento([(90, 100)], tmp_path / "b")
    a = pd.read_csv(gerar_base(tmp_path / "x.csv", raios=[50], alturas=[130], niveis=[1.36, 1.38]))
    b = pd.read_csv(gerar_base(tmp_path / "y.csv", raios=[70], alturas=[100], niveis=[1.36, 1.38]))
    a = a[(a.radius_nm == 50) & (a.height_nm == 130)]; b = b[(b.radius_nm == 70) & (b.height_nm == 100)]
    for d in (a, b):
        d["versao_config"] = "v2"; d["envelope_radius_nm"] = 80.0
    assert juntar_bases([a, b])[["radius_nm", "height_nm"]].drop_duplicates().shape[0] == 2
    b2 = b.copy(); b2["envelope_radius_nm"] = 110.0
    with pytest.raises(ValueError, match="configurações diferentes"):
        juntar_bases([a, b2])
    with pytest.raises(ValueError, match="repetidas"):
        juntar_bases([a, a.assign(sim_id=a["sim_id"] + "x")])
    # mesma geometria em duas campanhas (índices complementares): continua uma só geometria
    c = pd.read_csv(gerar_base(tmp_path / "z.csv", raios=[50], alturas=[130], niveis=[1.37, 1.39]))
    c = c[(c.radius_nm == 50) & (c.height_nm == 130)].copy()
    c["versao_config"] = "v2"; c["envelope_radius_nm"] = 80.0
    c["env_label"] = "campanha_p2"; c["sim_id"] = c["sim_id"] + "_p2"
    j = juntar_bases([a.assign(env_label="campanha_p1"), c])
    assert j["env_label"].unique().tolist() == ["campanha_p1"] and j["n_top"].nunique() == 4
