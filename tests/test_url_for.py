import asyncio

import pytest

from sanic_testing.testing import SanicTestClient

from sanic.blueprints import Blueprint


def test_routes_with_host(app):
    @app.route("/", name="hostindex", host="example.com")
    @app.route("/path", name="hostpath", host="path.example.com")
    def index(request):
        pass

    assert app.url_for("hostindex") == "/"
    assert app.url_for("hostpath") == "/path"
    assert app.url_for("hostindex", _external=True) == "http://example.com/"
    assert (
        app.url_for("hostpath", _external=True)
        == "http://path.example.com/path"
    )


def test_routes_with_multiple_hosts(app):
    @app.route("/", name="hostindex", host=["example.com", "path.example.com"])
    def index(request):
        pass

    assert app.url_for("hostindex") == "/"
    assert (
        app.url_for("hostindex", _host="example.com") == "http://example.com/"
    )

    with pytest.raises(ValueError) as e:
        assert app.url_for("hostindex", _external=True)
    assert str(e.value).startswith("Host is ambiguous")

    with pytest.raises(ValueError) as e:
        assert app.url_for("hostindex", _host="unknown.com")
    assert str(e.value).startswith(
        "Requested host (unknown.com) is not available for this route"
    )


@pytest.mark.parametrize(
    "name,expected",
    (
        ("test_route", "/bp/route"),
        ("test_route2", "/bp/route2"),
        ("foobar_3", "/bp/route3"),
    ),
)
def test_websocket_bp_route_name(app, name, expected):
    """Tests that blueprint websocket route is named."""
    event = asyncio.Event()
    bp = Blueprint("test_bp", url_prefix="/bp")

    @bp.get("/main")
    async def main(request): ...

    @bp.websocket("/route")
    async def test_route(request, ws):
        event.set()

    @bp.websocket("/route2")
    async def test_route2(request, ws):
        event.set()

    @bp.websocket("/route3", name="foobar_3")
    async def test_route3(request, ws):
        event.set()

    app.blueprint(bp)

    uri = app.url_for("test_bp.main")
    assert uri == "/bp/main"

    uri = app.url_for(f"test_bp.{name}")
    assert uri == expected
    request, response = SanicTestClient(app).websocket(uri)
    assert response.opened is True
    assert event.is_set()


# TODO: add test with a route with multiple hosts
# TODO: add test with a route with _host in url_for
@pytest.mark.parametrize(
    "path,strict,expected",
    (
        ("/foo", False, "/foo"),
        ("/foo/", False, "/foo"),
        ("/foo", True, "/foo"),
        ("/foo/", True, "/foo/"),
    ),
)
def test_trailing_slash_url_for(app, path, strict, expected):
    @app.route(path, strict_slashes=strict)
    def handler(*_): ...

    url = app.url_for("handler")
    assert url == expected


@pytest.mark.parametrize(
    "label,expected",
    (
        ("C# guide", "/catalog/C%23%20guide?page=2#details"),
        ("Why?", "/catalog/Why%3F?page=2"),
        ("a b", "/catalog/a%20b?page=2"),
        ("100%", "/catalog/100%25?page=2"),
        (r"\1", "/catalog/%5C1?page=2"),
        ("café", "/catalog/caf%C3%A9?page=2"),
    ),
)
def test_url_for_escapes_route_parameters(app, label, expected):
    @app.get("/catalog/<label:str>", name="item", unquote=True)
    async def item(request, label): ...

    kwargs = {"label": label, "page": 2}
    if label == "C# guide":
        kwargs["_anchor"] = "details"
    assert app.url_for("item", **kwargs) == expected


def test_url_for_escapes_path_parameter_segments(app):
    @app.get("/files/<path:path>", name="file")
    async def file(request, path): ...

    assert app.url_for("file", path="a b/c#d.txt") == "/files/a%20b/c%23d.txt"
