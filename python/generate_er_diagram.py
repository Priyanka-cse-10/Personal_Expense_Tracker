"""
generate_er_diagram.py
----------------------
Generates crisp, publication-quality database schema diagrams using Matplotlib:
  1. diagrams/er_diagram.png          (Oracle SQL Normalized 3NF Relational ER Diagram)
  2. diagrams/star_schema_diagram.png (Power BI Analytical Star Schema Diagram)

Run:
    python python/generate_er_diagram.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

BASE_DIR = Path(__file__).resolve().parent.parent
DIAG_DIR = BASE_DIR / "diagrams"
DIAG_DIR.mkdir(parents=True, exist_ok=True)


def draw_entity(
    ax,
    x: float,
    y: float,
    w: float,
    header_h: float,
    row_h: float,
    title: str,
    subtitle: str,
    columns: list[tuple[str, str, str]],
    header_color: str = "#1E3A8A",
    border_color: str = "#1E3A8A",
) -> dict[str, object]:
    """Draw a database table card and return bounding anchors."""
    total_h = header_h + len(columns) * row_h + 0.16
    bottom = y - total_h

    # Subtle shadow
    ax.add_patch(FancyBboxPatch(
        (x + 0.07, bottom - 0.07), w, total_h,
        boxstyle="round,pad=0.02,rounding_size=0.14",
        facecolor="#CBD5E1", edgecolor="none", alpha=0.50, zorder=1,
    ))

    # Card background
    ax.add_patch(FancyBboxPatch(
        (x, bottom), w, total_h,
        boxstyle="round,pad=0.02,rounding_size=0.14",
        facecolor="#FFFFFF", edgecolor=border_color, linewidth=1.8, zorder=2,
    ))

    # Header
    ax.add_patch(FancyBboxPatch(
        (x, y - header_h), w, header_h,
        boxstyle="round,pad=0.02,rounding_size=0.14",
        facecolor=header_color, edgecolor=border_color, linewidth=1.4, zorder=3,
    ))
    ax.add_patch(Rectangle(
        (x - 0.02, y - header_h - 0.02), w + 0.04, 0.16,
        facecolor=header_color, edgecolor="none", zorder=3,
    ))

    ax.text(x + w / 2, y - header_h * 0.36, title, color="#FFFFFF",
            fontsize=11.5, fontweight="bold", ha="center", va="center", zorder=4)
    ax.text(x + w / 2, y - header_h * 0.75, subtitle, color="#DBEAFE",
            fontsize=7.6, ha="center", va="center", zorder=4)

    badge_bg = {"PK": "#FEF3C7", "FK": "#DBEAFE", "UQ": "#EDE9FE"}
    badge_fg = {"PK": "#92400E", "FK": "#1E40AF", "UQ": "#5B21B6"}

    for i, (tag, cname, dtype) in enumerate(columns):
        ry = y - header_h - (i + 0.5) * row_h - 0.06
        if i % 2 == 1:
            ax.add_patch(Rectangle(
                (x + 0.03, ry - row_h / 2), w - 0.06, row_h,
                facecolor="#F8FAFC", edgecolor="none", zorder=2,
            ))
        if tag:
            bg = badge_bg.get(tag, "#E2E8F0")
            fg = badge_fg.get(tag, "#334155")
            ax.add_patch(FancyBboxPatch(
                (x + 0.15, ry - 0.115), 0.48, 0.23,
                boxstyle="round,pad=0.01,rounding_size=0.05",
                facecolor=bg, edgecolor=fg, linewidth=0.65, zorder=4,
            ))
            ax.text(x + 0.39, ry, tag, color=fg, fontsize=6.7,
                    fontweight="bold", ha="center", va="center", zorder=5)
        ax.text(x + 0.76, ry, cname, color="#0F172A", fontsize=7.9,
                fontweight="bold" if tag == "PK" else "normal",
                ha="left", va="center", family="monospace", zorder=4)
        ax.text(x + w - 0.15, ry, dtype, color="#64748B", fontsize=7.2,
                ha="right", va="center", family="monospace", zorder=4)

    return {
        "left": (x, bottom + total_h / 2),
        "right": (x + w, bottom + total_h / 2),
        "top": (x + w / 2, y),
        "bottom": (x + w / 2, bottom),
        "x": x,
        "w": w,
        "y_top": y,
        "y_bottom": bottom,
    }


def draw_connector(
    ax,
    p1: tuple[float, float],
    p2: tuple[float, float],
    label: str,
    label_pos: tuple[float, float],
    card_start: str = "1",
    card_end: str = "N",
    color: str = "#475569",
    rad: float = 0.0,
) -> None:
    """Draw relationship arrow with explicit non-overlapping label placement."""
    arrow = FancyArrowPatch(
        p1, p2,
        connectionstyle=f"arc3,rad={rad}",
        arrowstyle="-|>,head_length=6.5,head_width=3.8",
        linewidth=1.8, color=color, zorder=2,
        shrinkA=2, shrinkB=2,
    )
    ax.add_patch(arrow)

    ax.text(
        label_pos[0], label_pos[1], label,
        fontsize=7.6, fontweight="bold", color="#1E293B",
        ha="center", va="center",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#FFFFFF", edgecolor=color, linewidth=0.9),
        zorder=6,
    )

    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    sx = p1[0] + dx * 0.06
    sy = p1[1] + dy * 0.06
    ex = p2[0] - dx * 0.06
    ey = p2[1] - dy * 0.06
    ax.text(sx, sy, card_start, fontsize=7.6, fontweight="bold", color=color,
            ha="center", va="center",
            bbox=dict(boxstyle="circle,pad=0.14", facecolor="#FFFFFF", edgecolor=color, linewidth=0.8), zorder=6)
    ax.text(ex, ey, card_end, fontsize=7.6, fontweight="bold", color=color,
            ha="center", va="center",
            bbox=dict(boxstyle="circle,pad=0.14", facecolor="#FFFFFF", edgecolor=color, linewidth=0.8), zorder=6)


def build_er_diagram() -> None:
    fig, ax = plt.subplots(figsize=(16.5, 11.4), dpi=180)
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#F8FAFC")
    ax.set_xlim(0, 16.5)
    ax.set_ylim(0, 11.4)
    ax.axis("off")

    # Title
    ax.text(8.25, 10.82, "Personal Expense Tracker & Budget Dashboard — Oracle SQL ER Diagram (3NF)",
            fontsize=15.5, fontweight="bold", color="#0F172A", ha="center", va="center")
    ax.text(8.25, 10.38, "Normalized Relational Schema  |  Primary Keys (PK), Foreign Keys (FK), Unique Keys (UQ) & Cardinalities",
            fontsize=9.6, color="#475569", ha="center", va="center")

    # Top row: USERS & CATEGORIES
    users_box = draw_entity(
        ax, x=0.55, y=9.70, w=4.85, header_h=0.72, row_h=0.38,
        title="USERS", subtitle="Master Account Entity",
        header_color="#1D4ED8", border_color="#1E40AF",
        columns=[
            ("PK", "user_id", "VARCHAR2(10)"),
            ("", "full_name", "VARCHAR2(100)"),
            ("UQ", "email", "VARCHAR2(120)"),
            ("", "occupation", "VARCHAR2(80)"),
            ("", "city", "VARCHAR2(60)"),
            ("", "monthly_income_target", "NUMBER(12,2)"),
            ("", "currency_code", "CHAR(3)"),
            ("", "created_date", "DATE"),
        ],
    )

    cats_box = draw_entity(
        ax, x=11.10, y=9.70, w=4.85, header_h=0.72, row_h=0.38,
        title="CATEGORIES", subtitle="Income & Expense Classification",
        header_color="#0F766E", border_color="#115E59",
        columns=[
            ("PK", "category_id", "VARCHAR2(10)"),
            ("UQ", "category_name", "VARCHAR2(50)"),
            ("", "transaction_type", "VARCHAR2(10)"),
            ("", "description", "VARCHAR2(200)"),
            ("", "is_essential", "CHAR(1)"),
        ],
    )

    # Center Constraints Box
    ax.add_patch(FancyBboxPatch(
        (5.95, 6.82), 4.60, 2.86,
        boxstyle="round,pad=0.05,rounding_size=0.14",
        facecolor="#EFF6FF", edgecolor="#93C5FD", linewidth=1.3, zorder=2,
    ))
    ax.text(8.25, 9.35, "Key Business Constraints", fontsize=10.2,
            fontweight="bold", color="#1E3A8A", ha="center", va="center", zorder=3)
    notes_text = (
        "• CHECK (amount > 0 AND <= 500000)\n"
        "• CHECK (budget_amount > 0)\n"
        "• CHECK (budget_month 1..12)\n"
        "• CHECK (transaction_type IN\n"
        "    ('Income', 'Expense'))\n"
        "• CHECK (is_essential IN ('Y','N'))\n"
        "• UNIQUE (user_id, category_id,\n"
        "    budget_year, budget_month)\n"
        "• Trigger validates category type\n"
        "• Indexes on date, user, category"
    )
    ax.text(6.18, 7.98, notes_text, fontsize=7.65, color="#1E293B",
            ha="left", va="center", family="monospace", linespacing=1.42, zorder=3)

    # Bottom row: TRANSACTIONS & MONTHLY_BUDGET (plenty of clearance above legend!)
    txns_box = draw_entity(
        ax, x=0.55, y=4.78, w=4.85, header_h=0.72, row_h=0.38,
        title="TRANSACTIONS", subtitle="Daily Income & Expense Ledger",
        header_color="#1E3A8A", border_color="#1E3A8A",
        columns=[
            ("PK", "transaction_id", "VARCHAR2(12)"),
            ("FK", "user_id", "VARCHAR2(10)"),
            ("FK", "category_id", "VARCHAR2(10)"),
            ("", "transaction_date", "DATE"),
            ("", "description", "VARCHAR2(200)"),
            ("", "transaction_type", "VARCHAR2(10)"),
            ("", "amount", "NUMBER(12,2)"),
            ("", "payment_method", "VARCHAR2(25)"),
        ],
    )

    bgt_box = draw_entity(
        ax, x=11.10, y=4.78, w=4.85, header_h=0.72, row_h=0.38,
        title="MONTHLY_BUDGET", subtitle="Category-Level Monthly Targets",
        header_color="#4338CA", border_color="#3730A3",
        columns=[
            ("PK", "budget_id", "VARCHAR2(12)"),
            ("FK", "user_id", "VARCHAR2(10)"),
            ("FK", "category_id", "VARCHAR2(10)"),
            ("UQ", "budget_year", "NUMBER(4)"),
            ("UQ", "budget_month", "NUMBER(2)"),
            ("", "year_month", "CHAR(7)"),
            ("", "budget_amount", "NUMBER(12,2)"),
            ("", "notes", "VARCHAR2(200)"),
        ],
    )

    # Relationships with clearly separated label positions
    # 1. USERS -> TRANSACTIONS (vertical left)
    draw_connector(
        ax,
        (2.97, users_box["y_bottom"]),
        (2.97, txns_box["y_top"]),
        label="records  (1 : N)",
        label_pos=(2.97, 5.34),
        color="#1D4ED8",
    )

    # 2. CATEGORIES -> MONTHLY_BUDGET (vertical right)
    draw_connector(
        ax,
        (13.52, cats_box["y_bottom"]),
        (13.52, bgt_box["y_top"]),
        label="budgets  (1 : N)",
        label_pos=(13.52, 5.90),
        color="#0F766E",
    )

    # 3. USERS -> MONTHLY_BUDGET (diagonal down-right)
    draw_connector(
        ax,
        (users_box["right"][0], 7.15),
        (bgt_box["left"][0], 3.70),
        label="sets budget  (1 : N)",
        label_pos=(9.85, 4.65),
        color="#1D4ED8",
    )

    # 4. CATEGORIES -> TRANSACTIONS (diagonal down-left)
    draw_connector(
        ax,
        (cats_box["left"][0], 7.15),
        (txns_box["right"][0], 3.70),
        label="classifies  (1 : N)",
        label_pos=(6.65, 4.65),
        color="#0F766E",
    )

    # Legend bar at bottom with generous margin below tables (tables end at y = 0.86)
    ax.add_patch(FancyBboxPatch(
        (0.55, 0.16), 15.40, 0.48,
        boxstyle="round,pad=0.02,rounding_size=0.09",
        facecolor="#FFFFFF", edgecolor="#CBD5E1", linewidth=1.0, zorder=2,
    ))
    legend_items = [
        (0.95, "#FEF3C7", "#92400E", "PK", "Primary Key"),
        (3.10, "#DBEAFE", "#1E40AF", "FK", "Foreign Key"),
        (5.25, "#EDE9FE", "#5B21B6", "UQ", "Unique / Composite Key"),
    ]
    for lx, bg, fg, tag, desc in legend_items:
        ax.add_patch(FancyBboxPatch(
            (lx, 0.29), 0.48, 0.22,
            boxstyle="round,pad=0.01,rounding_size=0.05",
            facecolor=bg, edgecolor=fg, linewidth=0.7, zorder=4,
        ))
        ax.text(lx + 0.24, 0.40, tag, color=fg, fontsize=6.9, fontweight="bold", ha="center", va="center", zorder=5)
        ax.text(lx + 0.60, 0.40, desc, color="#334155", fontsize=8.3, ha="left", va="center", zorder=4)

    ax.text(11.45, 0.40,
            "Cardinality:  (1) One parent row  ->  (N) Zero or more child rows  |  Oracle SQL 19c / 21c / 23ai",
            color="#475569", fontsize=8.2, ha="center", va="center", zorder=4)

    out_path = DIAG_DIR / "er_diagram.png"
    fig.savefig(out_path, bbox_inches="tight", pad_inches=0.22, facecolor="#F8FAFC")
    plt.close(fig)
    print(f"Saved {out_path}")


def build_star_schema_diagram() -> None:
    fig, ax = plt.subplots(figsize=(17.0, 10.6), dpi=180)
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#F8FAFC")
    ax.set_xlim(0, 17.0)
    ax.set_ylim(0, 10.6)
    ax.axis("off")

    ax.text(8.50, 10.06, "Power BI Analytics — Proposed Star Schema (Dimensional Model)",
            fontsize=15.5, fontweight="bold", color="#0F172A", ha="center", va="center")
    ax.text(8.50, 9.63, "Fact Tables at Center Surrounded by Conformed Dimensions  |  Optimized for DAX Time Intelligence & Fast Slicers",
            fontsize=9.6, color="#475569", ha="center", va="center")

    # FACT_TRANSACTIONS (center top)
    draw_entity(
        ax, x=6.05, y=8.95, w=4.90, header_h=0.68, row_h=0.37,
        title="FACT_TRANSACTIONS", subtitle="Grain: 1 row per transaction",
        header_color="#B45309", border_color="#92400E",
        columns=[
            ("PK", "transaction_id", "VARCHAR2(12)"),
            ("FK", "user_id", "VARCHAR2(10)"),
            ("FK", "category_id", "VARCHAR2(10)"),
            ("FK", "date_key", "INT [YYYYMMDD]"),
            ("FK", "payment_method", "VARCHAR2(25)"),
            ("", "transaction_type", "VARCHAR2(10)"),
            ("", "amount", "NUMBER [Measure]"),
        ],
    )

    # FACT_MONTHLY_BUDGET (center bottom, ends around y = 1.38)
    draw_entity(
        ax, x=6.05, y=4.42, w=4.90, header_h=0.68, row_h=0.37,
        title="FACT_MONTHLY_BUDGET", subtitle="Grain: 1 row per user x category x month",
        header_color="#C2410C", border_color="#9A3412",
        columns=[
            ("PK", "budget_id", "VARCHAR2(12)"),
            ("FK", "user_id", "VARCHAR2(10)"),
            ("FK", "category_id", "VARCHAR2(10)"),
            ("FK", "month_start_key", "INT [YYYYMM01]"),
            ("", "year_month", "CHAR(7)"),
            ("", "budget_amount", "NUMBER [Measure]"),
        ],
    )

    # DIM_USER (left top, wider so label & type have generous gap)
    du = draw_entity(
        ax, x=0.45, y=8.60, w=4.45, header_h=0.66, row_h=0.36,
        title="DIM_USER", subtitle="Conformed User Dimension",
        header_color="#1D4ED8", border_color="#1E40AF",
        columns=[
            ("PK", "user_id", "VARCHAR2(10)"),
            ("", "full_name", "VARCHAR2(100)"),
            ("", "occupation", "VARCHAR2(80)"),
            ("", "city", "VARCHAR2(60)"),
            ("", "income_target", "NUMBER(12,2)"),
        ],
    )

    # DIM_PAYMENT_METHOD (left bottom)
    dp = draw_entity(
        ax, x=0.45, y=4.10, w=4.45, header_h=0.66, row_h=0.36,
        title="DIM_PAYMENT_METHOD", subtitle="Payment Channel Dimension",
        header_color="#4338CA", border_color="#3730A3",
        columns=[
            ("PK", "payment_method", "VARCHAR2(25)"),
            ("", "channel_group", "Digital / Cash"),
            ("", "is_instant", "Y / N"),
        ],
    )

    # DIM_DATE (right top)
    dd = draw_entity(
        ax, x=12.10, y=8.95, w=4.45, header_h=0.66, row_h=0.36,
        title="DIM_DATE", subtitle="Calendar Hierarchy (Year -> Qtr -> Mo)",
        header_color="#0F766E", border_color="#115E59",
        columns=[
            ("PK", "date_key", "INT [YYYYMMDD]"),
            ("", "full_date", "DATE"),
            ("", "year", "INT"),
            ("", "quarter", "Q1 - Q4"),
            ("", "month_num", "1 - 12"),
            ("", "month_name", "Jan - Dec"),
            ("", "year_month", "YYYY-MM"),
        ],
    )

    # DIM_CATEGORY (right bottom, wider column gap)
    dc = draw_entity(
        ax, x=12.10, y=4.22, w=4.45, header_h=0.66, row_h=0.36,
        title="DIM_CATEGORY", subtitle="Conformed Category Dimension",
        header_color="#047857", border_color="#065F46",
        columns=[
            ("PK", "category_id", "VARCHAR2(10)"),
            ("", "category_name", "VARCHAR2(50)"),
            ("", "txn_type", "Income / Expense"),
            ("", "is_essential", "Essential / Disc."),
        ],
    )

    # Connectors (1 -> *) with well-separated labels
    draw_connector(ax, (du["right"][0], 7.65), (6.05, 7.65), "1 : *", (5.48, 8.02), "1", "*", color="#1D4ED8")
    draw_connector(ax, (du["right"][0], 6.35), (6.05, 3.35), "1 : *", (5.52, 5.45), "1", "*", color="#1D4ED8")
    draw_connector(ax, (dp["right"][0], 3.30), (6.05, 6.25), "1 : *", (5.18, 4.78), "1", "*", color="#4338CA")

    draw_connector(ax, (dd["left"][0], 7.70), (10.95, 7.70), "1 : *", (11.52, 8.06), "1", "*", color="#0F766E")
    draw_connector(ax, (dd["left"][0], 6.45), (10.95, 3.40), "1 : *", (11.48, 5.58), "1", "*", color="#0F766E")
    draw_connector(ax, (dc["left"][0], 3.40), (10.95, 6.35), "1 : *", (11.82, 4.86), "1", "*", color="#047857")
    draw_connector(ax, (dc["left"][0], 2.55), (10.95, 2.55), "1 : *", (11.52, 2.22), "1", "*", color="#047857")

    # Summary strip well below tables (lowest table bottom is y = 1.36)
    ax.text(
        8.50, 0.56,
        "Star Schema Benefit: Single-direction (1 -> *) filtering from Dimensions to Facts avoids ambiguous many-to-many joins "
        "and enables native DAX Budget vs. Actual variance by Month, Quarter, Year, User, and Category.",
        fontsize=8.6, color="#334155", ha="center", va="center",
        bbox=dict(boxstyle="round,pad=0.38", facecolor="#FFFFFF", edgecolor="#CBD5E1", linewidth=1.0),
    )

    out_path = DIAG_DIR / "star_schema_diagram.png"
    fig.savefig(out_path, bbox_inches="tight", pad_inches=0.22, facecolor="#F8FAFC")
    plt.close(fig)
    print(f"Saved {out_path}")


if __name__ == "__main__":
    build_er_diagram()
    build_star_schema_diagram()
