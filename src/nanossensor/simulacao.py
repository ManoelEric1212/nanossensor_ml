"""Simulações FDTD no Tidy3D: preparar, enviar, acompanhar e baixar campanhas a partir de uma lista de tarefas.

A configuração reproduz a do notebook ``Mestrado_Varredura`` (05/06/2026), que gerou a base atual:
ouro Rakić Lorentz–Drude 1998 sobre SiO₂ Palik (sem perdas), domínio 750 nm + PML 150 nm, 400 nm acima e 250 nm de
substrato, fonte TFSF gaussiana em −z com polarização x, caixas fixas de fonte e monitores, malha 5 nm em x/y e
automática em z (≥ 25 passos/λ), run_time = 20/Δf e shutoff 1e-7. Os sinais são diferenças de fluxo entre a simulação
completa e o background (mesma convenção de ``ingestao.py``).

Fluxo (comando ``nanossensor simular``):
    verificar-acesso → preparar → enviar → status → baixar  (e reenviar, para tarefas com erro)

A chave da API nunca é gravada pelo projeto: ela vem da variável de ambiente ``SIMCLOUD_APIKEY``, de um arquivo
``.env`` na raiz do projeto (fora do git) ou da configuração do próprio Tidy3D (``tidy3d configure``).
"""
from __future__ import annotations

import os
import shutil
from copy import deepcopy
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

NM = 1e-3  # Tidy3D usa micrômetros

ESPEC_BASE = {
    "particula": {"material": "Au", "variante": "RakicLorentzDrude1998"},
    "substrato": {"material": "SiO2", "variante": "Palik_Lossless"},
    "dominio_nm": {"w": 750, "t_pml": 150, "h_ar": 400, "h_subs": 250},
    "espectro": {"lambda_min_nm": 400, "lambda_max_nm": 1200},
    "fonte": {"tfsf_centro_nm": [0, 0, 175], "tfsf_tamanho_nm": [600, 600, 650], "direcao": "-", "pol_angle": 0.0},
    "monitores": {"scat_centro_nm": [0, 0, 175], "scat_tamanho_nm": [700, 700, 750],
                  "abs_centro_nm": [0, 0, 150], "abs_tamanho_nm": [450, 450, 500],
                  "refl_z_nm": 330, "tran_z_nm": -200},
    "malha": {"dl_xy_nm": 5, "min_passos_z": 25},
    "execucao": {"fator_run_time": 20, "shutoff": 1e-7},
}
MONITORES_FLUXO = {"scat": "scat_box", "abs": "abs_box", "refl": "refl_flux", "tran": "tran_flux"}
COLUNAS_CONFIG = ["versao_config", "dl_particula_nm", "margem_pml_nm", "envelope_radius_nm", "envelope_height_nm"]
COLUNAS_MANIFESTO = ["tarefa", "tipo", "estudo", "family", "radius_nm", "height_nm", "n_top", "n_freqs", "malha_xy_nm",
                     "fator_dominio", "fator_run_time", "versao_config", "dl_particula_nm", "margem_pml_nm", "envelope_radius_nm",
                     "envelope_height_nm", "tarefa_background", "arquivo_simulacao", "task_id", "status", "custo_estimado",
                     "arquivo_resultado", "atualizado_em"]
COLUNAS_TEXTO = ["tarefa", "tipo", "estudo", "family", "versao_config", "tarefa_background", "arquivo_simulacao", "task_id", "status",
                 "arquivo_resultado", "atualizado_em"]
STATUS_FINAIS_OK = {"success"}
STATUS_ERRO = {"error", "diverged", "deleted", "aborted"}


# ------------------------------------------------------------------ chave da API
def carregar_chave(raiz: Path | None = None) -> bool:
    """Coloca SIMCLOUD_APIKEY no ambiente a partir de um arquivo .env (se ainda não estiver). Não imprime a chave."""
    if os.environ.get("SIMCLOUD_APIKEY"):
        return True
    env = Path(raiz or Path.cwd()) / ".env"
    if env.exists():
        for linha in env.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha.startswith("SIMCLOUD_APIKEY") and "=" in linha:
                os.environ["SIMCLOUD_APIKEY"] = linha.split("=", 1)[1].strip().strip('"').strip("'")
                return True
    return False  # pode ainda estar na configuração do próprio Tidy3D (~/.tidy3d)


