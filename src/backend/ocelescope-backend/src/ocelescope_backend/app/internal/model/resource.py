from enum import StrEnum
from typing import Literal

from ocelescope.resource.tabular import COLUMN_TYPE
from ocelescope.visualization.default.table import TableDataType
from pydantic import BaseModel, GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema

from ocelescope import (
    DirectlyFollowsGraph,
    PetriNet,
    ResourceBase,
    Table,
    TableColumn,
    TabularResource,
)
from ocelescope_backend.app.internal.artifacts import ResourceArtifact
from ocelescope_backend.app.internal.registry import resource_registry

COLUMN_DATA_TYPES: dict[COLUMN_TYPE, TableDataType] = {
    "int": "number",
    "float": "number",
    "str": "string",
    "timestamp": "datetime",
    "bool": "boolean",
    "date": "date",
}


class DefaultResource(StrEnum):
    DirectlyFollowsGraph = DirectlyFollowsGraph.get_schema_hash()
    PetriNet = PetriNet.get_schema_hash()

    @classmethod
    def __get_pydantic_json_schema__(
        cls, core_schema: CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        json_schema = handler.resolve_ref_schema(handler(core_schema))
        json_schema["x-enum-varnames"] = [member.name for member in cls]
        return json_schema


class ResourceTable(BaseModel):
    name: str
    columns: list[TableColumn]

    @classmethod
    def from_table(
        cls, name: str, table: Table, resource: TabularResource
    ) -> "ResourceTable":
        return cls(
            name=name,
            columns=[
                TableColumn(id=column_name, data_type=COLUMN_DATA_TYPES[column_type])
                for column_name, column_type in [
                    *table.schema,
                    *table.get_extra_columns(resource.con),
                ]
            ],
        )

    @classmethod
    def from_resource(cls, resource: TabularResource) -> "list[ResourceTable]":
        return [
            cls.from_table(name, table, resource)
            for name, table in resource.tables.items()
        ]


class ResourceTypeInfo(BaseModel):
    label: str
    description: str | None

    @classmethod
    def from_resource_type(
        cls, resource_type: type[ResourceBase]
    ) -> "ResourceTypeInfo":
        return cls(
            label=resource_type.get_label(), description=resource_type.description
        )


class ResourceApi(BaseModel):
    id: str
    name: str
    created_at: str
    source_id: str | None = None
    schema_hash: str
    resource_type_label: str
    kind: Literal["tabular", "json"]
    has_visualization: bool

    @classmethod
    def from_artifact(cls, artifact: ResourceArtifact) -> "ResourceApi":
        resource_type = artifact.resource_class()
        return cls(
            id=artifact.id,
            name=artifact.name,
            created_at=artifact.created_at,
            source_id=artifact.source_id,
            schema_hash=artifact.schema_hash,
            resource_type_label=resource_type.get_label(),
            kind="tabular" if issubclass(resource_type, TabularResource) else "json",
            has_visualization=resource_type.has_visualization(),
        )

    @classmethod
    def from_artifacts(cls, artifacts: list[ResourceArtifact]) -> "list[ResourceApi]":
        """The registered resources among ``artifacts``."""
        resource_types = resource_registry.resource_types()
        return [
            cls.from_artifact(artifact)
            for artifact in artifacts
            if artifact.schema_hash in resource_types
        ]
