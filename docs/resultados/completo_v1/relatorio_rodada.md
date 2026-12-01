# Relatório da rodada `completo_v1`

*Gerado automaticamente em 30/11/2026 19:55 — modo **completo**, 10 divisões por geometria.*

## Sobre este relatório

Este arquivo é gerado automaticamente ao final da rodada (seção 7 — consolidação). Ele resume por escrito o que as tabelas e figuras desta pasta mostram, na mesma lógica do relatório técnico do projeto (`Relatorio_Tec.pdf`): para cada seção executada, **o que foi feito**, **por que importa** para as hipóteses do trabalho e **o que o resultado mostra**, com a figura principal da seção embutida no texto. As tabelas completas (CSV/LaTeX) estão em `tabelas/` e todas as figuras em `figuras/`; aqui só entram números-resumo.

## O experimento em uma página

O projeto simula, por FDTD (Tidy3D), um nanocilindro de ouro sobre sílica em um meio superior homogêneo de índice de refração `n_top`, e treina modelos de aprendizado de máquina em três etapas:

- **Etapa A — modelo direto:** `(r, h, n_top, λ) → 5 sinais ópticos`. Pergunta: o modelo substitui o FDTD em geometrias novas? (H1)
- **Etapa B — modelo inverso:** `resposta óptica → n_top`, sem raio nem altura. Faz o papel do sensor. (H2, H3, H4)
- **Etapa C — curvas sintéticas:** curvas geradas pelo modelo direto, usadas para treinar/testar o inverso, para saber se simulações baratas podem complementar o FDTD.

Controles negativos (só geometria; alvo embaralhado) verificam que o desempenho do inverso vem da física da curva, e não de um atalho da base (H4). A seleção de geometrias por Pareto fica fora do escopo desta rodada.

## Base de dados usada nesta rodada

| Conjunto | Geometrias | Simulações |
|---|---|---|
| modelagem | 81 | 891 |
| teste_externo | 4 | 12 |
| excluida | 3 | 5 |

O conjunto **modelagem** treina e valida todas as etapas; **teste_externo** nunca entra em treino; **excluída** não tem raio ou altura registrados.

![Cobertura geométrica: raio × altura, por conjunto.](figuras/1_3_cobertura.png)
*Cobertura geométrica: raio × altura, por conjunto.*

- Raio: 50–150 nm
- Altura: 100–170 nm
- Índice do meio (n_top): 1.00–1.10 (11 níveis)
- Comprimento de onda: 400–1200 nm (50 pontos)

![Curvas de uma geometria de exemplo nos 11 níveis de n_top.](figuras/1_5_curvas_exemplo.png)
*Curvas de uma geometria de exemplo nos 11 níveis de n_top.*

**Integridade:** nenhum problema encontrado (sem NaN nos sinais, sem duplicatas, resíduo máximo σ_ext − (σ_scat + σ_abs) = 4.0e-08 µm²).

A posição do pico de extinção foi localizada de três formas. A posição **discreta** (o ponto simulado de maior valor) tem R² mediano de **0.750** no ajuste λ_res × n_top (referência: 0.750); a posição **parabólica** (refinada entre os pontos da grade) sobe para **0.999** (referência: 0.999). A ressonância é linear com o índice; a baixa linearidade aparente da posição discreta é um artefato da grade espectral, não um efeito físico. Esses números são determinísticos — não dependem do modo rápido/completo.

![Posição discreta × parabólica, linearidade por geometria e onde o pico salta.](figuras/2_3_pico_em_degraus.png)
*Posição discreta × parabólica, linearidade por geometria e onde o pico salta.*

## Etapa A — modelo direto

### Comparação dos regressores do modelo direto (seção 3.2)

**O que foi feito:** cada regressor foi treinado em `(r, h, n_top, λ) → 5 sinais` e avaliado em geometrias fora do treino, em 10 divisões.

**Por que importa:** decide se o aprendizado de máquina substitui o FDTD em geometrias novas (H1).

**O que o resultado mostra:** O modelo adotado nesta rodada é o **MLP**. R² médio por sinal (geometrias fora do treino): Extinção = 0.9995, Espalhamento = 0.9996, Absorção = 0.9992, Transmissão dif. = 0.9996, Reflexão dif. = 0.9917. 4/4 sinais principais passam de R² = 0,99; o melhor modelo alternativo em média é o **GB**.

