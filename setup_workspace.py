"""
AXIOM — Workspace Setup
Creates JPMC-flavored mock data files for demo purposes.
These are REAL files the agent will operate on.
"""

import os
import json

WORKSPACE = os.path.expanduser("~/Desktop/axiom-workspace")


def create_workspace():
    os.makedirs(WORKSPACE, exist_ok=True)
    print(f"📁 Creating workspace at: {WORKSPACE}\n")

    # ── 1. CLN Migration Config ──────────────────────────────────
    cln_config = {
        "project": "CLN_Migration_Phase3",
        "version": "2.4.1",
        "environment": "UAT",
        "region": "NA",
        "migration_date": "2026-06-15",
        "source_system": "MERCURY",
        "target_system": "ATLAS",
        "batch_size": 5000,
        "retry_policy": {
            "max_retries": 3,
            "backoff_seconds": 30,
            "dead_letter_queue": "dlq-cln-migration"
        },
        "field_mappings": {
            "trade_id": "TRADE_REF_ID",
            "counterparty": "CPTY_CODE",
            "notional": "NOTIONAL_AMT",
            "currency": "CCY_CODE",
            "settlement_date": "SETTLE_DT",
            "status": "TRADE_STATUS"
        },
        "validation_rules": [
            "notional_must_be_positive",
            "settlement_date_must_be_future",
            "counterparty_must_exist_in_registry"
        ],
        "notifications": {
            "on_success": ["cln-team@jpmc.internal", "ops-dashboard"],
            "on_failure": ["cln-team@jpmc.internal", "pagerduty-cln"]
        }
    }
    write_json("cln_config.json", cln_config)

    # ── 2. Trade Data CSV ────────────────────────────────────────
    trade_csv = """trade_id,counterparty,asset_class,notional,currency,trade_date,settlement_date,status,desk
TRD-2026-0001,GOLDMAN_SACHS,FX_FORWARD,2500000,USD,2026-06-01,2026-06-03,SETTLED,FX_DESK_NY
TRD-2026-0002,MORGAN_STANLEY,IRS,15000000,USD,2026-06-01,2026-06-15,PENDING,RATES_DESK_NY
TRD-2026-0003,BARCLAYS,CDS,750000,EUR,2026-06-02,2026-06-05,SETTLED,CREDIT_DESK_LN
TRD-2026-0004,DEUTSCHE_BANK,FX_SPOT,180000,GBP,2026-06-02,2026-06-04,SETTLED,FX_DESK_LN
TRD-2026-0005,CITI,EQUITY_SWAP,8200000,USD,2026-06-03,2026-06-17,PENDING,EQ_DESK_NY
TRD-2026-0006,UBS,BOND,3400000,CHF,2026-06-03,2026-06-06,SETTLED,FI_DESK_ZR
TRD-2026-0007,BNP_PARIBAS,FX_OPTION,12500000,EUR,2026-06-04,2026-06-18,PENDING,FX_DESK_LN
TRD-2026-0008,HSBC,IRS,950000,GBP,2026-06-04,2026-06-18,PENDING,RATES_DESK_LN
TRD-2026-0009,NOMURA,CDS,22000000,JPY,2026-06-05,2026-06-19,PENDING,CREDIT_DESK_TK
TRD-2026-0010,SOCIETE_GENERALE,EQUITY_SWAP,4100000,EUR,2026-06-05,2026-06-19,SETTLED,EQ_DESK_PR
TRD-2026-0011,GOLDMAN_SACHS,BOND,1200000,USD,2026-06-06,2026-06-09,FAILED,FI_DESK_NY
TRD-2026-0012,JP_MORGAN_INTERNAL,FX_FORWARD,45000000,USD,2026-06-06,2026-06-20,PENDING,FX_DESK_NY
TRD-2026-0013,BARCLAYS,IRS,6700000,GBP,2026-06-07,2026-06-21,PENDING,RATES_DESK_LN
TRD-2026-0014,CREDIT_SUISSE,FX_SPOT,320000,CHF,2026-06-07,2026-06-09,SETTLED,FX_DESK_ZR
TRD-2026-0015,WELLS_FARGO,CDS,1800000,USD,2026-06-08,2026-06-22,PENDING,CREDIT_DESK_NY"""

    write_text("trade_data.csv", trade_csv.strip())

    # ── 3. Settlement Engine Python File ─────────────────────────
    settlement_py = '''"""
Settlement Engine — Core Enums and Configuration
JPMC Internal — CLN Migration Project
"""

from enum import Enum
from dataclasses import dataclass
from datetime import datetime


class AssetClass(Enum):
    FX_FORWARD = "FX_FORWARD"
    FX_SPOT = "FX_SPOT"
    FX_OPTION = "FX_OPTION"
    IRS = "IRS"
    CDS = "CDS"
    EQUITY_SWAP = "EQUITY_SWAP"
    BOND = "BOND"


class TradeStatus(Enum):
    PENDING = "PENDING"
    VALIDATED = "VALIDATED"
    MATCHED = "MATCHED"
    SETTLED = "SETTLED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class Region(Enum):
    NA = "North America"
    EMEA = "Europe, Middle East, Africa"
    APAC = "Asia Pacific"


class Currency(Enum):
    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"
    JPY = "JPY"
    CHF = "CHF"


@dataclass
class Trade:
    trade_id: str
    counterparty: str
    asset_class: AssetClass
    notional: float
    currency: Currency
    trade_date: datetime
    settlement_date: datetime
    status: TradeStatus
    desk: str

    def is_large_trade(self) -> bool:
        """Check if trade exceeds $1M notional threshold."""
        return self.notional > 1_000_000

    def days_to_settlement(self) -> int:
        """Calculate business days until settlement."""
        delta = self.settlement_date - datetime.now()
        return max(0, delta.days)


@dataclass
class SettlementBatch:
    batch_id: str
    trades: list[Trade]
    created_at: datetime
    region: Region

    @property
    def total_notional(self) -> float:
        return sum(t.notional for t in self.trades)

    @property
    def trade_count(self) -> int:
        return len(self.trades)


# Settlement processing configuration
SETTLEMENT_CONFIG = {
    "max_batch_size": 500,
    "processing_window_start": "06:00",
    "processing_window_end": "22:00",
    "timezone": "America/New_York",
    "netting_enabled": True,
    "auto_match_threshold": 0.99,
}
'''
    write_text("settlement_engine.py", settlement_py.strip())

    # ── 4. Reconciliation Report CSV ─────────────────────────────
    recon_csv = """recon_id,trade_id,source_system,target_system,field,source_value,target_value,match_status,break_reason
REC-001,TRD-2026-0001,MERCURY,ATLAS,notional,2500000,2500000,MATCHED,
REC-002,TRD-2026-0002,MERCURY,ATLAS,notional,15000000,15000000,MATCHED,
REC-003,TRD-2026-0003,MERCURY,ATLAS,currency,EUR,USD,BREAK,Currency mismatch
REC-004,TRD-2026-0004,MERCURY,ATLAS,notional,180000,180000,MATCHED,
REC-005,TRD-2026-0005,MERCURY,ATLAS,counterparty,CITI,CITIBANK,BREAK,Counterparty name mismatch
REC-006,TRD-2026-0006,MERCURY,ATLAS,notional,3400000,3400000,MATCHED,
REC-007,TRD-2026-0007,MERCURY,ATLAS,settlement_date,2026-06-18,2026-06-19,BREAK,Settlement date off by 1 day
REC-008,TRD-2026-0008,MERCURY,ATLAS,notional,950000,950000,MATCHED,
REC-009,TRD-2026-0009,MERCURY,ATLAS,notional,22000000,22000000,MATCHED,
REC-010,TRD-2026-0010,MERCURY,ATLAS,status,SETTLED,PENDING,BREAK,Status not synced
REC-011,TRD-2026-0011,MERCURY,ATLAS,notional,1200000,1200000,MATCHED,
REC-012,TRD-2026-0012,MERCURY,ATLAS,notional,45000000,45000000,MATCHED,"""

    write_text("reconciliation_report.csv", recon_csv.strip())

    # ── 5. Infrastructure Notes ──────────────────────────────────
    infra_notes = """# CLN Migration — Infrastructure Notes
# Last Updated: 2026-06-10 by S. Mishra
# ================================================

## Current Architecture
- Source: MERCURY (legacy settlement engine, Java 11)
- Target: ATLAS (new platform, Python/FastAPI microservices)
- Message Queue: IBM MQ → migrating to Kafka
- Database: Oracle 19c → PostgreSQL 16
- Cache: Hazelcast → Redis 7.x

## Migration Phases
Phase 1 (COMPLETE): Schema mapping and validation rules
Phase 2 (COMPLETE): Batch migration tooling, dry-run testing
Phase 3 (IN PROGRESS): Live parallel processing, reconciliation
Phase 4 (PLANNED): Full cutover, MERCURY decommission

## Known Issues
1. MERCURY timestamps are in EST, ATLAS expects UTC
   → Conversion logic added in batch processor
   → Need to verify edge cases around DST transitions

2. Counterparty codes differ between systems
   → Mapping table created: cp_mapping_v3.csv
   → 12 counterparties still unmapped (see JIRA CLN-4521)

3. FX Option notionals stored differently
   → MERCURY: base currency notional
   → ATLAS: notional in both currencies
   → Transform function in settlement_engine.py

## Performance Benchmarks
- Batch size 1000: 4.2s average processing time
- Batch size 5000: 18.7s average processing time
- Batch size 10000: 41.3s (exceeds 30s SLA, not recommended)

## Contacts
- Tech Lead: Shivam Mishra (shivam.mishra@jpmc.internal)
- Product Owner: Sarah Chen (sarah.chen@jpmc.internal)
- DBA: Marcus Williams (marcus.williams@jpmc.internal)
- Infra: DevOps team (devops-cln@jpmc.internal)

## Upcoming
- [ ] Finalize Kafka topic partitioning strategy
- [ ] Load test with 100k trades
- [ ] Security review for ATLAS API endpoints
- [ ] DR failover testing scheduled for June 20
"""
    write_text("infra_notes.txt", infra_notes.strip())

    print("\n✅ Workspace ready! Files created:")
    for f in os.listdir(WORKSPACE):
        path = os.path.join(WORKSPACE, f)
        size = os.path.getsize(path)
        print(f"   📄 {f} ({size:,} bytes)")


def write_json(filename, data):
    path = os.path.join(WORKSPACE, filename)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    print(f"  ✓ {filename}")


def write_text(filename, content):
    path = os.path.join(WORKSPACE, filename)
    with open(path, "w") as f:
        f.write(content)
    print(f"  ✓ {filename}")


if __name__ == "__main__":
    create_workspace()
