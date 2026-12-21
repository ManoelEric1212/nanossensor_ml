"""Monta o pacote da base de simulações FDTD para depósito no Zenodo.

Uso (na raiz do projeto):
    python publicacao/zenodo/montar_pacote.py            # monta a pasta e o .zip
    python publicacao/zenodo/montar_pacote.py --versao 1.1.0

Lê as bases locais em ``dados/`` e as definições das simulações em ``simulacoes/*/sims/`` (nenhuma delas vai para o git)
e grava em ``publicacao/zenodo/saida/`` (também fora do git):
    au_nanocylinder_fdtd_v<versao>/   pasta com README, CSVs, dicionário de colunas, definições Tidy3D e checksums
    au_nanocylinder_fdtd_v<versao>.zip

O que o script faz com os dados:
* remove colunas com caminhos locais do Google Drive/Colab (``case_dir``, ``metrics_path``, ``case_name``) e colunas
  de controle interno que não descrevem a física (``malha_xy_nm`` e ``fator_dominio`` na v2, onde não se aplicam);
* acrescenta ``config_version`` (v1/v2), ``batch`` e, na base do ar, ``subset`` (modelling/external_test/excluded);
* copia os JSON de definição das simulações (Tidy3D 2.11.1) e os manifestos sem ``task_id``, status, custo e datas,
  que são dados da conta do Tidy3D e não da simulação;
* confere a integridade (sigma_ext = sigma_scat + sigma_abs; número de simulações esperado) antes de gravar.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
AQUI = Path(__file__).resolve().parent
DADOS = RAIZ / "dados"
SIMS = RAIZ / "simulacoes"

COLUNAS_REMOVER = ["case_dir", "metrics_path", "case_name", "malha_xy_nm", "fator_dominio", "env_category", "env_name",
                   "n_model", "lx_nm", "ly_nm", "geometry_kind", "with_particle"]

# arquivo de origem -> (arquivo no pacote, versão da configuração, nº esperado de simulações ou None)
BASES = {
    "dataset_long_campanha_completa.csv": ("data/v2_fuel_campaign.csv", "v2", 297),
    "dataset_long_convergencia_v2.csv": ("data/v2_convergence_test.csv", "v2", 7),
    "dataset_long_air.csv": ("data/v1_air_campaign.csv", "v1", None),
    "dataset_long_piloto_total.csv": ("data/v1_pilot_fuel_range.csv", "v1", 36),
    "dataset_long_verificacao.csv": ("data/v1_convergence_test.csv", "v1", 6),
}
# lotes de simulação cujas definições Tidy3D vão no pacote
LOTES = ["campanha_p1", "adensamento", "campanha_p2", "convergencia_v2", "piloto", "piloto_complemento", "verificacao"]
MANIFESTO_REMOVER = ["task_id", "status", "custo_estimado", "atualizado_em", "arquivo_resultado"]

SINAIS = ["sigma_ext_um2", "sigma_scat_um2", "sigma_abs_um2", "delta_tran_um2", "delta_refl_um2"]


def _subconjunto_ar(df: pd.DataFrame) -> pd.Series:
    """Classificação da base do ar usada no projeto (regra 2): 11 níveis = modelling; menos níveis = external_test;
    sem raio ou altura = excluded."""
    chave = ["radius_nm", "height_nm"]
    niveis = df.groupby(chave, dropna=False)["n_top"].nunique().rename("n_niveis").reset_index()
    df = df.merge(niveis, on=chave, how="left")
    sub = np.where(df["radius_nm"].isna() | df["height_nm"].isna(), "excluded",
                   np.where(df["n_niveis"] == 11, "modelling", "external_test"))
    return pd.Series(sub, index=df.index)


def preparar_base(origem: str, versao_cfg: str, esperado: int | None) -> pd.DataFrame:
    df = pd.read_csv(DADOS / origem)
    df = df.drop(columns=[c for c in COLUNAS_REMOVER if c in df.columns])
    if "estudo" in df.columns:
        df = df.rename(columns={"estudo": "batch"})
    elif "env_label" in df.columns:
        df["batch"] = df["env_label"]
    if "versao_config" in df.columns:
        df = df.drop(columns="versao_config")
    df.insert(0, "config_version", versao_cfg)
    if origem == "dataset_long_air.csv":
        df["subset"] = _subconjunto_ar(df).to_numpy()
    if origem == "dataset_long_campanha_completa.csv":
        df["envelope_radius_nm"], df["envelope_height_nm"] = 80.0, 170.0
    # integridade
    res = (df["sigma_ext_um2"] - df["sigma_scat_um2"] - df["sigma_abs_um2"]).abs().max()
    # tolerância absoluta: a base do ar foi gravada no Colab com menos casas decimais (resíduo ~4e-8 µm²)
    assert res < 1e-6, f"{origem}: sigma_ext != scat + abs (resíduo {res})"
    assert not df[SINAIS].isna().any().any(), f"{origem}: NaN nos sinais"
    n = df["sim_id"].nunique()
    if esperado is not None:
        assert n == esperado, f"{origem}: {n} simulações, esperado {esperado}"
    # ordem das colunas: identificação, geometria, meio, λ, sinais, fluxos brutos, resto
    primeiras = ["config_version", "batch", "subset", "sim_id", "tarefa", "family", "radius_nm", "height_nm", "n_top",
                 "lambda_nm"] + SINAIS + [f"raw_{k}_{t}" for k in ("scat", "abs", "refl", "tran") for t in ("full", "bg")]
    cols = [c for c in primeiras if c in df.columns] + [c for c in df.columns if c not in primeiras]
    df = df[cols].rename(columns={"tarefa": "task"})
    return df.sort_values([c for c in ["batch", "radius_nm", "height_nm", "n_top", "lambda_nm"] if c in df.columns])


def copiar_definicoes(destino: Path) -> dict:
    resumo = {}
    for lote in LOTES:
        pasta = SIMS / lote
        if not (pasta / "sims").exists():
            print(f"  aviso: {pasta / 'sims'} não encontrado; lote ignorado")
            continue
        alvo = destino / "simulation_definitions" / lote
        alvo.mkdir(parents=True, exist_ok=True)
        arquivos = sorted((pasta / "sims").glob("*.json"))
        for a in arquivos:
            shutil.copy2(a, alvo / a.name)
        man = pd.read_csv(pasta / "manifesto.csv")
        man = man.drop(columns=[c for c in MANIFESTO_REMOVER if c in man.columns])
        man = man.rename(columns={"tarefa": "task", "tipo": "kind", "estudo": "batch", "tarefa_background": "background_task",
                                  "arquivo_simulacao": "definition_file", "versao_config": "config_version"})
        man.to_csv(alvo / "manifest.csv", index=False)
        resumo[lote] = len(arquivos)
    return resumo


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--versao", default="1.0.0")
    args = ap.parse_args()

    nome = f"au_nanocylinder_fdtd_v{args.versao}"
    saida = AQUI / "saida" / nome
    if saida.exists():
        # apaga os arquivos e tenta apagar as pastas; uma pasta aberta no Explorer/terminal (Windows) fica, vazia
        for p in sorted(saida.rglob("*"), key=lambda q: len(q.parts), reverse=True):
            if p.is_file():
                p.unlink()
            else:
                try:
                    p.rmdir()
                except OSError:
                    pass
    (saida / "data").mkdir(parents=True, exist_ok=True)

    print("Bases:")
    resumo_bases = {}
    indice = []
    for origem, (arq, cfg, esperado) in BASES.items():
        df = preparar_base(origem, cfg, esperado)
        df.to_csv(saida / arq, index=False, float_format="%.10g")
        # índice: uma linha por simulação, com a posição discreta do pico de extinção para orientar o usuário
        cols = [c for c in ["config_version", "batch", "subset", "sim_id", "task", "radius_nm", "height_nm", "n_top"]
                if c in df.columns]
        g = df.groupby("sim_id", sort=False)
        ind = g[cols].first().reset_index(drop=True)
        ind.insert(0, "file", Path(arq).name)
        ind["n_wavelengths"] = g.size().to_numpy()
        ind["ext_peak_nm_discrete"] = g.apply(lambda x: x.loc[x["sigma_ext_um2"].idxmax(), "lambda_nm"],
                                              include_groups=False).to_numpy()
        ind["ext_max_um2"] = g["sigma_ext_um2"].max().to_numpy()
        indice.append(ind)
        resumo_bases[arq] = {"simulacoes": int(df["sim_id"].nunique()),
                             "geometrias": int(df.groupby(["radius_nm", "height_nm"], dropna=False).ngroups),
                             "linhas": len(df)}
        if "subset" in df.columns:
            resumo_bases[arq]["por_subset"] = df.groupby("subset")["sim_id"].nunique().to_dict()
        print(f"  {arq}: {resumo_bases[arq]}")

    indice = pd.concat(indice, ignore_index=True)
    indice.to_csv(saida / "data" / "simulations_index.csv", index=False, float_format="%.10g")
    total = {"simulacoes": len(indice), "linhas": int(indice["n_wavelengths"].sum()),
             "valores_de_sinal": int(indice["n_wavelengths"].sum()) * len(SINAIS)}
    resumo_bases["TOTAL"] = total
    print(f"  TOTAL: {total}")

    print("Definições das simulações:")
    print("  ", copiar_definicoes(saida))

    shutil.copy2(AQUI / "README_dataset.md", saida / "README.md")
    shutil.copy2(AQUI / "dicionario_colunas.csv", saida / "data" / "column_dictionary.csv")
    shutil.copy2(AQUI / "CITATION.cff", saida / "CITATION.cff")
    shutil.copy2(AQUI / "LICENSE_dados.txt", saida / "LICENSE.txt")
    (saida / "examples").mkdir(exist_ok=True)
    shutil.copy2(AQUI / "quickstart.py", saida / "examples" / "quickstart.py")

    arquivos = sorted(p for p in saida.rglob("*") if p.is_file())
    with open(saida / "CHECKSUMS.sha256", "w", encoding="utf-8") as f:
        for p in arquivos:
            f.write(f"{sha256(p)}  {p.relative_to(saida).as_posix()}\n")
    (AQUI / "saida" / "resumo_pacote.json").write_text(json.dumps(resumo_bases, indent=2, ensure_ascii=False),
                                                         encoding="utf-8")

    zip_path = AQUI / "saida" / f"{nome}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(saida.rglob("*")):
            if p.is_file():
                z.write(p, Path(nome) / p.relative_to(saida))
    print(f"\nPacote: {saida}\nZip:    {zip_path} ({zip_path.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
