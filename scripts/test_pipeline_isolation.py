import sys
import os

# Ensure the project root is in the Python search path
current_directory = os.path.dirname(os.path.abspath(__file__))
project_root_directory = os.path.dirname(current_directory)
if project_root_directory not in sys.path:
    sys.path.insert(0, project_root_directory)

from app.backend.database import (
    initialize_database,
    create_new_pipeline_run,
    get_pipeline_run_details,
    get_all_pipeline_runs,
    delete_pipeline_run_by_id,
    complete_pipeline_run_with_data
)


def run_pipeline_isolation_verification_test():
    # Verify that database tables and migrations are initialized
    initialize_database()

    print("[TEST 1] Creating a test incremental run...")
    incremental_run_identifier = create_new_pipeline_run("Worldwide", "incremental")
    print(f"Incremental Run ID created: {incremental_run_identifier}")

    print("[TEST 2] Creating a test fresh run without clearing the database...")
    fresh_run_identifier = create_new_pipeline_run("Worldwide", "fresh")
    print(f"Fresh Run ID created: {fresh_run_identifier}")

    # Verify that both runs exist independently in the database
    assert incremental_run_identifier != fresh_run_identifier, "Run identifiers must be unique"

    # Fetch details for both runs
    incremental_run_record = get_pipeline_run_details(incremental_run_identifier)
    fresh_run_record = get_pipeline_run_details(fresh_run_identifier)

    assert incremental_run_record is not None, "Incremental run record must exist"
    assert fresh_run_record is not None, "Fresh run record must exist"

    print(f"Incremental run record run_type: {incremental_run_record.get('run_type')}")
    print(f"Fresh run record run_type: {fresh_run_record.get('run_type')}")

    assert incremental_run_record.get("run_type") == "incremental", "Expected incremental run_type"
    assert fresh_run_record.get("run_type") == "fresh", "Expected fresh run_type"

    # Verify get_all_pipeline_runs includes both runs with correct types
    all_runs_list = get_all_pipeline_runs()
    found_incremental = False
    found_fresh = False

    for single_run_summary in all_runs_list:
        if single_run_summary.get("id") == incremental_run_identifier:
            found_incremental = True
            assert single_run_summary.get("run_type") == "incremental"
        if single_run_summary.get("id") == fresh_run_identifier:
            found_fresh = True
            assert single_run_summary.get("run_type") == "fresh"

    assert found_incremental, "Incremental run should appear in all runs list"
    assert found_fresh, "Fresh run should appear in all runs list"

    # Clean up test rows
    delete_pipeline_run_by_id(incremental_run_identifier)
    delete_pipeline_run_by_id(fresh_run_identifier)

    print("[TEST SUCCESS] All isolation tests passed! Both runs coexist and are saved independently.")


if __name__ == "__main__":
    run_pipeline_isolation_verification_test()
