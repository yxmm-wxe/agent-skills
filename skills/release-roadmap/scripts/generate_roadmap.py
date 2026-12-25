"""Render a release schedule from JSON as a high-resolution PNG."""

import argparse
import calendar
import json
import math
import os
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

try:
    from PIL import Image, ImageColor, ImageDraw, ImageFont
except ModuleNotFoundError as error:
    raise SystemExit("Install Pillow with: python -m pip install Pillow") from error


MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
HERE = Path(__file__).resolve().parent
PAGE_MARGIN = 42
CARD_HEIGHT = 122
DATE_SIZE = 21
RELEASE_SIZE = 18
STAGE_SIZE = 18
CARD_GAP = 16
CONNECTOR_INSET = 12
AXIS_MARGIN = PAGE_MARGIN + CONNECTOR_INSET
AXIS_GAP = 46
AXIS_HEIGHT = 42
PAST_AXIS = "#687C91"
TODAY = "#FFB538"
DONE = "#53687C"
MONTH_SIZE = 20
HEADER_HEIGHT = 156
BACKGROUND = "#FFFFFF"
INK = "#151D36"
MUTED = "#465E77"
AXIS_COLOR = "#304662"
RULE = "#DFE4EF"
ACCENT = "#5652CA"
CONNECTOR_WIDTH = 1
WHITE = "#FFFFFF"


@dataclass(frozen=True)
class Milestone:
    name: str
    color: str
    side: str
    stage: str
    display_date: str
    position: float
    window: tuple = ()
    open_ended: bool = False
    tentative: bool = False


@dataclass(frozen=True)
class Card:
    items: tuple
    anchors: tuple
    width: int

    @property
    def center(self):
        return (self.anchors[0] + self.anchors[-1]) / 2


@dataclass(frozen=True)
class Placement:
    card: Card
    left: float
    level: int


def position(day, day_fraction=0.5):
    days = calendar.monthrange(day.year, day.month)[1]
    return day.month - 1 + (day.day - 1 + day_fraction) / days


def month_day(day):
    return f"{MONTHS[day.month - 1]} {day.day}"


def parse_day(value, year):
    day = date.fromisoformat(value)
    if day.year != year:
        raise ValueError(f"{value} is outside the {year} roadmap.")
    return day


def month_index(value, year):
    if not re.fullmatch(r"\d{4}-\d{2}", value):
        raise ValueError(f"Expected a month in YYYY-MM format, got {value!r}.")
    return parse_day(f"{value}-01", year).month - 1


def read_milestones(releases, year):
    milestones = []
    for release in releases:
        ImageColor.getrgb(release["color"])
        for entry in release["milestones"]:
            name = release["name"]
            date_fields = [key for key in ("date", "from_month", "window") if key in entry]
            if len(date_fields) != 1:
                raise ValueError(f"{name} needs exactly one of date, from_month or window.")
            kind = date_fields[0]
            window = ()
            if kind == "date":
                day = parse_day(entry["date"], year)
                label, anchor = month_day(day), position(day)
            elif kind == "from_month":
                start = month_index(entry["from_month"], year)
                label, anchor = f"{MONTHS[start]}+", start + 0.5
            else:
                start, end = [month_index(month, year) for month in entry["window"]]
                if start >= end:
                    raise ValueError(f"{name} needs an ascending release window.")
                window = (start, end + 1)
                label, anchor = f"{MONTHS[start]}–{MONTHS[end]}", (start + end + 1) / 2

            side = entry.get("side", release.get("side", "above"))
            if side not in ("above", "below"):
                raise ValueError(f"{name} has an invalid side: {side!r}.")
            stage = entry["stage"]
            estimated = kind != "date" or stage.endswith("est.") or stage in ("Plan", "Target")
            tentative = entry.get("tentative", release.get("tentative", estimated))
            milestones.append(Milestone(name, release["color"], side, stage, label, anchor,
                                        window, kind == "from_month", tentative))
    return milestones


