# Learning Log

A simple step-by-step diary of what we built, why we built it, and questions someone might ask about it.

---

## Day 1 — Step 1: Create Project Folders

### What we did
We created our main project folders inside `d:\sliit\intern\food-waste-system`:
- `backend/` — for the server ("brain") that receives readings and makes calculations
- `simulator/` — for the pretend shelf weight sensors
- `frontend/` — for the web pages people see and click
- `data/raw/` — for original downloaded data files (kept untouched)
- `data/processed/` — for cleaned CSV files ready for Python to use
- `tests/` — for automatic checks that prove our code works
- `docs/` — for notes, data sources, and this learning log
- `paper/` — for our research paper and evaluation outputs

### Why we did it
Imagine sorting LEGO bricks into labeled bowls before building a big castle. Keeping sensor simulation, backend logic, website screens, raw data, cleaned data, and tests in separate folders stops everything from turning into one messy pile. Keeping `data/raw/` separate from `data/processed/` also protects original data so we never accidentally overwrite it.

### Questions someone might ask me (with simple answers)
1. **Q: Why do we have both `data/raw/` and `data/processed/` instead of just one `data/` folder?**
   **A:** `data/raw/` is like keeping the original receipt in a safe drawer—we never edit it. `data/processed/` holds our cleaned-up copies (like CSV files). If we ever make a mistake while cleaning, we still have the untouched original in `data/raw/`.

2. **Q: Why are the simulator, backend, and frontend in different folders?**
   **A:** Because each one does a different job. The `simulator/` pretends to be hardware sensors on a shelf, the `backend/` stores and analyzes the numbers, and the `frontend/` shows them on a screen. Separating them makes each part easier to build, fix, and test on its own.

---

## Day 1 — Step 2: Initialize Git Repository, Remote, and Component Branches

### What we did
- Turned our project folder into a Git repository with `main` as the starting branch (`git init -b main`).
- Connected it to our GitHub repository (`https://github.com/CBombu/Food-waste-system.git`) as `origin`.
- Created `.gitignore` so temporary files (like `.venv/`, `__pycache__/`, `node_modules/`, and `.env`) are not accidentally saved to Git.
- Added tiny `.gitkeep` files inside empty folders so Git saves our folder structure.
- Made our first commit on `main`.
- Created two separate branches from `main` for the two components of the project:
  - `component-a-shelf-monitoring` (for Component A: shelf weight simulator, stock/spoilage monitoring, and dashboard)
  - `component-b-crop-advisory` (for Component B: vegetable price scarcity analysis, seasonal filter, and farmer advisory)

### Why we did it
Git works like a video game save system. A commit is a save point, and pushing to GitHub backs up our work online. Creating separate branches is like making two separate worktables: we can build Component A on one branch and Component B on the other without breaking each other's code, while `main` stays clean and holds our shared setup and data.

### Questions someone might ask me (with simple answers)
1. **Q: Why did we put `.gitignore` in the project before our first commit?**
   **A:** `.gitignore` is a "do not pack this" list. Tools like Python virtual environments (`.venv/`) and Node packages (`node_modules/`) contain thousands of downloaded files that are huge and easy to reinstall—saving them in Git would slow everything down and clutter our history.

2. **Q: Why make separate branches (`component-a-shelf-monitoring` and `component-b-crop-advisory`) instead of doing everything directly on `main`?**
   **A:** Branches let us work on Component A and Component B safely in parallel. If something breaks while building Component A, Component B and `main` stay untouched and working. Once a feature is tested and working, we merge it into `main`.

