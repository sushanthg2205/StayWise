"""Automated functional tests for the StayWise support agent."""

from unittest.mock import Mock

import pytest

from agent.guest_support_agent import GuestSupportAgent


@pytest.fixture
def agent():
    """Create an agent without loading the embedding model."""
    instance = GuestSupportAgent.__new__(GuestSupportAgent)
    instance.retriever = Mock()
    return instance


@pytest.mark.parametrize(
    "question,expected",
    [
        ("What is the cancellation policy?", "cancellation"),
        ("How long does a refund take?", "refund"),
        ("Can I bring my pet?", "pet"),
        ("What time is check-in?", "checkin_checkout"),
        ("What should I do if my payment fails?", "payment_policy"),
        ("How do I report a property access issue?", "property_issue"),
        ("What is my booking status?", "booking_lookup"),
        ("What is my payment status?", "payment_lookup"),
        ("I am in immediate danger", "urgent_support"),
    ],
)
def test_intent_detection(agent, question, expected):
    assert agent.detect_intent(question) == expected


@pytest.mark.parametrize(
    "question",
    [
        "What is my booking status?",
        "What is my payment status?",
    ],
)
def test_missing_guest_verification(agent, question):
    response = agent.respond(question)

    assert "verification" in response["answer"].lower()
    assert response["data"] is None
    assert response["sources"] == []


def test_empty_question(agent):
    with pytest.raises(ValueError):
        agent.respond("   ")


def test_cancellation_policy_chunks(agent):
    agent.retriever.retrieve.return_value = [
        {
            "source": "cancellation_policy.pdf",
            "page": 1,
            "chunk_id": 0,
            "text": "Guest cancellation policy.",
            "similarity": 0.55,
        },
        {
            "source": "cancellation_policy.pdf",
            "page": 1,
            "chunk_id": 1,
            "text": "Host cancellation: full refund.",
            "similarity": 0.52,
        },
        {
            "source": "pet_policy.pdf",
            "page": 1,
            "chunk_id": 5,
            "text": "Pet-friendly properties only.",
            "similarity": 0.40,
        },
    ]

    response = agent.respond("What is the cancellation policy?")

    assert "Guest cancellation" in response["answer"]
    assert "Host cancellation" in response["answer"]
    assert "Pet-friendly" not in response["answer"]
    assert len(response["sources"]) == 2


def test_missing_policy_evidence(agent):
    agent.retriever.retrieve.return_value = []

    response = agent.respond("What is the refund policy?")

    assert response["escalation"] is True
    assert response["sources"] == []


def test_property_issue_escalation(agent):
    agent.retriever.retrieve.return_value = [
        {
            "source": "property_issue_policy.pdf",
            "page": 1,
            "chunk_id": 6,
            "text": "Contact the host and guest support.",
            "similarity": 0.46,
        }
    ]

    response = agent.respond("I have a property access issue")

    assert response["intent"] == "property_issue"
    assert response["escalation"] is True
    assert len(response["sources"]) == 1


def test_urgent_support(agent):
    response = agent.respond("I am in immediate danger")

    assert response["escalation"] is True
    assert "emergency services" in response["answer"]
    agent.retriever.retrieve.assert_not_called()