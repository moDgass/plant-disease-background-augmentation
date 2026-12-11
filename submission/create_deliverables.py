from __future__ import annotations

import argparse
import csv
import json
import statistics
import zipfile
from pathlib import Path

import matplotlib.pyplot as plt
from PIL import Image, ImageOps
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
PAPER = ROOT / "paper"
ANALYSIS = ROOT / "outputs" / "locked_evaluation_20261127" / "analysis_final"
PREDICTIONS = ROOT / "outputs" / "locked_evaluation_20261127" / "predictions"
MANIFEST = ROOT / "data" / "manifests" / "manifest.csv"

NAVY = "14263D"
INK = "182B3D"
MUTED = "52677A"
TEAL = "0C8F8A"
GOLD = "E6A23C"
PALE = "EFF4F6"
WHITE = "FFFFFF"
RED = "B85450"
BLUE = "4779A8"

CLASSES = [
    ("early_blight", "Early blight"),
    ("late_blight", "Late blight"),
    ("bacterial_spot", "Bacterial spot"),
    ("septoria_leaf_spot", "Septoria leaf spot"),
]


def load_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def set_background(slide, color: str = WHITE) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor.from_string(color)


def add_text(
    slide,
    text: str,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    size: float = 18,
    color: str = INK,
    bold: bool = False,
    font: str = "Aptos",
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    margin: float = 0.02,
):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(margin)
    frame.margin_right = Inches(margin)
    frame.margin_top = Inches(margin)
    frame.margin_bottom = Inches(margin)
    frame.vertical_anchor = valign
    for i, line in enumerate(text.split("\n")):
        paragraph = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.space_after = Pt(3)
        run = paragraph.add_run()
        run.text = line
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = RGBColor.from_string(color)
    return shape


def add_rich_bullets(slide, lines, x, y, w, h, size=17, color=INK):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(0.06)
    frame.margin_right = Inches(0.04)
    frame.margin_top = Inches(0.02)
    frame.margin_bottom = Inches(0.02)
    for i, text in enumerate(lines):
        paragraph = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        paragraph.text = f"• {text}"
        paragraph.level = 0
        paragraph.space_after = Pt(9)
        for run in paragraph.runs:
            run.font.name = "Aptos"
            run.font.size = Pt(size)
            run.font.color.rgb = RGBColor.from_string(color)
    return shape


def add_title(slide, title: str, number: int | None = None) -> None:
    add_text(slide, title, 0.55, 0.28, 12.1, 0.52, size=26, color=NAVY, bold=True)
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.58), Inches(0.91), Inches(12.15), Inches(0.035)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = RGBColor.from_string(TEAL)
    line.line.fill.background()


def add_card(slide, x, y, w, h, title, body, accent=TEAL, body_size=17):
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    card.fill.solid()
    card.fill.fore_color.rgb = RGBColor.from_string(PALE)
    card.line.fill.background()
    bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(0.075), Inches(h)
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = RGBColor.from_string(accent)
    bar.line.fill.background()
    add_text(slide, title, x + 0.22, y + 0.16, w - 0.4, 0.35, size=17, color=NAVY, bold=True)
    add_text(slide, body, x + 0.22, y + 0.58, w - 0.4, h - 0.72, size=body_size, color=INK)
    return card


def add_picture_contained(slide, path: Path, x, y, w, h):
    with Image.open(path) as im:
        ratio = im.width / im.height
    box_ratio = w / h
    if ratio > box_ratio:
        width = w
        height = w / ratio
        left = x
        top = y + (h - height) / 2
    else:
        height = h
        width = h * ratio
        left = x + (w - width) / 2
        top = y
    return slide.shapes.add_picture(str(path), Inches(left), Inches(top), Inches(width), Inches(height))


