from pathlib import Path
import os
import subprocess
import sys


ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
MANAGE_PY = BACKEND_DIR / "manage.py"


PROJECT_APPS_IN_ORDER = [
    "common",
    "accounts",
    "documents",
    "charities",
    "help_requests",
    "donations",
    "payments",
    "transparency",
    "audit",
    "fraud",
    "notifications",
    "business_support",
    "dashboard",
]


def run_command(command: list[str], cwd: Path) -> None:
    print("\nRunning:")
    print(" ".join(command))

    result = subprocess.run(
        command,
        cwd=str(cwd),
        text=True,
        shell=False,
    )

    if result.returncode != 0:
        raise SystemExit(
            f"\nCommand failed with exit code {result.returncode}: {' '.join(command)}"
        )


def check_backend() -> None:
    if not BACKEND_DIR.exists():
        raise SystemExit(f"Backend folder not found: {BACKEND_DIR}")

    if not MANAGE_PY.exists():
        raise SystemExit(f"manage.py not found: {MANAGE_PY}")


def create_missing_migration_init_files() -> None:
    apps_dir = BACKEND_DIR / "apps"

    if not apps_dir.exists():
        raise SystemExit(f"Apps folder not found: {apps_dir}")

    for app_dir in apps_dir.iterdir():
        if not app_dir.is_dir():
            continue

        migrations_dir = app_dir / "migrations"
        migrations_dir.mkdir(exist_ok=True)

        init_file = migrations_dir / "__init__.py"
        if not init_file.exists():
            init_file.touch()
            print(f"Created: {init_file}")


def makemigrations_all_apps() -> None:
    existing_apps = []

    for app_name in PROJECT_APPS_IN_ORDER:
        app_dir = BACKEND_DIR / "apps" / app_name

        if app_dir.exists():
            existing_apps.append(app_name)
        else:
            print(f"Skipped missing app: {app_name}")

    if not existing_apps:
        raise SystemExit("No project apps found.")

    command = [sys.executable, "manage.py", "makemigrations", *existing_apps]
    run_command(command, BACKEND_DIR)


def migrate_database() -> None:
    command = [sys.executable, "manage.py", "migrate"]
    run_command(command, BACKEND_DIR)


def show_migrations() -> None:
    command = [sys.executable, "manage.py", "showmigrations"]
    run_command(command, BACKEND_DIR)


def main() -> None:
    print("Starting fresh migration process...")
    print(f"Project root: {ROOT_DIR}")
    print(f"Backend: {BACKEND_DIR}")

    check_backend()
    create_missing_migration_init_files()

    print("\nStep 1: Running Django system check")
    run_command([sys.executable, "manage.py", "check"], BACKEND_DIR)

    print("\nStep 2: Creating migrations for project apps")
    makemigrations_all_apps()

    print("\nStep 3: Applying migrations")
    migrate_database()

    print("\nStep 4: Showing migration status")
    show_migrations()

    print("\nMigration process completed successfully.")


if __name__ == "__main__":
    main()