# Roteiro para a equipe de TI

1. Confirme o vínculo encerrado, o horário e os sistemas esperados em um inventário aprovado. Mantenha a associação entre o caso e a pessoa em um sistema restrito.
2. Para cada controle, consulte as exportações autorizadas. Registre o estado no corte e as alterações subsequentes. Registre a revogação efetiva quando confirmada. Uma solicitação de revogação pendente não equivale a encerramento.
3. Expresse as referências por apelidos opacos. Confira o fim da janela, o total esperado e a ordem. Quando uma fonte falhar, mantenha o controle na política e marque a evidência parcial.
4. Rode a análise em ambiente privado e registre a versão do software e das entradas. Preserve as evidências originais. Trate os relatórios como informações internas.
5. Para LP02, encaminhe a confirmação de revogação ao responsável. Para LP03, registre o tempo excedido. Para LP04, investigue novas concessões e automações de sincronização. Para LP01 ou LP05, aguarde a cobertura necessária e colete novamente.
6. Repita a análise após uma nova coleta. Um atraso ou uma concessão histórica continuam registrados mesmo após correção. Preserve o achado e documente o tratamento no chamado. Não reescreva a evidência para obter PASS.

## Release do software

A matriz roda em push e pull request para main ou execução manual. A publicação exige push para main no repositório oficial e aprovação de toda a matriz. O pacote é construído a partir da distribuição fonte e instalado em ambiente isolado. O trabalho de publicação verifica a revisão da main e as somas. Uma tag avulsa bloqueia a criação e uma release existente é preservada.

Após baixar os arquivos de uma [release](https://github.com/felipewatter/leaverproof/releases), valide ambos os pacotes em diretório limpo com `sha256sum -c SHA256SUMS` no Linux. Confira a origem separadamente.