def make_dataset_montage(manifest_rows: list[dict[str, str]]) -> Path:
    path = OUT / "dataset_examples.png"
    width, height = 1840, 900
    canvas = Image.new("RGB", (width, height), "#f4f7f8")
    from PIL import ImageDraw, ImageFont

    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("arial.ttf", 28)
        small = ImageFont.truetype("arial.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
        small = font

    draw.text((470, 24), "PlantVillage source training", fill=f"#{NAVY}", font=font)
    draw.text((1235, 24), "Cropped PlantDoc external test", fill=f"#{NAVY}", font=font)
    for row_index, (label, display) in enumerate(CLASSES):
        y = 95 + row_index * 190
        draw.text((18, y + 70), display, fill=f"#{INK}", font=small)
        for col_index, split in enumerate(("train", "external_test")):
            row = next(
                item
                for item in manifest_rows
                if item["split"] == split and item["label"] == label
            )
            image_path = ROOT / row["local_path"]
            with Image.open(image_path) as source:
                image = ImageOps.contain(source.convert("RGB"), (650, 155))
            x = 340 if col_index == 0 else 1090
            image_x = x + (650 - image.width) // 2
            canvas.paste(image, (image_x, y))
            draw.rectangle((x, y, x + 650, y + 155), outline="#cbd6dc", width=2)
    draw.text(
        (340, 875),
        "Illustrative pinned-repository images; folder labels are not independently diagnosed.",
        fill=f"#{MUTED}",
        font=small,
    )
    canvas.save(path)
    return path


def make_tradeoff_plot(model_rows: list[dict[str, str]]) -> Path:
    path = OUT / "source_external_tradeoff.png"
    colors = {"365": "#4779A8", "366": "#E6A23C", "367": "#0C8F8A"}
    series = {}
    for split in ("holdout", "external_test"):
        series[split] = {}
        for condition in ("B", "C50", "C100"):
            values = {}
            for row in model_rows:
                name = row["model"]
                if row["split"] != split or not name.startswith(condition + "_seed"):
                    continue
                seed = name.rsplit("seed", 1)[1]
                values[seed] = float(row["macro_f1"])
            if set(values) != {"365", "366", "367"}:
                raise ValueError(f"Expected all paired seeds for {split}/{condition}: {values}")
            series[split][condition] = values

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.7), constrained_layout=True)
    x = [0, 50, 100]
    conditions = ["B", "C50", "C100"]
    for ax, split, label, limits in [
        (axes[0], "holdout", "PlantVillage grouped holdout", (0.90, 1.0)),
        (axes[1], "external_test", "Cropped PlantDoc external test", (0.30, 0.58)),
    ]:
        for seed, color in colors.items():
            ys = [series[split][condition][seed] for condition in conditions]
            ax.plot(x, ys, marker="o", linewidth=2.1, markersize=7, color=color, alpha=0.9, label=f"Seed {seed}")
        means = [
            statistics.mean(series[split][condition].values())
            for condition in conditions
        ]
        ax.plot(x, means, marker="D", linewidth=3.5, markersize=9, color="#182B3D", label="Mean")
        for xpos, value in zip(x, means):
            ax.annotate(f"{value:.3f}", (xpos, value), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=9)
        ax.set_title(label, fontsize=17, fontweight="bold", color=f"#{NAVY}", pad=12)
        ax.set_xticks(x, ["B\n0%", "C50\n50%", "C100\n100%"])
        ax.set_ylim(limits)
        ax.set_ylabel("Macro-F1", fontsize=13)
        ax.tick_params(axis="both", labelsize=11)
        ax.grid(axis="y", alpha=0.25, linewidth=1)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].legend(frameon=False, loc="lower left", fontsize=11, ncol=2)
    fig.suptitle("Matched-seed performance: source fit vs external transfer", fontsize=19, fontweight="bold", color=f"#{NAVY}")
    fig.savefig(path, dpi=220, facecolor="white")
    plt.close(fig)
    return path


def make_interval_plot(paired: dict) -> Path:
    from matplotlib.ticker import FuncFormatter

    path = OUT / "paired_intervals.png"
    records = {
        row["comparison"]: row
        for row in paired["comparisons"]
        if row["split"] == "external_test"
    }
    fig, ax = plt.subplots(figsize=(11.8, 3.55), constrained_layout=True)
    rows = [
        ("C100 - B", "C100 − B (secondary)", GOLD),
        ("C50 - B", "C50 − B (primary)", TEAL),
    ]
    for y, (key, label, color) in enumerate(rows):
        record = records[key]
        mean = record["mean_difference"]
        low, high = record["bootstrap_mean_95_percentile_ci"]
        ax.errorbar(
            mean,
            y,
            xerr=[[mean - low], [high - mean]],
            fmt="o",
            markersize=10,
            capsize=8,
            capthick=2,
            elinewidth=3,
            color=f"#{color}",
            markeredgecolor=f"#{NAVY}",
            markeredgewidth=0.8,
        )
        ax.text(
            high + 0.006,
            y + 0.03,
            f"{mean:+.4f}  [{low:+.4f}, {high:+.4f}]",
            va="center",
            fontsize=11,
            color=f"#{INK}",
        )
    ax.axvline(0, color=f"#{NAVY}", linewidth=1.8, linestyle="--")
    ax.text(0.002, 1.43, "no difference", fontsize=10, color=f"#{MUTED}")
    ax.set_yticks([0, 1], [rows[0][1], rows[1][1]], fontsize=13)
    ax.set_xlim(-0.15, 0.24)
    ax.set_ylim(-0.55, 1.55)
    ax.set_xlabel("Difference in PlantDoc macro-F1 (replacement − B)", fontsize=13)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value * 100:+.0f} pp"))
    ax.tick_params(axis="x", labelsize=11)
    ax.grid(axis="x", alpha=0.22, linewidth=1)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=12)
    fig.savefig(path, dpi=230, facecolor="white")
    plt.close(fig)
    return path


def make_mask_panels() -> list[Path]:
    path = ROOT / "artifacts" / "mask_hull_v3_20261126" / "sample" / "early_blight_68e8df20bebec3dade74.png"
    panel_dir = OUT / "mask_panels"
    panel_dir.mkdir(exist_ok=True)
    with Image.open(path) as source:
        width, height = source.size
        bounds = [(0, 256), (256, 512), (512, 768), (768, 1024)]
        result = []
        for index, (left, right) in enumerate(bounds, 1):
            target = panel_dir / f"mask_panel_{index}.png"
            source.crop((left, 22, min(right, width), height)).save(target)
            result.append(target)
    return result




def add_line(slide, x1, y1, x2, y2, color, width=1.5, dash=None):
    line = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    line.line.color.rgb = RGBColor.from_string(color)
    line.line.width = Pt(width)
    if dash is not None:
        line.line.dash_style = dash
    return line


