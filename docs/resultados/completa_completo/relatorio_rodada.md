# Relatório da rodada `completa_completo`

*Gerado automaticamente em 21/12/2026 18:45 — modo **completo**, 10 divisões por geometria, tempo total 224.4 min.*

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
| modelagem | 27 | 297 |
| teste_externo | 0 | 0 |
| excluida | 0 | 0 |

O conjunto **modelagem** treina e valida todas as etapas; **teste_externo** nunca entra em treino; **excluída** não tem raio ou altura registrados.

![Cobertura geométrica: raio × altura, por conjunto.](figuras/1_3_cobertura.png)
*Cobertura geométrica: raio × altura, por conjunto.*

- Raio: 50–80 nm
- Altura: 100–170 nm
- Índice do meio (n_top): 1.36–1.46 (11 níveis)
- Comprimento de onda: 400–1200 nm (200 pontos)

![Curvas de uma geometria de exemplo nos 11 níveis de n_top.](figuras/1_5_curvas_exemplo.png)
*Curvas de uma geometria de exemplo nos 11 níveis de n_top.*

**Integridade:** nenhum problema encontrado (sem NaN nos sinais, sem duplicatas, resíduo máximo σ_ext − (σ_scat + σ_abs) = 1.4e-17 µm²).

A posição do pico de extinção foi localizada de três formas. A posição **discreta** (o ponto simulado de maior valor) tem R² mediano de **0.976** no ajuste λ_res × n_top (referência: 0.750); a posição **parabólica** (refinada entre os pontos da grade) sobe para **0.998** (referência: 0.999). A ressonância é linear com o índice; a baixa linearidade aparente da posição discreta é um artefato da grade espectral, não um efeito físico. Esses números são determinísticos — não dependem do modo rápido/completo.

![Posição discreta × parabólica, linearidade por geometria e onde o pico salta.](figuras/2_3_pico_em_degraus.png)
*Posição discreta × parabólica, linearidade por geometria e onde o pico salta.*

## Etapa A — modelo direto

### Comparação dos regressores do modelo direto (seção 3.2)

**O que foi feito:** cada regressor foi treinado em `(r, h, n_top, λ) → 5 sinais` e avaliado em geometrias fora do treino, em 10 divisões.

**Por que importa:** decide se o aprendizado de máquina substitui o FDTD em geometrias novas (H1).

**O que o resultado mostra:** O modelo adotado nesta rodada é o **MLP**. R² médio por sinal (geometrias fora do treino): Extinção = 0.9989, Espalhamento = 0.9990, Absorção = 0.9986, Transmissão dif. = 0.9988, Reflexão dif. = 0.9975. 4/4 sinais principais passam de R² = 0,99; o melhor modelo alternativo em média é o **ET**.

| sinal | ET | GB | MLP | RF | Ridge | SVR |
|---|---|---|---|---|---|---|
| Extinção | 0.9923 | 0.9819 | 0.9989 | 0.9745 | 0.2611 | 0.9156 |
| Espalhamento | 0.9959 | 0.9859 | 0.9990 | 0.9814 | 0.2083 | 0.9691 |
| Absorção | 0.9900 | 0.9858 | 0.9986 | 0.9757 | 0.5891 | 0.8556 |
| Transmissão dif. | 0.9892 | 0.9703 | 0.9988 | 0.9665 | 0.2306 | 0.8852 |
| Reflexão dif. | 0.9676 | 0.8977 | 0.9975 | 0.9265 | 0.2779 | 0.8429 |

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

**O que o resultado mostra:** resíduo relativo médio de 0.0029 entre σ_ext e σ_scat+σ_abs; erro médio na posição do pico de extinção de 4.1 nm (percentil 95: 17.4 nm).

### Quantas geometrias FDTD são necessárias (seção 3.6)

**O que foi feito:** o modelo direto foi treinado com subconjuntos crescentes de geometrias (5, 10, 20, 21) e avaliado sempre no mesmo teste.

**Por que importa:** mostra o ponto a partir do qual novas simulações FDTD deixam de melhorar o modelo direto.

**O que o resultado mostra:** com 5 geometrias, R² médio (entre modelos e sinais) de 0.8612; com 21, 0.9931.

![R² no teste em função do número de geometrias de treino.](figuras/3_6_curva_aprendizado.png)
*R² no teste em função do número de geometrias de treino.*

### O modelo direto prevê um n_top que não viu (seção 3.7)