| sinal | ET | GB | MLP | RF | Ridge | SVR |
|---|---|---|---|---|---|---|
| Extinção | 0.9965 | 0.9957 | 0.9995 | 0.9900 | 0.7359 | 0.9895 |
| Espalhamento | 0.9978 | 0.9968 | 0.9996 | 0.9936 | 0.6895 | 0.9940 |
| Absorção | 0.9966 | 0.9957 | 0.9992 | 0.9906 | 0.7635 | 0.9698 |
| Transmissão dif. | 0.9981 | 0.9968 | 0.9996 | 0.9947 | 0.6894 | 0.9965 |
| Reflexão dif. | 0.9420 | 0.9739 | 0.9917 | 0.9310 | 0.5123 | 0.9188 |

![R² médio por sinal e regressor, em geometrias fora do treino.](figuras/3_2_heatmap_regressores.png)
*R² médio por sinal e regressor, em geometrias fora do treino.*

### Curvas reconstruídas pelo modelo adotado (seção 3.4)

**O que foi feito:** o modelo direto adotado (**MLP**) reconstrói as curvas de três geometrias de teste; compara-se visualmente com o FDTD.

**Por que importa:** números de R² escondem desvios localizados (um pico deslocado, por exemplo) que só aparecem olhando a curva inteira.

**O que o resultado mostra:**

![FDTD (contínua) × modelo direto (tracejada) em geometrias de teste, nos 5 sinais.](figuras/3_4_curvas_reconstruidas.png)
*FDTD (contínua) × modelo direto (tracejada) em geometrias de teste, nos 5 sinais.*

### Consistência física e posição do pico (seção 3.5)

**O que foi feito:** verifica se σ_ext previsto ≈ σ_scat + σ_abs previstos (a relação não é imposta ao modelo) e se o pico de extinção previsto cai perto do pico real.

**Por que importa:** um R² ponto a ponto alto não garante que o pico — a grandeza que o sensor lê — esteja no lugar certo.

**O que o resultado mostra:** resíduo relativo médio de 0.0035 entre σ_ext e σ_scat+σ_abs; erro médio na posição do pico de extinção de 8.3 nm (percentil 95: 18.3 nm).

### Quantas geometrias FDTD são necessárias (seção 3.6)

**O que foi feito:** o modelo direto foi treinado com subconjuntos crescentes de geometrias (5, 10, 20, 40, 64) e avaliado sempre no mesmo teste.

**Por que importa:** mostra o ponto a partir do qual novas simulações FDTD deixam de melhorar o modelo direto.

**O que o resultado mostra:** com 5 geometrias, R² médio (entre modelos e sinais) de 0.9089; com 64, 0.9913.

![R² no teste em função do número de geometrias de treino.](figuras/3_6_curva_aprendizado.png)
*R² no teste em função do número de geometrias de treino.*

### O modelo direto prevê um n_top que não viu (seção 3.7)

**O que foi feito:** o modelo direto foi treinado sem um nível de n_top por vez e usado para gerar as curvas desse nível ausente.

**Por que importa:** essa é a capacidade que sustenta as curvas sintéticas da Etapa C.

**O que o resultado mostra:**
- **ET**: R² médio = 0.9788; erro no pico = 4.4 nm
- **MLP**: R² médio = 0.9778; erro no pico = 7.8 nm

## Etapa B — modelo inverso

### Regime calibrado — geometria nova (seção 4.3)

**O que foi feito:** cada representação da curva (espectros, características, só geometria) foi usada para estimar n_top em geometrias fora do treino, com os 11 níveis presentes no treino.

**Por que importa:** testa se a curva, sem raio nem altura, carrega informação suficiente sobre o índice do meio (H2).

**O que o resultado mostra:** a melhor combinação é **esp_5 + GP**, com MAE = 0.00012 (o passo entre níveis de n_top é 0,01). O controle só geometria chega a MAE = 0.0273 (equivalente a chutar a média).

