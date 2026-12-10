import csv
import io
import unittest
from dataclasses import asdict, replace
from datetime import date

from performance_engine.master_data.entities import (
    ENTITY_TYPES,
    PerformanceEntity,
    resolve_entity,
    validate_history,
)
from performance_engine.master_data.ingestion import FIELDS, ingest_entities
from performance_engine.master_data.relationships import (
    BenchmarkAssignment,
    CompositeMembership,
    primary_benchmark,
    validate_memberships,
)

D1, D2, D3 = date(2024, 1, 1), date(2025, 1, 1), date(2026, 1, 1)


def entity(id="A1", typ="ACCOUNT", **kwargs):
    defaults = {"entity_id": id, "entity_type": typ, "name": id, "base_currency": "USD",
                    "inception_date": D1, "effective_from": D1, "effective_to": None,
                    "default_return_method": "TWR_DAILY", "fee_basis": "BOTH",
                    "actual_or_model": "ACTUAL", "valuation_frequency": "DAILY",
                    "status": "ACTIVE", "source_system": "synthetic"}
    return PerformanceEntity(**(defaults | kwargs))


def csv_bytes(entities):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDS)
    writer.writeheader()
    for e in entities:
        writer.writerow(asdict(e))
    return buf.getvalue().encode()


class MasterDataTest(unittest.TestCase):
    def test_entity_types_and_model_separation(self):
        self.assertEqual(len(ENTITY_TYPES), 10)
        with self.assertRaises(ValueError):
            entity("M1", "MODEL")
        self.assertEqual(entity("M1", "MODEL", actual_or_model="BACKTEST").actual_or_model, "BACKTEST")

    def test_history_and_boundary(self):
        a = entity(effective_to=D2)
        b = replace(a, effective_from=D2, effective_to=None, name="new")
        self.assertEqual(resolve_entity((a,b), "A1", D1).name, "A1")
        self.assertEqual(resolve_entity((a,b), "A1", D2).name, "new")
        with self.assertRaises(ValueError):
            validate_history((a, replace(b, effective_from=D1)))
        with self.assertRaises(ValueError):
            validate_history((a, replace(b, entity_type="MANDATE")))

    def test_hierarchy_gaps_cycles_and_pe_parent(self):
        fund = entity("F1", "PE_FUND", default_return_method="IRR")
        child = entity("I1", "PE_INVESTMENT", parent_entity_id="F1", default_return_method="IRR")
        validate_history((fund, child))
        for bad in ((child,), (replace(fund, effective_to=D2), child),
                    (replace(fund, parent_entity_id="I1"), child),
                    (entity("F1"), child)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_history(bad)

    def test_memberships_are_distinct_from_hierarchy(self):
        a, c, d = entity(), entity("C1", "COMPOSITE"), entity("C2", "COMPOSITE")
        m = CompositeMembership("A1", "C1", D1, None)
        validate_memberships((a,c,d), (m, CompositeMembership("A1", "C2", D1, None)))
        with self.assertRaises(ValueError):
            validate_memberships((a,c,d), (m,m))
        with self.assertRaises(ValueError):
            validate_memberships((replace(a, actual_or_model="BACKTEST"),c), (m,))

    def test_benchmark_switch_and_ambiguity(self):
        a = entity()
        old = BenchmarkAssignment("A1", "B1", "PRIMARY", D1, D2)
        new = BenchmarkAssignment("A1", "B2", "PRIMARY", D2, None)
        self.assertEqual(primary_benchmark((a,), (old,new), {"B1","B2"}, "A1", D2).index_id, "B2")
        with self.assertRaises(ValueError):
            primary_benchmark((a,), (old, replace(new,effective_from=D1)), {"B1","B2"}, "A1", D2)
        with self.assertRaises(ValueError):
            primary_benchmark((a,), (old,new), {"B1"}, "A1", D2)

    def test_atomic_ingestion_and_hash(self):
        a = entity()
        b = entity("A2")
        good = ingest_entities(csv_bytes((a,b)))
        self.assertEqual(good["status"], "NORMALIZED_UNVERIFIED")
        self.assertEqual(good["normalized_sha256"], ingest_entities(csv_bytes((b,a)))["normalized_sha256"])
        bad = ingest_entities(csv_bytes((a,a)))
        self.assertEqual(bad["status"], "REJECTED")
        self.assertEqual(bad["records"], [])
        self.assertEqual(good["release_status"], "HOLD_PENDING_INDEPENDENT_VALIDATION")
        malformed = csv_bytes((a,b)).replace(b"USD", b"bad!", 1)
        self.assertEqual(ingest_entities(malformed)["records"], [])
