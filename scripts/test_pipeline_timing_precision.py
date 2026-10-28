"""
Verification Suite for Pipeline Run Timing, Durations, and Metadata Immutability.
Guarantees that:
1. Recomputing correlations or updating intelligence payloads never mutates run timestamps.
2. Completed runs preserve their authentic finish timestamps.
3. Generated keywords metadata timestamp is honored as completion time.
4. Stale multi-hour interrupted runs are capped and never show false 19-hour durations.
5. All runs in the database have valid, sensible execution durations.
"""

import os
import sys
import json
import sqlite3
from datetime import datetime, timedelta

current_script_dir = os.path.dirname(os.path.abspath(__file__))
project_root_dir = os.path.dirname(current_script_dir)
if project_root_dir not in sys.path:
    sys.path.insert(0, project_root_dir)

from app.backend import database


def test_data_update_does_not_mutate_timestamps():
    print("\n--- Test 1: Intelligence Data Update Timestamp Immutability ---")
    connection = database.get_database_connection()
    cursor = connection.cursor()

    test_start_iso = "2026-10-25T10:00:00"
    test_finish_iso = "2026-10-25T10:12:30"

    cursor.execute("""
        INSERT INTO pipeline_runs (country_name, started_at, finished_at, status, run_type)
        VALUES ('TestCountry', ?, ?, 'completed', 'fresh')
    """, (test_start_iso, test_finish_iso))
    test_run_id = cursor.lastrowid
    connection.commit()
    connection.close()

    try:
        # Update intelligence data
        sample_raw = json.dumps({"test_source": ["Headline 1"]})
        sample_kw = json.dumps({"topics": [{"label": "Test Topic"}]})

        database.update_pipeline_run_intelligence_data(
            run_identifier=test_run_id,
            raw_sources_string=sample_raw,
            keywords_string=sample_kw,
            log_output_string="Updated log message"
        )

        details = database.get_pipeline_run_details(test_run_id)
        assert details["started_at"] == test_start_iso, f"started_at changed: {details['started_at']}"
        assert details["finished_at"] == test_finish_iso, f"finished_at changed: {details['finished_at']}"
        assert details["status"] == "completed", f"status changed: {details['status']}"
        assert details["raw_sources_json"] == sample_raw, "raw_sources_json was not updated"
        assert details["keywords_json"] == sample_kw, "keywords_json was not updated"

        print(f"PASSED: update_pipeline_run_intelligence_data preserved timestamps: started={test_start_iso}, finished={test_finish_iso}")
        return True
    finally:
        database.delete_pipeline_run_by_id(test_run_id)


def test_complete_run_preserves_existing_finish_time():
    print("\n--- Test 2: complete_pipeline_run_with_data Preserves Existing Finish Timestamp ---")
    connection = database.get_database_connection()
    cursor = connection.cursor()

    original_start = "2026-10-24T08:00:00"
    original_finish = "2026-10-24T08:15:00"

    cursor.execute("""
        INSERT INTO pipeline_runs (country_name, started_at, finished_at, status, run_type)
        VALUES ('TestCountry2', ?, ?, 'completed', 'incremental')
    """, (original_start, original_finish))
    test_run_id = cursor.lastrowid
    connection.commit()
    connection.close()

    try:
        database.complete_pipeline_run_with_data(
            run_identifier=test_run_id,
            raw_sources_string="{}",
            keywords_string="{}",
            log_output_string="Re-completed run"
        )

        details = database.get_pipeline_run_details(test_run_id)
        assert details["finished_at"] == original_finish, f"finished_at was overwritten: {details['finished_at']} != {original_finish}"
        print(f"PASSED: Existing finish timestamp was preserved intact: {original_finish}")
        return True
    finally:
        database.delete_pipeline_run_by_id(test_run_id)


