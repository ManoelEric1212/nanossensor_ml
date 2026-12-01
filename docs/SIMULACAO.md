# Simulações no Tidy3D pelo projeto

As simulações rodam na nuvem da Flexcompute, a partir do **seu** computador (ou do Colab). O projeto monta, envia,
acompanha e baixa as simulações; a chave da API fica só na sua máquina.

## 1. Instalar e configurar a chave (uma vez)
```bash
pip install -e ".[simulacao]"          # instala tidy3d==2.11.1, a mesma versão da base atual
```
Escolha **uma** forma de informar a chave (gere-a no painel do Tidy3D):
* **Arquivo `.env`** na raiz do projeto (já está no `.gitignore`):
  ```
  SIMCLOUD_APIKEY=sua_chave
  ```
* **Configuração do Tidy3D:** `tidy3d configure --apikey=sua_chave`
* **Variável de ambiente** na sessão: `export SIMCLOUD_APIKEY=...` (Linux/macOS) ou `set SIMCLOUD_APIKEY=...` (Windows).

Teste: `nanossensor simular verificar-acesso`

> Nunca escreva a chave em notebooks ou scripts versionados. Se uma chave já esteve em um notebook, gere outra no painel e invalide a antiga.

## 2. Fluxo de uma campanha
```bash
nanossensor simular preparar --tarefas docs/piloto/piloto_tarefas.csv --campanha piloto   # monta e valida, sem custo
nanossensor simular enviar   --campanha piloto      # envia, mostra o custo estimado e pede confirmação
nanossensor simular status   --campanha piloto      # acompanha (pode fechar o terminal; roda na nuvem)
nanossensor simular baixar   --campanha piloto      # baixa, extrai fluxos e gera dados/dataset_long_piloto.csv
```
* `enviar --max-creditos 2` não inicia se a estimativa passar de 2 FlexCredits; `--sim` dispensa a confirmação.
* Se você recusar a confirmação, as tarefas ficam enviadas e paradas; `nanossensor simular iniciar --campanha piloto` as inicia depois.
* `baixar` pode ser repetido: só processa o que é novo. `--copiar-para "<pasta do Drive>"` copia a base gerada.
* Tarefas com erro: `nanossensor simular reenviar --campanha piloto` e depois `enviar` de novo.
* Verificação numérica: o mesmo fluxo com `--tarefas docs/piloto/verificacao_tarefas.csv --campanha verificacao`.

## 3. O que fica onde
| Item | Local | Git |
|---|---|---|
| Chave da API | `.env` / `~/.tidy3d` | **nunca** |
| Lista de tarefas | `docs/piloto/*.csv` | sim |
| Manifesto (estado e IDs na nuvem) | `simulacoes/<campanha>/manifesto.csv` | sim |
| Simulações montadas, jobs | `simulacoes/<campanha>/sims/`, `jobs/` | não |
| Resultados brutos (`.hdf5`) | `simulacoes/<campanha>/hdf5/` | não (grandes) |
| Fluxos por simulação e base longa | `simulacoes/<campanha>/csv/`, `dados/dataset_long_<campanha>.csv` | não |

## 4. Configuração física (igual à base atual)
Reproduz o notebook `Mestrado_Varredura` (05/06/2026): Au Rakić Lorentz–Drude 1998; SiO₂ Palik sem perdas; domínio
750 nm + PML 150 nm; 400 nm acima e 250 nm de substrato; TFSF gaussiana em −z, polarização x; caixas fixas
(TFSF 600×600×650 nm em z = 175; espalhamento 700×700×750 em z = 175; absorção 450×450×500 em z = 150);
reflexão em z = 330 nm e transmissão em z = −200 nm; malha 5 nm em x/y, automática em z (≥ 25 passos/λ);
run_time = 20/Δf; shutoff 1e-7. Diferenças em relação à base: número de frequências da tarefa (200 no piloto) e
ausência dos monitores de campo e de permissividade (não alteram os fluxos; só reduzem custo e tamanho dos arquivos).
Os parâmetros estão em `ESPEC_BASE`, em `src/nanossensor/simulacao.py`.

## 5. Versões da configuração
* **v1** (`montar_simulacao`, padrão): idêntica à base do ar e ao piloto. A verificação mostrou que não está convergida
  (ver `docs/verificacao/RESULTADO_V1.md`).
* **v2** (`montar_simulacao_v2`): caixas pela partícula com margem até a PML (`ESPEC_V2`), refino local da malha
  (`dl_particula_nm`, padrão 2 nm) e ΔR/ΔT pelas faces da caixa de espalhamento. Na v2 cada background é da mesma
  geometria e configuração da simulação completa (a grade depende da partícula).
* A versão é escolhida por tarefa (coluna `versao_config`; colunas `dl_particula_nm` e `margem_pml_nm` para a v2).
* Teste de convergência da v2: `nanossensor planejar-convergencia`, simular com `--campanha convergencia_v2`,
  depois `nanossensor analisar-convergencia`.
