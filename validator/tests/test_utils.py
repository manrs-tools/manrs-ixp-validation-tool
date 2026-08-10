import asyncio

import pytest

from validator.status import RouteEntry
from validator.utils import get_data_from_json, route_tasks_to_route_entries


def test_return_specified_key():
    data = get_data_from_json({"foo": "bar"}, ["foo"])

    assert data == "bar"


def test_return_all_data_if_no_key_specified():
    data = get_data_from_json({"foo": "bar"})

    assert data == {"foo": "bar"}


def test_return_first_key_if_it_exists():
    data = get_data_from_json({"foo": "bar"}, ["foo", "baz"])

    assert data == "bar"


def test_return_second_key_if_first_key_does_not_exist():
    data = get_data_from_json({"foo": "bar"}, ["baz", "foo"])

    assert data == "bar"


def test_return_none_if_no_provided_keys_exist():
    data = get_data_from_json({"foo": "bar"}, ["baz", "no-key"])

    assert data is None


async def _routes_task(as_paths):
    routes = [{"network": "192.0.2.0/24", "bgp": {"as_path": p}} for p in as_paths]
    return routes, {"peer_ip": "192.0.2.1", "peer_as": 64501}


@pytest.mark.asyncio
async def test_origin_unset_when_path_has_no_single_origin_as():
    # AS_SET/confederation segments and empty paths have no single origin AS
    tasks = [asyncio.ensure_future(_routes_task([[64501, "{", 64502, "64503}"], []]))]

    entries = [entry async for entry in route_tasks_to_route_entries(tasks, "test")]

    assert [(entry.origin, entry.aspath) for entry in entries] == [
        (None, "64501 { 64502 64503}"),
        (None, ""),
    ]


@pytest.mark.asyncio
async def test_origin_set_for_regular_path():
    tasks = [asyncio.ensure_future(_routes_task([[64501, 64502]]))]

    entries = [entry async for entry in route_tasks_to_route_entries(tasks, "test")]

    assert entries == [
        RouteEntry(
            origin=64502,
            aspath="64501 64502",
            prefix="192.0.2.0/24",
            peer_ip="192.0.2.1",
            peer_as=64501,
            communities=set(),
            source="test",
        )
    ]
