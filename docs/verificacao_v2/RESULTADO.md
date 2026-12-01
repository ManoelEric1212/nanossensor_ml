# Convergência da configuração v2

Referência: malha de 1 nm na partícula, margem de 200 nm até a PML (60 × 170 nm, n = 1,45).

| Configuração | Extinção | Absorção | Espalhamento | ΔT | ΔR |
|---|---|---|---|---|---|
| **malha 2 nm** | −0,8 nm (R² 0,999) | −1,2 nm (0,9996) | −0,4 nm (0,998) | −0,5 nm (0,998) | −3,5 nm (0,996) |
| malha 3 nm | +2,2 nm | +0,7 nm | +4,8 nm | +3,4 nm | −10 nm |
| malha 2 nm, margem 400 nm | −0,9 nm | −1,3 nm | −0,4 nm | −0,6 nm | −3,6 nm |

* **Decisão:** malha de 2 nm na partícula e margem de 200 nm. Extinção, espalhamento e ΔT abaixo de 1 nm; absorção 1,2 nm
  (≈ metade da separação entre índices vizinhos, ≈ 2,3 nm por 0,01). Na v1 os deslocamentos chegavam a 8,4 nm.
* Malha de 3 nm não é suficiente (também na 110 × 160: 3 a 4 nm de diferença para 2 nm).
* Margem de 400 nm muda os resultados em menos de 0,1 nm: 200 nm bastam.
* ΔR segue o sinal menos convergido; para a aplicação, extinção e absorção são os sinais preferenciais.

## Ponte com a base do ar (v2 × v1; 60 × 170, n = 1,10)
Extinção e absorção diferem ≈ 1,5 nm; espalhamento 7 nm. Em n = 1,45 a v1 errava até 8 nm: o erro numérico da base cresce
com o índice. ΔR e ΔT foram redefinidos na v2 (área fixa) e não são comparáveis com a base.

## Custo real
Teste completo: 0,74 FC. Por simulação (200 frequências): 60 × 170 com 2 nm, 0,027 FC; 110 × 160 com 2 nm, 0,052 FC.

## Aviso do Tidy3D sobre a fonte TFSF
Na v2 o refino local torna a grade não uniforme em x e y, e o Tidy3D avisa que o cancelamento do campo incidente na região
de campo espalhado pode não ser ideal. O background usa a mesma grade e a mesma fonte, então o campo incidente residual é
praticamente igual nas duas simulações e se cancela na subtração (sinais = completa − background). A convergência e a ponte
com a base do ar foram consistentes com essa configuração. **Verificado** (campanha p1 + adensamento, 162 simulações): a razão entre o máximo do fluxo de
espalhamento do background (campo incidente residual) e o da simulação completa tem média 3,5 × 10⁻¹² e máximo 8,8 × 10⁻¹².
O efeito do aviso é desprezível.