class Canvas:
    def __init__(self, width, height, scale):
        self.scale = scale
        self.image = Image.new("RGB", (width * scale, height * scale), BACKGROUND)
        self.draw = ImageDraw.Draw(self.image)
        self.fonts = {}

    def font(self, size, bold=False):
        key = (size, bold)
        if key not in self.fonts:
            self.fonts[key] = self.load_font(size * self.scale, bold)
        return self.fonts[key]

    @staticmethod
    def load_font(size, bold):
        fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        filenames = ("Roboto-Bold.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf") if bold else (
            "Roboto-Regular.ttf", "arial.ttf", "DejaVuSans.ttf"
        )
        for filename in filenames:
            for location in (fonts / filename, filename):
                try:
                    return ImageFont.truetype(str(location), size)
                except OSError:
                    continue
        return ImageFont.load_default(size=size)

    def text_width(self, text, size, bold=False):
        return self.font(size, bold).getlength(text) / self.scale

    def pixels(self, point):
        return tuple(round(value * self.scale) for value in point)

    def text(self, x, y, value, size, color=INK, bold=False, anchor="lm"):
        self.draw.text(self.pixels((x, y)), value, fill=color, font=self.font(size, bold), anchor=anchor)

    def rect(self, box, fill, outline=None, radius=0):
        self.draw.rounded_rectangle(
            self.pixels(box), radius * self.scale, fill=fill, outline=outline, width=self.scale
        )

    def line(self, points, fill, width=1):
        self.draw.line([self.pixels(point) for point in points], fill=fill, width=width * self.scale, joint="curve")

    def set_height(self, height):
        self.image = Image.new("RGB", (self.image.width, height * self.scale), BACKGROUND)
        self.draw = ImageDraw.Draw(self.image)


def make_cards(canvas, items, month_width, layout="tiles"):
    # Group consecutive milestones only when their arrows can share a card.
    groups = []
    for item in sorted(items, key=lambda event: event.position):
        if groups and groups[-1][-1].position == item.position:
            raise ValueError("Two milestones share a timeline point. Move one to the opposite side.")
        if groups and layout != "split":
            previous = groups[-1]
            if (item.name == previous[-1].name and item.color == previous[-1].color
                    and item.position - previous[0].position <= 1.6 and len(previous) < 3):
                previous.append(item)
                continue
        groups.append([item])

    cards = []
    for group in groups:
        anchors = tuple(AXIS_MARGIN + item.position * month_width for item in group)
        column = max(max(canvas.text_width(item.display_date, DATE_SIZE, True),
                         canvas.text_width(item.stage, STAGE_SIZE, True)) for item in group)
        width = max(155, canvas.text_width(group[0].name, RELEASE_SIZE, True) + 42,
                    (column + 24) * len(group), anchors[-1] - anchors[0] + 2 * CONNECTOR_INSET)
        if layout == "split":
            event = group[0]
            line_width = (canvas.text_width(event.display_date, DATE_SIZE, True)
                          + canvas.text_width(event.stage, STAGE_SIZE, True) + 29)
            width = max(140, line_width + 26, canvas.text_width(event.name, RELEASE_SIZE, True) + 26)
        if layout == "tiles" and len(group) > 1:
            step = max(column + 17, (anchors[-1] - anchors[0] + 24) / len(group))
            if len(group) == 3 and anchors[-1] - anchors[0] < step + 16:
                # Very close dates require separate rows to retain vertical arrows.
                cards.extend(make_cards(canvas, group, month_width, "split"))
                continue
            width = max(step * len(group), canvas.text_width(group[0].name, RELEASE_SIZE, True) + 18)
        if group[0].window:
            width = max(width, 210)
        cards.append(Card(tuple(group), anchors, math.ceil(width)))
    return cards


