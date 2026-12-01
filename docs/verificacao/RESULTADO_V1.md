# Verificação numérica da configuração v1 (a da base do ar e do piloto)

Geometria 60 × 170 nm, n = 1,00 e 1,45; cada variação comparada com a configuração padrão (`verificacao_convergencia.csv`).

| Variação | Deslocamento do pico | Observação |
|---|---|---|
| Malha 2,5 nm (padrão 5 nm) | até −8,4 nm (n = 1,45) | malha de 5 nm grossa para o ouro; afeta também a sensibilidade (~5%) |
| Domínio ×1,5 | espalhamento +10 nm; extinção +3 a +6,5 nm | a face superior da caixa de espalhamento coincide com a borda do domínio (z = 550 nm) |
| Domínio ×1,5 | ΔR com R² 0,35 e −1,2 | ΔR e ΔT usam planos com a largura do domínio: dependem dele por construção |

**Conclusão:** a v1 não está convergida para afirmações físicas absolutas (posição da ressonância com incerteza de até ~8 nm;
ΔR e ΔT não são grandezas bem definidas). As conclusões sobre o aprendizado de máquina (H1–H4) seguem válidas, pois
treino e teste vêm do mesmo conjunto consistente de simulações; a incerteza numérica deve ser declarada como limitação.

**Ação:** configuração v2 (`simulacao.montar_simulacao_v2`): caixas dimensionadas pela partícula com 200 nm até a PML,
refino local da malha na partícula e ΔR/ΔT pelas faces da caixa de espalhamento (área fixa). Teste de convergência em
`docs/verificacao_v2/` antes da campanha dos combustíveis.
