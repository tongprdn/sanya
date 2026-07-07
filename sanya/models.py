from pydantic import BaseModel
from typing import Optional
from enum import Enum


class Role(str, Enum):
    user = "user"
    assistant = "assistant"


class Message(BaseModel):
    role: Role
    content: str


class ContractData(BaseModel):
    """Fields Agent 1 collects during the interview."""
    contract_type: Optional[str] = None       # e.g. "condo_rental"
    landlord_name: Optional[str] = None
    tenant_name: Optional[str] = None
    property_address: Optional[str] = None
    rent_amount: Optional[float] = None
    deposit_amount: Optional[float] = None
    lease_start: Optional[str] = None
    lease_end: Optional[str] = None
    pet_policy: Optional[str] = None
    special_terms: Optional[str] = None

    def is_complete(self) -> bool:
        required = [
            self.contract_type, self.landlord_name, self.tenant_name,
            self.property_address, self.rent_amount, self.deposit_amount,
            self.lease_start, self.lease_end,
        ]
        return all(f is not None for f in required)
