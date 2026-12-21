# Projeto: FDTD + aprendizado de máquina para nanossensores plasmônicos

Mestrado de Manoel Eric Nascimento de Oliveira (PPGEEC/UFC Sobral).
Orientador: Prof. Carlos Alexandre Rolim Fernandes. Coorientador: Prof. Glendo de Freitas Guimarães.
Idioma do projeto: **português do Brasil** (textos, figuras, docstrings, mensagens). Nomes de variáveis podem seguir o notebook original.

## O que o projeto faz
Simulações FDTD (Tidy3D) de um **nanocilindro de ouro sobre sílica** em meio superior homogêneo de índice `n_top`.
Modelos de ML treinados sobre as simulações em três etapas:
- **Etapa A — modelo direto:** `(r, h, n_top, λ) -> 5 sinais`. Pergunta: substitui o FDTD em geometrias novas? (H1)
- **Etapa B — modelo inverso:** `resposta óptica -> n_top`, **sem raio nem altura**. Faz o papel do sensor. (H2, H3, H4)
- **Etapa C — curvas sintéticas:** curvas do modelo direto usadas para treinar/testar o inverso.
A seleção de geometrias por Pareto está **fora do escopo** atual (trabalho à parte).

## Hipóteses
- H1: o modelo direto reproduz as curvas em geometrias fora do treino.
- H2: as curvas permitem estimar `n_top` sem a geometria.
- H3: o inverso estima valores de `n_top` ausentes do treino (interpola entre níveis).
- H4: controles negativos (só geometria; alvo embaralhado) não reproduzem o desempenho.
- H5 (aplicação): espectros simulados em índices de misturas gasolina–etanol permitem estimar a concentração de etanol com erro quantificável e generalizar para índices intermediários não vistos (skill `nanossensor-combustivel`).

## Dados (fonte única)
- Arquivo: `dataset_long_air.csv` (base longa: 1 linha = 1 simulação × 1 comprimento de onda). O caminho fica na configuração; os dados **não** vão para o git.
- Colunas-chave: `sim_id`, `family`, `radius_nm`, `height_nm`, `n_top`, `lambda_nm`, `env_label`, sinais diferenciais e fluxos brutos `raw_*_full`, `raw_*_bg`.
- **Sinais usados como entrada (somente estes 5):** `sigma_ext_um2`, `sigma_scat_um2`, `sigma_abs_um2`, `delta_tran_um2`, `delta_refl_um2` (µm²).
- `geometry_id = family + "_r" + raio(3 casas) + "_h" + altura(3 casas) + "_" + env_label`, com NaN escrito como `"nan"` (cuidado: em pandas recentes `astype(str)` mantém NaN).
- Grade: 50 comprimentos de onda de 400 a 1200 nm, **uniformes em frequência** (passo de 5,5 a 47 nm). 11 níveis de `n_top` de 1,00 a 1,10.

## Regras que nunca devem ser quebradas
1. **Divisão por geometria inteira.** Nunca sortear linhas: 50 linhas formam uma curva e até 550 pertencem à mesma geometria.
2. **Conjuntos:** `modelagem` = geometrias com os 11 níveis (81 geometrias, 891 sim.); `teste_externo` = geometrias com menos níveis (nunca entram em treino); `excluida` = sem raio **ou** sem altura.
3. **Fluxos brutos (`raw_*`) nunca entram como entrada** dos modelos. Só podem aparecer num controle explícito.
4. **Raio e altura nunca entram no modelo inverso**, exceto no controle "só geometria".
5. Divisões fixas geradas uma vez (GroupShuffleSplit, 20% das geometrias em teste, semente 42) e gravadas; todas as etapas reutilizam as mesmas.
6. Hiperparâmetros escolhidos **só no treino** (validação aninhada com GroupKFold por geometria).
7. Na Etapa C, curvas sintéticas das geometrias de treino vêm de **validação cruzada interna** (o modelo direto nunca prevê uma geometria que viu).

