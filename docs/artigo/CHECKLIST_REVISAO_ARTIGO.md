# Checklist de revisão do artigo (PNFA)

Criado em 19/12/2026 a partir da conferência do artigo contra as rodadas oficiais
(`docs/resultados/completo_v1` = base do ar; `docs/resultados/p1_total_completo` = campanha + adensamento).

**Onde está o artigo:** repositório `ManoelEric1212/projeto-mestrado`, ramo `adiciona-artigo-formato`, pasta
`publication/paper_pnfa/` (template Elsevier CAS, `cas-sc`). Ainda não foi integrado ao `main` desse repositório.
As linhas abaixo se referem a esse ramo (commit `674e820`).

**Diagnóstico geral:** a base científica é sólida e quase todos os números conferem com as tabelas. Antes de submeter,
falta a parte de forma (inglês, TODOs, declarações) e alguns pontos que um revisor provavelmente levantaria (bloco A).

---

## A. Conteúdo científico (fazer antes de traduzir)

- [ ] **A0. Salto de amplitude em n = 1,46: explicar no artigo.** Achado em 19/12/2026 ao montar o pacote do Zenodo.
      **Decisão do autor: é físico** (o meio passa o índice do substrato). A base do Zenodo não muda: o README já descreve
      o efeito. Falta, no artigo: descrever o efeito em `sec:res-piloto`/`sec:res-calibrado`, explicar que o nível 1,44
      erra cerca de 2× os outros internos (≈ 2,4 pp contra 0,6–1,3 pp; `resultados_8.2.csv`, colunas `MAE_1.xx`) por
      ser vizinho do cruzamento, ajustar a frase "seguem lineares até 1,46" (a posição sim; a amplitude e a forma não) e
      considerar uma regra de projeto (substrato de índice maior que o da amostra). Detalhes do achado: De 1,36 a 1,44 a amplitude dos sinais muda cerca de 1–3% por passo. Em 1,46 ela salta
      (mediana das 27 geometrias, relativa a 1,44): extinção máx. +10%, cauda > 1000 nm +34%, espalhamento +12%,
      ΔT +10%, ΔR +14%. A absorção, que vinha **caindo** cerca de 3% por passo, **sobe** 7%. No piloto (v1, configuração
      independente) o mesmo salto já aparece em **1,45** (+12% nas partículas finas, +40% nas grandes).
      - Coincide com `n_top` passar o índice do substrato (SiO₂ Palik: 1,470 em 400 nm; 1,458 em 600 nm; 1,451 em
        1000 nm). A posição do pico segue quase linear (60×170: passos de ≈ 4,3 nm; 1,44 → 1,46: 5,2 nm).
      - Hipóteses: (a) física: o meio superior fica mais denso que o substrato e muda a irradiação para o substrato;
        (b) artefato: a fonte TFSF ou a normalização cruzando a interface quando `n_top > n_sub`.
      - Teste barato sugerido (≈ 0,03 FC por simulação): 60×170 nm em n = 1,445; 1,450; 1,455; 1,47; 1,50. Salto
        abrupto em n ≈ n_sub(λ) com recuperação suave → física a explicar; descontinuidade sem relação com n_sub → artefato.
        Conferir também os avisos do Tidy3D nos logs das simulações em 1,46.
      - Efeito nos resultados: 1,46 não entra nas métricas de concentração, mas **entra no treino** e é vizinho de
        1,44 no protocolo do sensor calibrado. Se for artefato, rodar de novo a 8.2/5.6/5.7 sem 1,46 (ou com 1,46 corrigido).
      - Se for físico, é um resultado interessante para o artigo (limite superior da faixa útil ≈ índice do substrato).

- [ ] **A1. Comparar com a calibração clássica (pico × índice) no sensor calibrado.** É o ponto mais provável de
      crítica: "se a partícula é conhecida, por que usar ML?".
      - Os dados já existem na campanha: `p1_total_completo/tabelas/resultados_4.8.csv`. Nos níveis internos, a
        calibração linear por geometria dá **0,0056 RIU** (pico parabólico) e **0,0049** (lorentziano); o SVR com os
        cinco espectros dá **0,0014 RIU** (`esp_5_sem_nivel_1.36`). Isso é favorável ao ML (≈ 4×).
      - Falta: converter para pp de etanol no **mesmo protocolo da seção 8.2** e verificar por região (a média da
        calibração pode estar inflada pelas partículas baixas, com competição de bandas). Fazer uma linha nova na
        Tab. `tab:res-concentracao` ou um parágrafo em `sec:res-calibrado`.
      - Atenção: no piloto, a reta ajustada estimou 1,41 com erro de ≈ 0,001 RIU (≈ 1,1 pp) nas partículas finas, um
        valor comparável ao do SVR. Explicar a diferença (o piloto tem 7 níveis densos e só partículas "boas").
      - Reforçar no texto que o ganho principal do ML é **dispensar o conhecimento da geometria** (dimensões novas).