def place_cards(cards, chart_width, layout="tiles"):
    # Fit each row from both ends, keeping every farther arrow in the gaps.
    pending = list(cards)
    placements = []
    level = 0
    while pending:
        row = []
        boundary = PAGE_MARGIN
        for index, card in enumerate(pending):
            low = max(boundary, card.anchors[-1] + CONNECTOR_INSET - card.width)
            high = min(chart_width - PAGE_MARGIN - card.width, card.anchors[0] - CONNECTOR_INSET)
            if layout == "tiles":
                # Each arrow must meet the tile for its own stage.
                step = card.width / len(card.items)
                for i, anchor in enumerate(card.anchors):
                    low = max(low, anchor - (i + 1) * step + 8)
                    high = min(high, anchor - i * step - 8)
            if index + 1 < len(pending):
                high = min(high, pending[index + 1].anchors[0] - 9 - card.width)
            if low <= high:
                row.append((card, low, high))
                boundary = low + card.width + CARD_GAP
            else:
                boundary = max(boundary, card.anchors[-1] + 9)
        if not row:
            raise ValueError("Milestones are too close. Increase --width or move a node to the other side.")
        # Reserve space for the remaining cards before centering earlier groups.
        right = chart_width - PAGE_MARGIN
        limits = []
        for card, low, high in reversed(row):
            latest = min(high, right - card.width)
            limits.append(latest)
            right = latest - CARD_GAP
        boundary = PAGE_MARGIN
        for (card, low, _), latest in zip(row, reversed(limits)):
            left = min(max(low, boundary, card.center - card.width / 2), latest)
            placements.append(Placement(card, left, level))
            boundary = left + card.width + CARD_GAP
            pending.remove(card)
        level += 1
    return placements, level


def tint(color, strength):
    return tuple(round(strength * channel + (1 - strength) * 255) for channel in ImageColor.getrgb(color))


def draw_arrow(canvas, x, start, tip, color):
    # Rasterize one symmetric silhouette at high resolution for smooth diagonal edges.
    scale = canvas.scale
    oversample = 6
    width = 12 * scale
    height = round(abs(tip - start) * scale)
    mask = Image.new("L", (width * oversample, height * oversample))
    center = (mask.width - 1) / 2
    shaft = CONNECTOR_WIDTH * scale * oversample / 2
    shoulder = 4 * scale * oversample
    base = mask.height - 8 * scale * oversample
    outline = [(center - shaft, 0), (center + shaft, 0),
               (center + shaft, base), (center + shoulder, base),
               (center, mask.height - 1), (center - shoulder, base),
               (center - shaft, base)]
    ImageDraw.Draw(mask).polygon(outline, fill=255)
    mask = mask.resize((width, height), Image.Resampling.LANCZOS)
    if start > tip:
        mask = mask.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    left = round(x * scale) - width // 2
    top = round(min(start, tip) * scale)
    canvas.image.paste(color, (left, top, left + width, top + height), mask)


def dashed_frame(canvas, box, color, radius=8):
    left, top, right, bottom = box
    for y in (top, bottom):
        count = max(1, round((right - left - 2 * radius) / 11))
        step = (right - left - 2 * radius) / count
        for i in range(count):
            x = left + radius + step * i
            canvas.line([(x + 2, y), (x + step - 2, y)], color)
    for x in (left, right):
        for y in range(top + radius + 2, bottom - radius, 11):
            canvas.line([(x, y), (x, min(y + 6, bottom - radius))], color)
    for x, y, angle in ((left + radius, top + radius, 180), (right - radius, top + radius, 270),
                        (right - radius, bottom - radius, 0), (left + radius, bottom - radius, 90)):
        bounds = (x - radius, y - radius, x + radius, y + radius)
        canvas.draw.arc(canvas.pixels(bounds), angle, angle + 90, fill=color, width=canvas.scale)


@dataclass(frozen=True)
class TileStyle:
    fill: object
    date_color: str
    stage_color: str
    accent: object


