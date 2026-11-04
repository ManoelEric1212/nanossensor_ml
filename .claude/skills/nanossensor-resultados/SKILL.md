---
name: nanossensor-resultados
description: Como consolidar, interpretar e apresentar resultados do projeto de nanossensores plasmônicos (tabelas, figuras, vereditos das hipóteses, textos para slides, relatório e dissertação). Use sempre que a tarefa envolver resumir uma rodada, comparar rodadas, gerar tabelas LaTeX, figuras em português ou explicar números aos orientadores.
---

# Resultados

## Leitura dos números
- MAE em `n_top`: comparar sempre com o passo entre níveis (0,01). Abaixo de 0,01 o modelo distingue níveis vizinhos; 0,01 equivale a errar sempre para o vizinho; ≈0,03 equivale a prever a média.
- No leave-one-out, 1,00 e 1,10 são extrapolação: reportar também `MAE_internos`.
- LOO não é "mais difícil" que geometria nova: no LOO a geometria aparece em outros níveis. O caso mais difícil é o combinado.
- R² ponto a ponto alto não garante pico no lugar certo: reportar também o erro na posição do pico.

## Vereditos (critérios)
- H1: R² > 0,99 nos 4 sinais principais com o modelo adotado.
- H2: melhor espectro com MAE < 0,005 e controle só geometria com R² < 0,1.
- H3: no protocolo combinado, modelos contínuos (SVR) abaixo de 0,005; comparar com árvores.
- H4: alvo embaralhado e só geometria com R² < 0,1.

## Saídas
- Tabelas: CSV por seção + tabela-mestra + LaTeX (booktabs).
- Figuras: PNG 200 dpi, rótulos em português, sem nomes de código, linha de referência em 0,01 quando o eixo for MAE de n_top.
- Sempre indicar o modo da rodada (rápido ou completo) e o número de divisões ao lado dos números.

## Estilo de texto
Português do Brasil, frases diretas, uma ideia por parágrafo; sempre dizer "o que foi feito", "por que importa" e "o que o resultado mostra".