| representacao | modelo | MAE |
|---|---|---|
| esp_5 | GP | 0.00012 |
| esp_ext_dT | GP | 0.00017 |
| esp_ext_scat | GP | 0.00023 |
| esp_3 | GP | 0.00025 |
| esp_ext | GP | 0.00046 |
| carac_v1 | GP | 0.00171 |
| carac_v2 | SVR | 0.00350 |
| picos_v2 | ET | 0.01006 |
| picos_v1 | GB | 0.01364 |
| so_geometria | GB | 0.02727 |

![MAE de n_top por representação e modelo (escala log).](figuras/4_3_heatmap_mae.png)
*MAE de n_top por representação e modelo (escala log).*

### Validação aninhada de hiperparâmetros (seção 4.4)

**O que foi feito:** para as melhores configurações da seção 4.3, os hiperparâmetros foram escolhidos só nas geometrias de treino (GroupKFold de 3 partes) e avaliados uma única vez no teste.

**Por que importa:** evita que o erro reportado fique otimista por ter espiado o teste na escolha do modelo.

**O que o resultado mostra:**
- **esp_3 + SVR**: MAE = 0.00060 (era 0.00166 com hiperparâmetros fixos)
- **esp_5 + SVR**: MAE = 0.00051 (era 0.00121 com hiperparâmetros fixos)
- **esp_ext + SVR**: MAE = 0.00125 (era 0.00155 com hiperparâmetros fixos)
- **esp_ext_dT + SVR**: MAE = 0.00055 (era 0.00147 com hiperparâmetros fixos)

### Controle: alvo embaralhado (seção 4.5)

**O que foi feito:** n_top foi embaralhado só no treino, desfazendo a relação física entre curva e índice; o modelo foi reavaliado no mesmo teste.

**Por que importa:** se o modelo continuasse acertando, o desempenho de H2 viria de um atalho espúrio, não da física (H4).

**O que o resultado mostra:** R² máximo observado = 0.000 (critério: < 0,1). O controle falhou como deveria: o desempenho de H2 depende da associação física entre curva e índice.

### Controle: só fluxos de background (seção 4.6)

**O que foi feito:** repete os protocolos de geometria nova e índice ausente usando só os fluxos de background (sem a partícula) como entrada.

**Por que importa:** quantifica se a interface/substrato sozinhos já entregam algum sinal sobre n_top.

**O que o resultado mostra:**

| protocolo | modelo | MAE | R2 |
|---|---|---|---|
| geometria_nova | ET | 0.00000 | 1.00000 |
| geometria_nova | Ridge | 0.00000 | 1.00000 |
| geometria_nova | SVR | 0.00091 | 0.99909 |
| loo_nivel | ET | 0.01235 | 0.67002 |
| loo_nivel | Ridge | 0.00122 | 0.99755 |
| loo_nivel | SVR | 0.01348 | 0.66939 |

### Índice ausente do treino — leave-one-n_top-out (seção 4.7)

**O que foi feito:** cada nível de n_top foi retirado do treino (nas geometrias de modelagem) e previsto; repete-se para todos os níveis.

**Por que importa:** testa se o modelo interpola entre níveis, não apenas memoriza valores vistos (H3). O leave-one-out não é mais difícil que a geometria nova — aqui a geometria aparece em outros níveis; o caso combinado (seção 4.9) é o mais difícil.

**O que o resultado mostra:** melhor combinação **esp_ext_dT + GP**, MAE = 0.00001 (internos, descontando os extremos 1,00/1,10 que exigem extrapolação: 0.00001). Com modelos de árvore, o melhor caso é **esp_ext_dT + ET** (MAE = 0.00336, 20% das previsões mais perto de um nível vizinho do que do verdadeiro) — evidência de que árvores não interpolam em n_top.

![MAE por nível retirado e para onde vão as previsões.](figuras/4_7_loo.png)
*MAE por nível retirado e para onde vão as previsões.*

### Alternativas para o índice novo (seção 4.8)

**O que foi feito:** compara o espectro completo com referências físicas: calibração linear por geometria (pico discreto, parabólico, lorentziano) e uma formulação relativa ao espectro de n_top = 1,00.

**Por que importa:** mostra quanto da posição discreta do pico é um artefato de grade, e não física.

**O que o resultado mostra:**

