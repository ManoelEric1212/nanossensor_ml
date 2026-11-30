"""Linha de comando do projeto.

Exemplos:
    nanossensor verificar --config config/rapido.yaml
    nanossensor baixar-dados --config config/rapido.yaml
    nanossensor secoes
    nanossensor rodar --config config/rapido.yaml
    nanossensor rodar --config config/completo.yaml --secoes 3.2 4.3 --rodada completo_tese
    nanossensor base-sintetica --saida dados/teste/dataset_long_air.csv
    nanossensor publicar --config config/completo.yaml --rodada completo_v1
    nanossensor viabilidade --erro 0.0013 0.0007 --temperatura 20
    nanossensor viabilidade --rodada resultados/completo_v1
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
    p = sub.add_parser("publicar", help="copia uma rodada para docs/resultados/<rodada> (para versionar no git)")
    p.add_argument("--config", required=True)
    p.add_argument("--rodada", required=True)
    p = sub.add_parser("viabilidade", help="converte o erro do inverso (RIU) em erro de concentração de etanol (pp)")
    p.add_argument("--erro", type=float, nargs="*", default=[], help="erros em RIU (ex.: 0.0013 0.0007)")
    p.add_argument("--rodada", help="pasta de uma rodada (lê tabelas/7_1_tabela_mestra.csv)")
    p.add_argument("--temperatura", type=float, default=20.0, help="°C (Nita et al.: 20–40)")
    p.add_argument("--sistema", default="gasolina+etanol")
    p = sub.add_parser("base-sintetica", help="gera uma base sintética pequena com a mesma estrutura (para testes)")
    p.add_argument("--saida", default="dados/teste/dataset_long_air.csv")
    a = ap.parse_args(argv)

    if a.cmd == "secoes":
        for s in SECOES: print(f"{s:>5}  {DESCRICAO_SECOES[s]}")
        return 0
    if a.cmd == "publicar":
        import shutil
        cfg = carregar_config(a.config)
        origem = Path(cfg["saida"]) / a.rodada
        if not (origem / "tabelas").exists():
            print(f"Rodada não encontrada em {origem}"); return 1
        destino = Path(cfg["raiz"]) / "docs" / "resultados" / a.rodada
        destino.mkdir(parents=True, exist_ok=True)
        for nome in ["configuracao.json", "registro_execucao.json", "relatorio_rodada.md"]:
            if (origem / nome).exists():
                shutil.copy2(origem / nome, destino / nome)
        for pasta in ["tabelas", "figuras"]:
            if (origem / pasta).exists():
                shutil.copytree(origem / pasta, destino / pasta, dirs_exist_ok=True)
        tam = sum(f.stat().st_size for f in destino.rglob("*") if f.is_file()) / 1e6
        print(f"Publicado em {destino} ({tam:.1f} MB). Agora:\n"
              f"  git add {destino.relative_to(Path(cfg['raiz'])).as_posix()}\n"
              f'  git commit -m "resultados: {a.rodada}"\n  git push')
        return 0
    if a.cmd == "viabilidade":
        import pandas as pd
        from .combustivel import CalibracaoNita, tabela_viabilidade, erros_da_rodada, pp_por_grau
        cal = CalibracaoNita.do_csv(a.sistema)
        erros = {f"erro informado {e:g}": e for e in a.erro}
        if a.rodada:
            erros.update(erros_da_rodada(Path(a.rodada)))
        if not erros:
            print("Informe --erro e/ou --rodada."); return 1
        tab = tabela_viabilidade(erros, cal, T_C=a.temperatura)
        with pd.option_context("display.width", 200, "display.max_colwidth", 60):
            print(tab.round(4).to_string(index=False))
        print(f"\n1 °C não compensado ≈ {float(pp_por_grau(cal, 0.27, a.temperatura)):.2f} pp de etanol (E27, {a.temperatura:g} °C)."
              f"\nCalibração: Nita et al. (2017), {cal.sistema}, {cal.lambda_nm} nm.")
        if a.rodada:
            destino = Path(a.rodada) / "tabelas" / "8_0_viabilidade_combustivel.csv"
            tab.to_csv(destino, index=False); print(f"Tabela gravada em {destino}")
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
