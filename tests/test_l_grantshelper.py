"""Tests for the l_grants helper."""

from types import SimpleNamespace

import pytest

from regolith.helpers.l_grantshelper import GrantsListerHelper, missing_grant_fields

COMPLETE_GRANT = {
    "_id": "dmref26",
    "title": "A grant",
    "amount": 1000.0,
    "currency": "USD",
    "funder": "NSF",
    "program": "DMREF",
    "awardnr": "DMR-0001",
    "account": "GG001",
    "alias": "dmref",
    "admin": "physics",
    "institution": "columbiau",
    "status": "accepted",
    "team": [{"name": "Simon Billinge", "position": "pi"}],
    "begin_date": "2026-09-01",
    "end_date": "2029-08-31",
}


# Test that the fields a grant still needs are reported, whichever date style it uses
@pytest.mark.parametrize(
    "changes, expected_missing",
    [
        # C1: a grant with every expected field, expect nothing missing
        pytest.param({}, [], id="complete"),
        # C2: dates in the legacy day, month and year style, expect nothing missing
        pytest.param(
            {"begin_date": None, "end_date": None, "begin_year": 2026, "begin_month": 9, "end_year": 2029},
            [],
            id="legacy-dates",
        ),
        # C3: 1. an empty awardnr, 2. no account and 3. an empty team, expect all three missing
        pytest.param({"awardnr": "", "account": None, "team": []}, ["awardnr", "account", "team"], id="unset"),
        # C4: no end date, expect only the end date missing
        pytest.param({"end_date": None}, ["end_date"], id="no-end-date"),
    ],
)
def test_missing_fields(changes, expected_missing):
    grant = {key: value for key, value in {**COMPLETE_GRANT, **changes}.items() if value is not None}
    assert missing_grant_fields(grant) == expected_missing


# Test displaying award numbers, expect the existing layout and stored values preserved
@pytest.mark.parametrize(
    "award_fields, expected_awardnr",
    [
        # C1: An integer award number, expect its decimal representation
        pytest.param({"awardnr": 1234567}, "1234567", id="integer"),
        # C2: A string award number, expect its original text
        pytest.param({"awardnr": "DMR-0001"}, "DMR-0001", id="string"),
        # C3: A string with leading zeros, expect those zeros preserved
        pytest.param({"awardnr": "0012345"}, "0012345", id="leading-zeros"),
        # C4: Zero, expect it displayed rather than treated as missing
        pytest.param({"awardnr": 0}, "0", id="zero"),
        # C5: An empty or omitted award number, expect a blank column
        pytest.param({"awardnr": ""}, "", id="empty"),
        pytest.param({}, "", id="missing"),
        # C6: An award number longer than the column width, expect no truncation
        pytest.param({"awardnr": "12345678901234567"}, "12345678901234567", id="long-string"),
    ],
)
def test_list_award_numbers(award_fields, expected_awardnr, capsys):
    grant = {key: value for key, value in COMPLETE_GRANT.items() if key != "awardnr"}
    grant.update(award_fields)
    helper = GrantsListerHelper.__new__(GrantsListerHelper)
    helper.rc = SimpleNamespace(
        filter=None, date="2026-09-02", current=False, reveal_hidden=False, keys=None, verbose=False
    )
    helper.gtx = {"grants": [grant]}

    helper.sout()

    expected_output = (
        "\nAdministered by: physics\n"
        f"  {'dmref':15}\t awardnr: {expected_awardnr:15}\t "
        f"acctn: {'GG001':20}\t 2026-09-01 to 2029-08-31\n"
    )
    assert capsys.readouterr().out == expected_output
    assert ("awardnr" in grant) == ("awardnr" in award_fields)
    assert grant.get("awardnr") is award_fields.get("awardnr")