**O que foi feito:** o modelo direto foi treinado sem um nível de n_top por vez e usado para gerar as curvas desse nível ausente.

**Por que importa:** essa é a capacidade que sustenta as curvas sintéticas da Etapa C.

**O que o resultado mostra:**
- **ET**: R² médio = 0.9975; erro no pico = 2.2 nm
- **MLP**: R² médio = 0.9858; erro no pico = 3.1 nm

## Etapa B — modelo inverso

### Regime calibrado — geometria nova (seção 4.3)

**O que foi feito:** cada representação da curva (espectros, características, só geometria) foi usada para estimar n_top em geometrias fora do treino, com os 11 níveis presentes no treino.

**Por que importa:** testa se a curva, sem raio nem altura, carrega informação suficiente sobre o índice do meio (H2).

**O que o resultado mostra:** a melhor combinação é **esp_ext + GP**, com MAE = 0.00111 (o passo entre níveis de n_top é 0,01). O controle só geometria chega a MAE = 0.0273 (equivalente a chutar a média).

| representacao | modelo | MAE |
|---|---|---|
| esp_ext | GP | 0.00111 |
| esp_5 | SVR | 0.00308 |
| esp_3 | SVR | 0.00389 |
| esp_ext_scat | SVR | 0.00416 |
| esp_ext_dT | SVR | 0.00494 |
| carac_v1 | GP | 0.00629 |
| carac_v2 | SVR | 0.00870 |
| picos_v2 | GB | 0.02432 |
| picos_v1 | Ridge | 0.02571 |
| so_geometria | GB | 0.02727 |

![MAE de n_top por representação e modelo (escala log).](figuras/4_3_heatmap_mae.png)
*MAE de n_top por representação e modelo (escala log).*

### Validação aninhada de hiperparâmetros (seção 4.4)

**O que foi feito:** para as melhores configurações da seção 4.3, os hiperparâmetros foram escolhidos só nas geometrias de treino (GroupKFold de 3 partes) e avaliados uma única vez no teste.

**Por que importa:** evita que o erro reportado fique otimista por ter espiado o teste na escolha do modelo.

**O que o resultado mostra:**
- **esp_3 + SVR**: MAE = 0.00344 (era 0.00389 com hiperparâmetros fixos)
- **esp_5 + Ridge**: MAE = 0.00191 (era 0.00312 com hiperparâmetros fixos)
- **esp_5 + SVR**: MAE = 0.00218 (era 0.00308 com hiperparâmetros fixos)
- **esp_ext_scat + SVR**: MAE = 0.00318 (era 0.00416 com hiperparâmetros fixos)

### Controle: alvo embaralhado (seção 4.5)

**O que foi feito:** n_top foi embaralhado só no treino, desfazendo a relação física entre curva e índice; o modelo foi reavaliado no mesmo teste.

**Por que importa:** se o modelo continuasse acertando, o desempenho de H2 viria de um atalho espúrio, não da física (H4).

**O que o resultado mostra:** R² máximo observado = 0.000 (critério: < 0,1). O controle falhou como deveria: o desempenho de H2 depende da associação física entre curva e índice.

### Índice ausente do treino — leave-one-n_top-out (seção 4.7)

**O que foi feito:** cada nível de n_top foi retirado do treino (nas geometrias de modelagem) e previsto; repete-se para todos os níveis.

**Por que importa:** testa se o modelo interpola entre níveis, não apenas memoriza valores vistos (H3). O leave-one-out não é mais difícil que a geometria nova — aqui a geometria aparece em outros níveis; o caso combinado (seção 4.9) é o mais difícil.

**O que o resultado mostra:** melhor combinação **carac_v2 + GP**, MAE = 0.00024 (internos, descontando os extremos 1,00/1,10 que exigem extrapolação: 0.00021). Com modelos de árvore, o melhor caso é **carac_v2 + ET** (MAE = 0.00439, 30% das previsões mais perto de um nível vizinho do que do verdadeiro) — evidência de que árvores não interpolam em n_top.

![MAE por nível retirado e para onde vão as previsões.](figuras/4_7_loo.png)
*MAE por nível retirado e para onde vão as previsões.*

### Alternativas para o índice novo (seção 4.8)

**O que foi feito:** compara o espectro completo com referências físicas: calibração linear por geometria (pico discreto, parabólico, lorentziano) e uma formulação relativa ao espectro de n_top = 1,00.

