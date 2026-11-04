"""Acesso à base de dados: arquivo local, Google Drive para computador ou download pelo Google Drive.

Arquivo necessário: apenas ``dataset_long_air.csv`` (a base longa). Todas as outras
representações são reconstruídas a partir dele.

Três formas de obter o arquivo (campo ``dados.fonte`` no YAML):

* ``local``: o arquivo já está no caminho ``dados.arquivo`` (por exemplo ``dados/dataset_long_air.csv``).
* ``drive_desktop``: o Google Drive para computador está instalado e sincronizado; informe em
  ``dados.pasta_drive_desktop`` a pasta local que corresponde a ``MyDrive/project/Mestrado/Nano/_Datasets``.
* ``gdown``: baixa o arquivo pelo ID do Google Drive (campo ``dados.drive_id``). O arquivo precisa estar
  compartilhado como "qualquer pessoa com o link". Requer ``pip install gdown``.
"""
from __future__ import annotations

from pathlib import Path
import shutil

ARQUIVO_BASE = "dataset_long_air.csv"
PASTA_NO_DRIVE = "MyDrive/project/Mestrado/Nano/_Datasets"

INSTRUCOES = f"""
Não encontrei a base de dados. O projeto precisa de UM arquivo do Google Drive:

    {PASTA_NO_DRIVE}/{ARQUIVO_BASE}

Escolha uma opção e ajuste a seção 'dados' do seu arquivo de configuração:

  1) Copiar manualmente:   baixe o arquivo e coloque em  dados/{ARQUIVO_BASE}   (fonte: local)
  2) Drive para computador: instale o Google Drive para computador e informe a pasta sincronizada
                            em 'pasta_drive_desktop'                            (fonte: drive_desktop)
  3) Download automático:  compartilhe o arquivo como "qualquer pessoa com o link", copie o ID
                            (o trecho entre /d/ e /view no link) para 'drive_id'
                            e rode:  nanossensor baixar-dados --config <arquivo.yaml>   (fonte: gdown)
"""


def localizar_base(cfg: dict) -> Path:
    """Devolve o caminho da base conforme a fonte configurada, ou explica o que falta."""
    d = cfg["dados"]
    fonte = d.get("fonte", "local")
    if fonte == "drive_desktop":
        pasta = Path(d.get("pasta_drive_desktop") or "")
        caminho = pasta / ARQUIVO_BASE
    else:
        caminho = Path(d["arquivo"])
    if caminho.exists():
        return caminho
    if fonte == "gdown":
        raise FileNotFoundError(f"Base ainda não baixada em {caminho}. Rode: nanossensor baixar-dados --config <arquivo.yaml>")
    raise FileNotFoundError(INSTRUCOES)


def baixar_base(cfg: dict) -> Path:
    """Baixa a base do Google Drive pelo ID configurado (fonte gdown)."""
    d = cfg["dados"]
    destino = Path(d["arquivo"]); destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        print(f"A base já existe em {destino}; nada a fazer.")
        return destino
    if d.get("fonte") == "drive_desktop":
        origem = Path(d.get("pasta_drive_desktop") or "") / ARQUIVO_BASE
        if not origem.exists():
            raise FileNotFoundError(INSTRUCOES)
        shutil.copy(origem, destino); print(f"Copiado de {origem} para {destino}")
        return destino
    if not d.get("drive_id"):
        raise ValueError("Informe 'dados.drive_id' no YAML (o ID do arquivo no Google Drive)." + INSTRUCOES)
    try:
        import gdown
    except ImportError as e:
        raise ImportError("Instale o gdown:  pip install gdown") from e
    url = f"https://drive.google.com/uc?id={d['drive_id']}"
    print(f"Baixando {ARQUIVO_BASE} do Google Drive…")
    gdown.download(url, str(destino), quiet=False)
    if not destino.exists():
        raise RuntimeError("O download falhou. Confira se o arquivo está compartilhado como 'qualquer pessoa com o link'.")
    return destino