# ------------------------------------------------------------------ montagem
def _td():
    try:
        import tidy3d as td
    except ImportError as e:
        raise ImportError('Instale o Tidy3D: pip install -e ".[simulacao]"  (tidy3d==2.11.1)') from e
    return td


def montar_simulacao(radius_nm, height_nm, n_top, n_freqs=200, completa=True, malha_xy_nm=5.0, fator_dominio=1.0,
                     espec: dict | None = None, fator_run_time: float | None = None):
    """Simulação Tidy3D de um nanocilindro de ouro sobre SiO₂ (ou só o background, se completa=False)."""
    td = _td()
    from tidy3d import material_library as ml
    e = deepcopy(espec or ESPEC_BASE)
    d = e["dominio_nm"]
    w, t_pml = d["w"] * fator_dominio * NM, d["t_pml"] * NM
    h_ar, h_subs = d["h_ar"] * fator_dominio * NM, d["h_subs"] * fator_dominio * NM
    freqs = np.linspace(td.C_0 / (e["espectro"]["lambda_max_nm"] * NM), td.C_0 / (e["espectro"]["lambda_min_nm"] * NM), int(n_freqs))
    f0, fwidth = 0.5 * (freqs[0] + freqs[-1]), freqs[-1] - freqs[0]
    substrato = td.Structure(geometry=td.Box(center=(0, 0, -(h_subs + t_pml) / 2), size=(td.inf, td.inf, h_subs + t_pml)),
                             medium=ml[e["substrato"]["material"]][e["substrato"]["variante"]])
    estruturas = [substrato]
    if completa:
        r, h = float(radius_nm) * NM, float(height_nm) * NM
        estruturas.append(td.Structure(geometry=td.Cylinder(center=(0, 0, h / 2), radius=r, length=h, axis=2),
                                       medium=ml[e["particula"]["material"]][e["particula"]["variante"]]))
    f, m = e["fonte"], e["monitores"]
    v = lambda xs: tuple(x * NM for x in xs)
    fonte = td.TFSF(center=v(f["tfsf_centro_nm"]), size=v(f["tfsf_tamanho_nm"]),
                    source_time=td.GaussianPulse(freq0=f0, fwidth=fwidth), injection_axis=2,
                    direction=f["direcao"], pol_angle=f["pol_angle"], name="tfsf")
    monitores = [
        td.FluxMonitor(center=v(m["scat_centro_nm"]), size=v(m["scat_tamanho_nm"]), freqs=freqs, name="scat_box"),
        td.FluxMonitor(center=v(m["abs_centro_nm"]), size=v(m["abs_tamanho_nm"]), freqs=freqs, name="abs_box"),
        td.FluxMonitor(center=(0, 0, m["refl_z_nm"] * NM), size=(w, w, 0), freqs=freqs, name="refl_flux"),
        td.FluxMonitor(center=(0, 0, m["tran_z_nm"] * NM), size=(w, w, 0), freqs=freqs, name="tran_flux"),
    ]
    malha = td.GridSpec(grid_x=td.UniformGrid(dl=float(malha_xy_nm) * NM), grid_y=td.UniformGrid(dl=float(malha_xy_nm) * NM),
                        grid_z=td.AutoGrid(min_steps_per_wvl=e["malha"]["min_passos_z"]))
    return td.Simulation(center=(0, 0, (h_ar - h_subs) / 2), size=(w + 2 * t_pml, w + 2 * t_pml, h_ar + h_subs + 2 * t_pml),
                         medium=td.Medium(permittivity=float(n_top) ** 2), structures=estruturas, sources=[fonte],
                         monitors=monitores, boundary_spec=td.BoundarySpec.all_sides(td.PML()), grid_spec=malha,
                         run_time=(fator_run_time or e["execucao"]["fator_run_time"]) / fwidth, shutoff=e["execucao"]["shutoff"])


