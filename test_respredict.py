import os

os.environ.setdefault("YELP_API_KEY", "test")

import matplotlib
matplotlib.use("Agg")

import requests
import respredict


def venue(id, **extra):
    return {"id": id, "name": id, "rating": 4.0, "review_count": 10,
            "location": {"zip_code": "95112", "city": "San Jose"},
            "categories": [{"title": "Japanese"}], **extra}


def test_results_without_any_price():
    df = respredict.process_to_dataframe([venue("a"), venue("a"), venue("b")])
    assert list(df["id"]) == ["a", "b"]
    assert df["price"].isna().all()


def test_cuisine_falls_back_when_yelp_uses_another_category():
    df = respredict.process_to_dataframe([venue("a", price="$")])
    assert list(respredict.recommend_dining(df, 2, "sushi")["name"]) == ["a"]


def test_large_groups_rank_by_review_count():
    df = respredict.process_to_dataframe([venue("small", rating=5.0), venue("big", review_count=900)])
    assert respredict.recommend_dining(df, 8)["name"][0] == "big"
    assert respredict.recommend_dining(df, 2)["name"][0] == "small"


def test_network_failure_returns_no_venues(monkeypatch):
    def fail(*args, **kwargs):
        raise requests.ConnectionError
    monkeypatch.setattr(requests, "get", fail)
    assert respredict.get_restaurant_data("95112") == []
