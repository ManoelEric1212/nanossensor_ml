# Dados necessários do Google Drive

O projeto precisa de **um único arquivo**:

| Arquivo | Onde está no Drive | Para onde vai no projeto |
|---|---|---|
| `dataset_long_air.csv` | `MyDrive/project/Mestrado/Nano/_Datasets/` | `dados/dataset_long_air.csv` |

Todas as outras representações (características, base larga, cubo espectral) são reconstruídas a partir dele. As divisões por geometria são geradas na primeira execução e gravadas em `resultados/splits/`.

Colunas obrigatórias: `sim_id`, `family`, `env_label`, `radius_nm`, `height_nm`, `n_top`, `lambda_nm`, `sigma_ext_um2`, `sigma_scat_um2`, `sigma_abs_um2`, `delta_tran_um2`, `delta_refl_um2`. As colunas `raw_*_bg` são opcionais (só usadas no controle da seção 4.6).

## Três formas de trazer o arquivo
1. **Manual (mais simples):** baixe o arquivo pelo navegador e coloque em `dados/dataset_long_air.csv`. No YAML: `fonte: local`.
2. **Google Drive para computador:** instale o aplicativo, deixe a pasta `_Datasets` sincronizada e informe o caminho local dela no YAML: `fonte: drive_desktop` e `pasta_drive_desktop: "G:/Meu Drive/project/Mestrado/Nano/_Datasets"` (no macOS algo como `/Users/<você>/Library/CloudStorage/GoogleDrive-<email>/Meu Drive/...`).
3. **Download automático:** no Drive, clique com o botão direito no arquivo → Compartilhar → "Qualquer pessoa com o link". O link tem a forma `https://drive.google.com/file/d/<ID>/view`; copie o `<ID>` para `drive_id` no YAML, use `fonte: gdown` e rode:
   ```
   pip install gdown
   nanossensor baixar-dados --config config/rapido.yaml
   ```

Os dados não vão para o git (`dados/` está no `.gitignore`).
