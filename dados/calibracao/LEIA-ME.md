# Dados de calibração (literatura)

Valores transcritos dos artigos em `docs/referencias/`. Cada linha registra fonte, comprimento de onda e temperatura,
porque índices medidos em condições diferentes **não são intercambiáveis** (dispersão e efeito térmico).

| Arquivo | Conteúdo | Uso no código |
|---|---|---|
| `nita2017_indices_puros.csv` | índices dos componentes puros a 20 °C e 589,3 nm | regras de mistura (Lorentz–Lorenz, Eykman…) |
| `nita2017_eq5_parametros.csv` | parâmetros da Eq. 5, ln n = a + b·φ + c/T + d·φ/T (φ = fração volumétrica de **gasolina**) | `combustivel.CalibracaoNita` |
| `nita2017_redlich_kister.csv` | desvio da idealidade Δn (Redlich–Kister) | quantificar o erro da mistura linear |
| `literatura_indices.csv` | índices de misturas e combustíveis em outros artigos | comparação e testes de faixa |
| `literatura_desempenho.csv` | resolução e sensibilidade de sensores publicados | comparação de desempenho |

Cuidados:
* A gasolina de Nita et al. (reformada, RON 95, n = 1,4520) é muito diferente da gasolina brasileira de Aristilde et al. (n = 1,3983).
  A calibração depende do lote de gasolina; num sensor real seria preciso medir uma referência.
* Todos os índices de Nita et al. são a 589,3 nm; as simulações FDTD cobrem 400–1200 nm. Usar índice constante é uma **aproximação refratométrica idealizada**.
