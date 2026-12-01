"""Leitura e validação da configuração do projeto.

A configuração vem de um arquivo YAML (config/rapido.yaml ou config/completo.yaml).
Os parâmetros que não estiverem no YAML recebem os valores padrão do modo escolhido.
"""
from __future__ import annotations

from pathlib import Path
import copy
import yaml

# Ordem oficial das seções (mesma numeração do notebook oficial e da apresentação)
SECOES = [
    "3.2", "3.4", "3.5", "3.6", "3.7",                 # Etapa A
    "4.3", "4.4", "4.5", "4.6", "4.7", "4.8", "4.9", "4.10", "4.11", "4.12",  # Etapa B
    "5.2", "5.3", "5.4", "5.5", "5.6", "5.7",          # Etapa C
    "6",                                               # teste externo
    "8.2",                                             # aplicação: concentração de etanol
]

DESCRICAO_SECOES = {
    "3.2": "Etapa A — comparação dos regressores do modelo direto",
    "3.4": "Etapa A — curvas reconstruídas (figura)",
    "3.5": "Etapa A — consistência física (soma dos sinais e posição do pico)",
    "3.6": "Etapa A — curva de aprendizado",
    "3.7": "Etapa A — interpolação do modelo direto em n_top",
    "4.3": "Etapa B — regime calibrado (geometria nova)",
    "4.4": "Etapa B — validação aninhada de hiperparâmetros",
    "4.5": "Etapa B — controle: alvo embaralhado",
    "4.6": "Etapa B — controle: só fluxos de background",
    "4.7": "Etapa B — índice ausente do treino (leave-one-out)",
    "4.8": "Etapa B — alternativas para o índice novo",
    "4.9": "Etapa B — geometria e índice novos (combinado)",
    "4.10": "Etapa B — robustez a perturbações",
    "4.11": "Etapa B — sinais mensuráveis (transmissão/absorção/extinção, bruto e normalizado)",
    "4.12": "Etapa B — robustez do processo gaussiano comparada ao SVR (com cobertura da incerteza)",
    "5.2": "Etapa C — fidelidade das curvas sintéticas",
    "5.3": "Etapa C — quatro protocolos real/sintético",
    "5.4": "Etapa C — poucas geometrias FDTD",
    "5.5": "Etapa C — aumento com índices intermediários",
    "5.6": "Etapa C — aumento com geometrias sintéticas intermediárias (geometria nova e combinado)",
    "5.7": "Etapa C — mapa de erro por geometria (cada geometria fora do treino uma vez), com e sem aumento",
    "6": "Teste externo com as geometrias incompletas",
    "8.2": "Aplicação — erro de concentração de etanol (pp), com e sem temperatura não compensada",
}

PADROES = {
    "rapido": dict(N_SPLITS=2, ARVORES=60, SVR_MAX_LINHAS_DIRETO=3000, MLP_ITER=60, USAR_GP=False,
                   N_PERMUTACOES=3, ROB_SPLITS=1, ROB_REPETICOES=1, CURVA_APRENDIZADO=[10, 30],
                   NIVEIS_INTERP=[1.03, 1.05, 1.08], C_POUCAS_GEOMETRIAS=[10, 30]),
    "completo": dict(N_SPLITS=10, ARVORES=500, SVR_MAX_LINHAS_DIRETO=12000, MLP_ITER=500, USAR_GP=True,
                     N_PERMUTACOES=30, ROB_SPLITS=5, ROB_REPETICOES=3, CURVA_APRENDIZADO=[5, 10, 20, 40, 65],
                     NIVEIS_INTERP=None, C_POUCAS_GEOMETRIAS=[5, 10, 20, 40]),
}

BASE = {
    "modo": "rapido",
    "campanha": "ar",            # "ar" (n_top 1,00–1,10) ou o nome de uma nova campanha (ex.: "combustivel_piloto")
    "dados": {"fonte": "local", "arquivo": "dados/dataset_long_air.csv", "drive_id": "",
              "pasta_drive_desktop": ""},
    "saida": "resultados",
    "semente": 42,
    "fracao_teste": 0.2,
    "n_jobs": -1,
    "modelo_direto_adotado": "MLP",
    "modelo_direto_interp": "MLP",
    "parametros": {},
    "executar": ["todas"],
}


def _mesclar(a: dict, b: dict) -> dict:
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        out[k] = _mesclar(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def carregar_config(caminho: str | Path, raiz: str | Path | None = None) -> dict:
    """Lê o YAML, completa com os padrões do modo e resolve caminhos relativos à raiz do projeto."""
    caminho = Path(caminho)
    with open(caminho, encoding="utf-8") as f:
        usuario = yaml.safe_load(f) or {}
    cfg = _mesclar(BASE, usuario)
    modo = cfg["modo"]
    if modo not in PADROES:
        raise ValueError(f"modo deve ser 'rapido' ou 'completo', não '{modo}'")
    cfg["parametros"] = {**PADROES[modo], **(cfg.get("parametros") or {})}
    cfg["parametros"]["SEMENTE"] = cfg["semente"]
    cfg["parametros"]["FRACAO_TESTE"] = cfg["fracao_teste"]
    raiz = Path(raiz) if raiz else caminho.resolve().parent.parent
    cfg["raiz"] = str(raiz)
    for chave in ("saida",):
        p = Path(cfg[chave]); cfg[chave] = str(p if p.is_absolute() else raiz / p)
    p = Path(cfg["dados"]["arquivo"]); cfg["dados"]["arquivo"] = str(p if p.is_absolute() else raiz / p)
    ex = cfg["executar"]
    cfg["executar"] = list(SECOES) if ex in (None, "todas") or "todas" in ex else [str(s) for s in ex]
    desconhecidas = [s for s in cfg["executar"] if s not in SECOES]
    if desconhecidas:
        raise ValueError(f"Seções desconhecidas em 'executar': {desconhecidas}. Válidas: {SECOES}")
    return cfg
