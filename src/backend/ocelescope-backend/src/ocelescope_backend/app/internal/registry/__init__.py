from ocelescope_backend.app.internal.registry.base import (
    NotRegistered,
    Registry,
    RegistryError,
)
from ocelescope_backend.app.internal.registry.log import log_registry
from ocelescope_backend.app.internal.registry.resource import resource_registry
from ocelescope_backend.app.internal.registry.upload import upload_claimers

registries: list[Registry] = [resource_registry, log_registry]
"""Every registry modules add classes to."""

__all__ = [
    "NotRegistered",
    "Registry",
    "RegistryError",
    "log_registry",
    "registries",
    "resource_registry",
    "upload_claimers",
]