## Resultados de referência (execução rápida: 2 divisões, 60 árvores, MLP 60 iter., sem GP)
Servem como teste de regressão da migração (tolerância sugerida: 5% relativo ou 2e-4 absoluto no MAE).
- Etapa A, R² médio em geometria nova: MLP ext 0,9993 / scat 0,9994 / abs 0,9990 / dT 0,9993 / dR 0,9813; ET ext 0,9973, dR 0,9400.
- Etapa B, geometria nova (MAE n_top): esp_5 SVR 0,00134; esp_ext_dT SVR 0,00145; esp_ext SVR 0,00164; carac_v1 SVR 0,00298; carac_v2 SVR 0,00323; só geometria GB 0,0273.
- Validação aninhada SVR: esp_5 0,00066; esp_ext_dT 0,00059.
- Índice novo (leave-one-n_top-out): esp_3 SVR 0,00074; esp_5 SVR 0,00090; carac_v1 SVR 0,00196; carac_v1 ET 0,00893 (60% das previsões perto de nível vizinho).
- Geometria + índice novos: esp_5 SVR 0,00159; carac_v1 SVR 0,00346; carac_v1 ET 0,0122.
- Pico de extinção, R² mediano da reta posição × n: discreto 0,750; parabólico 0,999.
- Etapa C, synth→real (ext+dT, SVR): 0,0048. Poucas geometrias (10): só FDTD 0,0122; FDTD+sintéticas 0,0080.
Referência: o passo entre níveis é 0,01; errar sempre para o vizinho dá MAE = 0,01; prever a média dá ≈ 0,03.

## Achados que orientam decisões
- A MLP é o melhor modelo direto; adotar `MODELO_DIRETO_ADOTADO = "MLP"`.
- Modelos de árvore **não interpolam** em `n_top` (saída em degraus). Para o inverso, preferir SVR/GP/modelos contínuos.
- A posição do pico deve ser refinada (parábola em frequência) para qualquer métrica de sensor (S, linearidade, FOM).
- A escala de amplitude é a perturbação mais crítica: considerar espectros normalizados.
- O modelo não extrapola para alturas < 100 nm.

## Documentação e dados de calibração
- `docs/relatorio_tecnico/`, `docs/apresentacoes/`, `docs/resultados/`, `docs/referencias/` (bib, fichamentos, PDFs CC BY).
- `dados/calibracao/`: Nita et al. 2017 (Tabela 1, Eq. 5, Redlich–Kister) e índices/desempenho de Aristilde 2019, Rodríguez 2014, Rahad 2023. É a única parte de `dados/` versionada.

## Campanhas
- `campanha: ar` (padrão) = base atual, n_top 1,00–1,10. Os "Resultados de referência" abaixo valem só para ela.
- Outras campanhas (ex.: `config/combustivel_piloto.yaml`) usam base, divisões e pasta de saída próprias; o código não assume faixa de índices.

## Próximos passos (roteiro)
1. Execução completa (10 divisões, 500 árvores, MLP 500 iter., GP).
2. **Sinais mensuráveis:** implementado como seção 4.11 (ΔT, absorção, absorção+ΔT, extinção, extinção+ΔT; bruto e normalizado; três protocolos e robustez). Falta rodar com a base real.
3. **Aplicação em combustíveis** (plano em sprints): verificação numérica (convergência, Mie) → piloto FDTD (3 geometrias, n 1,36–1,46) → decisão → campanha (~30 geometrias) → seções 8.x (composição, temperatura, incerteza, querosene em diesel) → H5. Já implementado: `combustivel.py`, `nanossensor viabilidade`, e o Sprint 2 (`piloto.py`, `ingestao.py`; comandos `planejar-piloto`, `ingerir`, `analisar-piloto`) e as simulações Tidy3D pelo projeto (`simulacao.py`, comando `simular`; ver `docs/SIMULACAO.md` e a skill `nanossensor-simulacao`). **Feito até a campanha completa (297 simulações) e a seção 8.2 (H5 sustentada).** Base publicada no Zenodo (DOI 10.5281/zenodo.25503437). Próximos: revisar o artigo pelo checklist (A1 calibração clássica, A3 ruído na campanha, forma/inglês); opcionais: geometrias de 700–750 nm e bordas (h = 170, r = 80), querosene em diesel.

