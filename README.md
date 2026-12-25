# Multi-Tenant Quota Manager

Gerencia cotas de recursos (projetos, chamadas de API, espaco de
armazenamento) para multiplos tenants de um sistema SaaS, com limite
padrao por recurso e sobreposicao de limite por tenant especifico (ex:
um plano enterprise com cotas maiores), usando o padrao
reserva/liberacao.

## Funcionalidades

- `try_reserve(tenant_id, resource, amount)`: reserva uso de um recurso
  se houver cota disponivel, incrementando o uso atomicamente; retorna
  `False` sem alterar nada se excederia a cota.
- `release(tenant_id, resource, amount)`: libera uso reservado
  previamente (ex: apos uma operacao falhar), sem nunca deixar o uso
  ficar negativo.
- `set_tenant_quota(tenant_id, resource, limit)`: sobrepoe o limite
  padrao de um recurso para um tenant especifico.
- `usage(tenant_id, resource)` / `remaining(tenant_id, resource)`:
  introspeccao do uso atual e da capacidade restante.

## Problema resolvido

Em um sistema multi-tenant (SaaS), cada cliente tem limites de uso de
recursos que variam por plano — um plano gratuito pode permitir 5
projetos, um plano enterprise pode permitir 500. Verificar a cota e
incrementar o uso em passos separados cria uma janela de corrida
(verificar, depois incrementar) onde duas requisicoes concorrentes
poderiam ambas passar a verificacao antes que qualquer uma incremente o
uso, excedendo a cota. O padrao reserva/liberacao deste gerenciador
resolve isso tratando a verificacao e o incremento como uma unica
operacao atomica (`try_reserve`), e permite que o chamador reserve
capacidade ANTES de uma operacao que pode falhar (ex: um upload),
liberando a reserva (`release`) se a operacao nao se concretizar — em
vez de contar uso que nunca de fato aconteceu.

## Arquitetura

- `src/quota_manager/manager.py` — `MultiTenantQuotaManager`:
  `_quota_for()` resolve o limite efetivo de um tenant para um recurso,
  preferindo uma sobreposicao especifica do tenant (`_tenant_quotas`)
  sobre o limite padrao (`_default_quotas`), levantando
  `UnknownResourceError` apenas quando nenhum dos dois define o
  recurso.

## Instalacao

```powershell
pip install -r requirements.txt
```

## Uso

```python
from quota_manager.manager import MultiTenantQuotaManager

manager = MultiTenantQuotaManager(default_quotas={"projetos": 5, "armazenamento_gb": 10})
manager.set_tenant_quota("tenant-enterprise", "projetos", 500)

if manager.try_reserve("tenant-a", "projetos", 1):
    criar_projeto()
else:
    retornar_erro_de_cota_excedida()
```

## Testes

```powershell
pytest -v
```

12 testes cobrindo reserva dentro e no limite exato da cota, falha ao
exceder sem alterar o uso, sobreposicao de cota por tenant, liberacao
de uso reservado, uso nunca negativo apos liberacao excessiva, isolamento
entre tenants, recurso desconhecido com e sem sobreposicao, e validacao
dos parametros.

## Limitacoes conhecidas

- Nao implementa reset periodico de cotas (ex: cotas mensais que
  reiniciam); cada cota e cumulativa ate ser liberada explicitamente.
- Estado mantido em memoria de processo unico; um sistema multi-tenant
  real distribuido precisaria de um armazenamento compartilhado com
  operacoes atomicas (ex: Redis com `INCR`/`DECR`) para evitar condicoes
  de corrida entre instancias.

## Licenca

MIT
