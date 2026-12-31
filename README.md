# LeaverProof

[![CI](https://github.com/felipewatter/leaverproof/actions/workflows/ci.yml/badge.svg)](https://github.com/felipewatter/leaverproof/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-226098)](pyproject.toml)
[![MIT](https://img.shields.io/badge/license-MIT-087f65)](LICENSE)

**Quanto tempo uma pessoa ainda teve acesso depois do desligamento?** O LeaverProof reconstitui o histórico declarado por cada sistema, verifica os prazos de revogação e sinaliza acessos concedidos novamente. A revisão distingue um controle sem acesso ativo de um controle sem evidência suficiente.

[English](README.en.md) · [Contrato JSON](docs/SCHEMA.md) · [Arquitetura](docs/ARCHITECTURE.md) · [Modelo de ameaças](docs/THREAT_MODEL.md) · [Operação](docs/OPERATIONS.md) · [Validação](docs/VALIDATION.md)

## Um desligamento às 10h

A equipe bloqueou a conta central às 10h02. Se encerrasse o chamado com base nesse registro, deixaria de considerar uma sessão válida até 10h18, um token revogado às 10h12 e uma permissão de armazenamento concedida novamente às 10h22.

![Linha do tempo de um desligamento fictício. A conta encerra aos dois minutos, a sessão aos dezoito e o token aos doze. A permissão volta aos vinte e dois e permanece aberta ao fim da revisão.](docs/images/timeline.svg)

| Controle | Prazo após o desligamento | Evidência até 10h30 UTC | Tempo fora do prazo |
|---|---:|---|---:|
| Conta central | 5 min | Encerrada às 10h02 | 0 min |
| Sessão do portal | 10 min | Encerrada às 10h18 | 8 min |
| Token do repositório | 5 min | Revogado às 10h12 | 7 min |
| Permissão de armazenamento | 5 min | Removida às 10h04 e reaberta às 10h22 | 8 min |

Houve algum acesso ativo durante **26 minutos**. O período fora do prazo totalizou **21 minutos**. Os dois minutos entre 10h10 e 10h12 contam uma vez, embora a sessão e o token estivessem atrasados ao mesmo tempo. A decisão é BLOCK.

O [gráfico](scripts/timeline.py) usa os mesmos dados do [incidente fictício](examples/incident.json) e do [relatório de referência](examples/report.json). O workflow confere se a imagem continua reproduzível.

> **Escopo** — A ferramenta analisa evidências normalizadas e trabalha offline. Não conecta ao diretório, consulta credenciais ou revoga permissões. Um PASS vale apenas para os controles e o período do contrato. A origem, a cobertura e a correspondência entre identidades precisam de revisão independente. Projeto experimental, sem auditoria externa.

## Instalação

Use Python 3.11 ou superior. A execução requer somente a biblioteca padrão. Instalar a partir do código pode baixar ferramentas de construção.

```bash
git clone https://github.com/felipewatter/leaverproof.git
cd leaverproof
python -m venv .venv
source .venv/bin/activate
python -m pip install .
leaverproof examples/policy.json examples/compliant.json
```

No PowerShell, substitua a ativação por `.\\.venv\\Scripts\\Activate.ps1`. Também é possível chamar `python -m leaverproof`. Para instalação offline, use o wheel da [release](https://github.com/felipewatter/leaverproof/releases) com `python -m pip install --no-index --no-deps leaverproof-1.0.0-py3-none-any.whl`.

## Três cenários reproduzíveis

A [política sintética](examples/policy.json) define 30 minutos de observação, quatro controles e prazos independentes. Todos os exemplos usam referências fictícias. Cada arquivo representa uma situação alternativa.

| Comando | Resultado esperado |
|---|---|
| `leaverproof examples/policy.json examples/compliant.json` | PASS · quatro controles encerrados dentro do prazo |
| `leaverproof examples/policy.json examples/incident.json` | BLOCK · concessão posterior, atraso e acesso aberto |
| `leaverproof examples/policy.json examples/partial.json` | INCOMPLETE · um controle verificado, três sem cobertura suficiente |

Ao reproduzir o incidente, o terminal mostra o seguinte resultado.

```text
LeaverProof 1.0.0 | BLOCK
Verified controls: 4/4 | open: 1
Verified exposure: 1560s | overdue: 1260s | peak: 4
Rules: LP02, LP03, LP04
drive/entitlement open=1 grants=1 overdue=480s LP02 LP03 LP04
idp/account open=0 grants=0 overdue=0s
portal/session open=0 grants=0 overdue=480s LP03
repo/token open=0 grants=0 overdue=420s LP03
```

## Como funciona

```mermaid
flowchart TD
    P["Inventário, prazos e caso"] --> V{"Entradas válidas?"}
    E["Estado inicial e eventos"] --> V
    V -->|Não| I["INVALID · 2"]
    V -->|Sim| C["Separar controles completos e lacunas"]
    C --> A["Reconstituir os controles completos"]
    A --> R{"Acesso aberto, atraso ou concessão?"}
    R -->|Sim| B["BLOCK · 1"]
    R -->|Não| Q{"Cobertura e tempo suficientes?"}
    Q -->|Não| U["INCOMPLETE · 3"]
    Q -->|Sim| O["PASS · 0"]
```

| Regra | Evidência | Como agir |
|---|---|---|
| LP01 | Controle ausente, parcial, desatualizado ou com salto na sequência | Conferir a extração e buscar a parte faltante |
| LP02 | Pelo menos uma referência aberta ao fim da revisão | Solicitar confirmação no sistema responsável, mesmo se ainda estiver no prazo |
| LP03 | Houve acesso após o prazo do controle | Documentar o atraso, inclusive quando a revogação já ocorreu |
| LP04 | Nova concessão depois do desligamento | Verificar automações, atribuições indiretas e eventual novo vínculo |
| LP05 | Período mínimo de observação ainda não cumprido | Coletar nova evidência até um horário posterior |

Uma violação confirmada prevalece sobre lacunas em outros controles. O relatório preserva as duas informações. Controles incompletos ficam fora das somas. Zero segundos com cobertura parcial não permite concluir que todo acesso foi encerrado.

## Preparar a entrada

1. Crie um identificador opaco para cada vínculo encerrado e registre o horário efetivo em UTC ou com deslocamento explícito. Recontratações recebem um novo caso.
2. Defina os pares de sistema e tipo de acesso esperados em política revisada, independentemente dos sistemas que responderam à coleta.
3. Para cada par, normalize o estado imediatamente após o horário de corte e os eventos posteriores até o instante de revisão. Preserve a sequência da fonte e a indicação de completude. Nunca use o token real como referência.
4. Confira o [contrato](docs/SCHEMA.md) e compare a saída com os registros dos sistemas. Só classifique como encerrado após revisar fontes externas ao escopo e pendências históricas.

## Integração operacional

Use um ambiente privado, com acesso restrito à política e aos registros. O exemplo em Bash mantém o código de saída e grava um relatório em diretório já protegido.

```bash
umask 077
leaverproof private/policy.json private/evidence.json --json > private/report.json
```

Aceite apenas código 0 acompanhado de um JSON válido com decisão PASS. O código 1 registra uma violação, 2 indica erro de entrada e 3 indica cobertura ou tempo insuficiente. Os campos terminados em `Us` medem microssegundos inteiros. Os relatórios omitem o caso e as referências individuais, mas preservam horários e apelidos de sistemas. Mantenha-os privados.

## Desenvolvimento

| Local | Conteúdo |
|---|---|
| [model.py](src/leaverproof/model.py) | Contratos, sequência, horário e limites |
| [engine.py](src/leaverproof/engine.py) | Reconstrução de estados, união de intervalos e pico simultâneo |
| [CLI](src/leaverproof/__main__.py) | Relatório textual, JSON e códigos de saída |
| [Testes](tests/) | Regressão, validação, casos temporais e simulação independente |
| [GitHub Actions](.github/workflows/ci.yml) | Matriz multiplataforma, construção e release condicionada |

```bash
python -m unittest discover -s tests -v
python scripts/timeline.py
python -m pip wheel . --no-deps -w dist
python scripts/smoke.py dist
```

Use uma pasta dist vazia. O último comando verifica os quatro códigos de saída em uma instalação isolada. Veja [como contribuir](CONTRIBUTING.md), [conduta](CODE_OF_CONDUCT.md), [segurança](SECURITY.md) e [histórico](CHANGELOG.md).

## Referências

A [documentação da Microsoft sobre revogação de acesso](https://learn.microsoft.com/en-us/entra/identity/users/users-revoke-access) descreve o papel das sessões mantidas pelas aplicações. O [OffboardProof](https://github.com/DevFoundry-labs/offboardproof) também aborda a verificação de desligamentos. O LeaverProof concentra-se na reconstrução temporal offline por controle, na medição das sobreposições e no tratamento explícito das lacunas.

Projeto independente de [Felipe Watter](https://github.com/felipewatter) · [Licença MIT](LICENSE).