def tile_style(theme, color, completed, tentative, stage="MKT"):
    if theme == "classic":
        if completed:
            return TileStyle("#EBEFF3", DONE, MUTED, DONE)
        return TileStyle(tint(color, 0.115), INK, MUTED, color)
    if completed:
        return TileStyle("#DCF4EB", "#12634F", "#12634F", "#098162")
    if tentative:
        return TileStyle(WHITE, "#465870", "#536782", "#7889A0")
    if theme == "executive":
        if stage == "MKT":
            return TileStyle("#184DC0", WHITE, WHITE, WHITE)
        return TileStyle("#E1ECFF", "#163F85", "#194E9B", "#235EC4")
    fill = "#245AC8" if theme == "status" else color
    # Preserve legibility for light release colors in custom schedules.
    r, g, b = ImageColor.getrgb(fill)
    text = INK if 0.299 * r + 0.587 * g + 0.114 * b > 145 else WHITE
    return TileStyle(fill, text, text, text)


def check(canvas, x, y, color=DONE):
    canvas.line([(x - 5, y), (x - 1, y + 4), (x + 6, y - 5)], color, 2)


def draw_status(canvas, width, year, as_of, legend_size, theme):
    right = width - PAGE_MARGIN
    text = f"As of {month_day(as_of)}, {as_of.year}"
    canvas.text(right, 52, text, 21, MUTED, False, "rm")
    if as_of.year == year:
        x = right - canvas.text_width(text, 21) - 16
        canvas.rect((x - 6, 46, x + 6, 58), TODAY, radius=6)
    labels = ("Tentative", "Confirmed", "Completed")
    if theme == "executive" and width >= 1200:
        labels = ("Tentative", "Confirmed MKT", "Confirmed CC / DEV", "Completed")
    for label in labels:
        style = tile_style(theme, "#245AC8", label == "Completed", label == "Tentative")
        canvas.text(right, 112, label, legend_size, MUTED, anchor="rm")
        x = right - canvas.text_width(label, legend_size) - 19
        box = (x - 11, 103, x + 11, 121)
        if label == "Tentative":
            dashed_frame(canvas, box, MUTED, 4)
        elif label == "Confirmed CC / DEV":
            canvas.rect(box, tile_style(theme, None, False, False, "DEV").fill, radius=4)
        elif label == "Confirmed MKT":
            canvas.rect(box, style.fill, radius=4)
        elif label == "Confirmed":
            if theme == "executive":
                engineering = tile_style(theme, None, False, False, "DEV")
                canvas.rect((x - 11, 103, x - 1, 121), engineering.fill, radius=3)
                canvas.rect((x + 1, 103, x + 11, 121), style.fill, radius=3)
            elif theme == "release":
                for i, swatch in enumerate(("#0070C0", "#AE4C16", "#48732D")):
                    canvas.rect((x - 12 + i * 9, 103, x - 5 + i * 9, 121), swatch, radius=2)
            else:
                canvas.rect(box, "#C9DBEF" if theme == "classic" else style.fill, radius=4)
        else:
            canvas.rect(box, style.fill, radius=4)
            check(canvas, x, 112, style.accent)
        right = x - 39


def draw_stage(canvas, event, center, y, completed=False, style=None):
    accent = style.accent if style else event.color
    if completed:
        center += 8
        check(canvas, center - canvas.text_width(event.stage, STAGE_SIZE, True) / 2 - 11, y, accent)
    elif event.stage.split()[0] in ("CC", "DEV", "MKT"):
        center += 8
        marker(canvas, center - canvas.text_width(event.stage, STAGE_SIZE, True) / 2 - 10,
               y, event.stage, accent, 4)
    canvas.text(center, y, event.stage, STAGE_SIZE, style.stage_color if style else MUTED, True, "mm")


