# Relatório da rodada `p1_total_completo`

*Gerado automaticamente em 01/12/2026 12:37 — modo **completo**, 10 divisões por geometria, tempo total 86.7 min.*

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
| modelagem | 27 | 162 |
| teste_externo | 0 | 0 |
| excluida | 0 | 0 |

O conjunto **modelagem** treina e valida todas as etapas; **teste_externo** nunca entra em treino; **excluída** não tem raio ou altura registrados.

![Cobertura geométrica: raio × altura, por conjunto.](figuras/1_3_cobertura.png)
*Cobertura geométrica: raio × altura, por conjunto.*

- Raio: 50–80 nm
- Altura: 100–170 nm
- Índice do meio (n_top): 1.36–1.46 (6 níveis)
- Comprimento de onda: 400–1200 nm (200 pontos)

![Curvas de uma geometria de exemplo nos 11 níveis de n_top.](figuras/1_5_curvas_exemplo.png)
*Curvas de uma geometria de exemplo nos 11 níveis de n_top.*

**Integridade:** nenhum problema encontrado (sem NaN nos sinais, sem duplicatas, resíduo máximo σ_ext − (σ_scat + σ_abs) = 1.4e-17 µm²).

A posição do pico de extinção foi localizada de três formas. A posição **discreta** (o ponto simulado de maior valor) tem R² mediano de **0.980** no ajuste λ_res × n_top (referência: 0.750); a posição **parabólica** (refinada entre os pontos da grade) sobe para **0.999** (referência: 0.999). A ressonância é linear com o índice; a baixa linearidade aparente da posição discreta é um artefato da grade espectral, não um efeito físico. Esses números são determinísticos — não dependem do modo rápido/completo.

![Posição discreta × parabólica, linearidade por geometria e onde o pico salta.](figuras/2_3_pico_em_degraus.png)
*Posição discreta × parabólica, linearidade por geometria e onde o pico salta.*

## Etapa A — modelo direto

### Comparação dos regressores do modelo direto (seção 3.2)

**O que foi feito:** cada regressor foi treinado em `(r, h, n_top, λ) → 5 sinais` e avaliado em geometrias fora do treino, em 10 divisões.

**Por que importa:** decide se o aprendizado de máquina substitui o FDTD em geometrias novas (H1).

**O que o resultado mostra:** O modelo adotado nesta rodada é o **MLP**. R² médio por sinal (geometrias fora do treino): Extinção = 0.9987, Espalhamento = 0.9988, Absorção = 0.9984, Transmissão dif. = 0.9986, Reflexão dif. = 0.9967. 4/4 sinais principais passam de R² = 0,99; o melhor modelo alternativo em média é o **ET**.

| sinal | ET | GB | MLP | RF | Ridge | SVR |
|---|---|---|---|---|---|---|
| Extinção | 0.9922 | 0.9819 | 0.9987 | 0.9747 | 0.2617 | 0.9176 |
| Espalhamento | 0.9959 | 0.9857 | 0.9988 | 0.9817 | 0.2082 | 0.9678 |
| Absorção | 0.9900 | 0.9859 | 0.9984 | 0.9756 | 0.5896 | 0.8617 |
| Transmissão dif. | 0.9891 | 0.9703 | 0.9986 | 0.9665 | 0.2309 | 0.8828 |
| Reflexão dif. | 0.9658 | 0.8951 | 0.9967 | 0.9241 | 0.2775 | 0.8442 |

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

**O que o resultado mostra:** resíduo relativo médio de 0.0038 entre σ_ext e σ_scat+σ_abs; erro médio na posição do pico de extinção de 3.5 nm (percentil 95: 10.5 nm).

### Quantas geometrias FDTD são necessárias (seção 3.6)

**O que foi feito:** o modelo direto foi treinado com subconjuntos crescentes de geometrias (5, 10, 20, 21) e avaliado sempre no mesmo teste.

**Por que importa:** mostra o ponto a partir do qual novas simulações FDTD deixam de melhorar o modelo direto.

**O que o resultado mostra:** com 5 geometrias, R² médio (entre modelos e sinais) de 0.8630; com 21, 0.9928.

![R² no teste em função do número de geometrias de treino.](figuras/3_6_curva_aprendizado.png)
*R² no teste em função do número de geometrias de treino.*

### O modelo direto prevê um n_top que não viu (seção 3.7)