**Por que importa:** mostra quanto da posição discreta do pico é um artefato de grade, e não física.

**O que o resultado mostra:**

| representacao | modelo | MAE | MAE_internos |
|---|---|---|---|
| rel_esp | GP | 0.00017 | 0.00011 |
| rel_picos | GP | 0.00021 | 0.00013 |
| rel_esp | Ridge | 0.00048 | 0.00048 |
| esp_5_sem_nivel_1.36 | SVR | 0.00092 | 0.00084 |
| carac_v2_sem_nivel_1.36 | SVR | 0.00140 | 0.00129 |
| rel_picos | Ridge | 0.00234 | 0.00226 |
| rel_esp | SVR | 0.00304 | 0.00247 |
| rel_picos | SVR | 0.00314 | 0.00245 |
| calibracao_linear_lorentziana | linear_por_geometria | 0.00599 | 0.00591 |
| calibracao_linear_parabolica | linear_por_geometria | 0.00623 | 0.00637 |

### Geometria e índice novos — o caso mais difícil (seção 4.9)

**O que foi feito:** para cada divisão e cada nível k, treina sem o nível k e sem as geometrias de teste; testa nas geometrias de teste, no nível k.

**Por que importa:** combina os dois regimes de generalização ao mesmo tempo (H3).

**O que o resultado mostra:**

| representacao | modelo | MAE | MAE_internos | R2 |
|---|---|---|---|---|
| esp_5 | GP | 0.00049 | 0.00045 | 0.99867 |
| esp_ext_dT | GP | 0.00062 | 0.00059 | 0.99768 |
| esp_3 | GP | 0.00064 | 0.00064 | 0.99756 |
| esp_5 | SVR | 0.00329 | 0.00297 | 0.97142 |
| esp_3 | SVR | 0.00413 | 0.00395 | 0.95072 |
| carac_v2 | SVR | 0.00889 | 0.00836 | 0.79746 |
| carac_v1 | SVR | 0.00984 | 0.00990 | 0.81330 |
| carac_v2 | GP | 0.01137 | 0.01149 | 0.30184 |
| carac_v1 | ET | 0.01739 | 0.01432 | 0.55472 |

### Robustez a perturbações (seção 4.10)

**O que foi feito:** o inverso (SVR) foi treinado com curvas limpas; as curvas de teste foram perturbadas (ruído, escala de amplitude, linha de base, deslocamento do eixo) antes de recalcular as representações.

**Por que importa:** simula limitações de um experimento real sem precisar medir nada ainda.

**O que o resultado mostra (na maior intensidade testada de cada perturbação):**

| perturbacao | intensidade | carac_v1 | carac_v2 | esp_5 |
|---|---|---|---|---|
| amplitude | 0.1000 | 0.0373 | 0.0305 | 0.0267 |
| eixo | 5.0000 | 0.0140 | 0.0214 | 0.0211 |
| linha_base | 0.0500 | 0.0468 | 0.0218 | 0.0147 |
| ruido | 0.0500 | 0.0303 | 0.0295 | 0.0040 |

![MAE de n_top por intensidade, para cada tipo de perturbação.](figuras/4_10_robustez.png)
*MAE de n_top por intensidade, para cada tipo de perturbação.*

### Sinais mensuráveis (seção 4.11)

**O que foi feito:** o inverso foi treinado só com transmissão e/ou absorção/extinção, em versão bruta e normalizada (cada curva dividida pelo seu máximo), nos protocolos geometria nova, índice novo e combinado.

**Por que importa:** são os sinais mais fáceis de medir; a versão normalizada imita uma medida sem amplitude absoluta conhecida.

