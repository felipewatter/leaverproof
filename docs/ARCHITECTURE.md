# Como os eventos viram uma decisão

O contrato identifica um único vínculo e um instante de desligamento. Cada controle é um par de sistema e tipo. O motor verifica a sequência declarada de cada controle antes de reconstituir as referências ativas. Uma fonte ausente permanece desconhecida, mesmo quando todas as outras confirmam encerramento.

## Estado e tempo

A coleção inicial representa o estado imediatamente após o corte. Cada evento open inicia uma janela e cada close encerra uma janela existente. Uma referência ainda ativa contribui até o instante de revisão. O estado nesse instante é contado separadamente. Por isso, uma abertura exatamente no fim bloqueia a revisão, mesmo com duração observada igual a zero.

O cálculo usa intervalos com início inclusivo e fim exclusivo. Um encerramento exatamente no prazo atende ao limite. Uma referência aberta e encerrada no mesmo instante produz LP04 e duração nula. O pico simultâneo considera os estados após agrupar eventos do mesmo instante e também o estado final.

## Agregação

1. Unir períodos sobrepostos ou adjacentes das referências de um controle.
2. Recortar cada período no prazo específico daquele controle para obter o atraso.
3. Unir os períodos de todos os controles verificados, separadamente para exposição e atraso. Somar as durações apenas após essa união.
4. Calcular o pico de controles simultâneos pelos eventos de início e fim das janelas. Duas sessões simultâneas do mesmo portal contam como um controle.
5. Priorizar BLOCK diante de LP02, LP03 ou LP04. Quando só há LP01 ou LP05, retornar INCOMPLETE. Ausência de achados nos controles completos e observação suficiente permitem PASS.

Com N referências e eventos, a ordenação custa O(N log N) e o consumo de memória cresce linearmente com o volume da evidência e do relatório. A duração do horizonte não determina o número de iterações.