**O que foi feito:** o modelo direto foi treinado sem um nível de n_top por vez e usado para gerar as curvas desse nível ausente.

**Por que importa:** essa é a capacidade que sustenta as curvas sintéticas da Etapa C.

**O que o resultado mostra:**
- **ET**: R² médio = 0.9912; erro no pico = 2.7 nm
- **MLP**: R² médio = 0.9919; erro no pico = 2.3 nm

## Etapa B — modelo inverso

### Regime calibrado — geometria nova (seção 4.3)

**O que foi feito:** cada representação da curva (espectros, características, só geometria) foi usada para estimar n_top em geometrias fora do treino, com os 11 níveis presentes no treino.

**Por que importa:** testa se a curva, sem raio nem altura, carrega informação suficiente sobre o índice do meio (H2).

**O que o resultado mostra:** a melhor combinação é **esp_ext + GP**, com MAE = 0.00134 (o passo entre níveis de n_top é 0,01). O controle só geometria chega a MAE = 0.0300 (equivalente a chutar a média).

| representacao | modelo | MAE |
|---|---|---|
| esp_ext | GP | 0.00134 |
| esp_5 | SVR | 0.00318 |
| esp_3 | SVR | 0.00399 |
| esp_ext_scat | SVR | 0.00422 |
| esp_ext_dT | SVR | 0.00503 |
| carac_v1 | GP | 0.00694 |
| carac_v2 | GP | 0.00745 |
| picos_v1 | Ridge | 0.02788 |
| picos_v2 | RF | 0.02809 |
| so_geometria | ET | 0.03000 |

![MAE de n_top por representação e modelo (escala log).](figuras/4_3_heatmap_mae.png)
*MAE de n_top por representação e modelo (escala log).*

### Validação aninhada de hiperparâmetros (seção 4.4)

**O que foi feito:** para as melhores configurações da seção 4.3, os hiperparâmetros foram escolhidos só nas geometrias de treino (GroupKFold de 3 partes) e avaliados uma única vez no teste.

**Por que importa:** evita que o erro reportado fique otimista por ter espiado o teste na escolha do modelo.

**O que o resultado mostra:**
- **esp_3 + SVR**: MAE = 0.00340 (era 0.00399 com hiperparâmetros fixos)
- **esp_5 + Ridge**: MAE = 0.00149 (era 0.00363 com hiperparâmetros fixos)
- **esp_5 + SVR**: MAE = 0.00228 (era 0.00318 com hiperparâmetros fixos)
- **esp_ext_scat + SVR**: MAE = 0.00341 (era 0.00422 com hiperparâmetros fixos)

### Controle: alvo embaralhado (seção 4.5)

**O que foi feito:** n_top foi embaralhado só no treino, desfazendo a relação física entre curva e índice; o modelo foi reavaliado no mesmo teste.

**Por que importa:** se o modelo continuasse acertando, o desempenho de H2 viria de um atalho espúrio, não da física (H4).

**O que o resultado mostra:** R² máximo observado = 0.002 (critério: < 0,1). O controle falhou como deveria: o desempenho de H2 depende da associação física entre curva e índice.

### Índice ausente do treino — leave-one-n_top-out (seção 4.7)

**O que foi feito:** cada nível de n_top foi retirado do treino (nas geometrias de modelagem) e previsto; repete-se para todos os níveis.

**Por que importa:** testa se o modelo interpola entre níveis, não apenas memoriza valores vistos (H3). O leave-one-out não é mais difícil que a geometria nova — aqui a geometria aparece em outros níveis; o caso combinado (seção 4.9) é o mais difícil.

**O que o resultado mostra:** melhor combinação **carac_v1 + GP**, MAE = 0.00279 (internos, descontando os extremos 1,00/1,10 que exigem extrapolação: 0.00067). Com modelos de árvore, o melhor caso é **esp_5 + ET** (MAE = 0.01526, 75% das previsões mais perto de um nível vizinho do que do verdadeiro) — evidência de que árvores não interpolam em n_top.

![MAE por nível retirado e para onde vão as previsões.](figuras/4_7_loo.png)
*MAE por nível retirado e para onde vão as previsões.*

### Alternativas para o índice novo (seção 4.8)

**O que foi feito:** compara o espectro completo com referências físicas: calibração linear por geometria (pico discreto, parabólico, lorentziano) e uma formulação relativa ao espectro de n_top = 1,00.

