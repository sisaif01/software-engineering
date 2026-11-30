# Contributing – Team F

These rules come from the [Project Standards](Our%20Project/Planning/Project%20Standards/Project_Standards.docx).

## Where files go

| Phase | Folder |
|---|---|
| Planning | `Our Project/Planning/<topic>/` |
| Analysis | `Our Project/Analysis/<topic>/` |
| Design | `Our Project/Design/` (diagrams in `Design/Diagrams/`) |
| Source code | `Our Project/Implementation/` |
| Testing | `Our Project/Testing/` |
| Delivery | `Our Project/Delivery/` |

- File names use words joined with underscores and always include the extension, for example `Project_Plan.docx`.
- Replace a file instead of adding copies such as `(2)`, `final` or `new`.
- Every document starts with a Document Control table and a version number.

## Working with code

1. Create a branch from `main` named after the feature: `feature/qr-attendance`.
2. Follow the five-layer structure described in `Our Project/Implementation/README.md`.
3. Add or update tests in `Our Project/Implementation/tests/` and run `pytest` before pushing.
4. Open a pull request; at least one other member reviews it before it is merged.
5. Write commit messages that say what changed, with the requirement ID when there is one:
   `Add enrollment capacity check (REQ-COURSE-08)`.

Never commit passwords, `.env` files, database files or real student data.