| representacao | modelo | MAE | MAE_internos |
|---|---|---|---|
| rel_esp | GP | 0.00011 | 0.00010 |
| rel_picos | GP | 0.00066 | 0.00062 |
| esp_5_sem_nivel_1.00 | SVR | 0.00097 | 0.00090 |
| rel_esp | Ridge | 0.00109 | 0.00102 |
| carac_v2_sem_nivel_1.00 | SVR | 0.00145 | 0.00135 |
| rel_picos | SVR | 0.00181 | 0.00145 |
| rel_esp | SVR | 0.00202 | 0.00159 |
| calibracao_linear_parabolica | linear_por_geometria | 0.00272 | 0.00270 |
| rel_picos | ET | 0.00427 | 0.00354 |
| calibracao_linear_lorentziana | linear_por_geometria | 0.00452 | 0.00422 |

### Geometria e índice novos — o caso mais difícil (seção 4.9)

**O que foi feito:** para cada divisão e cada nível k, treina sem o nível k e sem as geometrias de teste; testa nas geometrias de teste, no nível k.

**Por que importa:** combina os dois regimes de generalização ao mesmo tempo (H3).

**O que o resultado mostra:**

| representacao | modelo | MAE | MAE_internos | R2 |
|---|---|---|---|---|
| esp_5 | SVR | 0.00151 | 0.00131 | 0.99515 |
| esp_3 | SVR | 0.00174 | 0.00164 | 0.99305 |
| carac_v1 | SVR | 0.00377 | 0.00362 | 0.96860 |
| carac_v2 | SVR | 0.00387 | 0.00366 | 0.95031 |
| carac_v1 | ET | 0.01240 | 0.00986 | 0.75943 |

### Robustez a perturbações (seção 4.10)

**O que foi feito:** o inverso (SVR) foi treinado com curvas limpas; as curvas de teste foram perturbadas (ruído, escala de amplitude, linha de base, deslocamento do eixo) antes de recalcular as representações.

**Por que importa:** simula limitações de um experimento real sem precisar medir nada ainda.

**O que o resultado mostra (na maior intensidade testada de cada perturbação):**

| perturbacao | intensidade | carac_v1 | carac_v2 | esp_5 |
|---|---|---|---|---|
| amplitude | 0.1000 | 0.0297 | 0.0289 | 0.0156 |
| eixo | 5.0000 | 0.0060 | 0.0077 | 0.0064 |
| linha_base | 0.0500 | 0.0342 | 0.0095 | 0.0058 |
| ruido | 0.0500 | 0.0146 | 0.0172 | 0.0033 |

![MAE de n_top por intensidade, para cada tipo de perturbação.](figuras/4_10_robustez.png)
*MAE de n_top por intensidade, para cada tipo de perturbação.*

### Sinais mensuráveis (seção 4.11)

**O que foi feito:** o inverso foi treinado só com transmissão e/ou absorção/extinção, em versão bruta e normalizada (cada curva dividida pelo seu máximo), nos protocolos geometria nova, índice novo e combinado.

**Por que importa:** são os sinais mais fáceis de medir; a versão normalizada imita uma medida sem amplitude absoluta conhecida.

| representacao | modelo | combinado | geometria_nova | loo_nivel |
|---|---|---|---|---|
| esp_abs | SVR | 0.00180 | 0.00170 | 0.00072 |
| esp_abs_dT | GP | 0.00028 | 0.00026 | 0.00003 |
| esp_abs_dT | SVR | 0.00172 | 0.00164 | 0.00070 |
| esp_abs_dT_norm | GP | 0.00020 | 0.00021 | 0.00002 |
| esp_abs_dT_norm | SVR | 0.00157 | 0.00148 | 0.00078 |
| esp_abs_norm | SVR | 0.00209 | 0.00201 | 0.00078 |
| esp_dT | SVR | 0.00217 | 0.00193 | 0.00162 |
| esp_dT_norm | SVR | 0.00263 | 0.00242 | 0.00107 |
| esp_ext | SVR | 0.00173 | 0.00155 | 0.00111 |
| esp_ext_dT | GP | 0.00017 | 0.00017 | 0.00001 |
| esp_ext_dT | SVR | 0.00162 | 0.00147 | 0.00101 |
| esp_ext_dT_norm | GP | 0.00018 | 0.00017 | 0.00001 |
| esp_ext_dT_norm | SVR | 0.00165 | 0.00155 | 0.00072 |
| esp_ext_norm | SVR | 0.00218 | 0.00207 | 0.00077 |



