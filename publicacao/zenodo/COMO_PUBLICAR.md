# Como publicar a base no Zenodo (com DOI)

Tudo o que é preciso está nesta pasta. Os dados não vão para o git: o pacote é montado a partir de `dados/` e `simulacoes/`.

| Arquivo | Para quê |
|---|---|
| `montar_pacote.py` | Monta o pacote em `saida/` (pasta + .zip). |
| `README_dataset.md` | Vira o `README.md` do pacote (em inglês: o público é internacional). |
| `dicionario_colunas.csv` | Descrição e unidade de cada coluna. |
| `metadados_zenodo.json` | Texto pronto para o formulário do Zenodo (título, descrição, palavras-chave, licença). |
| `CITATION.cff` | Como citar (o GitHub e o Zenodo leem este formato). |
| `LICENSE_dados.txt` | Licença CC BY 4.0. |

## O pacote (versão 1.0.0, ≈ 9 MB)

Unidades: **simulação** = uma geometria num índice; **linha** = uma simulação num comprimento de onda (formato longo);
os **5 sinais são colunas**. Total: 1.254 simulações = 114.600 linhas = 573.000 valores de sinal. As simulações de
referência (background) não contam como simulações: os fluxos delas estão nas colunas `raw_*_bg` de cada linha.

```
au_nanocylinder_fdtd_v1.0.0/
  README.md, LICENSE.txt, CITATION.cff, CHECKSUMS.sha256
  data/simulations_index.csv       1 linha por simulação (1.254): arquivo, config., lote, geometria, n, pico
  data/v2_fuel_campaign.csv        297 sim. × 200 λ = 59.400 linhas; 27 geometrias × 11 índices, n 1,36–1,46 passo 0,01 (v2, verificada)
  data/v2_convergence_test.csv     7 sim. × 200 λ = 1.400 linhas (malha, margem, ponte com a base do ar)
  data/v1_air_campaign.csv         908 sim. × 50 λ = 45.400 linhas (891 de modelagem); n 1,00–1,10 (v1)
  data/v1_pilot_fuel_range.csv     36 sim. × 200 λ = 7.200 linhas; 4 geometrias (v1)
  data/v1_convergence_test.csv     6 sim. × 200 λ = 1.200 linhas (v1)
  data/column_dictionary.csv
  examples/quickstart.py           exemplo que roda: carregar, matriz de espectros, divisão por geometria, pico, figura
  simulation_definitions/<lote>/   JSON do Tidy3D por tarefa + manifest.csv (sem task_id nem custos)
```

Não entram: os `.hdf5` (os fluxos já estão nos CSV), o teste de fumaça e os resultados de ML. Os caminhos do Colab e do
Drive (`case_dir`, `metrics_path`) são removidos.

## Passo a passo

1. **Converse com os orientadores** sobre a ordem dos autores do *dataset*, e o vínculo com a UFC. (Sem financiamento: não há `grants`.)
2. **Preencha os TODO**: ORCID em `CITATION.cff` e `metadados_zenodo.json` (o do autor já está; faltam os dos orientadores, se tiverem).
3. **Monte o pacote** (na raiz do projeto):
   ```
   python publicacao/zenodo/montar_pacote.py
   ```
   O script confere a integridade (nº de simulações, σ_ext = σ_scat + σ_abs, sem NaN) e para se algo não bater.
4. **Crie a conta** em https://zenodo.org (entre com o ORCID ou o GitHub).
5. **New upload** → envie o `.zip` de `publicacao/zenodo/saida/` e, soltos, o `README.md` e o
   `data/simulations_index.csv` da pasta montada (o Zenodo mostra a pré-visualização deles na página do registro).
6. Em *Digital Object Identifier*, clique em **"Get a DOI now!"** (reserva o DOI antes de publicar).
7. Preencha o formulário com `metadados_zenodo.json`. *Resource type*: Dataset. Licença: CC BY 4.0.
8. **Acesso:** se quiser esperar o artigo, escolha *Restricted* ou *Embargoed* até a aceitação. O DOI já pode ir no
   manuscrito. Para dar mais visibilidade, publique aberto logo.
9. **Antes de publicar:** escreva o DOI reservado em `CITATION.cff` e no `README_dataset.md`, monte de novo (passo 3) e
   substitua os arquivos no rascunho do Zenodo. Depois de publicado, não dá para alterar os arquivos, só criar uma nova versão.
10. **Publish.**
11. No artigo (`main.tex`, seção *Disponibilidade de dados e código*), troque o TODO por:
    > The FDTD dataset is openly available at Zenodo, https://doi.org/10.5281/zenodo.XXXXXXX, under CC BY 4.0.
    > The code is available from the corresponding author upon reasonable request.
12. (Opcional, no futuro) **DOI para o código:** a decisão atual é não divulgar o repositório do código. Se um dia
    ele for aberto, dá para ligá-lo no Zenodo e criar uma *release* no GitHub (cada release ganha um DOI) e então
    acrescentar o link como *related identifier* numa nova versão dos metadados.

## Novas versões

Se houver novas simulações, atualize as listas `BASES`/`LOTES` em `montar_pacote.py` e rode com
`--versao 1.1.0`. No Zenodo, use **New version** no registro existente. O DOI "conceitual" (todas as versões) continua o mesmo.

## Data paper (opcional)

Uma publicação só da base é possível na *Data in Brief* (Elsevier, acesso aberto com taxa de publicação; confira o valor
atual). Ela aceita submissão ligada ao artigo principal e exige o depósito num repositório como o Zenodo. O
`README_dataset.md` já cobre boa parte do conteúdo exigido (*Specifications table*, *Experimental design*, *Data description*).
