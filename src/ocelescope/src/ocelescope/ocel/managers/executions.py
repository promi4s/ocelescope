from __future__ import annotations

from typing import cast

import pandas as pd
from duckdb import DuckDBPyRelation

from ocelescope.ocel.constants.executions import (
    EXECUTION_ACT_LIST_COL,
    EXECUTION_EID_LIST_COL,
    EXECUTION_OTYPE_COL,
    EXECUTION_TSTAMP_LIST_COL,
    EXECUTION_VARIANT_ID_COL,
    VARIANT_ACT_LIST_COL,
    VARIANT_FREQUENCY_COL,
    VARIANT_OTYPE_COL,
)
from ocelescope.ocel.constants.pm4py import OID_COL
from ocelescope.ocel.constants.tables import E2O_TABLE, EVENTS_TABLE, OBJECTS_TABLE
from ocelescope.ocel.managers.base import BaseManager
from ocelescope.ocel.sql.executions import object_executions, object_variants
from ocelescope.ocel.sql.objects import filter_by_object_type
from ocelescope.ocel.util.hash import hash_string_list
from ocelescope.util.sql import ident


class ExecutionsManager(BaseManager):
    """
    Manages object executions and their variants.

    An object's *execution* is the sequence of activities it takes part in, in
    time order; a *variant* is a distinct such sequence, and every object
    following it is one of its cases.

    A variant is identified by ``<object type>_<hash of the activity sequence>``,
    so the id depends only on the sequence itself -- the same execution keeps its
    id across logs, and across filtered views of one log. Two objects share a
    variant exactly when the same activities happened at the same times; events
    sharing a timestamp are ordered by activity, then by event id.

    The grouping runs in DuckDB, so an object's events are collapsed into its
    sequence without any of them being read into Python.
    """

    def _executions(
        self, object_types: list[str] | None, **lists: bool
    ) -> DuckDBPyRelation:
        cursor = self._cursor()
        objects = cursor.table(OBJECTS_TABLE)
        if object_types is not None:
            objects = filter_by_object_type(objects, object_types)
        return object_executions(
            cursor.table(EVENTS_TABLE), objects, cursor.table(E2O_TABLE), **lists
        )

    def _variant_ids(self, otypes: pd.Series, sequences: pd.Series) -> pd.Series:
        """The variant id of each ``(object type, activity sequence)`` pair."""
        return otypes + "_" + sequences.apply(hash_string_list)

    def get_object_executions(
        self,
        object_types: list[str] | None = None,
        include_timestamps: bool = False,
        include_eid: bool = False,
    ) -> pd.DataFrame:
        """
        Return one execution per object: its activity sequence and variant id.

        Objects taking part in no event have no execution and are left out.

        Args:
            object_types: Optional object types to include (None = all).
            include_timestamps: Also return each execution's event timestamps.
            include_eid: Also return each execution's event ids.

        Returns:
            pandas.DataFrame: Indexed by `ocel:oid`, with the object type, the
            activity sequence, the requested optional sequences, and `variant_id`.
        """
        executions = (
            self._executions(
                object_types, timestamps=include_timestamps, event_ids=include_eid
            )
            .order(ident(OID_COL))
            .df()
            .set_index(OID_COL)
        )

        for column in (EXECUTION_ACT_LIST_COL, EXECUTION_EID_LIST_COL):
            if column in executions.columns:
                executions[column] = executions[column].apply(list)
        if EXECUTION_TSTAMP_LIST_COL in executions.columns:
            executions[EXECUTION_TSTAMP_LIST_COL] = executions[
                EXECUTION_TSTAMP_LIST_COL
            ].apply(lambda times: [pd.Timestamp(time) for time in times])

        executions[EXECUTION_VARIANT_ID_COL] = self._variant_ids(
            cast(pd.Series, executions[EXECUTION_OTYPE_COL]),
            cast(pd.Series, executions[EXECUTION_ACT_LIST_COL]),
        )
        return executions

    def get_object_variants(
        self, object_types: list[str] | None = None
    ) -> pd.DataFrame:
        """
        Return the distinct executions, with how many objects follow each.

        Identical sequences are grouped by DuckDB, so this reads one row per
        variant rather than one per object.

        Args:
            object_types: Optional object types to include (None = all).

        Returns:
            pandas.DataFrame: Indexed by `variant_id`, with the object type, the
            activity sequence and the number of objects following it.
        """
        variants = (
            object_variants(self._executions(object_types))
            .order(
                f"{ident(VARIANT_OTYPE_COL)} DESC, {ident(VARIANT_FREQUENCY_COL)} DESC, "
                f"{ident(VARIANT_ACT_LIST_COL)}"
            )
            .df()
        )
        variants[VARIANT_ACT_LIST_COL] = variants[VARIANT_ACT_LIST_COL].apply(list)
        variants[EXECUTION_VARIANT_ID_COL] = self._variant_ids(
            cast(pd.Series, variants[VARIANT_OTYPE_COL]),
            cast(pd.Series, variants[VARIANT_ACT_LIST_COL]),
        )
        return cast(
            pd.DataFrame,
            variants.set_index(EXECUTION_VARIANT_ID_COL)[
                [VARIANT_OTYPE_COL, VARIANT_ACT_LIST_COL, VARIANT_FREQUENCY_COL]
            ],
        )

    def get_variant_object_ids(
        self, object_type: str, variant_ids: list[str]
    ) -> list[str]:
        """Return the ids of the objects of ``object_type`` that follow any of ``variant_ids``."""
        otype, activities = ident(EXECUTION_OTYPE_COL), ident(EXECUTION_ACT_LIST_COL)
        rows = (
            self._executions([object_type])
            .aggregate(
                f"{otype}, {activities}, list({ident(OID_COL)})",
                f"{otype}, {activities}",
            )
            .fetchall()
        )
        wanted = set(variant_ids)
        matched: list[str] = []
        for otype, act_list, ids in rows:
            if f"{otype}_{hash_string_list(act_list)}" in wanted:
                matched.extend(ids)
        return sorted(matched)