![MAE por representação e protocolo](figuras/4_11_sinais_mensuraveis.png)
*MAE por representação e protocolo*

### Robustez do processo gaussiano (seção 4.12)

**O que foi feito:** GP e SVR treinados com curvas limpas e testados com ruído, escala de amplitude, linha de base e deslocamento do eixo. Para o GP, mede-se a cobertura do intervalo de ±2σ previsto.

**Por que importa:** o GP foi o melhor inverso com dados limpos; é preciso saber se a vantagem resiste a perturbações de medição e se a incerteza que ele informa é confiável.

| perturbacao | intensidade | representacao | GP | SVR |
|---|---|---|---|---|
| amplitude | 0.00000 | esp_5 | 0.00010 | 0.00116 |
| amplitude | 0.00000 | esp_abs_dT | 0.00024 | 0.00155 |
| amplitude | 0.00000 | esp_abs_dT_norm | 0.00026 | 0.00152 |
| amplitude | 0.00000 | esp_ext_dT | 0.00016 | 0.00144 |
| amplitude | 0.00000 | esp_ext_dT_norm | 0.00020 | 0.00152 |
| amplitude | 0.05000 | esp_5 | 0.00787 | 0.00794 |
| amplitude | 0.05000 | esp_abs_dT | 0.02136 | 0.01608 |
| amplitude | 0.05000 | esp_abs_dT_norm | 0.00026 | 0.00152 |
| amplitude | 0.05000 | esp_ext_dT | 0.00372 | 0.01244 |
| amplitude | 0.05000 | esp_ext_dT_norm | 0.00020 | 0.00152 |
| amplitude | 0.10000 | esp_5 | 0.01592 | 0.01556 |
| amplitude | 0.10000 | esp_abs_dT | 0.04334 | 0.03146 |
| amplitude | 0.10000 | esp_abs_dT_norm | 0.00026 | 0.00152 |
| amplitude | 0.10000 | esp_ext_dT | 0.00746 | 0.02443 |
| amplitude | 0.10000 | esp_ext_dT_norm | 0.00020 | 0.00152 |
| eixo | 0.00000 | esp_5 | 0.00010 | 0.00116 |
| eixo | 0.00000 | esp_abs_dT | 0.00024 | 0.00155 |
| eixo | 0.00000 | esp_abs_dT_norm | 0.00026 | 0.00152 |
| eixo | 0.00000 | esp_ext_dT | 0.00016 | 0.00144 |
| eixo | 0.00000 | esp_ext_dT_norm | 0.00020 | 0.00152 |
| eixo | 5.00000 | esp_5 | 0.03775 | 0.00640 |
| eixo | 5.00000 | esp_abs_dT | 0.03451 | 0.00869 |
| eixo | 5.00000 | esp_abs_dT_norm | 0.11969 | 0.00759 |
| eixo | 5.00000 | esp_ext_dT | 0.03272 | 0.00503 |
| eixo | 5.00000 | esp_ext_dT_norm | 0.08059 | 0.00399 |
| linha_base | 0.00000 | esp_5 | 0.00010 | 0.00116 |
| linha_base | 0.00000 | esp_abs_dT | 0.00024 | 0.00155 |
| linha_base | 0.00000 | esp_abs_dT_norm | 0.00026 | 0.00152 |
| linha_base | 0.00000 | esp_ext_dT | 0.00016 | 0.00144 |
| linha_base | 0.00000 | esp_ext_dT_norm | 0.00020 | 0.00152 |
| linha_base | 0.05000 | esp_5 | 0.07124 | 0.00581 |
| linha_base | 0.05000 | esp_abs_dT | 0.03084 | 0.01272 |
| linha_base | 0.05000 | esp_abs_dT_norm | 0.03425 | 0.03609 |
| linha_base | 0.05000 | esp_ext_dT | 0.02102 | 0.01074 |
| linha_base | 0.05000 | esp_ext_dT_norm | 0.01862 | 0.00997 |
| ruido | 0.00000 | esp_5 | 0.00010 | 0.00116 |
| ruido | 0.00000 | esp_abs_dT | 0.00024 | 0.00155 |
| ruido | 0.00000 | esp_abs_dT_norm | 0.00026 | 0.00152 |
| ruido | 0.00000 | esp_ext_dT | 0.00016 | 0.00144 |
| ruido | 0.00000 | esp_ext_dT_norm | 0.00020 | 0.00152 |
| ruido | 0.05000 | esp_5 | 0.11467 | 0.00328 |
| ruido | 0.05000 | esp_abs_dT | 0.15557 | 0.00814 |
| ruido | 0.05000 | esp_abs_dT_norm | 0.55193 | 0.01996 |
| ruido | 0.05000 | esp_ext_dT | 0.19391 | 0.00792 |
| ruido | 0.05000 | esp_ext_dT_norm | 0.33471 | 0.01540 |

