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
    p = sub.add_parser("planejar-piloto", help="escolhe 3 geometrias e gera as simulações do piloto de combustíveis")
    p.add_argument("--config", required=True, help="configuração da base atual (ex.: config/completo.yaml)")
    p.add_argument("--saida", default="docs/piloto")
    p.add_argument("--n-freqs", type=int, default=200)
    p.add_argument("--geometrias", nargs="+", help="escolha manual, raio x altura em nm (ex.: 140x130 60x170 140x100)")
    p = sub.add_parser("ingerir", help="converte saídas do Tidy3D em base longa (ou verifica a convenção de sinais)")
    p.add_argument("--entrada", nargs="+", required=True, help="CSVs ou pastas com CSVs")
    p.add_argument("--saida", help="arquivo da base longa a gravar")
    p.add_argument("--env-label", default="combustivel")
    p.add_argument("--verificar", action="store_true", help="recalcula os sinais dos fluxos brutos e compara")
    p = sub.add_parser("analisar-piloto", help="seção 8.1: viabilidade na faixa dos combustíveis e decisão")
    p.add_argument("--base", required=True, help="base longa do piloto")
    p.add_argument("--referencia", default="docs/resultados/completo_v1", help="rodada da faixa do ar (para comparar S)")
    p.add_argument("--saida", default="docs/piloto/analise")
    p = sub.add_parser("simular", help="simulações Tidy3D: verificar-acesso, preparar, enviar, iniciar, status, baixar, reenviar")
    p.add_argument("acao", choices=["verificar-acesso", "preparar", "enviar", "iniciar", "status", "baixar", "reenviar"])
    p.add_argument("--campanha", help="nome da campanha (pasta simulacoes/<campanha>)")
    p.add_argument("--tarefas", help="CSV de tarefas (para 'preparar'), ex.: docs/piloto/piloto_tarefas.csv")
    p.add_argument("--parte", type=int, help="só as tarefas desta parte (listas de campanha divididas em partes)")
    p.add_argument("--max-creditos", type=float, help="não inicia se o custo estimado passar deste valor")
    p.add_argument("--sim", action="store_true", help="inicia sem pedir confirmação (use com --max-creditos)")
    p.add_argument("--saida-base", help="arquivo da base longa gerada por 'baixar' (padrão: dados/dataset_long_<campanha>.csv)")
    p.add_argument("--copiar-para", help="pasta para copiar a base gerada (ex.: a pasta do Google Drive para computador)")
    p = sub.add_parser("planejar-campanha", help="Sprint 3: campanha na faixa dos combustíveis com ressonância no visível")
    p.add_argument("--config", required=True, help="configuração da base do ar (ex.: config/completo.yaml)")
    p.add_argument("--saida", default="docs/campanha")
    p.add_argument("--limite-nm", type=float, default=750, help="pico previsto em n = 1,46 abaixo deste valor (visível: 750)")
    p.add_argument("--limite-parte1-nm", type=float, default=700, help="geometrias da parte 1 (cabe nos créditos atuais)")
    p.add_argument("--n-freqs", type=int, default=200)
    p = sub.add_parser("analisar-verificacao", help="convergência: malha fina e domínio maior × configuração padrão")
    p.add_argument("--base", default="dados/dataset_long_verificacao.csv")
    p.add_argument("--saida", default="docs/verificacao")
    p = sub.add_parser("planejar-convergencia", help="teste de convergência da configuração v2 (malha local e margem)")
    p.add_argument("--saida", default="docs/verificacao_v2")
    p = sub.add_parser("analisar-convergencia", help="compara as configurações v2 com a mais refinada")
    p.add_argument("--base", default="dados/dataset_long_convergencia_v2.csv")
    p.add_argument("--saida", default="docs/verificacao_v2")
    p = sub.add_parser("planejar-adensamento", help="geometrias extras com a mesma configuração de uma campanha")
    p.add_argument("--geometrias", nargs="+", required=True, help="raio x altura em nm (ex.: 70x100 65x105)")
    p.add_argument("--envelope", default="80x170", help="envelope da campanha (padrão: o da parte 1)")
    p.add_argument("--saida", default="docs/adensamento")
    p = sub.add_parser("juntar-bases", help="junta bases longas de campanhas compatíveis")
    p.add_argument("--entrada", nargs="+", required=True)
    p.add_argument("--saida", required=True)
    p = sub.add_parser("comparar-ponte", help="compara simulações novas com as da base nas mesmas condições (r, h, n_top)")
    p.add_argument("--nova", required=True, help="base longa nova (ex.: dados/dataset_long_fumaca.csv)")
    p.add_argument("--base", default="dados/dataset_long_air.csv")
    p.add_argument("--saida", help="CSV para gravar a comparação (ex.: docs/piloto/ponte_fumaca.csv)")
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
    if a.cmd == "ingerir":
        import pandas as pd
        from .ingestao import ingerir, verificar
        if a.verificar:
            df = pd.concat([pd.read_csv(e) for e in a.entrada], ignore_index=True)
            tab = verificar(df); print(tab.to_string(index=False))
            ok = (tab["dif_relativa"] < 1e-6).all()
            print("\nConvenção de sinais CONFERE com a base." if ok else
                  "\nATENÇÃO: os sinais armazenados NÃO são a diferença simples dos fluxos (há normalização ou outra convenção).")
            return 0 if ok else 1
        df = ingerir([Path(e) for e in a.entrada], env_label=a.env_label)
        print(f"{df['sim_id'].nunique()} simulações, {df['lambda_nm'].nunique()} λ, índices {sorted(df['n_top'].unique())}")
        if a.saida:
            Path(a.saida).parent.mkdir(parents=True, exist_ok=True); df.to_csv(a.saida, index=False); print(f"Gravado em {a.saida}")
        return 0
    if a.cmd == "analisar-piloto":
        import pandas as pd
        from .piloto import analisar
        ref = Path(a.referencia) / "tabelas" / "2_3_linearidade_pico_ext.csv"
        ref_ar = None
        if ref.exists():
            inv = pd.read_csv(Path(a.referencia) / "tabelas" / "1_3_inventario_geometrias.csv")
            ref_ar = pd.read_csv(ref).merge(inv[["geometry_id", "radius_nm", "height_nm"]], on="geometry_id")
        res = analisar(pd.read_csv(a.base), Path(a.saida), ref_ar)
        cols = [c for c in ["geometry_id", "S_nm_RIU", "S_relativa_ao_ar", "R2", "FWHM_nm", "troca_modo",
                            "resolucao_pp_dl_0.5nm", "erro_indice_fora_da_grade", "aprovada"] if c in res["decisao"]]
        print(res["decisao"][cols].round(4).to_string(index=False))
        print(f"\nAprovadas: {res['aprovadas']} de {len(res['decisao'])}. Detalhes em {a.saida}/DECISAO_PILOTO.md")
        return 0
    if a.cmd == "planejar-convergencia":
        from .piloto import planejar_convergencia_v2
        t = planejar_convergencia_v2(Path(a.saida))
        print(t.groupby(["estudo", "dl_particula_nm", "margem_pml_nm"]).size().to_string())
        print(f"\n{len(t)} tarefas em {a.saida}/convergencia_v2_tarefas.csv"); return 0
    if a.cmd == "analisar-convergencia":
        import pandas as pd
        from .piloto import analisar_convergencia_v2
        tab = analisar_convergencia_v2(pd.read_csv(a.base), Path(a.saida))
        if tab.empty:
            print("Sem configurações v2 comparáveis na base."); return 1
        print(tab[["radius_nm", "height_nm", "n_top", "comparada", "sinal", "R2", "erro_rel_max", "desloc_pico_nm"]].round(4).to_string(index=False))
        print(f"\nGravado em {a.saida}/convergencia_v2.csv"); return 0
    if a.cmd == "analisar-verificacao":
        import pandas as pd
        from .piloto import analisar_verificacao
        tab = analisar_verificacao(pd.read_csv(a.base), Path(a.saida))
        if tab.empty:
            print("Sem pares configuração padrão × variação na base."); return 1
        res = tab.groupby(["variacao", "n_top", "sinal"])[["R2", "erro_rel_max", "desloc_pico_nm"]].first().round(5)
        print(res.to_string()); print(f"\nMaior deslocamento de pico: {tab['desloc_pico_nm'].abs().max():.2f} nm "
                                      f"(referência: ≈2,3 nm por 0,01 de índice nas partículas do escopo). Gravado em {a.saida}/")
        return 0
    if a.cmd == "planejar-adensamento":
        from .piloto import planejar_adensamento, ler_geometrias
        t = planejar_adensamento(ler_geometrias(a.geometrias), Path(a.saida), envelope=ler_geometrias([a.envelope])[0])
        print(t.groupby("tipo").size().to_string()); print(f"\nTarefas em {a.saida}/adensamento_tarefas.csv"); return 0
    if a.cmd == "juntar-bases":
        import pandas as pd
        from .piloto import juntar_bases
        df = juntar_bases([pd.read_csv(e) for e in a.entrada])
        Path(a.saida).parent.mkdir(parents=True, exist_ok=True); df.to_csv(a.saida, index=False)
        geos = df[["radius_nm", "height_nm"]].drop_duplicates()
        print(f"{df['sim_id'].nunique()} simulações, {len(geos)} geometrias, índices {sorted(df['n_top'].unique())} → {a.saida}"); return 0
    if a.cmd == "comparar-ponte":
        import pandas as pd
        from .piloto import comparar_ponte
        tab = comparar_ponte(pd.read_csv(a.nova), pd.read_csv(a.base))
        if tab.empty:
            print("Nenhuma condição (r, h, n_top) em comum com a base."); return 1
        print(tab.round(5).to_string(index=False))
        print("\nREPRODUZ a base." if tab["confere"].all() else
              "\nATENÇÃO: diferenças acima da tolerância (R² ≥ 0,999 e pico a até 2 nm) em: "
              + ", ".join(tab.loc[~tab["confere"], "sinal"]))
        if a.saida:
            Path(a.saida).parent.mkdir(parents=True, exist_ok=True); tab.to_csv(a.saida, index=False); print(f"Gravado em {a.saida}")
        return 0
    if a.cmd == "simular":
        from . import simulacao as sm
        raiz = Path.cwd()
        if a.acao == "verificar-acesso":
            achou_env = sm.carregar_chave(raiz)
            print("Chave carregada de", "SIMCLOUD_APIKEY/.env" if achou_env else "configuração do Tidy3D (~/.tidy3d), se existir")
            ok = sm.verificar_acesso(raiz); print("Acesso ao Tidy3D OK." if ok else "Sem acesso: veja docs/SIMULACAO.md"); return 0 if ok else 1
        if not a.campanha:
            print("Informe --campanha."); return 1
        if a.acao == "preparar":
            if not a.tarefas:
                print("Informe --tarefas."); return 1
            m = sm.preparar(Path(a.tarefas), a.campanha, raiz, parte=a.parte)
            print(m["tipo"].value_counts().to_string()); print(f"Simulações montadas e validadas em simulacoes/{a.campanha}/ (nada foi enviado).")
        elif a.acao == "enviar":
            sm.enviar(a.campanha, raiz, max_creditos=a.max_creditos, confirmar=not a.sim)
        elif a.acao == "iniciar":
            sm.iniciar_enviadas(a.campanha, raiz); print("Tarefas enviadas foram iniciadas.")
        elif a.acao == "status":
            sm.status(a.campanha, raiz)
        elif a.acao == "baixar":
            sm.baixar(a.campanha, raiz, Path(a.saida_base) if a.saida_base else None, Path(a.copiar_para) if a.copiar_para else None)
        elif a.acao == "reenviar":
            sm.reenviar(a.campanha, raiz)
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
    if a.cmd == "planejar-campanha":
        import pandas as pd
        from .drive import localizar_base
        from .piloto import candidatos_da_base, planejar_campanha
        res = planejar_campanha(candidatos_da_base(pd.read_csv(localizar_base(cfg))), Path(a.saida), a.limite_nm,
                                a.limite_parte1_nm, a.n_freqs)
        print(f"{len(res['geometrias'])} geometrias selecionadas.\n"); print(res["resumo"].round(2).to_string())
        print(f"\nArquivos em {a.saida}/ (veja PROTOCOLO_CAMPANHA.md)")
        return 0
    if a.cmd == "planejar-piloto":
        import pandas as pd
        from .drive import localizar_base
        from .piloto import planejar
        from .piloto import ler_geometrias
        res = planejar(pd.read_csv(localizar_base(cfg)), Path(a.saida), n_freqs=a.n_freqs,
                       geometrias=ler_geometrias(a.geometrias) if a.geometrias else None)
        print(res["escolhidas"][["papel", "radius_nm", "height_nm", "S_ext_nm_RIU", "R2_ext", "FWHM_ext_nm"]].round(3).to_string(index=False))
        print(f"\n{(res['piloto']['tipo'] == 'completa').sum()} simulações completas + {(res['piloto']['tipo'] == 'background').sum()} backgrounds no piloto; "
              f"{len(res['verificacao'])} tarefas de verificação. Arquivos em {a.saida}/ (veja PROTOCOLO_PILOTO.md)")
        return 0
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