# ------------------------------------------------------------------ configuração v2 (corrigida)
ESPEC_V2 = {
    "margem_tfsf_lateral_nm": 100,   # da superfície lateral da partícula até a TFSF
    "margem_tfsf_topo_nm": 150,      # do topo da partícula até o topo da TFSF
    "tfsf_base_nm": -100,            # base da TFSF dentro do substrato
    "folga_scat_nm": 50,             # da TFSF até a caixa de espalhamento (região de campo espalhado)
    "margem_abs_nm": 30,             # da partícula até a caixa de absorção (dentro da TFSF)
    "margem_pml_nm": 200,            # da caixa de espalhamento até a borda do domínio (PML fora dela)
    "dl_particula_nm": 2.0,          # malha na região da partícula (mesh override)
    "folga_refino_nm": 20,           # quanto a região refinada excede a partícula
    "min_passos_por_lambda": 25,
}


def geometria_v2(radius_nm, height_nm, margem_pml_nm=None) -> dict:
    """Caixas e domínio (nm) da configuração v2, dimensionados pela partícula."""
    e = ESPEC_V2; r, h = float(radius_nm), float(height_nm)
    mp = float(margem_pml_nm if margem_pml_nm is not None else e["margem_pml_nm"])
    tf_lat = r + e["margem_tfsf_lateral_nm"]; tf_z0, tf_z1 = e["tfsf_base_nm"], h + e["margem_tfsf_topo_nm"]
    sc_lat = tf_lat + e["folga_scat_nm"]; sc_z0, sc_z1 = tf_z0 - e["folga_scat_nm"], tf_z1 + e["folga_scat_nm"]
    ab_lat = r + e["margem_abs_nm"]; ab_z0, ab_z1 = -e["margem_abs_nm"], h + e["margem_abs_nm"]
    return {"tfsf": (tf_lat, tf_z0, tf_z1), "scat": (sc_lat, sc_z0, sc_z1), "abs": (ab_lat, ab_z0, ab_z1),
            "dominio": (sc_lat + mp, sc_z0 - mp, sc_z1 + mp)}