**Por que importa:** mostra quanto da posição discreta do pico é um artefato de grade, e não física.

**O que o resultado mostra:**

| representacao | modelo | MAE | MAE_internos |
|---|---|---|---|
| rel_esp | GP | 0.00212 | 0.00048 |
| rel_picos | GP | 0.00313 | 0.00124 |
| rel_picos | Ridge | 0.00405 | 0.00288 |
| esp_5_sem_nivel_1.36 | SVR | 0.00632 | 0.00136 |
| calibracao_linear_parabolica | linear_por_geometria | 0.00634 | 0.00557 |
| calibracao_linear_lorentziana | linear_por_geometria | 0.00684 | 0.00490 |
| rel_esp | Ridge | 0.00849 | 0.00123 |
| carac_v2_sem_nivel_1.36 | SVR | 0.00987 | 0.00360 |
| calibracao_linear_discreta | linear_por_geometria | 0.00989 | 0.00903 |
| rel_picos | SVR | 0.01282 | 0.00692 |

### Geometria e índice novos — o caso mais difícil (seção 4.9)

**O que foi feito:** para cada divisão e cada nível k, treina sem o nível k e sem as geometrias de teste; testa nas geometrias de teste, no nível k.

**Por que importa:** combina os dois regimes de generalização ao mesmo tempo (H3).

**O que o resultado mostra:**

| representacao | modelo | MAE | MAE_internos | R2 |
|---|---|---|---|---|
| esp_5 | GP | 0.00225 | 0.00085 | 0.98229 |
| esp_3 | GP | 0.00409 | 0.00113 | 0.93694 |
| esp_5 | SVR | 0.00779 | 0.00325 | 0.86224 |
| carac_v2 | GP | 0.00944 | 0.00701 | 0.81085 |
| esp_3 | SVR | 0.00991 | 0.00451 | 0.78525 |
| esp_ext_dT | GP | 0.01208 | 0.00391 | 0.53458 |
| carac_v2 | SVR | 0.01381 | 0.00891 | 0.62432 |
| carac_v1 | SVR | 0.01434 | 0.00945 | 0.67039 |
| carac_v1 | ET | 0.02232 | 0.01296 | 0.34122 |

### Robustez a perturbações (seção 4.10)

**O que foi feito:** o inverso (SVR) foi treinado com curvas limpas; as curvas de teste foram perturbadas (ruído, escala de amplitude, linha de base, deslocamento do eixo) antes de recalcular as representações.

**Por que importa:** simula limitações de um experimento real sem precisar medir nada ainda.

**O que o resultado mostra (na maior intensidade testada de cada perturbação):**

| perturbacao | intensidade | carac_v1 | carac_v2 | esp_5 |
|---|---|---|---|---|
| amplitude | 0.1000 | 0.0316 | 0.0299 | 0.0258 |
| eixo | 5.0000 | 0.0145 | 0.0211 | 0.0206 |
| linha_base | 0.0500 | 0.0465 | 0.0218 | 0.0153 |
| ruido | 0.0500 | 0.0279 | 0.0323 | 0.0045 |

![MAE de n_top por intensidade, para cada tipo de perturbação.](figuras/4_10_robustez.png)
*MAE de n_top por intensidade, para cada tipo de perturbação.*

### Sinais mensuráveis (seção 4.11)

**O que foi feito:** o inverso foi treinado só com transmissão e/ou absorção/extinção, em versão bruta e normalizada (cada curva dividida pelo seu máximo), nos protocolos geometria nova, índice novo e combinado.

**Por que importa:** são os sinais mais fáceis de medir; a versão normalizada imita uma medida sem amplitude absoluta conhecida.

