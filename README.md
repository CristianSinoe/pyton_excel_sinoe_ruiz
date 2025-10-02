# Hopfield (versión talachera)

Implementa:
- Entrenamiento con regla de Hebb: W = sum(xᵖᵗ xᵖ), y luego W[i][i] = 0
- Actualización sincrónica y asincrónica
- Energía: E = -0.5 * sᵗ W s
- Ejemplos con x1=[1,1,1,-1], x2=[-1,-1,-1,1]

## Ejecutar

```bash
python -m hopfield.main
