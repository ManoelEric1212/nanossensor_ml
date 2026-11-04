Rode o projeto conforme $ARGUMENTS (padrão: `config/rapido.yaml`, todas as seções). Exemplos de argumento: `rapido 3.2 4.3`, `completo`, `teste`.
1. Rode `nanossensor verificar --config config/<modo>.yaml`. Se a base não for encontrada, pare e mostre as instruções impressas.
2. Execute `nanossensor rodar --config config/<modo>.yaml [--secoes ...] --rodada <nome>` e acompanhe.
3. Ao final, resuma em português: tempo por seção (registro_execucao.json), principais números (tabelas/7_1_tabela_mestra.csv), vereditos (tabelas/7_3_hipoteses.csv) e, no modo rápido com a base real, a comparação com os "Resultados de referência" do CLAUDE.md.
