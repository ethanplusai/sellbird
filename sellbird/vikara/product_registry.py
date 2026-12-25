"""Vikara Marketing OS — Product Registry.

Multi-product support: each SaaS product owned or managed by Vikara gets its
own marketing profile, positioning, audience, conversion goals, and data
isolation. Customer data, analytics, messaging, and performance are never
mixed between products.

The registry is extensible: new products can be added by registering them
here, without redesigning the system.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Optional

from sellbird.vikara.persistence import read_json, write_json


@dataclass
class Product:
    """A single SaaS product under the Vikara parent company."""

    id: str                      # e.g. "ai-slop-checker"
    name: str                    # e.g. "AI Slop Checker"
    description: str             # one-line description
    website: Optional[str] = None
    conversion_goal: Optional[str] = None  # signup / trial / demo / purchase
    target_audience: Optional[str] = None
    positioning: Optional[str] = None
    reply_to_email: Optional[str] = None   # product-specific support/contact address
    competitors: list[str] = field(default_factory=list)
    acquisition_channels: list[str] = field(default_factory=list)
    status: str = "active"           # active / archived
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return asdict(self)


class ProductRegistry:
    """In-memory product registry backed by Sellbird's state store.

    Every record carries a product_id so data can never leak between
    products. The registry is the single source of truth for which products
    exist and their marketing profiles.
    """

    def __init__(self, state_manager=None):
        self._products: dict[str, Product] = {}
        self._state = state_manager
        self._register_defaults()
        self._load_overrides()

    # ------------------------------------------------------------------ #
    # Default products
    # ------------------------------------------------------------------ #
    def _register_defaults(self) -> None:
        defaults = [
            Product(
                id="promptforger",
                name="Promptforger",
                description="AI prompt engineering and optimization platform.",
                conversion_goal="signup",
                target_audience="Prompt engineers, AI teams, content creators",
                acquisition_channels=["seo", "cold_outreach", "paid_search"],
            ),
            Product(
                id="citable",
                name="Citable",
                description="AI-powered citation and research management tool.",
                conversion_goal="signup",
                target_audience="Researchers, academics, students, analysts",
                acquisition_channels=["seo", "cold_outreach", "paid_search"],
            ),
            Product(
                id="morphfolio",
                name="MorphFolio",
                description="Portfolio automation for designers and creatives.",
                conversion_goal="trial",
                target_audience="Designers, photographers, agencies",
                acquisition_channels=["seo", "cold_outreach", "paid_social"],
            ),
            Product(
                id="ai-slop-checker",
                name="AI Slop Checker",
                description="Detects low-quality AI-generated content.",
                conversion_goal="signup",
                target_audience="Content teams, editors, publishers",
                acquisition_channels=["seo", "cold_outreach", "paid_search"],
            ),
        ]
        for p in defaults:
            self._products[p.id] = p

    def _load_overrides(self) -> None:
        """Load user-registered products persisted to disk."""
        data = read_json("vikara_products")
        if data:
            for pid, d in data.items():
                self._products[pid] = Product(**d)

    # ------------------------------------------------------------------ #
    # CRUD
    # ------------------------------------------------------------------ #
    def register(self, product: Product) -> Product:
        """Register a new product. Overwrites if id already exists."""
        product.updated_at = datetime.now(timezone.utc).isoformat()
        self._products[product.id] = product
        self._persist_overrides()
        return product

    def get(self, product_id: str) -> Optional[Product]:
        return self._products.get(product_id)

    def list(self) -> list[Product]:
        return sorted(self._products.values(), key=lambda p: p.name)

    def active(self) -> list[Product]:
        return [p for p in self._products.values() if p.status == "active"]

    def delete(self, product_id: str) -> bool:
        if product_id in self._products:
            del self._products[product_id]
            self._persist_overrides()
            return True
        return False

    def _persist_overrides(self) -> None:
        """Persist only user-added products (not defaults) to disk."""
        overrides = {}
        default_ids = {"promptforger", "citable", "morphfolio", "ai-slop-checker"}
        for pid, p in self._products.items():
            if pid not in default_ids:
                overrides[pid] = p.to_dict()
        write_json("vikara_products", overrides)

    # ------------------------------------------------------------------ #
    # Data isolation helper
    # ------------------------------------------------------------------ #
    def validate_product_id(self, product_id: str) -> bool:
        """Return True if product_id is a known active product."""
        p = self._products.get(product_id)
        return p is not None and p.status == "active"

    def portfolio_summary(self) -> dict:
        """High-level view of all products for reporting."""
        return {
            "total_products": len(self._products),
            "active_products": len(self.active()),
            "products": [
                {
                    "id": p.id,
                    "name": p.name,
                    "conversion_goal": p.conversion_goal,
                    "status": p.status,
                }
                for p in self.list()
            ],
        }
