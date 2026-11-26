# Gantrack

**Gantrack** is a lightweight, zero-dependency Python desktop application for visualizing project timelines with Gantt charts. It supports task dependency routing (`Blocked by` / `Blocking`), `Tag` grouping, `Urgency` sorting, and seamless two-way synchronization with Notion-compatible CSV/TXT files.

This repository has included a sample `.csv` file (`sample_data.csv`) to demonstrate the expected data format and features.

---

## 1. Key Features

- **Minimalist 8-Digit HEX Task Labels:** Each Gantt bar displays a unique, randomly generated 8-character HEX ID to keep the timeline clean and uncluttered. Click any bar to inspect full task details in the bottom panel.
- **Non-Overlapping Dependency Routing:** Automatically allocates distinct attachment ports and orthogonal routing lanes (`x_lane` / `y_gutter`) for `Blocked by` and `Blocking` relationships so dependency arrows never overlap each other.
- **Notion-Compatible CSV / TXT Import & Export:** Fully supports Notion's standard export schema (`Name`, `Blocked by`, `Blocking`, `Date`, `Note`, `Tags`, `Urgency`).
- **CLI Auto-Import:** Pass a `.txt`, `.csv`, or `.tsv` file path directly via command-line arguments to load your schedule on startup.
- **Flexible Grouping & Sorting:** Group tasks by their primary `Tag` and sort by `Urgency` (`High → Low` or `Low → High`).
- **Dark Mode & Timeline Zoom:** Switch between Light and Dark themes at any time, zoom in/out on the day grid, and scroll with a pinned top time axis.

---

## 2. Requirements & Setup

- **Python:** 3.8 or higher
- **Dependencies:** Standard library only (`tkinter`, `csv`, `argparse`, `datetime`, `random`) — no `pip install` required.

*(Note for Linux users: if Tkinter is not bundled with your Python installation, install it via your system package manager, e.g., `sudo apt install python3-tk`.)*

---

## 3. Usage Guide

### 3.1. Running the Application

**Launch with built-in sample data:**

```bash
python gantt_notion.py
```

**Auto-import a `.txt` or `.csv` file on startup:**

```bash
python gantt_notion.py data.txt
```

**Launch with CLI flags:**

```bash
python gantt_notion.py data.txt --dark --group-tag --sort-urgency desc
```

| Argument | Description |
| :--- | :--- |
| `file` | Optional path to a `.txt`, `.csv`, or `.tsv` file to import automatically |
| `--dark` | Start the application in Dark Mode |
| `--group-tag` | Enable grouping by primary Tag on startup |
| `--sort-urgency` | Sort order by Urgency: `none`, `desc` (High → Low), `asc` (Low → High) |

### 3.2. Notion-Compatible Data Format

Your `.csv` (comma-separated) or `.txt` / `.tsv` (tab-separated) file should include the following header columns:

```csv
Name Blocked by Blocking Date Note Tags Urgency
System Setup  Database Design, Auth API 2026-04-01 → 2026-04-03 Initialize repo Core, Setup Critical
Database Design System Setup Auth API 2026-04-03 → 2026-04-05 Design schema Backend High
Auth API System Setup, Database Design  2026-04-05 → 2026-04-08 JWT & RBAC Backend Medium
```

**Column Conventions:**

- **Name:** Unique task name used as the identifier for dependency linking.
- **Blocked by / Blocking:** Comma-separated list of related task names.
- **Date:** Supports single dates (`2026-04-01`) or date ranges (`2026-04-01 → 2026-04-05`, `April 1, 2026 → April 5, 2026`).
- **Tags:** Comma-separated tags (the first tag is used as the primary group when **Group by Tag** is enabled).
- **Urgency:** `Critical`, `High`, `Medium`, or `Low`.

### 3.3. Interactive Controls

- **Click a HEX Bar:** Highlights the selected task, colors its **Blocked by** arrows red and **Blocking** arrows blue, and displays all task metadata in the bottom detail panel.
- **Add / Edit / Delete:** Manage tasks and dependencies directly in the GUI, then click **Export CSV (Notion)** to save locally or re-import into Notion.
- **Navigation:** Scroll vertically with the mouse wheel; hold `Shift + Mouse Wheel` to scroll horizontally along the pinned top time axis.

---

## 4. Principles of Effective Time Management with Gantt Charts

### 4.1. Break Tasks Down Using WBS (Work Breakdown Structure)

- Avoid creating monolithic tasks spanning several weeks or months, as they hide delays until it is too late.
- Break work into actionable items lasting **1 to 5 days** each with clear deliverables.

### 4.2. Map Dependencies & Monitor the Critical Path

- Explicitly link sequential tasks using `Blocked by` and `Blocking`.
- Your **Critical Path** is the longest chain of dependent tasks that determines the project's earliest completion date—any slip on this chain delays the whole project.
- **Avoid Circular Dependencies:** Never let `Task A` block `Task B` while `Task B` also blocks `Task A`.

### 4.3. Prioritize by Impact × Urgency

- When using **Sort Urgency: High → Low**, prioritize tasks that are both `Critical` / `High` urgency and have multiple outgoing `Blocking` links (downstream bottlenecks).
- Reserve `Critical` for truly urgent blockers (roughly 15–20% of tasks) so priority levels remain meaningful.

### 4.4. Group by Tag to Balance Track Workload

- Enable **Group by Tag** (e.g., `Core`, `Backend`, `Frontend`, `QA`) to inspect parallel work within each stream.
- Multiple overlapping bars inside the same `Tag` group on the same dates signal local resource contention and indicate where schedules should be staggered.

### 4.5. Build in Schedule Buffers

- Never chain dependent tasks back-to-back at 100% capacity without margin.
- Leave a **15–20% time buffer** before major milestones or after high-risk technical tasks.

### 4.6. Separate Timeline Overview from Execution Details

- Long task titles clutter timelines and make dependency flows harder to read. Gantrack uses compact **8-digit HEX IDs** on bars so you can focus purely on pacing and dependencies at a glance, then click a bar whenever you need to read its `Note` and execution details.

### 4.7. Review and Sync Regularly

- A Gantt chart is only useful when it reflects reality. Review and update dates and dependencies at least **twice a week** (or at every sprint boundary), and export to CSV/TXT to keep clean local snapshots.
