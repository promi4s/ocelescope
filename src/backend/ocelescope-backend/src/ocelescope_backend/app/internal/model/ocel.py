import warnings

from ocelescope_backend.app.internal.artifacts import OcelArtifact

warnings.warn(
    "model.ocel is deprecated, import OcelArtifact from "
    "ocelescope_backend.app.internal.artifacts instead.",
    DeprecationWarning,
    stacklevel=2,
)

SessionOCEL = OcelArtifact
