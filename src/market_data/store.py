import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from threading import RLock

from src.market_data.models import MarketQuote


class MarketDataStore:
    def __init__(
        self,
        db_path: str | Path = ":memory:",
    ):
        self.db_path = str(db_path)
        self._lock = RLock()

        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(
                parents=True,
                exist_ok=True,
            )

        self._connection = sqlite3.connect(
            self.db_path,
            check_same_thread=False,
            timeout=10,
        )

        self._connection.row_factory = sqlite3.Row

        with self._lock:
            self._connection.execute("PRAGMA foreign_keys = ON")

            if self.db_path != ":memory:":
                self._connection.execute("PRAGMA journal_mode = WAL")

            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS market_quotes (
                    bond_id TEXT PRIMARY KEY,
                    observed_at_utc TEXT NOT NULL,
                    payload TEXT NOT NULL
                )
                """
            )

            self._connection.commit()

    def upsert(self, quote: MarketQuote) -> MarketQuote:
        observed_at_dt = quote.observed_at.astimezone(UTC)

        # Store timestamps in a consistent format.
        observed_at = observed_at_dt.isoformat(timespec="microseconds")

        payload = quote.model_dump_json(exclude={"mid_yield"})

        with self._lock:
            try:
                self._connection.execute("BEGIN IMMEDIATE")

                existing = self._connection.execute(
                    """
                    SELECT observed_at_utc
                    FROM market_quotes
                    WHERE bond_id = ?
                    """,
                    (quote.bond_id,),
                ).fetchone()

                if existing is not None:
                    existing_dt = datetime.fromisoformat(existing["observed_at_utc"])

                    if observed_at_dt < existing_dt:
                        raise ValueError(
                            "Older market quote cannot replace newer quote."
                        )

                self._connection.execute(
                    """
                    INSERT INTO market_quotes (
                        bond_id,
                        observed_at_utc,
                        payload
                    )
                    VALUES (?, ?, ?)
                    ON CONFLICT(bond_id)
                    DO UPDATE SET
                        observed_at_utc = excluded.observed_at_utc,
                        payload = excluded.payload
                    """,
                    (quote.bond_id, observed_at, payload),
                )

                self._connection.commit()

            except Exception:
                self._connection.rollback()
                raise

        return quote

    def get(self, bond_id: str) -> MarketQuote | None:
        with self._lock:
            row = self._connection.execute(
                """
                SELECT payload
                FROM market_quotes
                WHERE bond_id = ?
                """,
                (bond_id,),
            ).fetchone()

        if row is None:
            return None

        payload = json.loads(row["payload"])
        payload.pop("mid_yield", None)

        return MarketQuote.model_validate(payload)

    def delete(self, bond_id: str) -> bool:
        with self._lock:
            cursor = self._connection.execute(
                """
                DELETE FROM market_quotes
                WHERE bond_id = ?
                """,
                (bond_id,),
            )
            self._connection.commit()

        return cursor.rowcount > 0

    def list_quotes(self) -> list[MarketQuote]:
        with self._lock:
            rows = self._connection.execute(
                """
                SELECT payload
                FROM market_quotes
                ORDER BY bond_id
                """
            ).fetchall()

        return [MarketQuote.model_validate_json(row["payload"]) for row in rows]

    def close(self) -> None:
        with self._lock:
            self._connection.close()


market_data_store = MarketDataStore(db_path="data/market_data.sqlite3")