Cobertura média do intervalo ±2σ do GP (ideal ≈ 0,95):

| perturbacao | intensidade | cobertura_2sigma |
|---|---|---|
| amplitude | 0.000 | 0.812 |
| amplitude | 0.010 | 0.592 |
| amplitude | 0.020 | 0.588 |
| amplitude | 0.050 | 0.585 |
| amplitude | 0.100 | 0.586 |
| eixo | 0.000 | 0.812 |
| eixo | 0.500 | 0.208 |
| eixo | 1.000 | 0.206 |
| eixo | 2.000 | 0.207 |
| eixo | 5.000 | 0.206 |
| linha_base | 0.000 | 0.812 |
| linha_base | 0.005 | 0.596 |
| linha_base | 0.010 | 0.592 |
| linha_base | 0.020 | 0.591 |
| linha_base | 0.050 | 0.633 |
| ruido | 0.000 | 0.812 |
| ruido | 0.005 | 0.865 |
| ruido | 0.010 | 0.865 |
| ruido | 0.020 | 0.865 |
| ruido | 0.050 | 0.864 |



![MAE e cobertura do GP sob perturbações](figuras/4_12_robustez_GP_SVR.png)
*MAE e cobertura do GP sob perturbações*

## Etapa C — curvas sintéticas

### Fidelidade das curvas sintéticas (seção 5.2)

**O que foi feito:** o modelo direto adotado gera curvas para as geometrias de teste de cada divisão; compara-se com o FDTD.

**Por que importa:** as curvas sintéticas só são úteis se reproduzirem a física das curvas FDTD.

**O que o resultado mostra:**
- Reflexão dif.: R² = 0.9917, MAE = 0.00079
- Transmissão dif.: R² = 0.9996, MAE = 0.00057
- Absorção: R² = 0.9992, MAE = 0.00053
- Extinção: R² = 0.9995, MAE = 0.00138
- Espalhamento: R² = 0.9996, MAE = 0.00130

### Protocolos real→real, synth→real, real→synth e synth→synth (seção 5.3)

**O que foi feito:** o inverso foi treinado e testado em combinações de curvas FDTD ("real") e sintéticas, sempre com geometrias de treino e teste separadas.

**Por que importa:** o protocolo synth→real decide se curvas baratas podem treinar o sensor.

**O que o resultado mostra:**

