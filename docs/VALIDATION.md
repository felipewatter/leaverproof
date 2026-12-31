# Plano de validação

Em um ambiente Python 3.11+ com pasta dist vazia, execute a partir da raiz do repositório.

```bash
python -m pip install .
python -m unittest discover -s tests -v
python scripts/timeline.py
git diff --exit-code -- docs/images/timeline.svg
python -m pip wheel . --no-deps -w dist
python scripts/smoke.py dist
```

A instalação isolada remove PYTHONPATH, instala o wheel sem consultar índices e executa a CLI fora da árvore do projeto. As quatro saídas esperadas são 0 para compliant, 1 para incident, 2 para arquivo ausente e 3 para partial. O incidente também precisa reproduzir integralmente o JSON de referência.

| Suíte | Verificação |
|---|---|
| test_model | Contrato fechado, limites, tipos, datas, ordem e referências |
| test_engine | Decisões, precedência, duração, extremos e preservação de privacidade |
| test_cli | Códigos, mensagens, documentação, versão e SVG |

O ensaio diferencial de intervalos usa 2000 cenários com semente 1776. A referência conta instantes discretos e verifica duração e pico. O ensaio de reconstrução usa 500 históricos com semente 213 e quatro controles durante 20 segundos. A simulação mantém conjuntos ativos por segundo e compara exposição, atraso e pico com o cálculo por eventos. Há ainda testes específicos de um microssegundo.

O [workflow](https://github.com/felipewatter/leaverproof/actions/workflows/ci.yml) cobre Python 3.11, 3.13 e 3.14 em Ubuntu, macOS e Windows. Consulte o histórico remoto para confirmar uma execução. Os exemplos são sintéticos e nenhum provedor de identidade é consultado.