def draw_card(canvas, placement, axis_top, axis_bottom, month_width, layout, card_height, cutoff, theme):
    card = placement.card
    item = card.items[0]
    color = item.color
    above = item.side == "above"
    direction = -1 if above else 1
    tip = axis_top if above else axis_bottom
    start = tip + direction * (AXIS_GAP + placement.level * (card_height + CARD_GAP))
    top = start - card_height if above else start
    left = placement.left
    right = left + card.width
    completed = [layout == "tiles" and not event.tentative and event.position < cutoff
                 for event in card.items]
    for event, x, done in zip(card.items, card.anchors, completed):
        if event.window and not event.tentative:
            first, last = (AXIS_MARGIN + index * month_width for index in event.window)
            inner = tip - direction * 4
            canvas.rect((first + 4, min(tip, inner), last - 4, max(tip, inner)),
                        tint(color, 0.56), radius=2)
        arrow = color
        if done:
            arrow = "#93A1B0"
        elif event.tentative:
            arrow = tint(color, 0.65)
        if theme != "classic":
            if done:
                arrow = "#59A791"
            elif event.tentative:
                arrow = "#899AB0"
            elif theme in ("status", "executive"):
                arrow = "#245AC8"
        draw_arrow(canvas, x, start, tip, arrow)
    bottom = top + card_height
    center = (left + right) / 2
    if layout == "split":
        canvas.rect((left, top, right, bottom), tint(color, 0.065), radius=10)
        canvas.text(center, top + 21, item.name, RELEASE_SIZE, color, True, "mm")
        date_width = canvas.text_width(item.display_date, DATE_SIZE, True)
        stage_width = canvas.text_width(item.stage, STAGE_SIZE, True) + 16
        canvas.text(center - (stage_width + 12) / 2, top + 52, item.display_date, DATE_SIZE, INK, True, "mm")
        draw_stage(canvas, item, center + (date_width + 12) / 2, top + 53)
        return

    tiles = layout == "tiles"
    if not tiles:
        canvas.rect((left, top, right, bottom), WHITE, RULE, radius=10)
        canvas.rect((left + 1, top + 1, right - 1, top + 41), tint(color, 0.085), radius=9)
        canvas.rect((left + 1, top + 26, right - 1, top + 41), tint(color, 0.085))
    title_y = bottom - 21 if tiles and not above else top + 21
    title_color = DONE if theme == "classic" and all(completed) else color
    if theme == "executive":
        title_color = MUTED if all(completed) or all(e.tentative for e in card.items) else INK
        title_left = center - canvas.text_width(item.name, RELEASE_SIZE, True) / 2
        canvas.rect((title_left - 7, title_y - 7, title_left - 3, title_y + 7), color, radius=2)
        center += 5
    canvas.text(center, title_y, item.name, RELEASE_SIZE, title_color, True, "mm")
    column_width = card.width / len(card.items)
    for index, event in enumerate(card.items):
        x = left + column_width * index
        center = x + column_width / 2
        style = tile_style(theme, color, completed[index], event.tentative, event.stage)
        if tiles:
            tile_y = top + 42 if above else top
            box = (x + 3, tile_y, x + column_width - 3, tile_y + 80)
            if event.tentative:
                dashed_frame(canvas, box, tint(color, 0.75) if theme == "classic" else style.accent)
            else:
                canvas.rect(box, style.fill, radius=9)
        else:
            tile_y = top + 42
            if index:
                canvas.line([(x, top + 55), (x, bottom - 13)], RULE)
        draw_stage(canvas, event, center, tile_y + 56, completed[index], style)
        canvas.text(center, tile_y + 26, event.display_date, DATE_SIZE, style.date_color, True, "mm")


def marker(canvas, x, y, stage, color, radius=6):
    if stage.startswith("MKT"):
        vertices = [(x, y - radius - 1), (x + radius + 1, y),
                    (x, y + radius + 1), (x - radius - 1, y)]
        canvas.draw.polygon([canvas.pixels(v) for v in vertices], fill=color)
    else:
        corners = radius if stage == "DEV" else 2
        canvas.rect((x - radius, y - radius, x + radius, y + radius), color, radius=corners)