## Estado dos resultados (rodada completo_v1, docs/resultados/completo_v1)
- Direto: MLP (R² 0,9995 nos 4 sinais principais; ΔR 0,992).
- Inverso: GP é o melhor com curvas limpas (combinado, ext+ΔT: 0,00017), mas é FRÁGIL: 0,5% de ruído leva o erro a 0,01–0,06 (seção 4.12). Para dados medidos, o SVR é a recomendação (0,0015–0,008 sob as perturbações testadas).
- Sinais mensuráveis (4.11): absorção e/ou transmissão bastam na Etapa B; na Etapa C só em versão bruta (normalizada transfere mal).
- Treinar com ruído (proposta 4.13) ficou para depois, por decisão do autor.

## Estrutura do código (já implementada)
| Arquivo | Conteúdo |
|---|---|
| `src/nanossensor/config.py` | leitura do YAML, padrões por modo, lista e descrição das seções |
| `src/nanossensor/drive.py` | obtenção da base (local, Drive para computador, gdown) |
| `src/nanossensor/contexto.py` | Partes 1–2: carga, inventário, integridade, cubo, representações, diagnóstico do pico, divisões fixas, base longa |
| `src/nanossensor/representacoes.py` | espectros, características v1/v2, funções de pico (classe `Picos`) |
| `src/nanossensor/modelos.py` | fábricas dos modelos e grades da validação aninhada |
| `src/nanossensor/registro.py` | métricas, `Registro` (resultados por seção, retomada), `Cronometro` |
| `src/nanossensor/etapa_a.py` | seções 3.2, 3.4, 3.5, 3.6, 3.7 |
| `src/nanossensor/etapa_b.py` | seções 4.3 a 4.10 |
| `src/nanossensor/etapa_c.py` | seções 5.2 a 5.5 |
| `src/nanossensor/teste_externo.py` | seção 6 |
| `src/nanossensor/consolidacao.py` | seção 7 (tabela-mestra, LaTeX, hipóteses, registro) |
| `src/nanossensor/relatorio.py` | seção 7.4: `relatorio_rodada.md` — síntese em português da rodada (o que foi feito/por que importa/o que mostra por seção, vereditos, comparação com a execução de referência) |
| `src/nanossensor/pipeline.py` | ordem das seções e retomada |
| `src/nanossensor/cli.py` | comandos `verificar`, `baixar-dados`, `secoes`, `rodar`, `base-sintetica` |
| `src/nanossensor/sintetica.py` | base sintética para testes |
| `tests/` | regras do projeto e execução de ponta a ponta |

Para adicionar uma seção: criar `secao_X_Y(ctx)` no módulo da etapa, registrar em `config.SECOES`/`DESCRICAO_SECOES` e em `pipeline.FUNCOES`, e escrever teste.

## Convenções de código
- Python ≥ 3.10, pacote em `src/nanossensor/`, configuração em YAML, execução por linha de comando (`nanossensor`).
- Toda função pública com docstring em português explicando o que faz e a pergunta científica que responde.
- Cada experimento grava uma linha por (etapa, seção, protocolo, representação, modelo, divisão) no registro de resultados; a coluna `secao` é sempre texto.
- Cada rodada grava em `resultados/<modo>_<AAAAMMDD_HHMM>/` (tabelas CSV e LaTeX, figuras PNG, configuração e registro de execução). Nunca sobrescrever rodadas anteriores.
- Figuras em português, com rótulos sem nomes de código.
- Testes com `pytest`, usando uma base sintética pequena com a mesma estrutura da real.

## Publicação: pendências (dez. 2026) — ler primeiro ao retomar
- **Artigo (PNFA) e dissertação:** repositório `ManoelEric1212/projeto-mestrado`. Atualizados com a campanha completa
  e integrados na `main` em 21/12/2026 (merge 8b06a44, que inclui `adiciona-artigo-formato` e
  `atualiza-campanha-completa`). Artigo em `publication/paper_pnfa/`. Checklist em `docs/artigo/CHECKLIST_REVISAO_ARTIGO.md`.
  O `main.pdf` do artigo não foi regenerado (falta `stfloats.sty` no MiKTeX local); o da dissertação foi.