| representacao | modelo | combinado | geometria_nova | loo_nivel |
|---|---|---|---|---|
| esp_abs | SVR | 0.01098 | 0.00437 | 0.00831 |
| esp_abs_dT | GP | 0.00350 | 0.00077 | 0.00424 |
| esp_abs_dT | SVR | 0.01016 | 0.00407 | 0.00758 |
| esp_abs_dT_norm | GP | 0.00369 | 0.00154 | 0.00252 |
| esp_abs_dT_norm | SVR | 0.01689 | 0.00865 | 0.00996 |
| esp_abs_norm | SVR | 0.01623 | 0.00776 | 0.01013 |
| esp_dT | SVR | 0.01050 | 0.00626 | 0.00627 |
| esp_dT_norm | SVR | 0.02248 | 0.01192 | 0.01171 |
| esp_ext | SVR | 0.01002 | 0.00469 | 0.00704 |
| esp_ext_abs | SVR | 0.01019 | 0.00416 | 0.00755 |
| esp_ext_abs_norm | SVR | 0.01539 | 0.00763 | 0.00960 |
| esp_ext_dT | GP | 0.01208 | 0.00361 | 0.01216 |
| esp_ext_dT | SVR | 0.01039 | 0.00503 | 0.00700 |
| esp_ext_dT_norm | GP | 0.00302 | 0.00153 | 0.00157 |
| esp_ext_dT_norm | SVR | 0.01566 | 0.00718 | 0.00966 |
| esp_ext_norm | SVR | 0.01852 | 0.00949 | 0.01123 |



![MAE por representação e protocolo](figuras/4_11_sinais_mensuraveis.png)
*MAE por representação e protocolo*

## Etapa C — curvas sintéticas

### Fidelidade das curvas sintéticas (seção 5.2)

**O que foi feito:** o modelo direto adotado gera curvas para as geometrias de teste de cada divisão; compara-se com o FDTD.

**Por que importa:** as curvas sintéticas só são úteis se reproduzirem a física das curvas FDTD.

**O que o resultado mostra:**
- Reflexão dif.: R² = 0.9967, MAE = 0.00012
- Transmissão dif.: R² = 0.9986, MAE = 0.00026
- Absorção: R² = 0.9984, MAE = 0.00042
- Extinção: R² = 0.9987, MAE = 0.00084
- Espalhamento: R² = 0.9988, MAE = 0.00066

### Protocolos real→real, synth→real, real→synth e synth→synth (seção 5.3)

**O que foi feito:** o inverso foi treinado e testado em combinações de curvas FDTD ("real") e sintéticas, sempre com geometrias de treino e teste separadas.

**Por que importa:** o protocolo synth→real decide se curvas baratas podem treinar o sensor.

**O que o resultado mostra:**

| representacao | modelo | real_to_real | synth_to_real | real_to_synth | synth_to_synth |
|---|---|---|---|---|---|
| carac_v2 | ET | 0.01654 | 0.01850 | 0.01714 | 0.01876 |
| carac_v2 | SVR | 0.00930 | 0.01422 | 0.01245 | 0.01558 |
| esp_3 | ET | 0.01268 | 0.01535 | 0.01363 | 0.01557 |
| esp_3 | SVR | 0.00399 | 0.00790 | 0.00768 | 0.00904 |
| esp_5 | ET | 0.01003 | 0.01387 | 0.01170 | 0.01419 |
| esp_5 | SVR | 0.00318 | 0.00750 | 0.00671 | 0.00815 |
| esp_abs_dT | ET | 0.01392 | 0.01660 | 0.01484 | 0.01646 |
| esp_abs_dT | SVR | 0.00407 | 0.00902 | 0.00817 | 0.01019 |
| esp_abs_dT_norm | ET | 0.02488 | 0.02871 | 0.02359 | 0.02583 |
| esp_abs_dT_norm | SVR | 0.00865 | 0.02656 | 0.01828 | 0.02174 |
| esp_dT | ET | 0.01498 | 0.01506 | 0.01516 | 0.01485 |
| esp_dT | SVR | 0.00626 | 0.01593 | 0.01204 | 0.01453 |
| esp_dT_norm | ET | 0.02784 | 0.03069 | 0.02694 | 0.02659 |
| esp_dT_norm | SVR | 0.01192 | 0.03129 | 0.03315 | 0.02792 |
| esp_ext | ET | 0.01132 | 0.01304 | 0.01306 | 0.01347 |
| esp_ext | SVR | 0.00469 | 0.01315 | 0.00876 | 0.01002 |
| esp_ext_dT | ET | 0.01190 | 0.01371 | 0.01355 | 0.01390 |
| esp_ext_dT | SVR | 0.00503 | 0.01156 | 0.00888 | 0.00953 |
| esp_ext_dT_norm | ET | 0.02234 | 0.02760 | 0.02232 | 0.02419 |
| esp_ext_dT_norm | SVR | 0.00718 | 0.02158 | 0.01487 | 0.01824 |
| esp_ext_scat | ET | 0.01106 | 0.01339 | 0.01278 | 0.01371 |
| esp_ext_scat | SVR | 0.00422 | 0.01154 | 0.00901 | 0.00930 |

