from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal

from ocelescope.resource.tabular import COLUMN_TYPE
from ocelescope.visualization.default.table import TableDataType
from pydantic import BaseModel, Field, GetJsonSchemaHandler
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
from ocelescope_backend.app.internal.model.artifact import Artifact, ArtifactFormat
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


class ResourceInfo(BaseModel):
    """Ocelescope-owned metadata of a resource held by a session."""

    name: str
    created_at: str = Field(default_factory=lambda: datetime.now(tz=UTC).isoformat())
    source_id: str | None = None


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


class ResourceHeader(ResourceInfo):
    schema_hash: str


class ResourceStore(Artifact):
    """A resource dumped into its own file at ``path``, e.g. by a session."""

    kind: Literal["resource"] = "resource"
    schema_hash: str

    @property
    def resource_type(self) -> type[ResourceBase]:
        return resource_registry.get_resource_class(self.schema_hash)

    @property
    def types(self) -> list[str]:
        return [self.resource_type.get_label()]

    @property
    def formats(self) -> list[ArtifactFormat]:
        return [
            ArtifactFormat(suffix=method.suffix, label=method.label)
            for method in self.resource_type.export_methods().values()
        ]


class ResourceApi(ResourceHeader):
    id: str
    resource_type_label: str
    kind: Literal["tabular", "json"]
    has_visualization: bool

    @classmethod
    def from_store(
        cls, store: ResourceStore, resource_type: type[ResourceBase]
    ) -> "ResourceApi":
        return cls(
            id=store.id,
            name=store.name,
            created_at=store.created_at,
            source_id=store.source_id,
            schema_hash=store.schema_hash,
            resource_type_label=resource_type.get_label(),
            kind="tabular" if issubclass(resource_type, TabularResource) else "json",
            has_visualization=resource_type.has_visualization(),
        )

    @classmethod
    def from_stores(
        cls,
        stores: list[ResourceStore],
        resource_types: dict[str, type[ResourceBase]],
    ) -> "list[ResourceApi]":
        return [
            cls.from_store(store, resource_types[store.schema_hash])
            for store in stores
            if store.schema_hash in resource_types
        ]
