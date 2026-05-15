from pathlib import Path
import shutil


ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
APPS_DIR = BACKEND_DIR / "apps"


def delete_pycache_files_and_folders() -> None:
    print("\nCleaning Python cache files...")

    patterns = [
        "__pycache__",
        "*.pyc",
        "*.pyo",
        ".pytest_cache",
    ]

    deleted_count = 0

    for pattern in patterns:
        for path in ROOT_DIR.rglob(pattern):
            if not path.exists():
                continue

            try:
                if path.is_dir():
                    shutil.rmtree(path)
                    print(f"Deleted folder: {path}")
                else:
                    path.unlink()
                    print(f"Deleted file: {path}")

                deleted_count += 1
            except PermissionError:
                print(f"Permission denied, skipped: {path}")
            except OSError as exc:
                print(f"Could not delete {path}: {exc}")

    print(f"Cache cleanup complete. Deleted items: {deleted_count}")


def delete_migration_files() -> None:
    print("\nCleaning Django migration files...")

    if not APPS_DIR.exists():
        print(f"Apps folder not found: {APPS_DIR}")
        return

    deleted_count = 0

    for migrations_dir in APPS_DIR.rglob("migrations"):
        if not migrations_dir.is_dir():
            continue

        init_file = migrations_dir / "__init__.py"

        if not init_file.exists():
            init_file.touch()
            print(f"Created missing file: {init_file}")

        for migration_file in migrations_dir.glob("*.py"):
            if migration_file.name == "__init__.py":
                continue

            try:
                migration_file.unlink()
                print(f"Deleted migration: {migration_file}")
                deleted_count += 1
            except PermissionError:
                print(f"Permission denied, skipped: {migration_file}")
            except OSError as exc:
                print(f"Could not delete {migration_file}: {exc}")

    print(f"Migration cleanup complete. Deleted migration files: {deleted_count}")


def main() -> None:
    print("Starting cleanup...")
    print(f"Root directory: {ROOT_DIR}")

    delete_pycache_files_and_folders()
    delete_migration_files()

    print("\nCleanup finished.")
    print("Next recommended command:")
    print("cd backend")
    print("python manage.py makemigrations")
    print("python manage.py migrate")


if __name__ == "__main__":
    main()