| representacao | modelo | real_to_real | synth_to_real | real_to_synth | synth_to_synth |
|---|---|---|---|---|---|
| carac_v2 | ET | 0.00735 | 0.00927 | 0.01016 | 0.00937 |
| carac_v2 | SVR | 0.00350 | 0.00678 | 0.00557 | 0.00649 |
| esp_3 | ET | 0.00708 | 0.00862 | 0.00815 | 0.00854 |
| esp_3 | SVR | 0.00166 | 0.00468 | 0.00461 | 0.00497 |
| esp_5 | ET | 0.00523 | 0.00694 | 0.00663 | 0.00714 |
| esp_5 | SVR | 0.00121 | 0.00400 | 0.00379 | 0.00384 |
| esp_abs_dT | ET | 0.00727 | 0.00886 | 0.00808 | 0.00856 |
| esp_abs_dT | SVR | 0.00164 | 0.00493 | 0.00546 | 0.00555 |
| esp_abs_dT_norm | ET | 0.01143 | 0.01559 | 0.01453 | 0.01543 |
| esp_abs_dT_norm | SVR | 0.00148 | 0.01345 | 0.01111 | 0.01232 |
| esp_dT | ET | 0.01052 | 0.01321 | 0.01274 | 0.01334 |
| esp_dT | SVR | 0.00193 | 0.00767 | 0.01123 | 0.00892 |
| esp_dT_norm | ET | 0.01487 | 0.02055 | 0.02056 | 0.02068 |
| esp_dT_norm | SVR | 0.00242 | 0.02312 | 0.02697 | 0.02226 |
| esp_ext | ET | 0.00992 | 0.01135 | 0.01050 | 0.01146 |
| esp_ext | SVR | 0.00155 | 0.00521 | 0.00623 | 0.00586 |
| esp_ext_dT | ET | 0.00980 | 0.01121 | 0.01061 | 0.01144 |
| esp_ext_dT | SVR | 0.00147 | 0.00486 | 0.00502 | 0.00522 |
| esp_ext_dT_norm | ET | 0.01096 | 0.01393 | 0.01458 | 0.01471 |
| esp_ext_dT_norm | SVR | 0.00155 | 0.00773 | 0.00772 | 0.00861 |
| esp_ext_scat | ET | 0.01006 | 0.01185 | 0.01148 | 0.01216 |
| esp_ext_scat | SVR | 0.00172 | 0.00537 | 0.00607 | 0.00540 |

### Treino do inverso com poucas geometrias FDTD (seção 5.4)

**O que foi feito:** compara inversos treinados só com um subconjunto pequeno de geometrias FDTD, só com curvas sintéticas, e com os dois juntos.

**Por que importa:** mostra se completar uma base pequena com curvas sintéticas compensa a falta de simulações.

**O que o resultado mostra:**

| representacao | n_geometrias_FDTD | FDTD_n_mais_sinteticas | so_FDTD_n | so_sinteticas |
|---|---|---|---|---|
| esp_5 | 5.00000 | 0.01557 | 0.01385 | 0.01495 |
| esp_5 | 10.00000 | 0.00740 | 0.01144 | 0.00735 |
| esp_5 | 20.00000 | 0.00700 | 0.00667 | 0.00731 |
| esp_5 | 40.00000 | 0.00248 | 0.00285 | 0.00348 |
| esp_abs_dT | 5.00000 | 0.02073 | 0.01839 | 0.02103 |
| esp_abs_dT | 10.00000 | 0.01463 | 0.01471 | 0.01441 |
| esp_abs_dT | 20.00000 | 0.00938 | 0.00995 | 0.01069 |
| esp_abs_dT | 40.00000 | 0.00325 | 0.00301 | 0.00498 |
| esp_abs_dT_norm | 5.00000 | 0.04264 | 0.03247 | 0.04055 |
| esp_abs_dT_norm | 10.00000 | 0.02968 | 0.02102 | 0.03254 |
| esp_abs_dT_norm | 20.00000 | 0.01368 | 0.01040 | 0.02141 |
| esp_abs_dT_norm | 40.00000 | 0.00507 | 0.00355 | 0.01197 |
| esp_ext_dT | 5.00000 | 0.02152 | 0.03176 | 0.01986 |
| esp_ext_dT | 10.00000 | 0.00865 | 0.01690 | 0.01017 |
| esp_ext_dT | 20.00000 | 0.00622 | 0.00828 | 0.00789 |
| esp_ext_dT | 40.00000 | 0.00239 | 0.00217 | 0.00472 |

![MAE de n_top em função do número de geometrias FDTD disponíveis.](figuras/5_4_poucas_geometrias.png)
*MAE de n_top em função do número de geometrias FDTD disponíveis.*

### Aumento com níveis intermediários sintéticos (seção 5.5)

**O que foi feito:** compara o índice ausente do treino com e sem curvas sintéticas extras em níveis intermediários (geradas por outra MLP, treinada sem o nível de teste).

**Por que importa:** testa se o SVR já interpola sozinho ou se precisa de mais pontos entre os níveis simulados.

**O que o resultado mostra:**

