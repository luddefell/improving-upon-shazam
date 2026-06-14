from song_detective.api import app


def test_plan_rest_surface_is_registered():
    routes = {
        (route.path, method)
        for route in app.routes
        if hasattr(route, "methods")
        for method in route.methods
    }

    expected = {
        ("/api/catalog/tracks", "GET"),
        ("/api/catalog/tracks", "POST"),
        ("/api/catalog/stats", "GET"),
        ("/api/cases", "GET"),
        ("/api/cases", "POST"),
        ("/api/cases/{case_id}", "GET"),
        ("/api/cases/{case_id}/clues", "POST"),
        ("/api/cases/{case_id}/producer-lens", "GET"),
        ("/internal/index-track", "POST"),
        ("/internal/match-clip", "POST"),
        ("/internal/analyze-track", "GET"),
    }

    assert expected.issubset(routes)
