"""
Sentinel AML — Data Ingestion Service
Loads synthetic datasets into in-memory stores.
"""

import json
import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")

# In-memory data stores
_entities: list[dict] = []
_accounts: list[dict] = []
_transactions: list[dict] = []
_sanctions: list[dict] = []
_alerts: list[dict] = []

# O(1) lookup indexes (built during load_all_data)
_entity_index: dict[str, dict] = {}
_account_index: dict[str, dict] = {}
_alert_index: dict[str, dict] = {}
_tx_index: dict[str, dict] = {}

_loaded = False


def load_all_data():
    """Load all datasets from JSON files into memory."""
    global _entities, _accounts, _transactions, _sanctions, _alerts, _loaded
    global _entity_index, _account_index, _alert_index, _tx_index

    if _loaded:
        return

    files = {
        "entities": "entities.json",
        "accounts": "accounts.json",
        "transactions": "transactions.json",
        "sanctions": "sanctions.json",
        "alerts": "alerts.json",
    }

    for key, filename in files.items():
        filepath = os.path.join(DATA_DIR, filename)
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Dataset not found: {filepath}. Run generate_dataset.py first.")
        with open(filepath, "r") as f:
            data = json.load(f)
            if key == "entities":
                _entities = data
            elif key == "accounts":
                _accounts = data
            elif key == "transactions":
                _transactions = data
            elif key == "sanctions":
                _sanctions = data
            elif key == "alerts":
                _alerts = data

    # Build O(1) lookup indexes
    _entity_index = {e["entity_id"]: e for e in _entities}
    _account_index = {a["account_id"]: a for a in _accounts}
    _alert_index = {a["alert_id"]: a for a in _alerts}
    _tx_index = {t["tx_id"]: t for t in _transactions}

    _loaded = True
    logger.info(
        "Data loaded: %d entities, %d accounts, %d transactions, %d sanctions, %d alerts",
        len(_entities), len(_accounts), len(_transactions), len(_sanctions), len(_alerts),
    )


def get_entities() -> list[dict]:
    return _entities


def get_accounts() -> list[dict]:
    return _accounts


def get_transactions() -> list[dict]:
    return _transactions


def get_sanctions() -> list[dict]:
    return _sanctions


def get_alerts() -> list[dict]:
    return _alerts


def get_alert_by_id(alert_id: str) -> Optional[dict]:
    return _alert_index.get(alert_id)


def get_entity_by_id(entity_id: str) -> Optional[dict]:
    return _entity_index.get(entity_id)


def get_account_by_id(account_id: str) -> Optional[dict]:
    return _account_index.get(account_id)


def get_transactions_for_entity(entity_id: str) -> list[dict]:
    return [t for t in _transactions
            if t["sender_entity"] == entity_id or t["receiver_entity"] == entity_id]


def get_transactions_by_ids(tx_ids: list[str]) -> list[dict]:
    return [_tx_index[tid] for tid in tx_ids if tid in _tx_index]


def get_accounts_for_entity(entity_id: str) -> list[dict]:
    return [a for a in _accounts if a["entity_id"] == entity_id]


def check_sanctions(name: str, country: str) -> list[dict]:
    """Check if a name/country appears on sanctions list."""
    matches = []
    name_lower = name.lower()
    for s in _sanctions:
        if (s["name"].lower() in name_lower or
            name_lower in s["name"].lower() or
            any(name_lower in alias.lower() or alias.lower() in name_lower for alias in s.get("aliases", []))):
            matches.append(s)
        elif s["country"] == country:
            matches.append(s)
    return matches


def update_alert_status(alert_id: str, status: str):
    """Update alert status in memory."""
    alert = get_alert_by_id(alert_id)
    if alert:
        alert["status"] = status
