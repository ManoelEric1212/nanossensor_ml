# Relatório da rodada `rapido_20261128_1333`

*Gerado automaticamente em 28/11/2026 13:34 — modo **rapido**, 2 divisões por geometria, tempo total 0.5 min.*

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

### Sinais mensuráveis (seção 4.11)

**O que foi feito:** o inverso foi treinado só com transmissão e/ou absorção/extinção, em versão bruta e normalizada (cada curva dividida pelo seu máximo), nos protocolos geometria nova, índice novo e combinado.

**Por que importa:** são os sinais mais fáceis de medir; a versão normalizada imita uma medida sem amplitude absoluta conhecida.

| representacao | modelo | combinado | geometria_nova | loo_nivel |
|---|---|---|---|---|
| esp_abs | SVR | 0.00191 | 0.00177 | 0.00072 |
| esp_abs_dT | SVR | 0.00181 | 0.00176 | 0.00070 |
| esp_abs_dT_norm | SVR | 0.00142 | 0.00136 | 0.00078 |
| esp_abs_norm | SVR | 0.00183 | 0.00173 | 0.00078 |
| esp_dT | SVR | 0.00210 | 0.00190 | 0.00162 |
| esp_dT_norm | SVR | 0.00277 | 0.00260 | 0.00107 |
| esp_ext | SVR | 0.00179 | 0.00164 | 0.00111 |
| esp_ext_dT | SVR | 0.00155 | 0.00145 | 0.00101 |
| esp_ext_dT_norm | SVR | 0.00168 | 0.00158 | 0.00072 |
| esp_ext_norm | SVR | 0.00215 | 0.00207 | 0.00077 |



![MAE por representação e protocolo](figuras/4_11_sinais_mensuraveis.png)
*MAE por representação e protocolo*

## Vereditos das hipóteses

Nenhuma hipótese pôde ser avaliada nesta rodada: as seções necessárias (3.2, 4.3, 4.5 e/ou 4.9) não foram executadas.

## Arquivos desta rodada

- Pasta da rodada: `C:\Users\Manoel\Desktop\mestrado 2026\Projeto\Code\nanossensor_ml\resultados\rapido_20261128_1333`
- Tabelas: `tabelas/` (7 arquivos CSV, mais LaTeX quando aplicável)
- Figuras: `figuras/` (5 arquivos PNG)
- Configuração: `configuracao.json`
- Registro da execução: `registro_execucao.json`