def test_complete_run_extracts_generated_at_from_keywords():
    print("\n--- Test 3: complete_pipeline_run_with_data Extracts generated_at From Keywords ---")
    connection = database.get_database_connection()
    cursor = connection.cursor()

    run_start = "2026-10-24T09:00:00"
    expected_gen_at = "2026-10-24T09:08:45"
    keywords_payload = json.dumps({"generated_at": expected_gen_at, "topics": []})

    cursor.execute("""
        INSERT INTO pipeline_runs (country_name, started_at, finished_at, status, run_type)
        VALUES ('TestCountry3', ?, NULL, 'running', 'fresh')
    """, (run_start,))
    test_run_id = cursor.lastrowid
    connection.commit()
    connection.close()

    try:
        database.complete_pipeline_run_with_data(
            run_identifier=test_run_id,
            raw_sources_string="{}",
            keywords_string=keywords_payload,
            log_output_string="Completed with generated_at"
        )

        details = database.get_pipeline_run_details(test_run_id)
        assert details["finished_at"] == expected_gen_at, f"finished_at was not extracted: {details['finished_at']} != {expected_gen_at}"
        print(f"PASSED: finished_at correctly extracted from keywords metadata: {expected_gen_at}")
        return True
    finally:
        database.delete_pipeline_run_by_id(test_run_id)


def test_mark_active_runs_cancelled_caps_stale_runs():
    print("\n--- Test 4: mark_active_runs_cancelled Caps Stale Multi-Hour Runs ---")
    connection = database.get_database_connection()
    cursor = connection.cursor()

    yesterday_start = (datetime.now() - timedelta(hours=20)).isoformat()

    cursor.execute("""
        INSERT INTO pipeline_runs (country_name, started_at, finished_at, status, run_type)
        VALUES ('StaleRun', ?, NULL, 'running', 'fresh')
    """, (yesterday_start,))
    test_run_id = cursor.lastrowid
    connection.commit()
    connection.close()

    try:
        database.mark_active_runs_cancelled("Cancelled stale test run")

        details = database.get_pipeline_run_details(test_run_id)
        assert details["status"] == "cancelled"
        assert details["finished_at"] is not None

        start_dt = datetime.fromisoformat(details["started_at"])
        finish_dt = datetime.fromisoformat(details["finished_at"])
        elapsed_seconds = (finish_dt - start_dt).total_seconds()

        # Elapsed time must be reasonable (<= 10 minutes) and NOT 20 hours!
        assert elapsed_seconds <= 600, f"Stale run was not capped: elapsed seconds = {elapsed_seconds}"
        print(f"PASSED: Stale run from 20 hours ago was cleanly capped to {elapsed_seconds}s (not 20h)")
        return True
    finally:
        database.delete_pipeline_run_by_id(test_run_id)


def test_database_historical_runs_sanity():
    print("\n--- Test 5: Historical Runs Duration Sanity in Database ---")
    runs = database.get_all_pipeline_runs()
    all_sane = True

    for r in runs:
        if r["status"] == "completed" and r["started_at"] and r["finished_at"]:
            s_dt = datetime.fromisoformat(r["started_at"])
            f_dt = datetime.fromisoformat(r["finished_at"])
            duration_sec = (f_dt - s_dt).total_seconds()
            duration_min = duration_sec / 60.0

            # Under normal operation, a completed pipeline run never takes more than 120 minutes (2 hours)
            if duration_min > 120.0:
                print(f"  FAIL: Run #{r['id']} has abnormal duration: {duration_min:.1f} minutes")
                all_sane = False
            else:
                print(f"  OK: Run #{r['id']} duration: {duration_min:.1f} minutes ({r['run_type']})")

    assert all_sane, "One or more completed runs have an abnormal duration > 2 hours"
    print("PASSED: All completed historical runs in the database have sane execution durations.")
    return True


if __name__ == "__main__":
    t1 = test_data_update_does_not_mutate_timestamps()
    t2 = test_complete_run_preserves_existing_finish_time()
    t3 = test_complete_run_extracts_generated_at_from_keywords()
    t4 = test_mark_active_runs_cancelled_caps_stale_runs()
    t5 = test_database_historical_runs_sanity()

    if t1 and t2 and t3 and t4 and t5:
        print("\nALL PIPELINE TIMING AND DURATION VERIFICATION TESTS PASSED SUCCESSFULLY!")
        sys.exit(0)
    else:
        print("\nONE OR MORE VERIFICATION TESTS FAILED.")
        sys.exit(1)