def add_marker(slide, x, y, color, diamond=False, size=0.11):
    shape_type = MSO_SHAPE.DIAMOND if diamond else MSO_SHAPE.OVAL
    marker = slide.shapes.add_shape(
        shape_type,
        Inches(x - size / 2),
        Inches(y - size / 2),
        Inches(size),
        Inches(size),
    )
    marker.fill.solid()
    marker.fill.fore_color.rgb = RGBColor.from_string(color)
    marker.line.color.rgb = RGBColor.from_string(WHITE)
    marker.line.width = Pt(0.7)
    return marker


def draw_performance_charts(slide, model_rows: list[dict[str, str]]) -> None:
    seed_colors = {"365": BLUE, "366": GOLD, "367": TEAL}
    conditions = ["B", "C50", "C100"]
    seed_map = {}
    for split in ("holdout", "external_test"):
        seed_map[split] = {}
        for condition in conditions:
            seed_map[split][condition] = {
                row["model"].rsplit("seed", 1)[1]: float(row["macro_f1"])
                for row in model_rows
                if row["split"] == split and row["model"].startswith(condition + "_seed")
            }

    panels = [
        ("holdout", "PlantVillage grouped holdout", (0.90, 1.00), 0.68),
        ("external_test", "Cropped PlantDoc external test", (0.30, 0.58), 6.95),
    ]
    for split, title, limits, left in panels:
        plot_left, plot_top, plot_width, plot_height = left + 0.52, 1.85, 5.02, 2.72
        add_text(slide, title, left, 1.3, 5.85, 0.38, size=18, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
        low, high = limits
        for tick in range(5):
            value = low + (high - low) * tick / 4
            y = plot_top + plot_height * (1 - tick / 4)
            add_line(slide, plot_left, y, plot_left + plot_width, y, "D9E1E5", 0.7)
            add_text(slide, f"{value:.2f}", left, y - 0.1, 0.44, 0.22, size=10, color=MUTED, align=PP_ALIGN.RIGHT)
        add_line(slide, plot_left, plot_top, plot_left, plot_top + plot_height, MUTED, 1)
        add_line(slide, plot_left, plot_top + plot_height, plot_left + plot_width, plot_top + plot_height, MUTED, 1)
        xpos = [plot_left + i * plot_width / 2 for i in range(3)]
        for i, label in enumerate(["B\n0%", "C50\n50%", "C100\n100%"]):
            add_text(slide, label, xpos[i] - 0.4, plot_top + plot_height + 0.12, 0.8, 0.5, size=11, color=INK, bold=True, align=PP_ALIGN.CENTER)
        for seed, color in seed_colors.items():
            points = []
            for index, condition in enumerate(conditions):
                value = seed_map[split][condition][seed]
                y = plot_top + (high - value) / (high - low) * plot_height
                points.append((xpos[index], y))
            for first, second in zip(points, points[1:]):
                add_line(slide, first[0], first[1], second[0], second[1], color, 2.0)
            for x, y in points:
                add_marker(slide, x, y, color, size=0.14)
        means = [
            statistics.mean(seed_map[split][condition].values())
            for condition in conditions
        ]
        mean_points = [
            (xpos[index], plot_top + (high - value) / (high - low) * plot_height)
            for index, value in enumerate(means)
        ]
        for first, second in zip(mean_points, mean_points[1:]):
            add_line(slide, first[0], first[1], second[0], second[1], NAVY, 3.2)
        for (x, y), value in zip(mean_points, means):
            add_marker(slide, x, y, NAVY, diamond=True, size=0.18)
            add_text(slide, f"{value:.3f}", x - 0.35, y - 0.34, 0.7, 0.22, size=11, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
    for label_x in (1.0, 7.27):
        add_text(slide, "Macro-F1", label_x, 1.62, 1.0, 0.2, size=10, color=MUTED, align=PP_ALIGN.CENTER)
    legend_y = 5.25
    x = 1.2
    for seed, color in seed_colors.items():
        add_line(slide, x, legend_y + 0.11, x + 0.35, legend_y + 0.11, color, 2.2)
        add_marker(slide, x + 0.17, legend_y + 0.11, color, size=0.13)
        add_text(slide, f"Seed {seed}", x + 0.42, legend_y, 0.85, 0.25, size=11, color=INK)
        x += 1.62
    add_line(slide, 6.7, legend_y + 0.11, 7.05, legend_y + 0.11, NAVY, 3)
    add_marker(slide, 6.88, legend_y + 0.11, NAVY, diamond=True, size=0.15)
    add_text(slide, "Mean", 7.12, legend_y, 0.7, 0.25, size=11, color=INK)


def draw_interval_plot(slide, paired: dict) -> None:
    records = {
        row["comparison"]: row
        for row in paired["comparisons"]
        if row["split"] == "external_test"
    }
    x_left, x_right = 2.0, 10.55
    x_min, x_max = -15, 20

    def x_coord(value):
        return x_left + (value - x_min) / (x_max - x_min) * (x_right - x_left)

    axis_y = 5.0
    for tick in range(-15, 21, 5):
        x = x_coord(tick)
        add_line(slide, x, 1.75, x, axis_y, "D9E1E5", 0.8)
        add_text(slide, f"{tick:+d}", x - 0.22, axis_y + 0.1, 0.44, 0.24, size=11, color=MUTED, align=PP_ALIGN.CENTER)
    zero_x = x_coord(0)
    add_line(slide, zero_x, 1.68, zero_x, axis_y, NAVY, 2.0, dash=2)
    add_text(slide, "no difference", zero_x - 0.55, 1.42, 1.1, 0.24, size=10, color=MUTED, align=PP_ALIGN.CENTER)
    treatments = [
        ("C50 - B", "C50 − B (primary)", TEAL, 2.65),
        ("C100 - B", "C100 − B (secondary)", GOLD, 3.9),
    ]
    for key, label, color, y in treatments:
        record = records[key]
        mean = record["mean_difference"] * 100
        low, high = [value * 100 for value in record["bootstrap_mean_95_percentile_ci"]]
        left, right, center = x_coord(low), x_coord(high), x_coord(mean)
        add_text(slide, label, 0.68, y - 0.2, 1.25, 0.4, size=14, color=NAVY, bold=True)
        add_line(slide, left, y, right, y, color, 3.2)
        add_line(slide, left, y - 0.12, left, y + 0.12, color, 2)
        add_line(slide, right, y - 0.12, right, y + 0.12, color, 2)
        add_marker(slide, center, y, color, size=0.2)
        add_text(
            slide,
            f"{mean:+.2f} pp\n[{low:+.2f}, {high:+.2f}]",
            10.78,
            y - 0.3,
            2.1,
            0.62,
            size=12,
            color=INK,
            bold=True,
        )
    add_text(
        slide,
        "Difference in PlantDoc macro-F1 (replacement minus B), percentage points",
        2.0,
        5.35,
        8.55,
        0.32,
        size=12,
        color=MUTED,
        align=PP_ALIGN.CENTER,
    )


def baseline_class_accuracy(
    manifest_rows: list[dict[str, str]],
    prediction_dir: Path,
) -> dict[str, tuple[int, int, int]]:
    external = {
        row["id"]: row["label"]
        for row in manifest_rows
        if row["split"] == "external_test"
    }
    results = {label: [0, 0, 0] for label, _ in CLASSES}
    for seed in (365, 366, 367):
        rows = load_rows(prediction_dir / f"B_seed{seed}_external_test.csv")
        if len(rows) != len(external) or {row["id"] for row in rows} != set(external):
            raise ValueError(f"B seed {seed} prediction IDs do not match the frozen external cohort")
        for row in rows:
            label = external[row["id"]]
            if row["label"] != label:
                raise ValueError(f"Prediction label mismatch for external ID {row['id']}")
            results[label][1] += 1
            if row["prediction"] == label:
                results[label][0] += 1
    for label, _ in CLASSES:
        results[label][2] = sum(
            row["split"] == "external_test" and row["label"] == label
            for row in manifest_rows
        )
    return {label: tuple(values) for label, values in results.items()}


def draw_baseline_class_accuracy(slide, class_accuracy: dict[str, tuple[int, int, int]]) -> None:
    x_label, x_bar, bar_width = 0.72, 2.9, 4.2
    add_text(slide, "Folder-label class", x_label, 1.52, 2.0, 0.28, size=12, color=MUTED, bold=True)
    add_text(slide, "B predictions correct across three seeds", x_bar, 1.52, 4.3, 0.28, size=12, color=MUTED, bold=True)
    for index, (label, display) in enumerate(CLASSES):
        y = 2.15 + index * 0.88
        correct, total, support = class_accuracy[label]
        ratio = correct / total if total else 0
        add_text(slide, display, x_label, y, 2.0, 0.36, size=15, color=NAVY, bold=True)
        base = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, Inches(x_bar), Inches(y + 0.06), Inches(bar_width), Inches(0.24)
        )
        base.fill.solid()
        base.fill.fore_color.rgb = RGBColor.from_string("E2E9EA")
        base.line.fill.background()
        if ratio > 0:
            bar = slide.shapes.add_shape(
                MSO_SHAPE.RECTANGLE,
                Inches(x_bar),
                Inches(y + 0.06),
                Inches(bar_width * ratio),
                Inches(0.24),
            )
            bar.fill.solid()
            bar.fill.fore_color.rgb = RGBColor.from_string(TEAL)
            bar.line.fill.background()
        add_text(
            slide,
            f"{correct}/{total}  |  {support} images",
            x_bar,
            y + 0.36,
            3.9,
            0.25,
            size=11,
            color=INK,
        )
    for tick in (0, 0.5, 1):
        x = x_bar + bar_width * tick
        add_line(slide, x, 1.9, x, 5.87, "D9E1E5", 0.7)
        add_text(slide, f"{tick:.0%}", x - 0.2, 5.95, 0.4, 0.22, size=10, color=MUTED, align=PP_ALIGN.CENTER)




def build_redesigned_presentation(
    manifest_rows: list[dict[str, str]],
    model_rows: list[dict[str, str]],
    paired: dict,
    mask_summary: dict,
    run_verification: list[dict],
    class_accuracy: dict[str, tuple[int, int, int]],
) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    def row_for(split, label):
        return next(row for row in manifest_rows if row["split"] == split and row["label"] == label)

    def example_row(split, label, *, last: bool = False):
        candidates = sorted(
            (row for row in manifest_rows if row["split"] == split and row["label"] == label),
            key=lambda row: (row["sha256"], row["id"]),
        )
        if not candidates:
            raise ValueError(f"No example for {label} in split {split}")
        return candidates[-1] if last else candidates[0]

    training_count = sum(row["split"] == "train" for row in manifest_rows)
    eligible_count = sum(values["eligible"] for values in mask_summary["counts"].values())
    eligibility_percent = eligible_count / training_count * 100
    eligibility = (
        f"{eligible_count:,} / {training_count:,} eligible "
        f"({eligibility_percent:.1f}%)"
    )
    c50_rates = [
        row["replacement_rate_all_images"]
        for row in run_verification
        if row["condition"] == "C50"
    ]
    c100_rates = [
        row["replacement_rate_all_images"]
        for row in run_verification
        if row["condition"] == "C100"
    ]
    c50_actual = f"{min(c50_rates) * 100:.2f}–{max(c50_rates) * 100:.2f}%"
    c100_actual = f"{statistics.mean(c100_rates) * 100:.2f}%"

    def photo_panel(slide, path, x, y, w, h, tag, color):
        panel = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
        )
        panel.fill.solid()
        panel.fill.fore_color.rgb = RGBColor.from_string("F8F7F1")
        panel.line.color.rgb = RGBColor.from_string("D6E0E2")
        panel.line.width = Pt(1)
        add_text(slide, tag, x + 0.14, y + 0.08, w - 0.28, 0.28, size=13, color=color, bold=True)
        add_picture_contained(slide, ROOT / path, x + 0.16, y + 0.43, w - 0.32, h - 0.56)

    slide = prs.slides.add_slide(blank)
    set_background(slide, NAVY)
    stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.16), Inches(7.5))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = RGBColor.from_string(TEAL)
    stripe.line.fill.background()
    add_text(
        slide,
        "Can Background Replacement Improve Tomato Disease Classification Across Datasets?",
        0.68,
        0.5,
        12.0,
        0.98,
        size=28,
        color=WHITE,
        bold=True,
    )
    add_text(
        slide,
        "Training on PlantVillage and testing transfer to Cropped PlantDoc",
        0.72,
        1.55,
        11.9,
        0.38,
        size=17,
        color="C5DED9",
    )
    source_early = example_row("train", "early_blight")
    plantdoc_early = example_row("external_test", "early_blight", last=True)
    photo_panel(
        slide,
        source_early["local_path"],
        0.78,
        2.12,
        5.72,
        3.75,
        "PLANTVILLAGE  /  CONTROLLED SOURCE IMAGE",
        "3479A2",
    )
    photo_panel(
        slide,
        plantdoc_early["local_path"],
        6.78,
        2.12,
        5.72,
        3.75,
        "CROPPED PLANTDOC  /  VARIED EXTERNAL IMAGE",
        TEAL,
    )
    add_line(slide, 6.56, 4.0, 6.73, 4.0, GOLD, 2.5)
    add_text(
        slide,
        "Mohamed Gassama   •   Emmanuel Akanle   •   Michael Bekele",
        0.78,
        6.36,
        11.9,
        0.42,
        size=18,
        color=WHITE,
        bold=True,
    )
    add_text(
        slide,
        "Early-blight folder labels • pinned examples • not independently confirmed diagnoses",
        0.8,
        6.91,
        11.8,
        0.25,
        size=10,
        color="B9C9D0",
    )

    slide = prs.slides.add_slide(blank)
    set_background(slide, "F8F7F1")
    add_title(slide, "Two datasets, four tomato folder-label classes", 2)
    add_text(
        slide,
        "PlantVillage  •  controlled source images",
        0.72,
        1.08,
        5.6,
        0.34,
        size=17,
        color=BLUE,
        bold=True,
    )
    add_text(
        slide,
        "Cropped PlantDoc  •  varied external photographs",
        6.9,
        1.08,
        5.7,
        0.34,
        size=17,
        color=TEAL,
        bold=True,
    )
    add_text(
        slide,
        "Different collections, not a random split of one dataset",
        0.72,
        1.45,
        11.8,
        0.28,
        size=12,
        color=MUTED,
    )
    external_counts = {label: sum(row["split"] == "external_test" and row["label"] == label for row in manifest_rows) for label, _ in CLASSES}
    tile_positions = [(0.72, 1.92), (6.82, 1.92), (0.72, 4.14), (6.82, 4.14)]
    displayed_examples = {}
    for (label, display), (x, y) in zip(CLASSES, tile_positions):
        row = example_row("external_test", label)
        displayed_examples[label] = row["id"]
        add_picture_contained(slide, ROOT / row["local_path"], x, y, 3.15, 1.82)
        add_line(slide, x + 3.3, y + 0.08, x + 3.3, y + 1.72, GOLD, 2.0)
        add_text(slide, display, x + 3.48, y + 0.22, 2.55, 0.55, size=17, color=NAVY, bold=True)
        add_text(
            slide,
            f"PlantDoc folder label\nExternal support: {external_counts[label]}",
            x + 3.48,
            y + 0.92,
            2.45,
            0.62,
            size=12,
            color=MUTED,
        )
    add_text(
        slide,
        "32 retained external images • uneven class support • folder labels are not independently diagnosed",
        0.72,
        6.38,
        11.9,
        0.32,
        size=12,
        color=INK,
        bold=True,
    )
    add_text(
        slide,
        "Dataset sources: Mohanty et al. (2016), PlantVillage; Singh et al. (2020), PlantDoc. Displayed examples follow pinned repository folder labels.",
        0.72,
        6.78,
        11.9,
        0.28,
        size=9,
        color=MUTED,
    )

    slide = prs.slides.add_slide(blank)
    set_background(slide, "F8F7F1")
    add_title(slide, "Separate source splits; matched training conditions", 3)
    pv_panel = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(1.2), Inches(8.0), Inches(1.9)
    )
    pv_panel.fill.solid()
    pv_panel.fill.fore_color.rgb = RGBColor.from_string("FFFFFF")
    pv_panel.line.color.rgb = RGBColor.from_string("C9D8DF")
    add_text(slide, "PLANTVILLAGE  |  SOURCE DATASET", 0.88, 1.34, 7.45, 0.28, size=13, color=BLUE, bold=True)
    source_splits = [
        ("TRAIN", "4,759", "fit model"),
        ("VALIDATION", "1,024", "select checkpoint"),
        ("GROUPED HOLDOUT", "1,016", "254 known leaf groups"),
    ]
    for i, (heading, count, detail) in enumerate(source_splits):
        x = 0.88 + i * 2.5
        add_text(slide, heading, x, 1.82, 2.25, 0.22, size=10, color=MUTED, bold=True)
        add_text(slide, count, x, 2.07, 2.25, 0.42, size=23, color=NAVY, bold=True)
        add_text(slide, detail, x, 2.55, 2.25, 0.28, size=10, color=MUTED)
        if i < 2:
            add_line(slide, x + 2.22, 1.9, x + 2.22, 2.78, "D9E1E5", 1.0)
    external_panel = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(9.03), Inches(1.2), Inches(3.65), Inches(1.9)
    )
    external_panel.fill.solid()
    external_panel.fill.fore_color.rgb = RGBColor.from_string("E8F3F1")
    external_panel.line.color.rgb = RGBColor.from_string(TEAL)
    add_text(slide, "CROPPED PLANTDOC", 9.28, 1.34, 3.15, 0.28, size=13, color=TEAL, bold=True)
    add_text(slide, "32 external-test images", 9.28, 1.95, 3.12, 0.42, size=20, color=NAVY, bold=True)
    add_text(slide, "Separate dataset • never train/select", 9.28, 2.49, 3.12, 0.32, size=10, color=MUTED)
    add_text(
        slide,
        "MobileNetV3-Small: a compact ImageNet-pretrained convolutional network, adapted with a new four-class output layer",
        0.72,
        3.38,
        11.9,
        0.42,
        size=16,
        color=NAVY,
        bold=True,
        align=PP_ALIGN.CENTER,
    )
    lanes = [
        ("B", "0%", "No replacement"),
        ("C50", "50%", "Primary"),
        ("C100", "100%", "Secondary"),
    ]
    for i, (name, rate, description) in enumerate(lanes):
        y = 4.12 + i * 0.58
        add_text(slide, name, 1.0, y, 1.05, 0.34, size=17, color=NAVY, bold=True)
        add_text(slide, rate, 2.15, y, 0.8, 0.34, size=17, color=TEAL, bold=True)
        add_text(slide, description, 3.15, y, 2.2, 0.34, size=15, color=INK)
        add_text(slide, "replacement probability among eligible images", 5.35, y + 0.02, 5.7, 0.3, size=13, color=MUTED)
    add_text(
        slide,
        "Matched within three seeds (365, 366, 367) • AdamW • 224×224 • batch 16 • 4 epochs • select by source-validation macro-F1",
        0.9,
        5.95,
        11.6,
        0.34,
        size=12,
        color=NAVY,
        bold=True,
        align=PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "Also reported: model A, the RGB color- and texture-histogram logistic-regression reference.",
        0.9,
        6.47,
        11.6,
        0.28,
        size=11,
        color=MUTED,
        align=PP_ALIGN.CENTER,
    )

    slide = prs.slides.add_slide(blank)
    set_background(slide, "F8F7F1")
    add_title(slide, "Masking needed a conservative fix to keep diseased tissue", 4)
    panels = make_mask_panels()
    labels = [
        ("Original RGB", "leaf and visible lesions", BLUE),
        ("Upstream segmented RGB", "lesion tissue is missing", RED),
        ("Conservative mask", "hull + 5-pixel margin", TEAL),
        ("Actual composite", "same leaf, synthetic background", GOLD),
    ]
    panel_x = [0.55, 3.75, 6.95, 10.15]
    for path, (heading, sub, color), x in zip(panels, labels, panel_x):
        add_text(slide, heading, x, 1.32, 2.65, 0.34, size=14, color=color, bold=True, align=PP_ALIGN.CENTER)
        add_picture_contained(slide, path, x + 0.05, 1.77, 2.55, 2.35)
        add_text(slide, sub, x + 0.02, 4.16, 2.6, 0.48, size=11, color=INK, align=PP_ALIGN.CENTER)
    add_text(
        slide,
        f"{eligibility}  •  rejected masks stay in the shared cohort and receive ordinary augmentation",
        0.72,
        4.92,
        11.9,
        0.4,
        size=16,
        color=NAVY,
        bold=True,
        align=PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "Nominal probability among eligible images:  B 0%   |   C50 50%   |   C100 100%",
        0.8,
        5.6,
        11.75,
        0.32,
        size=14,
        color=INK,
        bold=True,
        align=PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        f"Observed replacement across the full training cohort:  B 0%   |   C50 {c50_actual}   |   C100 {c100_actual}",
        0.8,
        6.06,
        11.75,
        0.38,
        size=15,
        color=TEAL,
        bold=True,
        align=PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "Mask view: white keeps leaf pixels; black is replaced. Conservative masks may retain background/shadows; sampled QA cannot certify every mask.",
        0.78,
        6.65,
        11.8,
        0.28,
        size=11,
        color=MUTED,
        align=PP_ALIGN.CENTER,
    )

    slide = prs.slides.add_slide(blank)
    set_background(slide, "F8F7F1")
    add_title(slide, "Replacement trades source performance for uncertain transfer", 5)
    draw_performance_charts(slide, model_rows)
    add_text(
        slide,
        "Different scales: PlantVillage holdout 0.90–1.00 • Cropped PlantDoc test 0.30–0.58",
        0.75,
        5.78,
        11.9,
        0.32,
        size=11,
        color=MUTED,
        align=PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "Macro-F1: calculate F1 separately for each disease, then average the four scores so every disease gets equal weight.",
        0.75,
        6.28,
        11.9,
        0.38,
        size=14,
        color=NAVY,
        bold=True,
        align=PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "Horizontal positions show nominal replacement probability among eligible images.",
        0.75,
        6.78,
        11.9,
        0.24,
        size=10,
        color=MUTED,
        align=PP_ALIGN.CENTER,
    )

    slide = prs.slides.add_slide(blank)
    set_background(slide, "F8F7F1")
    add_title(slide, "C50 is positive on average, but the result is inconclusive", 6)
    draw_interval_plot(slide, paired)
    add_text(
        slide,
        "C50 − B is primary  •  C100 − B is secondary  •  both intervals cross zero",
        0.78,
        5.88,
        11.8,
        0.38,
        size=16,
        color=TEAL,
        bold=True,
        align=PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "10,000 paired, class-stratified group-bootstrap draws • interval conditions on the 3 fitted seeds and observed class mix",
        0.78,
        6.32,
        11.8,
        0.34,
        size=12,
        color=INK,
        align=PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "PlantDoc photo relationships are unknown; treating singleton placeholders as independent may understate uncertainty.",
        0.78,
        6.72,
        11.8,
        0.28,
        size=11,
        color=MUTED,
        align=PP_ALIGN.CENTER,
    )

    slide = prs.slides.add_slide(blank)
    set_background(slide, "F8F7F1")
    add_title(slide, "External errors: bacterial spot was hardest for baseline B", 7)
    draw_baseline_class_accuracy(slide, class_accuracy)
    bacterial_id = "bf71712fe56b0f5bed0a"
    bacterial_example = next(row for row in manifest_rows if row["id"] == bacterial_id)
    add_picture_contained(
        slide,
        ROOT / bacterial_example["local_path"],
        8.15,
        1.62,
        4.35,
        3.65,
    )
    add_text(
        slide,
        "Bacterial-spot folder-label example\nB missed it in all three seeds",
        8.18,
        5.42,
        4.25,
        0.62,
        size=14,
        color=NAVY,
        bold=True,
    )
    add_text(
        slide,
        f"PlantDoc image ID: {bacterial_id}  •  folder label, not a confirmed diagnosis",
        8.18,
        6.12,
        4.25,
        0.42,
        size=10,
        color=MUTED,
    )
    add_text(
        slide,
        "Counts pool three predictions on the same images; they are not additional independent test images.",
        0.72,
        6.62,
        7.1,
        0.34,
        size=10,
        color=MUTED,
    )

    slide = prs.slides.add_slide(blank)
    set_background(slide, NAVY)
    add_text(slide, "Our answer", 0.82, 0.62, 11.6, 0.5, size=20, color="A7D7CD", bold=True)
    add_text(
        slide,
        "Background replacement reduced source performance consistently, while the external benefit remained uncertain.",
        0.82,
        1.32,
        11.65,
        1.18,
        size=27,
        color=WHITE,
        bold=True,
    )
    add_text(
        slide,
        "What we learned",
        0.86,
        3.03,
        5.1,
        0.38,
        size=18,
        color="F1BE67",
        bold=True,
    )
    add_text(
        slide,
        "Imperfect masks, uneven class support, dataset differences, and limited training constrain our interpretation.",
        0.86,
        3.5,
        5.35,
        1.1,
        size=17,
        color="EAF1EE",
    )
    add_text(
        slide,
        "Next experiment",
        6.75,
        3.03,
        5.1,
        0.38,
        size=18,
        color="F1BE67",
        bold=True,
    )
    add_text(
        slide,
        "More independent external photos + improved masks + a longer, prespecified training budget.",
        6.75,
        3.5,
        5.45,
        1.1,
        size=17,
        color="EAF1EE",
    )
    add_text(
        slide,
        "Thank you",
        0.86,
        6.27,
        11.4,
        0.48,
        size=24,
        color="A7D7CD",
        bold=True,
    )
    prs.save(OUT / "final_presentation.pptx")


