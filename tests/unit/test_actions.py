"""Unit tests for BaseAction contract and ActionResult behaviour.

Run with -s to see the printed flow trace.
"""

import pytest

from showup.actions.base import ActionResult, BaseAction

# ─── BaseAction interface contract ───────────────────────────────────────────


def test_base_action__cannot_be_instantiated_directly():
    print(
        "\n[FLOW] BaseAction is abstract — cannot be instantiated without implementing execute + validate"
    )
    with pytest.raises(TypeError):
        BaseAction()  # type: ignore[abstract]
    print("  → TypeError raised as expected ✓")


def test_base_action__concrete_subclass_must_implement_both_methods():
    print("\n[FLOW] Subclass missing execute() also raises TypeError")

    class IncompleteAction(BaseAction):
        async def validate(self, payload: dict) -> bool:
            return True

        # execute not implemented

    with pytest.raises(TypeError):
        IncompleteAction()
    print("  → TypeError raised for incomplete subclass ✓")


# ─── ActionResult ─────────────────────────────────────────────────────────────


def test_action_result__success_state__carries_detail_message():
    print("\n[FLOW] successful action execution → ActionResult.success=True with detail")
    result = ActionResult(success=True, detail="Reply sent to boss@company.com")
    print(f"  → success: {result.success}")
    print(f"  → detail:  {result.detail}")
    assert result.success is True
    assert "boss@company.com" in result.detail
    print("  → success result carries meaningful detail ✓")


def test_action_result__failure_state__carries_error_detail():
    print("\n[FLOW] failed action execution → ActionResult.success=False with error detail")
    result = ActionResult(success=False, detail="SMTP timeout — could not deliver message")
    print(f"  → success: {result.success}")
    print(f"  → detail:  {result.detail}")
    assert result.success is False
    assert "timeout" in result.detail
    print("  → failure result carries meaningful error detail ✓")


# ─── Concrete BaseAction subclass contract ───────────────────────────────────


class FakeSendReplyAction(BaseAction):
    """Minimal concrete action used only in these tests."""

    async def validate(self, payload: dict) -> bool:
        return "recipient" in payload and "body" in payload

    async def execute(self, payload: dict) -> ActionResult:
        if not await self.validate(payload):
            return ActionResult(success=False, detail="Missing required fields: recipient or body")
        return ActionResult(
            success=True,
            detail=f"Reply sent to {payload['recipient']}",
        )


@pytest.mark.anyio
async def test_base_action__validate__returns_true_when_payload_is_complete():
    print("\n[FLOW] validate(): complete payload → True")
    action = FakeSendReplyAction()
    payload = {"recipient": "boss@company.com", "body": "Numbers attached."}
    result = await action.validate(payload)
    print(f"  → payload:  {payload}")
    print(f"  → valid:    {result}")
    assert result is True
    print("  → complete payload passes validation ✓")


@pytest.mark.anyio
async def test_base_action__validate__returns_false_when_required_field_is_missing():
    print("\n[FLOW] validate(): missing 'body' → False")
    action = FakeSendReplyAction()
    payload = {"recipient": "boss@company.com"}
    result = await action.validate(payload)
    print(f"  → payload: {payload}")
    print(f"  → valid:   {result}")
    assert result is False
    print("  → incomplete payload fails validation ✓")


@pytest.mark.anyio
async def test_base_action__execute__sends_reply_and_returns_success():
    print("\n[FLOW] execute(): valid payload → action runs → ActionResult.success=True")
    action = FakeSendReplyAction()
    payload = {
        "recipient": "boss@company.com",
        "body": "Here are the updated Q3 numbers.",
    }
    result = await action.execute(payload)
    print(f"  → success: {result.success}")
    print(f"  → detail:  {result.detail}")
    assert result.success is True
    assert "boss@company.com" in result.detail
    print("  → reply dispatched successfully ✓")


@pytest.mark.anyio
async def test_base_action__execute__returns_failure_when_payload_invalid():
    print("\n[FLOW] execute(): missing fields → ActionResult.success=False without raising")
    action = FakeSendReplyAction()
    payload = {"body": "Numbers attached."}  # no recipient
    result = await action.execute(payload)
    print(f"  → success: {result.success}")
    print(f"  → detail:  {result.detail}")
    assert result.success is False
    assert "recipient" in result.detail
    print("  → invalid payload produces graceful failure, no exception ✓")