def montar_simulacao_v2(radius_nm, height_nm, n_top, n_freqs=200, completa=True, dl_particula_nm=None, margem_pml_nm=None,
                        fator_run_time=None, geometria_de: tuple | None = None):
    """Configuração v2: caixas pela partícula e longe da PML, refino local da malha e ΔR/ΔT pelas faces da caixa de
    espalhamento (área fixa, independente do domínio). O background usa as caixas e a malha da partícula do par
    (``geometria_de`` = (raio, altura)), para que a subtração seja feita sobre a mesma grade."""
    td = _td()
    from tidy3d import material_library as ml
    e1, e2 = ESPEC_BASE, ESPEC_V2
    rg, hg = geometria_de if geometria_de is not None else (radius_nm, height_nm)
    g = geometria_v2(rg, hg, margem_pml_nm)
    dom_lat, dom_z0, dom_z1 = g["dominio"]
    freqs = np.linspace(td.C_0 / (e1["espectro"]["lambda_max_nm"] * NM), td.C_0 / (e1["espectro"]["lambda_min_nm"] * NM), int(n_freqs))
    f0, fwidth = 0.5 * (freqs[0] + freqs[-1]), freqs[-1] - freqs[0]
    # substrato de z = 0 até bem além da PML inferior (o Tidy3D não aceita inf em um só lado da caixa)
    estruturas = [td.Structure(geometry=td.Box.from_bounds(rmin=(-td.inf, -td.inf, -20.0), rmax=(td.inf, td.inf, 0)),
                               medium=ml[e1["substrato"]["material"]][e1["substrato"]["variante"]])]
    if completa:
        r, h = float(radius_nm) * NM, float(height_nm) * NM
        estruturas.append(td.Structure(geometry=td.Cylinder(center=(0, 0, h / 2), radius=r, length=h, axis=2),
                                       medium=ml[e1["particula"]["material"]][e1["particula"]["variante"]]))
    caixa = lambda lat, z0, z1: dict(center=(0, 0, 0.5 * (z0 + z1) * NM), size=(2 * lat * NM, 2 * lat * NM, (z1 - z0) * NM))
    f = e1["fonte"]
    fonte = td.TFSF(**caixa(*g["tfsf"]), source_time=td.GaussianPulse(freq0=f0, fwidth=fwidth), injection_axis=2,
                    direction=f["direcao"], pol_angle=f["pol_angle"], name="tfsf")
    sc_lat, sc_z0, sc_z1 = g["scat"]
    face = lambda z: dict(center=(0, 0, z * NM), size=(2 * sc_lat * NM, 2 * sc_lat * NM, 0))
    monitores = [td.FluxMonitor(**caixa(*g["scat"]), freqs=freqs, name="scat_box"),
                 td.FluxMonitor(**caixa(*g["abs"]), freqs=freqs, name="abs_box"),
                 td.FluxMonitor(**face(sc_z1), freqs=freqs, name="refl_flux"),
                 td.FluxMonitor(**face(sc_z0), freqs=freqs, name="tran_flux")]
    dl = float(dl_particula_nm if dl_particula_nm is not None else e2["dl_particula_nm"]) * NM
    fr = e2["folga_refino_nm"]
    refino = td.MeshOverrideStructure(geometry=td.Box.from_bounds(rmin=(-(rg + fr) * NM, -(rg + fr) * NM, -fr * NM),
                                                                  rmax=((rg + fr) * NM, (rg + fr) * NM, (hg + fr) * NM)),
                                      dl=(dl, dl, dl))
    malha = td.GridSpec.auto(min_steps_per_wvl=e2["min_passos_por_lambda"], override_structures=[refino])
    return td.Simulation(center=(0, 0, 0.5 * (dom_z0 + dom_z1) * NM),
                         size=(2 * dom_lat * NM, 2 * dom_lat * NM, (dom_z1 - dom_z0) * NM),
                         medium=td.Medium(permittivity=float(n_top) ** 2), structures=estruturas, sources=[fonte],
                         monitors=monitores, boundary_spec=td.BoundarySpec.all_sides(td.PML()), grid_spec=malha,
                         run_time=(fator_run_time or e1["execucao"]["fator_run_time"]) / fwidth, shutoff=e1["execucao"]["shutoff"])


# ------------------------------------------------------------------ manifesto
class Campanha:
    """Pasta ``simulacoes/<nome>/`` com o manifesto (versionado) e as simulações/resultados (fora do git)."""

    def __init__(self, nome: str, raiz: Path | None = None):
        self.nome = nome
        self.raiz = Path(raiz or Path.cwd())
        self.pasta = self.raiz / "simulacoes" / nome
        self.arq_manifesto = self.pasta / "manifesto.csv"
        for sub in ("sims", "hdf5", "csv", "jobs"):
            (self.pasta / sub).mkdir(parents=True, exist_ok=True)

    def ler(self) -> pd.DataFrame:
        if not self.arq_manifesto.exists():
            raise FileNotFoundError(f"Campanha '{self.nome}' não preparada. Rode: nanossensor simular preparar ...")
        m = pd.read_csv(self.arq_manifesto, dtype={c: str for c in COLUNAS_TEXTO}, keep_default_na=False)
        for c in ["radius_nm", "height_nm", "n_top", "malha_xy_nm", "fator_dominio", "custo_estimado", "fator_run_time",
                  "dl_particula_nm", "margem_pml_nm", "envelope_radius_nm", "envelope_height_nm"]:
            if c in m:
                m[c] = pd.to_numeric(m[c].replace("", np.nan), errors="coerce")
        if "fator_run_time" not in m:
            m["fator_run_time"] = ESPEC_BASE["execucao"]["fator_run_time"]
        if "versao_config" not in m:
            m["versao_config"] = "v1"
        for c in ["dl_particula_nm", "margem_pml_nm", "envelope_radius_nm", "envelope_height_nm"]:
            if c not in m:
                m[c] = np.nan
        return m

    def gravar(self, m: pd.DataFrame):
        m.to_csv(self.arq_manifesto, index=False)


