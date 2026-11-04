"""Linha de comando do projeto.

Exemplos:
    nanossensor verificar --config config/rapido.yaml
    nanossensor baixar-dados --config config/rapido.yaml
    nanossensor secoes
    nanossensor rodar --config config/rapido.yaml
    nanossensor rodar --config config/completo.yaml --secoes 3.2 4.3 --rodada completo_tese
    nanossensor base-sintetica --saida dados/teste/dataset_long_air.csv
"""
from __future__ import annotations

import argparse
import sys
import warnings

warnings.filterwarnings("ignore")  # avisos de convergência da MLP nos modos curtos
from pathlib import Path

from .config import carregar_config, SECOES, DESCRICAO_SECOES


def main(argv=None):
    ap = argparse.ArgumentParser(prog="nanossensor", description="FDTD + aprendizado de máquina para nanossensores plasmônicos")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("verificar", help="confere a configuração e a base de dados, sem treinar nada")
    p.add_argument("--config", required=True)
    p = sub.add_parser("baixar-dados", help="obtém a base do Google Drive (gdown ou Drive para computador)")
    p.add_argument("--config", required=True)
    sub.add_parser("secoes", help="lista as seções disponíveis")
    p = sub.add_parser("rodar", help="executa as seções (todas, por padrão)")
    p.add_argument("--config", required=True)
    p.add_argument("--secoes", nargs="*", help="ex.: 3.2 4.3 4.7 (padrão: as do YAML)")
    p.add_argument("--rodada", help="nome da pasta da rodada; reutilize para retomar uma execução")
    p.add_argument("--refazer", action="store_true", help="recalcula seções já concluídas na rodada")
    p = sub.add_parser("base-sintetica", help="gera uma base sintética pequena com a mesma estrutura (para testes)")
    p.add_argument("--saida", default="dados/teste/dataset_long_air.csv")
    a = ap.parse_args(argv)

    if a.cmd == "secoes":
        for s in SECOES: print(f"{s:>5}  {DESCRICAO_SECOES[s]}")
        return 0
    if a.cmd == "base-sintetica":
        from .sintetica import gerar_base
        caminho = gerar_base(Path(a.saida)); print(f"Base sintética gravada em {caminho}"); return 0
    cfg = carregar_config(a.config)
    if a.cmd == "baixar-dados":
        from .drive import baixar_base
        baixar_base(cfg); return 0
    if a.cmd == "verificar":
        from .drive import localizar_base
        base = localizar_base(cfg)
        print(f"Modo: {cfg['modo']} | base: {base}")
        print("Parâmetros:", cfg["parametros"]); print("Seções:", cfg["executar"])
        import pandas as pd
        cab = pd.read_csv(base, nrows=5)
        from .representacoes import SINAIS
        falt = [c for c in ["sim_id", "radius_nm", "height_nm", "n_top", "lambda_nm", "family", "env_label"] + SINAIS if c not in cab.columns]
        print("Colunas obrigatórias ausentes:", falt or "nenhuma")
        return 1 if falt else 0
    if a.cmd == "rodar":
        from .pipeline import executar
        executar(cfg, secoes=a.secoes, rodada=a.rodada, refazer=a.refazer); return 0


if __name__ == "__main__":
    sys.exit(main())
