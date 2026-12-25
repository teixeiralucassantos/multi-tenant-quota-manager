import pytest

from quota_manager.manager import MultiTenantQuotaManager, UnknownResourceError


def test_reserve_within_default_quota_succeeds():
    manager = MultiTenantQuotaManager(default_quotas={"projetos": 5})
    assert manager.try_reserve("tenant-a", "projetos", 3) is True
    assert manager.usage("tenant-a", "projetos") == 3


def test_reserve_exceeding_default_quota_fails_and_does_not_change_usage():
    manager = MultiTenantQuotaManager(default_quotas={"projetos": 5})
    manager.try_reserve("tenant-a", "projetos", 5)
    assert manager.try_reserve("tenant-a", "projetos", 1) is False
    assert manager.usage("tenant-a", "projetos") == 5


def test_reserve_exactly_at_quota_limit_succeeds():
    manager = MultiTenantQuotaManager(default_quotas={"projetos": 5})
    assert manager.try_reserve("tenant-a", "projetos", 5) is True


def test_tenant_specific_quota_overrides_default():
    manager = MultiTenantQuotaManager(default_quotas={"projetos": 5})
    manager.set_tenant_quota("tenant-enterprise", "projetos", 100)

    assert manager.try_reserve("tenant-enterprise", "projetos", 50) is True
    assert manager.remaining("tenant-enterprise", "projetos") == 50
    # outro tenant continua com o limite padrao
    assert manager.remaining("tenant-a", "projetos") == 5


def test_release_frees_up_quota():
    manager = MultiTenantQuotaManager(default_quotas={"armazenamento_gb": 10})
    manager.try_reserve("tenant-a", "armazenamento_gb", 10)
    assert manager.try_reserve("tenant-a", "armazenamento_gb", 1) is False

    manager.release("tenant-a", "armazenamento_gb", 4)
    assert manager.try_reserve("tenant-a", "armazenamento_gb", 4) is True


def test_release_never_takes_usage_below_zero():
    manager = MultiTenantQuotaManager(default_quotas={"projetos": 5})
    manager.try_reserve("tenant-a", "projetos", 2)
    manager.release("tenant-a", "projetos", 10)  # libera mais do que foi reservado
    assert manager.usage("tenant-a", "projetos") == 0


def test_tenants_are_tracked_independently():
    manager = MultiTenantQuotaManager(default_quotas={"projetos": 5})
    manager.try_reserve("tenant-a", "projetos", 5)
    assert manager.try_reserve("tenant-a", "projetos", 1) is False
    assert manager.try_reserve("tenant-b", "projetos", 5) is True


def test_unknown_resource_without_override_raises():
    manager = MultiTenantQuotaManager(default_quotas={"projetos": 5})
    with pytest.raises(UnknownResourceError):
        manager.try_reserve("tenant-a", "recurso-inexistente", 1)


def test_unknown_resource_with_tenant_override_is_allowed():
    manager = MultiTenantQuotaManager(default_quotas={"projetos": 5})
    manager.set_tenant_quota("tenant-a", "recurso-especial", 10)
    assert manager.try_reserve("tenant-a", "recurso-especial", 5) is True


def test_remaining_reflects_quota_minus_usage():
    manager = MultiTenantQuotaManager(default_quotas={"projetos": 10})
    manager.try_reserve("tenant-a", "projetos", 4)
    assert manager.remaining("tenant-a", "projetos") == 6


def test_negative_limit_raises():
    manager = MultiTenantQuotaManager(default_quotas={"projetos": 5})
    with pytest.raises(ValueError):
        manager.set_tenant_quota("tenant-a", "projetos", -1)


def test_negative_amount_raises():
    manager = MultiTenantQuotaManager(default_quotas={"projetos": 5})
    with pytest.raises(ValueError):
        manager.try_reserve("tenant-a", "projetos", -1)
