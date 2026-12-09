# Gantrack

**Gantrack** is a lightweight, zero-dependency Python desktop application for visualizing project timelines with Gantt charts. It supports task dependency routing (`Blocked by` / `Blocking`), `Tag` grouping, `Urgency` sorting, Notion-compatible CSV/TXT import and export, and quick creation of Google Tasks from a selected item.

This repository includes `sample.csv` (Notion-format sample data) and `deprecated.csv` (sample data for the `Deprecated` urgency level) to demonstrate the expected data format.

---

## 1. Key Features

- **Minimalist 8-Digit HEX Task Labels:** Each Gantt bar displays a unique, randomly generated 8-character HEX ID to keep the timeline clean and uncluttered. Click any bar to inspect full task details in the bottom panel.
- **Non-Overlapping Dependency Routing:** Automatically allocates distinct attachment ports and orthogonal routing lanes for `Blocked by` and `Blocking` relationships so dependency arrows never overlap each other.
- **Notion-Compatible CSV / TXT Import & Export:** Fully supports Notion's standard export schema (`Name`, `Blocked by`, `Blocking`, `Date`, `Note`, `Tags`, `Urgency`).
- **Deprecated Export:** Export only the items marked `Deprecated` to a separate file, with the save location of your choice.
- **Google Task Helper:** Select an item and generate a ready-to-paste Google Task title and body, with copy buttons.
- **CLI Auto-Import:** Pass a `.txt`, `.csv`, or `.tsv` file path directly via command-line arguments to load your schedule on startup.
- **Flexible Grouping & Sorting:** Group tasks by their primary `Tag` and sort by `Urgency` (`High → Low` or `Low → High`).
- **Dark Mode & Timeline Zoom:** Switch between Light and Dark themes at any time, zoom in/out on the day grid, and scroll with a pinned top time axis.

---

## 2. Requirements & Setup

- **Python:** 3.8 or higher
- **Dependencies:** Standard library only (`tkinter`, `csv`, `argparse`, `datetime`, `random`, `re`, `os`, `dataclasses`) — no `pip install` required.

*(Note for Linux users: if Tkinter is not bundled with your Python installation, install it via your system package manager, e.g., `sudo apt install python3-tk`.)*

---

## 3. Usage Guide

### 3.1. Running the Application

**Launch with an empty chart:**

```bash
python gantrack.py
```

**Auto-import a `.txt`, `.csv`, or `.tsv` file on startup:**

```bash
python gantrack.py sample.csv
```

**Launch with CLI flags:**

```bash
python gantrack.py sample.csv --dark --group-tag --sort-urgency desc
```

| Argument | Description |
| :--- | :--- |
| `file` | Optional path to a `.txt`, `.csv`, or `.tsv` file to import automatically |
| `--dark` | Start the application in Dark Mode |
| `--group-tag` | Enable grouping by primary Tag on startup |
| `--sort-urgency` | Sort order by Urgency: `none`, `desc` (High → Low), `asc` (Low → High) |

If no file is given (or the file cannot be loaded), the chart starts empty. Use **Import CSV / TXT** to load data.

### 3.2. Notion-Compatible Data Format

Your `.csv` (comma-separated) or `.txt` / `.tsv` (tab-separated) file should include the following header columns:

```csv
Name,Blocked by,Blocking,Date,Note,Tags,Urgency
System Setup,,"Database Design, Auth API",2026-04-01 → 2026-04-03,Initialize repo,"Core, Setup",Critical
Database Design,System Setup,"Auth API",2026-04-03 → 2026-04-05,Design schema,Backend,High
Auth API,"System Setup, Database Design",,2026-04-05 → 2026-04-08,JWT & RBAC,Backend,Medium
```

**Column Conventions:**

- **Name:** Unique task name used as the identifier for dependency linking.
- **Blocked by / Blocking:** Comma-separated list of related task names.
- **Date:** Supports single dates (`2026-04-01`) or date ranges (`2026-04-01 → 2026-04-05`, `April 1, 2026 → April 5, 2026`). Items without a date default to today through tomorrow.
- **Tags:** Comma-separated tags (the first tag is used as the primary group when **Group by Tag** is enabled).
- **Urgency:** `Critical`, `High`, `Medium`, `Low`, or `Deprecated`. An empty Urgency defaults to `Medium`. Unrecognized values use the default color and are sorted last.

### 3.3. Interactive Controls

**Toolbar (top row):**

| Button | Action |
| :--- | :--- |
| **Import CSV / TXT** | Load a Notion-format file, replacing the current chart |
| **Export CSV (Notion)** | Save all items to a file of your choice |
| **Export Deprecated** | Save only items with `Urgency = Deprecated` to a file of your choice (default name `deprecated.csv`) |
| **+ Thêm Item / Sửa Item / Xóa Item** | Add, edit, or delete the selected item |
| **Google Task** | Open a dialog with the selected item's Google Task title and details |
| **Zoom - / Zoom +** | Change the width of each day on the timeline |
| **Đổi mã HEX** | Regenerate all HEX IDs |
| **Dark / Light Mode** | Toggle the theme |

**Chart interaction:**

- **Click a HEX Bar:** Highlights the selected task, colors its **Blocked by** arrows red and **Blocking** arrows blue, and displays all task metadata in the bottom detail panel.
- **Add / Edit / Delete:** Manage tasks and dependencies directly in the GUI. Changes to relations are synced in both directions automatically.
- **Navigation:** Scroll vertically with the mouse wheel; hold `Shift + Mouse Wheel` to scroll horizontally along the pinned top time axis.

### 3.4. Google Task Helper

1. Click a HEX bar to select an item.
2. Click **Google Task**.
3. Use **Copy** next to the title or the details, then paste into Google Tasks.

The title has the form `[Tag - Name]`, using the first tag of the item (or `[Name]` if the item has no tag). The details are:

```text
Hex ID: 1A2B3C4D
Blocking: API Auth [7E3F9A01]
Blocked: Database Design [5C2D8B44]
Note: Initialize repo
Deadline: 2026-04-03
```

`Deadline` is the item's end date. Relations show the related item's HEX ID in brackets when that item exists in the chart.

### 3.5. Deprecated Items

Setting `Urgency` to `Deprecated` marks a task that was finished or closed ahead of its schedule. Deprecated items are drawn in grey and sorted after all other urgency levels. Use **Export Deprecated** to archive them to a separate CSV, so the active chart stays focused on current work.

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
- Move finished work to `Deprecated` and export it, so the active chart reflects what is still open.
