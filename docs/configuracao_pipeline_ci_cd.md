# Configuração de pipeline CI/CD

## Objetivo

O pipeline de CI/CD deve automatizar validações essenciais antes de qualquer merge ou deploy. A configuração precisa ser simples de entender, reproduzível e organizada por etapas claras.

## Etapas recomendadas do pipeline

O time recomenda dividir o pipeline nas seguintes etapas:

1. instalação de dependências
2. validação de lint e formatação
3. execução de testes automatizados
4. coleta de cobertura de testes
5. build do artefato
6. deploy controlado para o ambiente alvo

Cada etapa deve falhar rapidamente quando encontrar erro, evitando gasto desnecessário de tempo nas etapas seguintes.

## Boas práticas para CI

- Execute testes unitários antes de qualquer etapa de build final.
- Publique relatórios de cobertura quando o projeto suportar esse recurso.
- Separe variáveis sensíveis em secrets do provedor de CI.
- Evite scripts monolíticos longos. Prefira comandos pequenos por etapa.
- Defina nomes claros para jobs e estágios para facilitar troubleshooting.

## Configuração de cobertura

Quando a cobertura fizer parte do pipeline, o padrão interno é:

- gerar relatório após a etapa de testes
- falhar o pipeline quando a cobertura mínima do módulo crítico não for atendida
- armazenar artefatos de relatório para consulta posterior

Para projetos Python, um fluxo comum é executar `pytest` com relatório de cobertura e publicar o resultado na própria plataforma de CI.

## Estratégia de deploy

O deploy deve ocorrer apenas após aprovação das etapas anteriores. Em pipelines mais simples, use:

- branch principal para deploy em produção
- branch de desenvolvimento para validações contínuas
- gates manuais quando o deploy afetar sistemas críticos

## Convenções do time

- Jobs de lint e testes devem rodar em paralelo quando possível.
- A etapa de build deve depender do sucesso de lint e testes.
- A etapa de deploy deve depender do build validado.
- Sempre documente no repositório como as etapas do pipeline se relacionam.
