Offline dependencies for linux/amd64 (Python 3.12)

The application uses only the Python standard library and local source files.
The course image python:3.12-slim supplies the runtime, including sqlite3.
requirements.txt has no third-party dependencies, so there are no .whl files.
The Dockerfile does not need to install packages or access a package index.

To verify the dependency list from code/ inside the course image, run
python -m pip download --no-index --only-binary=:all: --no-cache-dir -r requirements.txt -d wheels