| protocolo | MAE | RMSE | R2 |
|---|---|---|---|
| sem_aumento | 0.00090 | 0.00120 | 0.99856 |
| com_aumento_MLP | 0.00081 | 0.00109 | 0.99881 |

## Teste externo — geometrias que nunca entraram em treino (seção 6)

**O que foi feito:** os modelos treinados nas geometrias completas ("modelagem") foram aplicados às geometrias incompletas, nunca vistas em treino.

**Por que importa:** é o teste mais rigoroso de generalização geométrica.

**O que o resultado mostra:**

Modelo direto nas geometrias incompletas: Reflexão dif. R²=0.539, Transmissão dif. R²=0.980, Absorção R²=0.994, Extinção R²=0.983, Espalhamento R²=0.982

Modelo inverso (MAE de n_top) por configuração:

| representacao | modelo | MAE | R2 |
|---|---|---|---|
| esp_3 | SVR | 0.0132 | 0.1508 |
| esp_5 | SVR | 0.0178 | -0.7035 |
| carac_v1 | ET | 0.0184 | -0.1109 |
| carac_v2 | SVR | 0.0191 | -0.3699 |

As geometrias com altura < 100 nm (fora da faixa simulada na modelagem) têm erro de 0.018 a 0.104 em n_top — o modelo não extrapola bem para essa região.

![Curvas FDTD (contínuas) e previstas (tracejadas) nas geometrias incompletas.](figuras/6_teste_externo_curvas.png)
*Curvas FDTD (contínuas) e previstas (tracejadas) nas geometrias incompletas.*

## Vereditos das hipóteses

### H1 — um modelo direto treinado na base FDTD reproduz as curvas ópticas em geometrias fora do treino.

**Veredito desta rodada: sustentada**

- Critério: R² > 0,99 nos 4 sinais principais (modelo adotado)
- Evidência: dT=0.9996; abs=0.9992; ext=0.9995; scat=0.9996

### H2 — as curvas ópticas contêm informação suficiente para estimar n_top sem usar a geometria como entrada.

**Veredito desta rodada: sustentada**

- Critério: melhor espectro MAE < 0,005 e só geometria R² < 0,1
- Evidência: melhor espectro MAE=0.00012; só geometria R²=-0.031

### H3 — o modelo inverso estima valores de n_top ausentes do treino, isto é, interpola entre os níveis simulados.

**Veredito desta rodada: sustentada (modelos contínuos)**

- Critério: geometria e índice novos: espectros + SVR com MAE < 0,005
- Evidência: esp_5 SVR 0.00151; carac_v1 SVR 0.00377; carac_v1 ET 0.01240

### H4 — controles negativos (só geometria; alvo embaralhado) não reproduzem o desempenho do modelo principal.

**Veredito desta rodada: sustentada**

- Critério: alvo embaralhado e só geometria com R² < 0,1
- Evidência: embaralhado R² máx=0.000; só geometria R²=-0.031

> Lembrete de leitura: o passo entre níveis de n_top é 0,01. MAE abaixo desse valor indica que o modelo distingue níveis vizinhos; MAE ≈ 0,01 equivale a sempre errar para o nível vizinho; MAE ≈ 0,03 equivale a prever a média. O leave-one-out (índice novo) não é mais difícil que a geometria nova — a geometria aparece em outros níveis; o caso combinado (geometria **e** índice novos) é o mais difícil.

## Comparação com a execução de referência

Os valores de referência do relatório técnico vêm de uma execução **rápida** (2 divisões, 60 árvores, MLP com 60 iterações, sem processo gaussiano). Esta rodada é do modo **completo**: números diferentes são esperados (mais divisões, mais árvores, MLP mais treinada, GP ativo) — a comparação direta não é o objetivo aqui; compare esta rodada com outras rodadas completas.

## Arquivos desta rodada

- Pasta da rodada: `C:\Users\Manoel\Desktop\mestrado 2026\Projeto\Code\nanossensor_ml\resultados\completo_v1`
- Tabelas: `tabelas/` (37 arquivos CSV, mais LaTeX quando aplicável)
- Figuras: `figuras/` (14 arquivos PNG)
- Configuração: `configuracao.json`
- Registro da execução: `registro_execucao.json`