- [ ] **A2. Corrigir a afirmação sobre as geometrias sintéticas** — `sections/02_metodos.tex:132` ("de modo que nunca
      coincidem com uma geometria de teste"). Na grade adensada, ao deixar de fora **65×105** ou **65×115**, a função
      `geometrias_intermediarias` ([etapa_c.py:134](../../src/nanossensor/etapa_c.py#L134)) gera uma curva
      sintética exatamente na geometria de teste. Não há vazamento de dados FDTD, porque o modelo direto não viu
      essa geometria. Escolher uma saída:
      - (a) só texto: dizer que, na região adensada, a geometria sintética pode coincidir com a de teste, gerada por
        um modelo direto que não a viu; e ligar isso ao aumento do erro em 65×105 (0,8 → 2,6 pp) e 65×115
        (1,5 → 2,2 pp), em `sections/03_resultados.tex` §`sec:res-aumento`;
      - (b) corrigir o código (excluir explicitamente as geometrias de teste e as da grade completa) e rodar de novo
        as seções 5.6 e 5.7 (`config/combustivel_p1_..._completo.yaml`). Isso muda as Tabs. `tab:res-aumento`, o mapa
        e os números "29%", "0,94/1,07/1,50" e "2,16/2,30/2,74" (resumo, destaques e conclusão).
- [ ] **A3. Ruído na campanha.** Os erros de concentração (1,4 pp etc.) são de espectros limpos, e a robustez só foi
      testada na base do ar. Um teste simples na campanha (SVR, ruído de 0,5–2% e escala de amplitude) fortaleceria
      muito o artigo. Se não fizer, declarar explicitamente em `sec:limitacoes`.
- [ ] **A4. Equilibrar mediana × média.** Os destaques (`sections/destaques.tex:4`) e a Tab. de literatura
      (`04_discussao.tex:22`) citam só a mediana de 0,9 pp. Incluir a média (2,2 pp) e o pior caso (≈ 16 pp, 50×100)
      ou dizer "no interior da região coberta". O texto de resultados já faz isso; os destaques e o resumo não.
- [ ] **A5. Discutir a H3 na campanha.** O veredito automático da rodada saiu "não sustentada" no caso combinado
      (SVR 0,0078 RIU ≈ 3,6 pp). O artigo apresenta 3,63 pp sem comentar. Uma frase explicando que, com 27 geometrias e
      passo 0,02, o caso combinado é o limite do método.

## B. Números a corrigir

- [ ] **B1. Tab. `tab:res-temperatura`, coluna de 2 °C** (`sections/03_resultados.tex:165-167`). Valores corretos de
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
- [ ] **B3. Convergência** (`02_metodos.tex:59`): "(0,2 nm em ΔR)". O valor medido é 0,12 nm → escrever "≈ 0,1 nm".
- [ ] **B4. Referência compartilhada** (`02_metodos.tex:35`): "uma única simulação de referência por índice é
      compartilhada por todas as geometrias". A parte 1 e o adensamento têm referências próprias (o mesmo envelope
      80×170). Escrever "por índice, em cada lote de simulações".

## C. Pendências de forma (já listadas no README do artigo)

- [ ] C1. Autores: ORCID (`main.tex:37`), e-mail institucional (`:39`), cidade/campus (`:52`, Sobral?),
      departamento de cada autor e ordem dos autores (confirmar com os orientadores).
- [ ] C2. **Disponibilidade de dados** (`main.tex:83`): DOI do Zenodo. Ver `publicacao/zenodo/COMO_PUBLICAR.md`, passo 11.
- [ ] C3. Declaração de uso de IA generativa (`main.tex:89`). Texto padrão da Elsevier: *"During the preparation of
      this work the author(s) used [ferramenta] in order to [motivo]. After using this tool/service, the author(s)
      reviewed and edited the content as needed and take(s) full responsibility for the content of the publication."*
- [ ] C4. Financiamento (`main.tex:92`): agência e número do processo (também no `README_dataset.md` e no Zenodo).
- [ ] C5. Tabela de literatura: conferir a temperatura em Rodríguez (2014) (`04_discussao.tex:19`) e a faixa espectral
      de Rahad (2023) (`:21`). PDFs/fichamentos em `docs/referencias/`.
- [ ] C6. Figuras 1–7 em inglês, geradas a partir do `nanossensor_ml` (ver os `\todo` em cada legenda). Incluir as
      sugestões das legendas: painel SVR previsto × verdadeiro (Fig. 2), ET ao lado do SVR (Fig. 3), espectros de uma
      partícula fina 1,36–1,46 (Fig. 4), ordem calibrado → dimensões → ambos + MAE × ΔT (Fig. 5), escala limitada e
      pior caso anotado (Fig. 6).
- [ ] C7. Figura de cobertura raio × altura das 27 geometrias (`02_metodos.tex:68`, pode ir ao suplementar;
      `p1_total_completo/figuras/1_3_cobertura.png`).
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
- [ ] D2. Publicar a base no Zenodo (ou ao menos reservar o DOI) — `publicacao/zenodo/COMO_PUBLICAR.md`.
- [ ] D3. Compilar sem avisos (referências indefinidas, `\todo` restantes: `grep -n todo sections/*.tex main.tex`).
- [ ] D4. Carta de apresentação (*cover letter*) e sugestão de revisores (a PNFA pede).

---

### O que já foi conferido e está correto (não precisa refazer)
Base do ar: R² da MLP, curva de aprendizado, Ridge, Tab. do inverso (SVR 0,0012; GP 0,00012; picos 0,010; controle
0,027), índice ausente (GP, SVR e ET com as frações), caso combinado (0,0015), robustez (GP 0,012–0,019; cobertura
81% → 21%; SVR com 5% de ruído 0,0033) e poucas geometrias (0,0114 → 0,0074). Campanha: modelo direto
(0,9984–0,9988; ΔR 0,9967), Tab. de concentração, aumento sintético (29%), medianas e médias, valores do mapa.
Métodos: Tab. de configuração v2, convergência, TFSF (3,5×10⁻¹²), Nita (a, b, c, d), piloto (S, R², FWHM, erro em
1,41), Tidy3D 2.11.1, faixas de raio e altura.
