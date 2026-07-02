# Boas práticas para testes unitários

## Objetivo

Os testes unitários do time de engenharia devem validar regras de negócio de forma rápida, previsível e isolada. Sempre que possível, um teste unitário deve exercitar apenas uma responsabilidade por cenário e evitar dependência de rede, banco de dados real ou serviços externos.

## Organização sugerida

- Agrupe os testes por módulo ou domínio funcional.
- Mantenha nomes de arquivos e funções de teste descritivos, preferindo o padrão `test_<comportamento>`.
- Use fixtures pequenas e reutilizáveis para reduzir repetição e manter legibilidade.
- Evite cenários muito amplos no mesmo teste. Um teste deve falhar por um motivo claro.

## Cobertura de testes

A cobertura é um indicador útil, mas não deve ser o único objetivo. O time recomenda acompanhar cobertura por módulo crítico e priorizar:

- fluxos principais de negócio
- validações e regras condicionais
- tratamento de erros esperados
- integração entre classes pequenas quando houver lógica relevante

Como referência inicial, módulos críticos devem buscar ao menos 85% de cobertura. Módulos utilitários podem ter metas menores quando a complexidade for baixa, desde que os caminhos importantes estejam cobertos.

## Boas práticas de isolamento

- Prefira mocks ou doubles apenas para dependências externas.
- Não faça mock da lógica que você quer validar.
- Para bibliotecas de terceiros, use wrappers simples no código de produção e teste esse wrapper separadamente.
- Use dados de entrada pequenos e explícitos para facilitar a leitura do cenário.

## Estrutura dos cenários

Ao escrever um teste, siga uma estrutura simples:

1. preparar o contexto
2. executar a ação
3. validar o resultado esperado

Se o teste exigir muitos passos de preparação, provavelmente a unidade está grande demais ou a fixture precisa ser extraída.

## Convenções do time

- Para projetos Python, o padrão interno é usar `pytest`.
- Prefira asserts diretos e mensagens claras de erro.
- Sempre inclua ao menos um caso feliz e um caso de falha para funções com validação.
- Quando houver transformação de dados, valide o conteúdo final e não apenas o tipo de retorno.
