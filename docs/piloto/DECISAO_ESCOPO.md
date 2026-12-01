# Decisão de escopo: partículas com ressonância no visível

**Decisão (autor, com base no piloto):** a campanha na faixa dos combustíveis usa apenas geometrias cuja ressonância de
extinção fica no visível (≤ 750 nm) em toda a faixa n_top = 1,36–1,46. Partículas grandes ficam fora.

## Evidências do piloto (`docs/piloto/analise/`)
Partículas altas e finas (50 × 170 e 60 × 170 nm):
* pico de extinção de 621 → 645 nm e de 636 → 659 nm entre n = 1,36 e 1,46, cerca de 2,3 nm por 0,01 de índice, sem saltos;
* resposta linear (R² = 0,999) mesmo acima do índice do substrato (≈ 1,45);
* banda **mais estreita** que no ar (FWHM 174–187 nm e 147–174 nm, contra 255–290 nm no ar);
* a reta ajustada estima o índice fora da grade (1,41) com erro de 0,001.

Partículas grandes (140 × 130 e 140 × 100 nm):
* a ressonância principal vai para o infravermelho próximo: 1129–1163 nm (140 × 100) entre 1,36 e 1,44, encostando na borda
  da janela simulada (1200 nm) em n ≥ 1,45;
* na 140 × 130, a análise passou a seguir outra banda (de 1021 nm em n = 1,10 para 725–754 nm), porque a banda principal
  ficou larga e perto da borda: o acompanhamento do pico fica ambíguo justamente na faixa de interesse;
* a banda de absorção dominante fica abaixo de 400 nm.

## Justificativa
1. **Instrumentação:** ressonâncias no visível são medidas com espectrômetros de silício comuns; acima de ~1100 nm seriam
   necessários espectrômetros de InGaAs, bem mais caros. Para um sensor de controle de qualidade de combustível, o custo
   do instrumento é parte da viabilidade.
2. **Sinal inequívoco:** no visível, o pico acompanhado é sempre a mesma banda; nas partículas grandes há competição entre
   bandas e saída da janela.
3. **Desempenho físico:** as partículas do escopo mantêm sensibilidade (81–95% da faixa do ar), linearidade e bandas mais
   estreitas na faixa dos combustíveis.

## Custo da escolha
As partículas grandes têm maior sensibilidade (≈ 430 nm/RIU na 140 × 100, entre 1,36 e 1,44). Com o escopo do visível,
a resolução por posição de pico fica em ≈ 2,3 pontos percentuais de etanol para Δλ = 0,5 nm e ≈ 1,4 para Δλ = 0,3 nm
(S ≈ 235 nm/RIU). A resolução do método completo (espectro inteiro + aprendizado de máquina) será medida na campanha.

## Critério operacional
Pico de extinção previsto em n = 1,46, a + S·1,46 (a e S da base do ar), ≤ 750 nm; geometria linear (R² ≥ 0,99) e sem
troca de modo na base do ar. No piloto, a previsão foi conservadora (654 previsto × 645 real; 679 × 659).
