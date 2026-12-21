# Checklist de revisão do artigo (PNFA)

Criado em 19/12/2026 a partir da conferência do artigo contra as rodadas oficiais.
**Atualizado em 21/12/2026** com a campanha completa (297 simulações, passo 0,01): rodada oficial da campanha passou a
ser `docs/resultados/completa_completo` (antes `p1_total_completo`); base do ar continua `docs/resultados/completo_v1`.

**Onde está o artigo:** repositório `ManoelEric1212/projeto-mestrado`, pasta `publication/paper_pnfa/` (template
Elsevier CAS, `cas-sc`). Versão atualizada no ramo `atualiza-campanha-completa` (commit `2c6be57`, a partir de
`adiciona-artigo-formato`/`674e820`), que também atualiza a dissertação. Nenhum dos dois foi integrado ao `main`.
Os números de linha abaixo eram do `674e820` e podem ter mudado.

**Diagnóstico geral:** a base científica é sólida e quase todos os números conferem com as tabelas. Antes de submeter,
falta a parte de forma (inglês, TODOs, declarações) e alguns pontos que um revisor provavelmente levantaria (bloco A).

---

## A. Conteúdo científico (fazer antes de traduzir)

- [x] **A0. Cruzamento do índice do substrato (físico).** Feito em 21/12/2026: com passo 0,01 o salto de amplitude
      fica todo entre 1,44 e 1,45 (mediana: extinção +10%, espalhamento +12%, absorção +8%, cauda > 1000 nm +34%;
      fora disso < 2% por 0,01; não é efeito de lote). Descrito em `sec:res-calibrado` (artigo) e na seção da campanha
      (dissertação), com o erro por nível: 1,36, 1,44 e 1,46 ≈ 0,0016 RIU contra 0,0005–0,0009 nos demais; limitação
      reescrita; destaque ajustado ("a ressonância desloca-se linearmente até 1,46").
      - [ ] Opcional: regra de projeto (substrato de índice maior que o da amostra) e o teste fino em 1,445–1,50.
- [ ] **A1. Comparar com a calibração clássica (pico × índice) no sensor calibrado.** É o ponto mais provável de
      crítica: "se a partícula é conhecida, por que usar ML?".
      - Os dados já existem na campanha: `completa_completo/tabelas/resultados_4.8.csv`. Nos níveis internos, a
        calibração linear por geometria dá **0,0064 RIU** (pico parabólico) e **0,0059** (lorentziano); o SVR com os
        cinco espectros dá **0,00084 RIU** (`esp_5_sem_nivel_1.36`). Isso é favorável ao ML (≈ 7×).
      - Falta: converter para pp de etanol no **mesmo protocolo da seção 8.2** e verificar por região (a média da
        calibração pode estar inflada pelas partículas baixas, com competição de bandas). Fazer uma linha nova na
        Tab. `tab:res-concentracao` ou um parágrafo em `sec:res-calibrado`.
      - Atenção: no piloto, a reta ajustada estimou 1,41 com erro de ≈ 0,001 RIU (≈ 1,1 pp) nas partículas finas, um
        valor comparável ao do SVR. Explicar a diferença (o piloto tem 7 níveis densos e só partículas "boas").
      - Reforçar no texto que o ganho principal do ML é **dispensar o conhecimento da geometria** (dimensões novas).