def draw_next_release(canvas, config, width, items, cutoff):
    upcoming = [event for event in items if event.stage == "MKT" and not event.tentative
                and not event.window and not event.open_ended and event.position >= cutoff]
    if not upcoming:
        return
    first = min(upcoming, key=lambda event: event.position)
    names = " / ".join(event.name for event in upcoming if event.position == first.position)
    value = f"{first.display_date}   ·   {names}"
    label = "Next Market Release"
    title = f"{config['product']} {config['year']} Roadmap"
    left = PAGE_MARGIN + canvas.text_width(title, 34, True) + 32
    value_x = left + 44 + canvas.text_width(label, 18)
    if value_x + canvas.text_width(value, 21, True) > width - PAGE_MARGIN - 250:
        return
    canvas.line([(left, 37), (left, 67)], "#CBD6E6", 2)
    canvas.text(left + 26, 52, label, 18, MUTED)
    canvas.text(value_x, 52, value, 21, "#184DC0", True)


def draw_header(canvas, config, width, title_size=37, legend_size=17):
    x = PAGE_MARGIN
    canvas.text(x, 52, f"{config['product']} {config['year']} Roadmap", title_size, INK, True)
    canvas.line([(x, 82), (width - x, 82)], RULE, 2)
    legend_x = x + 6
    for stage, label in (("CC", "Code Complete"), ("DEV", "Dev Release"), ("MKT", "Market Release")):
        marker(canvas, legend_x, 112, stage, MUTED, 5)
        text = f"{label} ({stage})"
        canvas.text(legend_x + 15, 112, text, legend_size, MUTED)
        legend_x += canvas.text_width(text, legend_size) + 48
    holiday = config.get("holiday")
    if not holiday:
        return None
    start, end = (parse_day(holiday[key], config["year"]) for key in ("start", "end"))
    if start > end:
        raise ValueError("The holiday end must be on or after its start.")
    date_range = f"{month_day(start)}–{end.day if end.month == start.month else month_day(end)}"
    x = width - PAGE_MARGIN
    label = f"{holiday['name']}  {date_range}"
    canvas.text(x, 112, label, legend_size, MUTED, True, "rm")
    key = x - canvas.text_width(label, legend_size, True) - 14
    canvas.rect((key - 24, 109, key, 115), "#F1A43C", radius=3)
    return position(start, 0), position(end, 1)


def render(config, width, scale, layout="tiles", as_of=None, preview=False, theme=None):
    if theme is None:
        theme = "status" if layout == "tiles" else "classic"
    items = read_milestones(config["releases"], config["year"])
    if not items:
        raise ValueError("Add at least one milestone to the roadmap.")
    canvas = Canvas(width, 1, scale)
    month_width = (width - 2 * AXIS_MARGIN) / 12
    placements = []
    rows = {}
    for side in ("above", "below"):
        events = [item for item in items if item.side == side]
        cards = make_cards(canvas, events, month_width, layout)
        side_cards, rows[side] = place_cards(cards, width, layout)
        placements.extend(side_cards)
    card_height = 74 if layout == "split" else CARD_HEIGHT
    pitch = card_height + CARD_GAP
    axis_top = HEADER_HEIGHT + rows["above"] * pitch + AXIS_GAP - CARD_GAP
    axis_bottom = axis_top + AXIS_HEIGHT
    height = axis_bottom + rows["below"] * pitch + AXIS_GAP - CARD_GAP + 42
    canvas.set_height(height)
    legend_size = 20 if width >= 1450 else (16 if width >= 1100 else 14)
    holiday = draw_header(canvas, config, width, title_size=34, legend_size=legend_size)
    axis_right = width - AXIS_MARGIN
    canvas.rect((AXIS_MARGIN, axis_top, axis_right, axis_bottom), AXIS_COLOR, radius=9)
    cutoff = 0
    if layout == "tiles":
        as_of = as_of or date.today()
        year = config["year"]
        if not holiday:
            draw_status(canvas, width, year, as_of, legend_size, theme)
        if as_of.year == year:
            cutoff = position(as_of, 0)
        elif as_of.year > year:
            cutoff = 12
        if theme in ("status", "executive"):
            draw_next_release(canvas, config, width, items, cutoff)
        if cutoff:
            edge = AXIS_MARGIN + cutoff * month_width
            canvas.rect((AXIS_MARGIN, axis_top, edge, axis_bottom), PAST_AXIS, radius=min(6, int((edge - AXIS_MARGIN) / 2)))
            if cutoff < 12:
                canvas.rect((max(AXIS_MARGIN, edge - 7), axis_top, edge, axis_bottom), PAST_AXIS)
        if as_of.year == year:
            x = AXIS_MARGIN + position(as_of) * month_width
            y = axis_bottom - 4
            canvas.rect((x - 5, y - 5, x + 5, y + 5), TODAY, AXIS_COLOR, radius=5)
    for index, label in enumerate(MONTHS):
        x = AXIS_MARGIN + index * month_width
        if index:
            inset = 5 if index % 3 == 0 else 10
            canvas.line([(x, axis_top + inset), (x, axis_bottom - inset)], "#70849D")
        canvas.text(x + month_width / 2, axis_top + AXIS_HEIGHT / 2, label, MONTH_SIZE, WHITE, True, "mm")
    if holiday:
        first, last = (AXIS_MARGIN + anchor * month_width for anchor in holiday)
        canvas.rect((first, axis_top, last, axis_top + 5), "#FFBE62", radius=2)
    for placement in placements:
        draw_card(canvas, placement, axis_top, axis_bottom, month_width, layout, card_height, cutoff, theme)
    return canvas.image


