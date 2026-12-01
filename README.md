# nanossensor — FDTD + aprendizado de máquina para nanossensores plasmônicos

Projeto Python que executa, por linha de comando, tudo o que o notebook oficial faz: base de dados, diagnóstico do pico, **Etapa A** (modelo direto), **Etapa B** (modelo inverso), **Etapa C** (curvas sintéticas), teste externo e consolidação (tabelas, LaTeX, figuras e vereditos das hipóteses).

## Passo a passo

### 1. Instalar
Requer Python 3.10 ou superior.
```bash
cd nanossensor_ml
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -e ".[dev,drive]"
```
Isso cria o comando `nanossensor`.

### 2. Conferir a instalação (sem dados reais, ~5 min)
```bash
nanossensor base-sintetica                     # cria dados/teste/dataset_long_air.csv
nanossensor rodar --config config/teste.yaml   # roda todas as seções numa base de mentira
pytest                                         # testes das regras do projeto
```
Os números dessa etapa não têm valor físico; só mostram que tudo funciona.

### 3. Trazer os dados reais
Veja **DADOS_DO_DRIVE.md**. É um único arquivo: `dataset_long_air.csv`. Depois:
```bash
nanossensor verificar --config config/rapido.yaml
```

### 4. Rodar
```bash
nanossensor secoes                                         # lista as seções
nanossensor rodar --config config/rapido.yaml              # execução rápida (~20–40 min)
nanossensor rodar --config config/completo.yaml --rodada completo_v1   # execução completa (horas)
```
- Só algumas seções: `--secoes 3.2 4.3 4.7`
- **Retomar** uma rodada interrompida: rode de novo com o mesmo `--rodada`; seções concluídas são carregadas, não recalculadas.
- Recalcular seções já feitas: `--refazer`

### 5. Versionar uma rodada no git
```bash
nanossensor publicar --config config/completo.yaml --rodada completo_v1   # copia para docs/resultados/completo_v1
git add docs/resultados/completo_v1 && git commit -m "resultados: completo_v1" && git push
```
Só tabelas, figuras, relatório e registros são copiados (alguns MB). A pasta `resultados/` da raiz continua fora do git.

### 6. Onde ficam os resultados
`resultados/<rodada>/`
- `tabelas/` — um CSV por seção, `7_1_tabela_mestra.csv`, tabelas LaTeX (`*.tex`) e `7_3_hipoteses.csv`
- `figuras/` — PNG em português
- `configuracao.json` e `registro_execucao.json` (versões, tempos, integridade)

As divisões por geometria ficam em `resultados/splits/` e são reutilizadas por todas as rodadas com o mesmo número de divisões.

## Aplicação em combustíveis
O módulo `combustivel.py` converte índice em concentração de etanol pela calibração de Nita et al. (2017) (dados em `dados/calibracao/`).
```bash
nanossensor viabilidade --erro 0.0013 0.0007 --temperatura 20     # erro em índice -> pontos percentuais de etanol
nanossensor viabilidade --rodada resultados/<rodada>               # usa os melhores erros de uma rodada
```
Novas campanhas (por exemplo, a faixa 1,36–1,46 dos combustíveis) usam um YAML próprio: veja `config/combustivel_piloto.yaml`.

**Simulações no Tidy3D** (veja `docs/SIMULACAO.md`; a chave da API fica num `.env` local, fora do git):
```bash
pip install -e ".[simulacao]"
nanossensor simular verificar-acesso
nanossensor simular preparar --tarefas docs/piloto/piloto_tarefas.csv --campanha piloto
nanossensor simular enviar --campanha piloto        # custo estimado + confirmação
nanossensor simular status --campanha piloto
nanossensor simular baixar --campanha piloto        # gera dados/dataset_long_piloto.csv
```

**Piloto (Sprint 2):**
```bash
nanossensor planejar-piloto --config config/completo.yaml               # escolhe geometrias e gera docs/piloto/
nanossensor ingerir --verificar --entrada dados/dataset_long_air.csv    # confere a convenção de sinais na base atual
nanossensor ingerir --entrada <saídas do Tidy3D> --saida dados/dataset_long_combustivel_piloto.csv
nanossensor analisar-piloto --base dados/dataset_long_combustivel_piloto.csv   # decisão em docs/piloto/analise/
```

## Documentação
Relatório técnico, apresentações, referências (bib, fichamentos, PDFs de acesso aberto) e resumos de rodadas ficam em `docs/`.

## Seções
| Seção | O que faz |
|---|---|
| 3.2–3.7 | Etapa A: comparação de regressores, curvas, consistência física, curva de aprendizado, interpolação em n_top |
| 4.3–4.11 | Etapa B: geometria nova, validação aninhada, controles, background, índice novo, alternativas, combinado, robustez, sinais mensuráveis |
| 5.2–5.5 | Etapa C: fidelidade das sintéticas, quatro protocolos, poucas geometrias, aumento com índices intermediários |
| 6 | Teste externo com as geometrias incompletas |
| 7 | Consolidação (sempre executada ao final) |

## Regras do projeto
Estão em `CLAUDE.md` (divisão por geometria, incompletas só como teste externo, sem fluxos brutos nem geometria no inverso, hiperparâmetros só no treino) e são verificadas pelos testes em `tests/`.

## Usando com o Claude Code (VS Code)
O arquivo `CLAUDE.md` e a pasta `.claude/` (skills e comandos) dão ao Claude o contexto do projeto.
1. Abra a pasta `nanossensor_ml` no VS Code e abra o Claude Code.
2. Confira: *"Resuma o projeto a partir do CLAUDE.md e liste as skills."*
3. Atalhos: `/rodar rapido 4.3` e `/novo-experimento <descrição>`.
4. Primeiro experimento sugerido: `/novo-experimento sinais mensuráveis (dT; abs; abs+dT; ext; ext+dT; bruto e normalizado)`.
Mantenha os "Resultados de referência" do `CLAUDE.md` atualizados quando a execução completa terminar.
