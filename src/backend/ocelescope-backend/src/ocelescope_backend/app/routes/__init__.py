from .artifacts import artifact_router
from .resources import resource_router
from .session import session_router
from .tasks import tasks_router

routes = [
    session_router,
    tasks_router,
    resource_router,
    artifact_router,
]
__all__ = ["routes"]