def render_lanes(config, width, scale):
    rows = []
    for release in config["releases"]:
        events = read_milestones([release], config["year"])
        if events:
            rows.append(sorted(events, key=lambda event: event.position))
    if not rows:
        raise ValueError("Add at least one milestone to the roadmap.")
    rows.sort(key=lambda row: row[0].position)
    top, row_height = 132, 77
    body = top + 76
    bottom = body + len(rows) * row_height
    canvas = Canvas(width, bottom + 40, scale)
    holiday = draw_header(canvas, config, width)
    left = PAGE_MARGIN
    grid = left + max(222, max(canvas.text_width(row[0].name, 18, True) for row in rows) + 53)
    right = width - PAGE_MARGIN
    summary_width = min(101, width // 12)
    end = right - summary_width * 3
    month_width = (end - grid) / 12
    if month_width < 35:
        raise ValueError("Increase --width to fit the release names and months.")
    canvas.rect((left, top, right, body), "#F5F6FB", radius=10)
    canvas.text(left + 20, top + 39, "Release", 18, INK, True)
    for quarter in range(4):
        x = grid + quarter * month_width * 3
        if quarter % 2 == 0:
            canvas.rect((x, body, x + 3 * month_width, bottom), "#F9FAFE")
        canvas.text(x + month_width * 1.5, top + 20, f"Q{quarter + 1}", 16, ACCENT, True, "mm")
    for index, label in enumerate(MONTHS):
        x = grid + index * month_width
        canvas.line([(x, top if index % 3 == 0 else top + 38), (x, bottom)],
                    RULE if index % 3 == 0 else "#ECEFF6")
        canvas.text(x + month_width / 2, top + 54, label, 17, MUTED, True, "mm")
    if holiday:
        begin, finish = [grid + pos * month_width for pos in holiday]
        canvas.rect((begin, body, finish, bottom), "#FFF4DC")
        canvas.rect((begin, body - 4, finish, body), "#F1A43C", radius=2)
    for index, stage in enumerate(("CC", "DEV", "MKT")):
        x = end + (index + 0.5) * summary_width
        canvas.text(x, top + 39, stage, 17, INK, True, "mm")
    canvas.line([(end, top), (end, bottom)], RULE)
    for index, events in enumerate(rows):
        y = body + row_height * index
        canvas.line([(left, y), (right, y)], RULE)
        center = y + row_height / 2
        color = events[0].color
        canvas.rect((left + 15, center - 12, left + 20, center + 12), color, radius=2)
        canvas.text(left + 33, center, events[0].name, 18, INK, True)
        first = grid + events[0].position * month_width
        last = grid + events[-1].position * month_width
        if len(events) > 1:
            canvas.rect((first, center - 4, last, center + 4), tint(color, 0.28), radius=4)
        for event in events:
            x = grid + event.position * month_width
            stage = event.stage.split()[0]
            if stage not in ("CC", "DEV", "MKT"):
                label = f"{event.display_date}  {event.stage}"
                label_width = canvas.text_width(label, 16, True)
                if event.open_ended:
                    x = grid + math.floor(event.position) * month_width
                label_x = x + 14 if x + 14 + label_width < end else x - label_width - 14
                canvas.rect((x - 4, center - 8, x + 4, center + 8), WHITE, color, radius=4)
                canvas.text(label_x, center, label, 16, color, True)
                continue
            if event.window:
                start_x, end_x = [grid + month * month_width for month in event.window]
                canvas.rect((start_x + 3, center - 15, end_x - 3, center + 15),
                            tint(color, 0.13), radius=7)
                if end_x - start_x > canvas.text_width(event.display_date, 16, True) + 12:
                    canvas.text(x, center, event.display_date, 16, color, True, "mm")
            else:
                marker(canvas, x, center, event.stage, color, 7)
            column = ("CC", "DEV", "MKT").index(stage)
            label = event.display_date
            note = "est." if "est." in event.stage else ""
            text_x = end + (column + 0.5) * summary_width
            canvas.text(text_x, center - (9 if note else 0), label, 17, INK, True, "mm")
            if note:
                canvas.text(text_x, center + 13, note, 14, MUTED, False, "mm")
    canvas.line([(left, bottom), (right, bottom)], RULE)
    return canvas.image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", nargs="?", type=Path, default=HERE / "roadmap.json")
    parser.add_argument("-o", "--output", type=Path, help="Output PNG path.")
    parser.add_argument("--width", type=int, help="Layout width before scaling (timeline: 1920, lanes: 1760).")
    parser.add_argument("--scale", type=int, choices=(1, 2, 3), default=2, help="Resolution multiplier (default: 2).")
    parser.add_argument("--layout", choices=("timeline", "split", "tiles", "lanes"), default="tiles")
    parser.add_argument("--as-of", type=date.fromisoformat, help="Preview the tiles layout on YYYY-MM-DD.")
    parser.add_argument("--theme", choices=("classic", "status", "release", "executive"), help="Default for tiles: status.")
    args = parser.parse_args()
    if args.theme not in (None, "classic") and args.layout != "tiles":
        parser.error("Themes require the tiles layout.")
    if args.as_of and args.layout != "tiles":
        parser.error("--as-of requires the tiles layout.")
    if args.width is None:
        args.width = 1760 if args.layout == "lanes" else 1920
    if args.width < 1000:
        parser.error("--width must be at least 1000 pixels.")
    try:
        config = json.loads(args.config.read_text(encoding="utf-8-sig"))
        if args.layout == "lanes":
            image = render_lanes(config, args.width, args.scale)
        else:
            image = render(config, args.width, args.scale, args.layout, args.as_of, bool(args.as_of), args.theme)
        name = re.sub(r'[<>:"/\\|?*]+', "-", config["product"]).strip(". ")
        suffix = "" if args.layout == "tiles" else f" - {args.layout.title()}"
        if args.as_of:
            suffix = f" - Preview {args.as_of}"
        if args.theme and args.layout == "tiles":
            suffix += f" - {args.theme.title()}"
        output = args.output or args.config.with_name(f"{name} {config['year']} Roadmap{suffix}.png")
        output.parent.mkdir(parents=True, exist_ok=True)
        image.save(output, format="PNG")
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(1, f"Roadmap generation failed: {error}\n")
    print(f"{output.resolve()} ({image.width} × {image.height} px)")


if __name__ == "__main__":
    main()
