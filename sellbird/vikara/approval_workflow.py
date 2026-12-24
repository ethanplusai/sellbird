"""Vikara Marketing OS — Approval Workflow.

Extends Sellbird's existing outbox approval to cover all departments:
paid ads, email, CRM changes, publishing, any operation with material
financial or external impact.

Status flow: Proposed -> Approved -> Executing -> Completed / Failed / Rejected.
An approval is not proof of execution. A workflow call is not proof of success.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from sellbird.vikara.persistence import read_json, write_json


@dataclass
class ApprovalRecord:
    id: str
    action: str                      # exact action being approved
    payload: dict                    # exact payload — if it changes materially, re-approve
    product_id: str
    department: str
    requested_by: str = "hermes"
    status: str = "pending"          # pending / approved / rejected
    requested_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    decided_at: Optional[str] = None
    decided_by: Optional[str] = None
    decision_reason: Optional[str] = None
    executed_at: Optional[str] = None
    execution_result: Optional[dict] = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "action": self.action,
            "payload": self.payload,
            "product_id": self.product_id,
            "department": self.department,
            "requested_by": self.requested_by,
            "status": self.status,
            "requested_at": self.requested_at,
            "decided_at": self.decided_at,
            "decided_by": self.decided_by,
            "decision_reason": self.decision_reason,
            "executed_at": self.executed_at,
            "execution_result": self.execution_result,
        }


class ApprovalWorkflow:
    """Manages approval requests across all Vikara Marketing OS departments."""

    def __init__(self, state_manager=None):
        self._records: dict[str, ApprovalRecord] = {}
        self._state = state_manager
        self._counter = 0
        self._load()

    def request_approval(
        self, action: str, payload: dict, product_id: str,
        department: str, requested_by: str = "hermes",
    ) -> ApprovalRecord:
        """Create an approval request. The payload is frozen at request time."""
        self._counter += 1
        record = ApprovalRecord(
            id=f"appr-{self._counter:06d}",
            action=action,
            payload=dict(payload),
            product_id=product_id,
            department=department,
            requested_by=requested_by,
        )
        self._records[record.id] = record
        self._persist()
        return record

    def get(self, approval_id: str) -> Optional[ApprovalRecord]:
        return self._records.get(approval_id)

    def list_pending(self) -> list[ApprovalRecord]:
        return sorted(
            [r for r in self._records.values() if r.status == "pending"],
            key=lambda r: r.requested_at,
        )

    def approve(self, approval_id: str, decided_by: str) -> ApprovalRecord:
        """Approve the exact action and payload. Returns the record."""
        record = self._records.get(approval_id)
        if not record:
            raise KeyError(f"Approval {approval_id} not found")
        if record.status != "pending":
            raise ValueError(f"Approval {approval_id} is {record.status}, not pending")
        record.status = "approved"
        record.decided_at = datetime.now(timezone.utc).isoformat()
        record.decided_by = decided_by
        self._persist()
        return record

    def reject(self, approval_id: str, decided_by: str, reason: str = "") -> ApprovalRecord:
        record = self._records.get(approval_id)
        if not record:
            raise KeyError(f"Approval {approval_id} not found")
        if record.status != "pending":
            raise ValueError(f"Approval {approval_id} is {record.status}, not pending")
        record.status = "rejected"
        record.decided_at = datetime.now(timezone.utc).isoformat()
        record.decided_by = decided_by
        record.decision_reason = reason
        self._persist()
        return record

    def mark_executed(self, approval_id: str, result: Optional[dict] = None) -> ApprovalRecord:
        """Mark that the approved action has been executed. Execution is
        separate from approval."""
        record = self._records.get(approval_id)
        if not record:
            raise KeyError(f"Approval {approval_id} not found")
        record.executed_at = datetime.now(timezone.utc).isoformat()
        if result:
            record.execution_result = result
        self._persist()
        return record

    def payload_changed(self, approval_id: str, new_payload: dict) -> bool:
        """True if the payload differs materially from what was approved."""
        record = self._records.get(approval_id)
        if not record:
            return True
        return record.payload != dict(new_payload)

    def _persist(self) -> None:
        write_json(
            "vikara_approvals",
            {rid: r.to_dict() for rid, r in self._records.items()},
        )

    def _load(self) -> None:
        data = read_json("vikara_approvals")
        if data:
            self._records = {
                rid: ApprovalRecord(**d) for rid, d in data.items()
            }
            self._counter = max(self._counter, len(self._records))
