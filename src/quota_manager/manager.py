from collections import defaultdict
from typing import Dict


class UnknownResourceError(Exception):
    pass


class MultiTenantQuotaManager:
    """Gerencia cotas de recursos (ex: numero de projetos, chamadas de
    API por minuto, espaco de armazenamento) para multiplos tenants de
    um sistema SaaS, com um limite padrao por recurso e a possibilidade
    de sobrepor esse limite para tenants especificos (ex: um plano
    enterprise com cotas maiores).

    Usa o padrao reserva/liberacao (`try_reserve`/`release`) em vez de
    apenas verificar e incrementar separadamente -- isso permite que o
    chamador reserve capacidade ANTES de executar uma operacao que pode
    falhar, e libere a reserva se a operacao nao se concretizar (ex:
    reservar espaco de armazenamento antes de um upload, liberando se o
    upload falhar), evitando contar uso que nunca de fato aconteceu.
    """

    def __init__(self, default_quotas: Dict[str, int]):
        self._default_quotas = dict(default_quotas)
        self._tenant_quotas: Dict[str, Dict[str, int]] = defaultdict(dict)
        self._usage: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))

    def set_tenant_quota(self, tenant_id: str, resource: str, limit: int) -> None:
        if limit < 0:
            raise ValueError("limit nao pode ser negativo")
        self._tenant_quotas[tenant_id][resource] = limit

    def _quota_for(self, tenant_id: str, resource: str) -> int:
        override = self._tenant_quotas.get(tenant_id, {}).get(resource)
        if override is not None:
            return override
        if resource not in self._default_quotas:
            raise UnknownResourceError(f"recurso desconhecido: '{resource}'")
        return self._default_quotas[resource]

    def usage(self, tenant_id: str, resource: str) -> int:
        return self._usage.get(tenant_id, {}).get(resource, 0)

    def remaining(self, tenant_id: str, resource: str) -> int:
        quota = self._quota_for(tenant_id, resource)
        return max(0, quota - self.usage(tenant_id, resource))

    def try_reserve(self, tenant_id: str, resource: str, amount: int) -> bool:
        if amount < 0:
            raise ValueError("amount nao pode ser negativo")

        quota = self._quota_for(tenant_id, resource)
        current_usage = self._usage[tenant_id][resource]

        if current_usage + amount > quota:
            return False

        self._usage[tenant_id][resource] = current_usage + amount
        return True

    def release(self, tenant_id: str, resource: str, amount: int) -> None:
        if amount < 0:
            raise ValueError("amount nao pode ser negativo")
        current_usage = self._usage[tenant_id][resource]
        self._usage[tenant_id][resource] = max(0, current_usage - amount)