| representacao | modelo | combinado | geometria_nova | loo_nivel |
|---|---|---|---|---|
| esp_abs | SVR | 0.00458 | 0.00417 | 0.00112 |
| esp_abs_dT | GP | 0.00089 | 0.00100 | 0.00012 |
| esp_abs_dT | SVR | 0.00415 | 0.00390 | 0.00101 |
| esp_abs_dT_norm | GP | 0.00122 | 0.00113 | 0.00011 |
| esp_abs_dT_norm | SVR | 0.00864 | 0.00831 | 0.00130 |
| esp_abs_norm | SVR | 0.00823 | 0.00798 | 0.00116 |
| esp_dT | SVR | 0.00611 | 0.00592 | 0.00091 |
| esp_dT_norm | SVR | 0.01138 | 0.01086 | 0.00138 |
| esp_ext | SVR | 0.00489 | 0.00465 | 0.00111 |
| esp_ext_abs | SVR | 0.00426 | 0.00395 | 0.00108 |
| esp_ext_abs_norm | SVR | 0.00771 | 0.00748 | 0.00138 |
| esp_ext_dT | GP | 0.00062 | 0.00049 | 0.00007 |
| esp_ext_dT | SVR | 0.00514 | 0.00494 | 0.00099 |
| esp_ext_dT_norm | GP | 0.00116 | 0.00110 | 0.00007 |
| esp_ext_dT_norm | SVR | 0.00701 | 0.00656 | 0.00138 |
| esp_ext_norm | SVR | 0.00999 | 0.00960 | 0.00156 |



![MAE por representação e protocolo](figuras/4_11_sinais_mensuraveis.png)
*MAE por representação e protocolo*

## Etapa C — curvas sintéticas

### Fidelidade das curvas sintéticas (seção 5.2)

**O que foi feito:** o modelo direto adotado gera curvas para as geometrias de teste de cada divisão; compara-se com o FDTD.

**Por que importa:** as curvas sintéticas só são úteis se reproduzirem a física das curvas FDTD.

**O que o resultado mostra:**
- Reflexão dif.: R² = 0.9975, MAE = 0.00010
- Transmissão dif.: R² = 0.9988, MAE = 0.00024
- Absorção: R² = 0.9986, MAE = 0.00037
- Extinção: R² = 0.9989, MAE = 0.00074
- Espalhamento: R² = 0.9990, MAE = 0.00057

### Protocolos real→real, synth→real, real→synth e synth→synth (seção 5.3)

**O que foi feito:** o inverso foi treinado e testado em combinações de curvas FDTD ("real") e sintéticas, sempre com geometrias de treino e teste separadas.

**Por que importa:** o protocolo synth→real decide se curvas baratas podem treinar o sensor.

**O que o resultado mostra:**

| representacao | modelo | real_to_real | synth_to_real | real_to_synth | synth_to_synth |
|---|---|---|---|---|---|
| carac_v2 | ET | 0.01604 | 0.01615 | 0.01635 | 0.01618 |
| carac_v2 | SVR | 0.00870 | 0.01419 | 0.01059 | 0.01383 |
| esp_3 | ET | 0.01178 | 0.01410 | 0.01273 | 0.01388 |
| esp_3 | SVR | 0.00389 | 0.00777 | 0.00702 | 0.00703 |
| esp_5 | ET | 0.00950 | 0.01278 | 0.01079 | 0.01256 |
| esp_5 | SVR | 0.00308 | 0.00780 | 0.00541 | 0.00681 |
| esp_abs_dT | ET | 0.01262 | 0.01507 | 0.01378 | 0.01489 |
| esp_abs_dT | SVR | 0.00390 | 0.00762 | 0.00761 | 0.00794 |
| esp_abs_dT_norm | ET | 0.02332 | 0.02628 | 0.02233 | 0.02307 |
| esp_abs_dT_norm | SVR | 0.00831 | 0.02268 | 0.01687 | 0.01785 |
| esp_dT | ET | 0.01357 | 0.01369 | 0.01408 | 0.01411 |
| esp_dT | SVR | 0.00592 | 0.01659 | 0.01174 | 0.01329 |
| esp_dT_norm | ET | 0.02644 | 0.02883 | 0.02620 | 0.02631 |
| esp_dT_norm | SVR | 0.01086 | 0.02795 | 0.03037 | 0.02282 |
| esp_ext | ET | 0.00995 | 0.01261 | 0.01124 | 0.01275 |
| esp_ext | SVR | 0.00465 | 0.01313 | 0.00782 | 0.01060 |
| esp_ext_dT | ET | 0.01054 | 0.01297 | 0.01212 | 0.01310 |
| esp_ext_dT | SVR | 0.00494 | 0.01171 | 0.00820 | 0.00934 |
| esp_ext_dT_norm | ET | 0.02101 | 0.02467 | 0.02095 | 0.02176 |
| esp_ext_dT_norm | SVR | 0.00656 | 0.01878 | 0.01414 | 0.01580 |
| esp_ext_scat | ET | 0.00988 | 0.01310 | 0.01147 | 0.01334 |
| esp_ext_scat | SVR | 0.00416 | 0.01152 | 0.00805 | 0.00940 |