def write_source_zip() -> None:
    build_instructions = """# Editable paper source

This archive contains the compiled paper and all project-specific source,
generated tables, figures, bibliography, and CVPR style files needed to
rebuild it. It does not include datasets, training outputs, or machine-specific
paths.

## Compile

Use a TeX installation that provides `pdflatex`, `bibtex`, and the packages
required by `cvpr.sty`. In this directory run:

```text
pdflatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```

The generated table inputs and figure are included; ordinary PDF compilation
does not run evidence-generation scripts or require ignored experiment output.
The source PDF is included as a visual reference.
"""
    files = [
        "main.tex",
        "references.bib",
        "model_rows.tex",
        "paired_rows.tex",
        "cvpr.sty",
        "ieeenat_fullname.bst",
        "main.pdf",
    ]
    with zipfile.ZipFile(OUT / "plant_disease_paper_source.zip", "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("BUILD.md", build_instructions)
        for name in files:
            zf.write(PAPER / name, name)
        for path in sorted((PAPER / "figures").glob("*")):
            if path.is_file():
                zf.write(path, f"figures/{path.name}")
        entries = ["BUILD.md", *files, *[f"figures/{p.name}" for p in sorted((PAPER / "figures").glob("*")) if p.is_file()]]
        zf.writestr("FILES.txt", "\n".join(entries) + "\n")






def main() -> None:
    global OUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=OUT,
        help="Directory for generated presentation files (default: submission/).",
    )
    args = parser.parse_args()
    output_dir = args.output_dir.resolve()
    default_dir = Path(__file__).resolve().parent
    if output_dir != default_dir and output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Use a new or empty output directory: {output_dir}")
    OUT = output_dir
    OUT.mkdir(parents=True, exist_ok=True)
    manifest_rows = load_rows(MANIFEST)
    model_rows = load_rows(ANALYSIS / "model_comparison.csv")
    # Fail early if the frozen target cohort or the locked models are incomplete.
    expected_splits = {"train": 4759, "validation": 1024, "holdout": 1016, "external_test": 32}
    actual_splits = {
        split: sum(row["split"] == split for row in manifest_rows)
        for split in expected_splits
    }
    if actual_splits != expected_splits:
        raise ValueError(f"Frozen split counts changed: {actual_splits}")
    external = [row for row in manifest_rows if row["split"] == "external_test"]
    actual = {label: sum(row["label"] == label for row in external) for label, _ in CLASSES}
    if len(external) != 32 or actual != {
        "early_blight": 8,
        "late_blight": 10,
        "bacterial_spot": 5,
        "septoria_leaf_spot": 9,
    }:
        raise ValueError(f"Frozen external cohort mismatch: {len(external)} {actual}")
    expected_models = {
        f"{condition}_seed{seed}"
        for condition in ("B", "C50", "C100")
        for seed in ("365", "366", "367")
    }
    present = {row["model"] for row in model_rows}
    if not expected_models.issubset(present):
        raise ValueError(f"Missing locked comparison models: {expected_models - present}")
    paired = json.loads((ANALYSIS / "paired_comparisons.json").read_text(encoding="utf-8"))
    external_pairs = {
        row["comparison"]: row
        for row in paired["comparisons"]
        if row["split"] == "external_test"
    }
    expected_effects = {
        "C50 - B": (0.021965051217193683, [-0.0691159517680163, 0.11082644989571609]),
        "C100 - B": (0.017274692317598445, [-0.11875185198502836, 0.14544196874854123]),
    }
    for comparison, (mean, interval) in expected_effects.items():
        record = external_pairs[comparison]
        if abs(record["mean_difference"] - mean) > 1e-12 or any(
            abs(actual - expected) > 1e-12
            for actual, expected in zip(record["bootstrap_mean_95_percentile_ci"], interval)
        ):
            raise ValueError(f"Locked paired estimate changed for {comparison}")

    def prediction(filename: str, image_id: str) -> dict[str, str]:
        rows = load_rows(PREDICTIONS / filename)
        return next(row for row in rows if row["id"] == image_id)

    bacterial_id = "bf71712fe56b0f5bed0a"
    for seed in ("365", "366", "367"):
        row = prediction(f"B_seed{seed}_external_test.csv", bacterial_id)
        if row["label"] != "bacterial_spot" or row["prediction"] == "bacterial_spot":
            raise ValueError(f"Bacterial-spot presentation claim changed for B seed {seed}")
    expected_correct = {
        "C50_seed365_external_test.csv": False,
        "C50_seed366_external_test.csv": True,
        "C50_seed367_external_test.csv": False,
        "C100_seed365_external_test.csv": True,
        "C100_seed366_external_test.csv": True,
        "C100_seed367_external_test.csv": False,
    }
    for filename, is_correct in expected_correct.items():
        row = prediction(filename, bacterial_id)
        if (row["prediction"] == row["label"]) != is_correct:
            raise ValueError(f"Bacterial-spot example prediction changed in {filename}")

    mask_summary = json.loads(
        (ROOT / "data" / "audit" / "mask_v3_summary.json").read_text(encoding="utf-8")
    )
    run_verification = json.loads(
        (ROOT / "outputs" / "final_matched_20261126" / "verification.json").read_text(encoding="utf-8")
    )
    eligible_count = sum(values["eligible"] for values in mask_summary["counts"].values())
    if eligible_count != 4158 or len(run_verification) != 9:
        raise ValueError("Frozen mask eligibility or matched-run inventory changed")
    expected_runs = {
        (condition, seed)
        for condition in ("B", "C50", "C100")
        for seed in (365, 366, 367)
    }
    actual_runs = {(row["condition"], row["seed"]) for row in run_verification}
    if actual_runs != expected_runs:
        raise ValueError(f"Unexpected matched-run inventory: {actual_runs}")
    class_accuracy = baseline_class_accuracy(manifest_rows, PREDICTIONS)
    expected_class_accuracy = {
        "early_blight": (15, 24, 8),
        "late_blight": (24, 30, 10),
        "bacterial_spot": (0, 15, 5),
        "septoria_leaf_spot": (13, 27, 9),
    }
    if class_accuracy != expected_class_accuracy:
        raise ValueError(f"Unexpected baseline per-class prediction counts: {class_accuracy}")
    build_redesigned_presentation(
        manifest_rows, model_rows, paired, mask_summary, run_verification, class_accuracy
    )


if __name__ == "__main__":
    main()
