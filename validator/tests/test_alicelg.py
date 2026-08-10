import pytest
from aioresponses import aioresponses

from ..alicelg import get_routes, query_rpki_invalid_community
from ..status import RouteEntry

PAYLOAD_CONFIG = {
    "rpki": {
        "invalid": ["64501", "10", "20"],
    },
}

PAYLOAD_ROUTESERVERS = {
    "routeservers": [
        {"id": "server1", "group": "group1"},
        {"id": "server2", "group": "group1"},
        {"id": "server-ignored", "group": "group2"},
    ],
}

PAYLOAD_NEIGHBORS = {
    "neighbors": [
        {"id": "peer1", "state": "up", "address": "192.0.2.1", "asn": 64501},
        {"id": "peer-ignored", "state": "down"},
    ],
}

PAYLOAD_NEIGHBOURS = {
    "neighbours": [
        {"id": "peer1", "state": "up", "address": "192.0.2.1", "asn": 64501},
        {"id": "peer-ignored", "state": "down"},
    ],
}

PAYLOAD_ROUTES = {
    "imported": [
        {
            "network": "192.0.2.0/24",
            "bgp": {
                "as_path": ["64501", "64502"],
                "communities": [[64501, 1], [64501, 2]],
                "large_communities": [[64501, 10, 20]],
            },
        }
    ],
}


def prepare_query_rpki_invalid_community(http_mock, payload=PAYLOAD_CONFIG):
    http_mock.get("http://example.net/api/v1/config", status=200, payload=payload)


def prepare_get_routes(http_mock):
    http_mock.get(
        "http://example.net/api/v1/routeservers", status=200, payload=PAYLOAD_ROUTESERVERS
    )
    http_mock.get(
        "http://example.net/api/v1/routeservers/server1/neighbors",
        status=200,
        payload=PAYLOAD_NEIGHBORS,
    )
    http_mock.get(
        "http://example.net/api/v1/routeservers/server2/neighbors",
        status=200,
        payload=PAYLOAD_NEIGHBOURS,
    )
    http_mock.get(
        "http://example.net/api/v1/routeservers/server1/neighbors/peer1/routes/received",
        status=200,
        payload=PAYLOAD_ROUTES,
    )
    http_mock.get(
        "http://example.net/api/v1/routeservers/server2/neighbors/peer1/routes/received",
        status=200,
        payload=PAYLOAD_ROUTES,
    )


@pytest.mark.asyncio
async def test_query_rpki_invalid_community():
    with aioresponses() as http_mock:
        prepare_query_rpki_invalid_community(http_mock)
        response = await query_rpki_invalid_community("http://example.net/api/v1", True)
    assert response == {"64501:10:20"}

    # Newer Alice LG instances return a list of communities
    payload = {
        "rpki": {
            "invalid": [["64501", "10", "20"], ["64501", "10", "21"]],
        },
    }
    with aioresponses() as http_mock:
        prepare_query_rpki_invalid_community(http_mock, payload)
        response = await query_rpki_invalid_community("http://example.net/api/v1", True)
    assert response == {"64501:10:20", "64501:10:21"}

    payload = {
        "rpki": {
            "invalid": [],
        },
    }
    with aioresponses() as http_mock:
        prepare_query_rpki_invalid_community(http_mock, payload)
        response = await query_rpki_invalid_community("http://example.net/api/v1", True)
    assert response == set()

    payload = {}
    with aioresponses() as http_mock:
        prepare_query_rpki_invalid_community(http_mock, payload)
        response = await query_rpki_invalid_community("http://example.net/api/v1", True)
    assert response == set()


@pytest.mark.asyncio
async def test_get_routes():
    with aioresponses() as http_mock:
        prepare_get_routes(http_mock)
        response = [r async for r in get_routes("http://example.net/api/v1", "group1")]
    assert response == [
        RouteEntry(
            origin=64502,
            aspath="64501 64502",
            prefix="192.0.2.0/24",
            peer_ip="192.0.2.1",
            peer_as=64501,
            communities={"64501:2", "64501:10:20", "64501:1"},
            source="Alice LG route server server1 peer peer1",
        ),
        RouteEntry(
            origin=64502,
            aspath="64501 64502",
            prefix="192.0.2.0/24",
            peer_ip="192.0.2.1",
            peer_as=64501,
            communities={"64501:2", "64501:10:20", "64501:1"},
            source="Alice LG route server server2 peer peer1",
        ),
    ]
