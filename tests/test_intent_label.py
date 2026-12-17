"""The reply classifier's answer becomes the right intent label.

A model sometimes answers "Not interested" instead of "not_interested". Matched
as a plain substring, that read as "interested" and drafted a cheerful reply to
someone who had said no.
"""
import pytest

from sellbird.agents.handler import INTENT_LABELS, parse_intent_label


@pytest.mark.parametrize("answer, label", [
    ("not_interested", "not_interested"),
    ("Not interested", "not_interested"),
    ("not-interested", "not_interested"),
    ("NOT INTERESTED.", "not_interested"),
    ('"not interested"', "not_interested"),
    ("The label is: not interested", "not_interested"),
    ("Uninterested", "not_interested"),
    ("interested", "interested"),
    ("Interested", "interested"),
    ("accepted offer", "accepted_offer"),
    ("Wrong person", "wrong_person"),
    ("wrong-contact", "wrong_person"),
    ("Out of office", "ooo"),
    ("auto-reply", "ooo"),
    ("OOO", "ooo"),
    ("opt out", "unsubscribe"),
    ("Unsubscribe", "unsubscribe"),
    ("escalate", "escalate"),
])
def test_answers_map_to_labels(answer, label):
    assert parse_intent_label(answer) == label


@pytest.mark.parametrize("answer", ["", "   ", "maybe", "I can't tell"])
def test_unknown_answers_give_no_label(answer):
    assert parse_intent_label(answer) == ""


def test_every_label_parses_as_itself():
    for label in INTENT_LABELS:
        assert parse_intent_label(label) == label