- [x] **A2. Geometrias sintéticas que coincidem com a de teste.** Feito (opção a, só texto) no artigo
      (`02_metodos`, `sec:res-aumento`) e na dissertação (metodologia): na região adensada (grade de 5 nm), 65×105 e
      65×115 podem coincidir com a de teste, com curva gerada por um modelo direto que não as viu. Números novos:
      65×105 0,4 → 1,4 pp; 65×115 1,7 → 2,2 pp. A opção (b), corrigir `geometrias_intermediarias`
      ([etapa_c.py:134](../../src/nanossensor/etapa_c.py#L134)) e rodar 5.6/5.7 de novo, continua possível.
- [ ] **A3. Ruído na campanha.** Os erros de concentração (0,9 pp etc.) são de espectros limpos, e a robustez só foi
      testada na base do ar. Um teste simples na campanha (SVR, ruído de 0,5–2% e escala de amplitude) fortaleceria
      muito o artigo. Se não fizer, declarar explicitamente em `sec:limitacoes`.
- [x] **A4. Mediana × média.** Destaques, resumo e tabela de literatura agora dizem "no interior da região coberta"
      (mediana 0,7 pp); o resumo traz também a média (2,1 pp). O pior caso (≈ 16 pp, 50×100) está nos resultados.
- [ ] **A5. H3 na campanha.** Com a grade completa, o veredito automático passou a "sustentada (modelos contínuos)":
      caso combinado SVR esp_5 0,0033 RIU (3,33 pp). Falta só uma frase no artigo sobre o caso combinado ser o mais
      difícil (3,3 pp contra 0,9 pp do calibrado).

## B. Números a corrigir

- [x] **B1. Tab. `tab:res-temperatura`, coluna de 2 °C** — resolvido: a tabela foi regerada da rodada nova. (`sections/03_resultados.tex:165-167`). Valores corretos de
      `p1_total_completo/tabelas/8_2_concentracao_etanol.csv`:
      | Entrada | Está | Correto |
      |---|---|---|
      | Extinção + absorção, normalizados | 1,89 | **1,83** |
      | Extinção + ΔT | 2,01 | **2,04** |
      | Extinção + absorção | 2,15 | **2,17** |
- [ ] **B2. Tab. `tab:res-continuo`** (`03_resultados.tex:62` e `:64`): a linha "Descritores das curvas" usa a v2 com
      SVR (0,00139; 3,7%) e a v1 com Extra Trees (0,00859; 58,5%). Uniformizar:
      - só v1: SVR **0,00196 / 7,1%** e ET 0,00859 / 58,5%;
      - ou só v2: SVR 0,00139 / 3,7% e ET **0,00579 / 38,5%**.
      Ajustar o texto da linha 76 ("de 44% a 58%") se mudar.
- [x] **B3. Convergência** (feito) (`02_metodos.tex:59`): "(0,2 nm em ΔR)". O valor medido é 0,12 nm → escrever "≈ 0,1 nm".
- [x] **B4. Referência compartilhada** (feito: "em cada parte da campanha") (`02_metodos.tex:35`): "uma única simulação de referência por índice é
      compartilhada por todas as geometrias". A parte 1 e o adensamento têm referências próprias (o mesmo envelope
      80×170). Escrever "por índice, em cada lote de simulações".

## C. Pendências de forma (já listadas no README do artigo)

- [ ] C1. Autores: ORCID (`main.tex:37`), e-mail institucional (`:39`), cidade/campus (`:52`, Sobral?),
      departamento de cada autor e ordem dos autores (confirmar com os orientadores).
- [x] C2. **Disponibilidade de dados** — feito: DOI 10.5281/zenodo.25503437 (entrada `oliveira2026dataset`); código "mediante solicitação" (sem link do GitHub). (`main.tex:83`): DOI do Zenodo. Ver `publicacao/zenodo/COMO_PUBLICAR.md`, passo 11.
- [ ] C3. Declaração de uso de IA generativa (`main.tex:89`). Texto padrão da Elsevier: *"During the preparation of
      this work the author(s) used [ferramenta] in order to [motivo]. After using this tool/service, the author(s)
      reviewed and edited the content as needed and take(s) full responsibility for the content of the publication."*
- [x] C4. Financiamento: não houve; seção "Financiamento" declara isso.
- [ ] C5. Tabela de literatura: conferir a temperatura em Rodríguez (2014) (`04_discussao.tex:19`) e a faixa espectral
      de Rahad (2023) (`:21`). PDFs/fichamentos em `docs/referencias/`.
- [ ] C6. Figuras 1–7 em inglês, geradas a partir do `nanossensor_ml` (ver os `\todo` em cada legenda). Incluir as
      sugestões das legendas: painel SVR previsto × verdadeiro (Fig. 2), ET ao lado do SVR (Fig. 3), espectros de uma
      partícula fina 1,36–1,46 (Fig. 4), ordem calibrado → dimensões → ambos + MAE × ΔT (Fig. 5), escala limitada e
      pior caso anotado (Fig. 6).
- [ ] C7. Figura de cobertura raio × altura das 27 geometrias (`02_metodos.tex:68`, pode ir ao suplementar;
      `completa_completo/figuras/1_3_cobertura.png`).
- [ ] C8. Material Suplementar: configuração v1, base do ar completa, hiperparâmetros, tabela por nanocilindro
      (`5_7_mapa_por_geometria.csv`), robustez (`completo_v1/tabelas/4_12_*`).
- [ ] C9. Revisar com os orientadores as interpretações físicas (estreitamento das bandas; separação dimensões × índice).
- [ ] C10. Reescrever o resumo (`main.tex:62`) depois de A1–A5 e B1–B4.
- [ ] C11. Tradução para o inglês: `babel` e `cleveref` → `english`, `siunitx` → separador `.`, vírgulas decimais
      → pontos no texto e nas tabelas.
- [ ] C12. Destaques: 3 a 5 itens com no máximo 85 caracteres cada (conferir depois da tradução).
- [ ] C13. Decidir qual manuscrito é a versão de referência: o do template (`projeto-mestrado`, ramo do artigo) ou o
      `docs/artigo/artigo.tex` deste repositório (formato próprio, mais curto). Recomendo manter só o do template.

## D. Antes de submeter

- [ ] D1. Integrar o ramo `adiciona-artigo-formato` ao `main` do `projeto-mestrado` (PR).
- [ ] D2. Publicar a base no Zenodo — DOI já reservado (10.5281/zenodo.25503437); falta o autor clicar em *Publish* — `publicacao/zenodo/COMO_PUBLICAR.md`.
- [ ] D3. Compilar sem avisos (referências indefinidas, `\todo` restantes: `grep -n todo sections/*.tex main.tex`).
- [ ] D4. Carta de apresentação (*cover letter*) e sugestão de revisores (a PNFA pede).

---

### O que já foi conferido e está correto (não precisa refazer)
Base do ar: R² da MLP, curva de aprendizado, Ridge, Tab. do inverso (SVR 0,0012; GP 0,00012; picos 0,010; controle
0,027), índice ausente (GP, SVR e ET com as frações), caso combinado (0,0015), robustez (GP 0,012–0,019; cobertura
81% → 21%; SVR com 5% de ruído 0,0033) e poucas geometrias (0,0114 → 0,0074). Campanha (refeita em 21/12/2026 com
`completa_completo`, extraída por script e conferida contra a rodada antiga): modelo direto (0,9986–0,9990; ΔR 0,9975),
Tabs. de concentração, temperatura e aumento (até 28%), medianas e médias, valores do mapa, erro de pico (4,1 nm),
sensibilidade (204 nm/RIU). Métodos: Tab. de configuração v2, convergência, TFSF (4,5×10⁻¹² em 297 simulações), Nita (a, b, c, d), piloto (S, R², FWHM, erro em
1,41), Tidy3D 2.11.1, faixas de raio e altura.