### Treino do inverso com poucas geometrias FDTD (seção 5.4)

**O que foi feito:** compara inversos treinados só com um subconjunto pequeno de geometrias FDTD, só com curvas sintéticas, e com os dois juntos.

**Por que importa:** mostra se completar uma base pequena com curvas sintéticas compensa a falta de simulações.

**O que o resultado mostra:**

| representacao | n_geometrias_FDTD | FDTD_n_mais_sinteticas | so_FDTD_n | so_sinteticas |
|---|---|---|---|---|
| esp_5 | 5.00000 | 0.02388 | 0.02175 | 0.02384 |
| esp_5 | 10.00000 | 0.00569 | 0.00914 | 0.00646 |
| esp_5 | 20.00000 | 0.00429 | 0.00433 | 0.00596 |
| esp_abs_dT | 5.00000 | 0.02363 | 0.02428 | 0.02462 |
| esp_abs_dT | 10.00000 | 0.00722 | 0.01216 | 0.00827 |
| esp_abs_dT | 20.00000 | 0.00564 | 0.00538 | 0.00622 |
| esp_abs_dT_norm | 5.00000 | 0.03913 | 0.04082 | 0.03875 |
| esp_abs_dT_norm | 10.00000 | 0.02039 | 0.02745 | 0.02401 |
| esp_abs_dT_norm | 20.00000 | 0.00968 | 0.00942 | 0.01532 |
| esp_ext_dT | 5.00000 | 0.02464 | 0.02539 | 0.02580 |
| esp_ext_dT | 10.00000 | 0.00980 | 0.01222 | 0.00941 |
| esp_ext_dT | 20.00000 | 0.00735 | 0.00632 | 0.00960 |

![MAE de n_top em função do número de geometrias FDTD disponíveis.](figuras/5_4_poucas_geometrias.png)
*MAE de n_top em função do número de geometrias FDTD disponíveis.*

## Vereditos das hipóteses

### H1 — um modelo direto treinado na base FDTD reproduz as curvas ópticas em geometrias fora do treino.

**Veredito desta rodada: sustentada**

- Critério: R² > 0,99 nos 4 sinais principais (modelo adotado)
- Evidência: dT=0.9988; abs=0.9986; ext=0.9989; scat=0.9990

### H2 — as curvas ópticas contêm informação suficiente para estimar n_top sem usar a geometria como entrada.

**Veredito desta rodada: sustentada**

- Critério: melhor espectro MAE < 0,005 e só geometria R² < 0,1
- Evidência: melhor espectro MAE=0.00111; só geometria R²=-0.301

### H3 — o modelo inverso estima valores de n_top ausentes do treino, isto é, interpola entre os níveis simulados.

**Veredito desta rodada: sustentada (modelos contínuos)**

- Critério: geometria e índice novos: espectros + SVR com MAE < 0,005
- Evidência: esp_5 SVR 0.00329; carac_v1 SVR 0.00984; carac_v1 ET 0.01739

### H4 — controles negativos (só geometria; alvo embaralhado) não reproduzem o desempenho do modelo principal.

**Veredito desta rodada: sustentada**

- Critério: alvo embaralhado e só geometria com R² < 0,1
- Evidência: embaralhado R² máx=0.000; só geometria R²=-0.301

> Lembrete de leitura: o passo entre níveis de n_top é 0,01. MAE abaixo desse valor indica que o modelo distingue níveis vizinhos; MAE ≈ 0,01 equivale a sempre errar para o nível vizinho; MAE ≈ 0,03 equivale a prever a média. O leave-one-out (índice novo) não é mais difícil que a geometria nova — a geometria aparece em outros níveis; o caso combinado (geometria **e** índice novos) é o mais difícil.

## Comparação com a execução de referência

Campanha **combustivel_completa**: os valores de referência do relatório técnico são da campanha de ar (n_top 1,00–1,10) e não se aplicam aqui.

## Arquivos desta rodada

- Pasta da rodada: `C:\Users\Manoel\Desktop\mestrado 2026\Projeto\Code\nanossensor_ml\resultados\combustivel_completa\completa_completo`
- Tabelas: `tabelas/` (37 arquivos CSV, mais LaTeX quando aplicável)
- Figuras: `figuras/` (15 arquivos PNG)
- Configuração: `configuracao.json`
- Registro da execução: `registro_execucao.json`