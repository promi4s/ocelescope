import warnings

from ocelescope_backend.app.internal.artifacts import OcelArtifactView

warnings.warn(
    "model.view is deprecated, import OcelArtifactView from "
    "ocelescope_backend.app.internal.artifacts instead.",
    DeprecationWarning,
    stacklevel=2,
)

SessionView = OcelArtifactView