def _geometria_grade(r) -> tuple:
    """Geometria que define domínio, caixas e malha na v2: o envelope da campanha, se houver; senão a própria partícula."""
    er, eh = getattr(r, "envelope_radius_nm", np.nan), getattr(r, "envelope_height_nm", np.nan)
    if pd.notna(er) and pd.notna(eh):
        return (float(er), float(eh))
    return (float(r.radius_nm), float(r.height_nm))


def _parear_backgrounds(t: pd.DataFrame) -> pd.Series:
    """Para cada simulação completa, o background com a mesma condição numérica. Na v2 o domínio e a malha dependem da
    partícula, então o background também é da mesma geometria (raio, altura)."""
    def chave(r):
        base = (round(float(r.n_top), 4), int(r.n_freqs), float(r.malha_xy_nm), float(r.fator_dominio), float(r.fator_run_time),
                str(r.versao_config))
        if str(r.versao_config) == "v2":
            base += (float(r.dl_particula_nm), float(r.margem_pml_nm)) + _geometria_grade(r)
        return base
    bgs = {chave(r): r.tarefa for r in t[t["tipo"] == "background"].itertuples()}
    return t.apply(lambda r: bgs.get(chave(r), "") if r.tipo == "completa" else "", axis=1)


def preparar(tarefas_csv: Path, nome: str, raiz: Path | None = None, validar=True, parte: int | None = None) -> pd.DataFrame:
    """Monta e valida localmente todas as simulações da lista de tarefas (sem acessar a nuvem nem gastar créditos)."""
    c = Campanha(nome, raiz)
    t = pd.read_csv(tarefas_csv)
    if parte is not None:
        if "parte" not in t:
            raise ValueError("A lista de tarefas não tem a coluna 'parte'.")
        t = t[t["parte"] == parte]
        if t.empty:
            raise ValueError(f"Nenhuma tarefa na parte {parte}.")
    for col, padrao in [("estudo", nome), ("malha_xy_nm", ESPEC_BASE["malha"]["dl_xy_nm"]), ("fator_dominio", 1.0), ("n_freqs", 200),
                        ("fator_run_time", ESPEC_BASE["execucao"]["fator_run_time"]), ("versao_config", "v1"),
                        ("dl_particula_nm", ESPEC_V2["dl_particula_nm"]), ("margem_pml_nm", ESPEC_V2["margem_pml_nm"]),
                        ("envelope_radius_nm", np.nan), ("envelope_height_nm", np.nan)]:
        if col not in t:
            t[col] = padrao
        t[col] = t[col].fillna(padrao)
    t = t[t["family"].fillna("cylinder") == "cylinder"].copy()
    t["tarefa_background"] = _parear_backgrounds(t)
    sem_bg = t[(t["tipo"] == "completa") & (t["tarefa_background"] == "")]
    if len(sem_bg):
        raise ValueError(f"Simulações completas sem background correspondente: {list(sem_bg['tarefa'])}")
    linhas = []
    for r in t.itertuples():
        if str(r.versao_config) == "v2":
            sim = montar_simulacao_v2(r.radius_nm, r.height_nm, r.n_top, r.n_freqs, completa=(r.tipo == "completa"),
                                      dl_particula_nm=r.dl_particula_nm, margem_pml_nm=r.margem_pml_nm,
                                      fator_run_time=r.fator_run_time, geometria_de=_geometria_grade(r))
        else:
            sim = montar_simulacao(r.radius_nm, r.height_nm, r.n_top, r.n_freqs, completa=(r.tipo == "completa"),
                                   malha_xy_nm=r.malha_xy_nm, fator_dominio=r.fator_dominio, fator_run_time=r.fator_run_time)
        if validar:
            sim.validate_pre_upload()
        arq = c.pasta / "sims" / f"{r.tarefa}.json"
        sim.to_file(str(arq))
        linhas.append({"tarefa": r.tarefa, "tipo": r.tipo, "estudo": r.estudo, "family": "cylinder",
                       "radius_nm": r.radius_nm, "height_nm": r.height_nm, "n_top": r.n_top, "n_freqs": int(r.n_freqs),
                       "malha_xy_nm": r.malha_xy_nm, "fator_dominio": r.fator_dominio, "fator_run_time": r.fator_run_time,
                       "versao_config": r.versao_config, "dl_particula_nm": r.dl_particula_nm, "margem_pml_nm": r.margem_pml_nm,
                       "envelope_radius_nm": r.envelope_radius_nm, "envelope_height_nm": r.envelope_height_nm,
                       "tarefa_background": r.tarefa_background,
                       "arquivo_simulacao": arq.relative_to(c.pasta).as_posix(), "task_id": "", "status": "preparada",
                       "custo_estimado": np.nan, "arquivo_resultado": "", "atualizado_em": _agora()})
    m = pd.DataFrame(linhas, columns=COLUNAS_MANIFESTO)
    if c.arq_manifesto.exists():  # preserva tarefas já enviadas
        antigo = c.ler().set_index("tarefa")
        _conferir_tarefas_enviadas(antigo, m.set_index("tarefa"), nome)
        m = m.set_index("tarefa")
        for col in ["task_id", "status", "custo_estimado", "arquivo_resultado"]:
            com = antigo.index.intersection(m.index)
            enviados = antigo.loc[com, "task_id"].fillna("").astype(str) != ""
            m.loc[com[enviados.values], col] = antigo.loc[com[enviados.values], col]
        m = m.reset_index()
    c.gravar(m)
    return m