- **Campanha completa (concluída):** parte 1 + adensamento (índices pares) + parte 2 (ímpares 1,37…1,45) =
  27 geometrias × 11 índices = 297 simulações. Base: `dados/dataset_long_campanha_completa.csv`
  (`juntar-bases` de `..._p1_total.csv` e `..._p2.csv`). Rodada oficial: `docs/resultados/completa_completo`
  (`config/combustivel_completa_completo.yaml`). Números principais: sensor calibrado 0,89 pp; geometria nova 3,26 pp;
  ambos 3,33 pp; mediana LOO no interior da região coberta 0,7 pp; aumento sintético até −28%.
- **Base no Zenodo:** **publicada** em 21/12/2026, DOI **10.5281/zenodo.25503437** (versão 1.0.0; arquivos
  definitivos — correções só como nova versão no Zenodo). Ao publicar o artigo, acrescentar o DOI dele em *Related works*. Pacote em `publicacao/zenodo/` (1.254 simulações), passo a passo em `COMO_PUBLICAR.md`. O link do
  repositório de código **não** é divulgado (código "mediante solicitação"); **não há financiamento**.

## Aplicação em combustíveis: estado (Sprint 3)
- Piloto concluído (`docs/piloto/analise/`): partículas altas e finas são lineares, sem troca de modo e com bandas mais estreitas
  na faixa 1,36–1,46; nas grandes, a ressonância vai para o infravermelho próximo e sai da janela de 400–1200 nm.
- **Decisão de escopo (autor):** só geometrias com ressonância no visível (pico previsto em n = 1,46 ≤ 750 nm).
  Justificativa em `docs/piloto/DECISAO_ESCOPO.md`.
- Campanha em `docs/campanha/` (`planejar-campanha`): 35 geometrias; grade 1,36–1,46 (passo 0,01) + índices de teste
  1,365…1,445. Parte 1 (22 geometrias, grade) ≈ 6,3 FC; parte 2 (testes + 13 geometrias) ≈ 8,4 FC. Cada parte é uma
  campanha própria (`campanha_p1`, `campanha_p2`), que deve ser enviada e baixada com a mesma conta do Tidy3D.
- Verificação numérica: `simular ... --campanha verificacao` e `analisar-verificacao`.
- **Verificação da v1 (configuração da base): não convergida** (pico até ~8 nm com malha fina; caixa de espalhamento
  encostada na borda; ΔR/ΔT dependem do domínio). Ver `docs/verificacao/RESULTADO_V1.md`. Conclusões de ML (H1–H4)
  seguem válidas; valores físicos absolutos têm incerteza numérica. A campanha dos combustíveis deve usar a **v2**,
  depois do teste `convergencia_v2`. Não misturar v1 e v2 numa mesma base de treino.
- **Campanha concluída** (v2, 200 λ): parte 1 (22 geometrias, índices pares; 4,5 FC), adensamento (5 geometrias,
  pares; ≈ 1 FC) e parte 2 (27 geometrias, ímpares; ≈ 4,6 FC). Base completa: `dados/dataset_long_campanha_completa.csv`
  (297 simulações, n 1,36…1,46 passo 0,01). Configs: `config/combustivel_completa_{rapido,completo}.yaml`.
  As 13 geometrias de 700–750 nm não foram simuladas.
- **Cruzamento do índice do substrato (físico, decisão do autor):** a amplitude dos sinais salta entre 1,44 e 1,45
  (mediana: extinção +10%, espalhamento +12%, absorção +8%, cauda > 1000 nm +34%); fora disso varia < 2% por 0,01.
  No sensor calibrado, 1,36, 1,44 e 1,46 têm erro ≈ 0,0016 RIU contra 0,0005–0,0009 nos outros níveis.
- **Sprint 4:** seção 8.2 (`aplicacao.py`) converte índice → concentração de etanol (Nita, 20 °C) e reporta erro em pp
  (MAE, RMSE, p95, viés) nos três protocolos, com temperatura não compensada de 0,5 a 5 °C. Nova entrada `esp_ext_abs`
  (extinção + absorção, os sinais mais convergidos na v2).