### Treino do inverso com poucas geometrias FDTD (seção 5.4)

**O que foi feito:** compara inversos treinados só com um subconjunto pequeno de geometrias FDTD, só com curvas sintéticas, e com os dois juntos.

**Por que importa:** mostra se completar uma base pequena com curvas sintéticas compensa a falta de simulações.

**O que o resultado mostra:**

| representacao | n_geometrias_FDTD | FDTD_n_mais_sinteticas | so_FDTD_n | so_sinteticas |
|---|---|---|---|---|
| esp_5 | 5.00000 | 0.01857 | 0.02293 | 0.02093 |
| esp_5 | 10.00000 | 0.00842 | 0.00920 | 0.00914 |
| esp_5 | 20.00000 | 0.00494 | 0.00451 | 0.00581 |
| esp_abs_dT | 5.00000 | 0.02053 | 0.02504 | 0.02035 |
| esp_abs_dT | 10.00000 | 0.00964 | 0.01202 | 0.01193 |
| esp_abs_dT | 20.00000 | 0.00604 | 0.00547 | 0.00625 |
| esp_abs_dT_norm | 5.00000 | 0.03882 | 0.03898 | 0.03895 |
| esp_abs_dT_norm | 10.00000 | 0.02054 | 0.02800 | 0.02749 |
| esp_abs_dT_norm | 20.00000 | 0.01056 | 0.01094 | 0.01793 |
| esp_ext_dT | 5.00000 | 0.02911 | 0.02632 | 0.03050 |
| esp_ext_dT | 10.00000 | 0.01662 | 0.01169 | 0.01671 |
| esp_ext_dT | 20.00000 | 0.00800 | 0.00620 | 0.00921 |

![MAE de n_top em função do número de geometrias FDTD disponíveis.](figuras/5_4_poucas_geometrias.png)
*MAE de n_top em função do número de geometrias FDTD disponíveis.*

## Vereditos das hipóteses

### H1 — um modelo direto treinado na base FDTD reproduz as curvas ópticas em geometrias fora do treino.

**Veredito desta rodada: sustentada**

- Critério: R² > 0,99 nos 4 sinais principais (modelo adotado)
- Evidência: dT=0.9986; abs=0.9984; ext=0.9987; scat=0.9988

### H2 — as curvas ópticas contêm informação suficiente para estimar n_top sem usar a geometria como entrada.

**Veredito desta rodada: sustentada**

- Critério: melhor espectro MAE < 0,005 e só geometria R² < 0,1
- Evidência: melhor espectro MAE=0.00134; só geometria R²=-0.186

### H3 — o modelo inverso estima valores de n_top ausentes do treino, isto é, interpola entre os níveis simulados.

**Veredito desta rodada: não sustentada**

- Critério: geometria e índice novos: espectros + SVR com MAE < 0,005
- Evidência: esp_5 SVR 0.00779; carac_v1 SVR 0.01434; carac_v1 ET 0.02232

### H4 — controles negativos (só geometria; alvo embaralhado) não reproduzem o desempenho do modelo principal.

**Veredito desta rodada: sustentada**

- Critério: alvo embaralhado e só geometria com R² < 0,1
- Evidência: embaralhado R² máx=0.002; só geometria R²=-0.186

> Lembrete de leitura: o passo entre níveis de n_top é 0,01. MAE abaixo desse valor indica que o modelo distingue níveis vizinhos; MAE ≈ 0,01 equivale a sempre errar para o nível vizinho; MAE ≈ 0,03 equivale a prever a média. O leave-one-out (índice novo) não é mais difícil que a geometria nova — a geometria aparece em outros níveis; o caso combinado (geometria **e** índice novos) é o mais difícil.

## Comparação com a execução de referência

Campanha **combustivel_p1_total**: os valores de referência do relatório técnico são da campanha de ar (n_top 1,00–1,10) e não se aplicam aqui.

## Arquivos desta rodada

- Pasta da rodada: `C:\Users\Manoel\Desktop\mestrado 2026\Projeto\Code\nanossensor_ml\resultados\combustivel_p1_total\p1_total_completo`
- Tabelas: `tabelas/` (37 arquivos CSV, mais LaTeX quando aplicável)
- Figuras: `figuras/` (15 arquivos PNG)
- Configuração: `configuracao.json`
- Registro da execução: `registro_execucao.json`