def _conferir_tarefas_enviadas(antigo: pd.DataFrame, novo: pd.DataFrame, nome: str):
    """Impede que uma tarefa já enviada à nuvem mude de condição física (misturaria resultados de planos diferentes)."""
    enviadas = antigo[antigo["task_id"].fillna("").astype(str) != ""]
    comuns = enviadas.index.intersection(novo.index)
    cols = ["tipo", "radius_nm", "height_nm", "n_top", "n_freqs", "malha_xy_nm", "fator_dominio"] + \
           [c for c in COLUNAS_CONFIG if c in enviadas and c in novo]
    mudou = []
    for t in comuns:
        a, b = enviadas.loc[t, cols], novo.loc[t, cols]
        iguais = all((pd.isna(x) and pd.isna(y)) or (str(x) == str(y)) or
                     (isinstance(x, (int, float)) and isinstance(y, (int, float)) and np.isclose(x, y)) for x, y in zip(a, b))
        if not iguais:
            mudou.append(t)
    if mudou:
        raise ValueError(f"As tarefas {mudou[:5]}{'…' if len(mudou) > 5 else ''} já foram enviadas na campanha '{nome}' com outra "
                         "condição física. Use outro nome de campanha (ex.: --campanha {nome}_v2).")


def _agora():
    return datetime.now().isoformat(timespec="seconds")


# ------------------------------------------------------------------ nuvem
def _web(raiz):
    carregar_chave(raiz)
    import tidy3d.web as web
    return web


def verificar_acesso(raiz: Path | None = None) -> bool:
    web = _web(raiz)
    try:
        web.test()
        return True
    except Exception as e:  # noqa: BLE001
        print(f"Falha de acesso ao Tidy3D: {e}")
        return False


