"""A2 acceptance check: confirm papers and runs exist and accept a round-trip write."""

from __future__ import annotations

import sys
import uuid

from src.store import Store


def main() -> int:
    store = Store()
    probe_id = f"0000.{uuid.uuid4().hex[:5]}"

    store.client.table("papers").insert(
        {
            "arxiv_id": probe_id,
            "title": "schema probe",
            "abstract": "schema probe",
            "status": "rejected",
        }
    ).execute()

    read_back = (
        store.client.table("papers").select("arxiv_id").eq("arxiv_id", probe_id).execute()
    )
    assert read_back.data, "papers row did not read back"

    run = store.start_run()
    store.finish_run(run, outcome="skipped", candidates_seen=0)

    store.client.table("papers").delete().eq("arxiv_id", probe_id).execute()
    store.client.table("runs").delete().eq("id", run).execute()

    print("schema OK: papers and runs both writable")
    return 0


if __name__ == "__main__":
    sys.exit(main())