def enviar(nome: str, raiz: Path | None = None, max_creditos: float | None = None, confirmar=True,
           pasta_nuvem: str | None = None) -> pd.DataFrame:
    """Envia as tarefas preparadas (uma a uma, gravando o manifesto a cada uma), soma o custo estimado de todas as
    tarefas enviadas e ainda não iniciadas, pede confirmação e inicia. Pode ser repetido: continua de onde parou."""
    td = _td(); web = _web(raiz); c = Campanha(nome, raiz); m = c.ler()
    pend = m[m["status"].isin(["preparada", "reenviar"])]
    if len(pend):
        print(f"Enviando {len(pend)} tarefas e estimando o custo de cada uma (ainda não inicia; pode levar alguns minutos)...",
              flush=True)
    for k, (i, r) in enumerate(pend.iterrows(), 1):
        sim = td.Simulation.from_file(str(c.pasta / r.arquivo_simulacao))
        job = web.Job(simulation=sim, task_name=f"{nome}_{r.tarefa}", folder_name=pasta_nuvem or f"nanossensor_{nome}", verbose=False)
        m.at[i, "task_id"] = str(job.task_id)
        job.to_file(str(c.pasta / "jobs" / f"{r.tarefa}.json"))
        m.at[i, "custo_estimado"] = float(job.estimate_cost(verbose=False) or 0.0)
        m.at[i, "status"] = "enviada"; m.at[i, "atualizado_em"] = _agora()
        c.gravar(m)  # grava a cada tarefa: uma interrupção não perde os IDs já enviados
        print(f"  [{k}/{len(pend)}] {r.tarefa}: {m.at[i, 'custo_estimado']:.3f} FlexCredits", flush=True)
    paradas = m[m["status"] == "enviada"]
    if paradas.empty:
        print("Nenhuma tarefa enviada aguardando início."); return m
    total = float(paradas["custo_estimado"].fillna(0).sum())
    print(f"Custo estimado total: {total:.3f} FlexCredits ({len(paradas)} tarefas enviadas e não iniciadas)")
    if max_creditos is not None and total > max_creditos:
        print(f"Acima do limite --max-creditos {max_creditos}. Nada foi iniciado (as tarefas ficam enviadas, sem rodar)."); return m
    if confirmar and input("Iniciar as simulações? [s/N] ").strip().lower() not in ("s", "sim", "y"):
        print("Cancelado. Nada foi iniciado. Para iniciar depois: nanossensor simular enviar --campanha", nome); return m
    for k, (i, r) in enumerate(paradas.iterrows(), 1):
        web.Job.from_file(str(c.pasta / "jobs" / f"{r.tarefa}.json")).start()
        m.at[i, "status"] = "iniciada"; m.at[i, "atualizado_em"] = _agora(); c.gravar(m)
        print(f"  [{k}/{len(paradas)}] {r.tarefa} iniciada", flush=True)
    print("Simulações iniciadas na nuvem. Acompanhe com: nanossensor simular status --campanha", nome)
    return m


def iniciar_enviadas(nome: str, raiz: Path | None = None) -> pd.DataFrame:
    """Inicia tarefas que foram enviadas mas não iniciadas (por exemplo, após cancelar a confirmação)."""
    web = _web(raiz); c = Campanha(nome, raiz); m = c.ler()
    for i, r in m[m["status"] == "enviada"].iterrows():
        web.Job.from_file(str(c.pasta / "jobs" / f"{r.tarefa}.json")).start()
        m.at[i, "status"] = "iniciada"; m.at[i, "atualizado_em"] = _agora()
    c.gravar(m); return m


def status(nome: str, raiz: Path | None = None) -> pd.DataFrame:
    """Consulta o estado de cada tarefa na nuvem e atualiza o manifesto."""
    web = _web(raiz); c = Campanha(nome, raiz); m = c.ler()
    for i, r in m.iterrows():
        if not isinstance(r.task_id, str) or not r.task_id or r.status in ("baixada", "processada"):
            continue
        try:
            st = str(web.get_info(r.task_id, verbose=False).status).lower()
        except Exception as e:  # noqa: BLE001
            st = f"consulta_falhou: {e}"
        m.at[i, "status"] = st; m.at[i, "atualizado_em"] = _agora()
    c.gravar(m)
    print(m["status"].value_counts().to_string())
    return m


def reenviar(nome: str, raiz: Path | None = None) -> pd.DataFrame:
    """Marca tarefas com erro para reenvio (o próximo 'enviar' as manda de novo)."""
    c = Campanha(nome, raiz); m = c.ler()
    erro = m["status"].astype(str).str.lower().isin(STATUS_ERRO) | m["status"].astype(str).str.startswith("consulta_falhou")
    m.loc[erro, ["task_id", "status"]] = ["", "reenviar"]
    c.gravar(m); print(f"{int(erro.sum())} tarefas marcadas para reenvio."); return m


# ------------------------------------------------------------------ volta
def extrair_fluxos(dados_sim) -> pd.DataFrame:
    """λ (nm, crescente) e os quatro fluxos de uma SimulationData (mesma leitura do notebook de varredura)."""
    f = np.asarray(dados_sim["scat_box"].flux.coords["f"].values, float)
    lam = 1e3 * (299792458e6 / f)  # C_0 = 299792458e6 µm/s (unidade do Tidy3D): λ[µm] = C_0/f; ×1e3 → nm
    df = pd.DataFrame({"lambda_nm": lam})
    for k, mon in MONITORES_FLUXO.items():
        df[k] = np.squeeze(np.real(dados_sim[mon].flux.values))
    return df.sort_values("lambda_nm").reset_index(drop=True)


def _resultado(web, c: Campanha, r) -> Path:
    arq = c.pasta / "hdf5" / f"{r.tarefa}.hdf5"
    if not arq.exists():
        web.load(r.task_id, path=str(arq), verbose=False)
    return arq


def baixar(nome: str, raiz: Path | None = None, saida_base: Path | None = None, copiar_para: Path | None = None) -> pd.DataFrame | None:
    """Baixa os resultados concluídos, extrai os fluxos (completa − background) e monta a base longa da campanha."""
    td = _td(); web = _web(raiz); c = Campanha(nome, raiz)
    status(nome, raiz); m = c.ler()
    ok = m["status"].astype(str).str.lower().isin(STATUS_FINAIS_OK | {"baixada", "processada"})
    fluxos_bg = {}
    for i, r in m[ok].iterrows():
        arq = _resultado(web, c, r); m.at[i, "arquivo_resultado"] = arq.relative_to(c.pasta).as_posix()
        if r.tipo == "background":
            fluxos_bg[r.tarefa] = extrair_fluxos(td.SimulationData.from_file(str(arq)))
        if m.at[i, "status"] not in ("processada",):
            m.at[i, "status"] = "baixada"
    feitos = 0
    for i, r in m[ok & (m["tipo"] == "completa")].iterrows():
        bg = fluxos_bg.get(r.tarefa_background)
        if bg is None:
            continue  # background ainda não concluído
        full = extrair_fluxos(td.SimulationData.from_file(str(c.pasta / m.at[i, "arquivo_resultado"])))
        if not np.allclose(full["lambda_nm"], bg["lambda_nm"]):
            raise ValueError(f"{r.tarefa}: grades espectrais diferentes entre completa e background")
        out = pd.DataFrame({"family": "cylinder", "radius_nm": r.radius_nm, "height_nm": r.height_nm, "n_top": r.n_top,
                            "lambda_nm": full["lambda_nm"], "malha_xy_nm": r.malha_xy_nm, "fator_dominio": r.fator_dominio,
                            "fator_run_time": r.fator_run_time, "versao_config": r.versao_config,
                            "dl_particula_nm": r.dl_particula_nm, "margem_pml_nm": r.margem_pml_nm,
                            "estudo": r.estudo, "tarefa": r.tarefa})
        for k in MONITORES_FLUXO:
            out[f"raw_{k}_full"] = full[k].to_numpy(); out[f"raw_{k}_bg"] = bg[k].to_numpy()
        out.to_csv(c.pasta / "csv" / f"{r.tarefa}.csv", index=False)
        m.at[i, "status"] = "processada"; m.at[i, "atualizado_em"] = _agora(); feitos += 1
    c.gravar(m)
    csvs = sorted((c.pasta / "csv").glob("*.csv"))
    print(f"{feitos} simulações processadas nesta execução; {len(csvs)} no total.")
    if not csvs:
        return None
    from .ingestao import ingerir
    base = ingerir(csvs, env_label=nome)
    destino = Path(saida_base or (c.raiz / "dados" / f"dataset_long_{nome}.csv"))
    destino.parent.mkdir(parents=True, exist_ok=True); base.to_csv(destino, index=False)
    print(f"Base longa: {destino} ({base['sim_id'].nunique()} simulações)")
    if copiar_para:
        Path(copiar_para).mkdir(parents=True, exist_ok=True); shutil.copy2(destino, Path(copiar_para) / destino.name)
        print(f"Cópia em {Path(copiar_para) / destino.name}")
    return base
