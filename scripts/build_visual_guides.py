"""Build the Roman Rows print guide and illustrated player materials."""
from io import BytesIO
from pathlib import Path
from random import Random

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFont, ImageOps
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
FRAMES = ROOT / "dist" / "example-turn-frames"
RENDERS = ROOT / "renders"
GUIDE = ROOT / "docs" / "roman-rows-print-guide.pdf"
BASKERVILLE = Path("/System/Library/Fonts/Supplemental/Baskerville.ttc")

INK = "#30241c"
MUTED = "#66513c"
OCHRE = "#a47a42"
RULE = "#c4aa81"
PARCHMENT = "#f6edd9"
PANEL = "#eee1c7"
TERRACOTTA = "#8d402e"
OLIVE = "#505931"
BLUE = "#304f60"
W, H = letter
GIF_SIZE = (680, 488)


def pil_font(size, index=0):
    if BASKERVILLE.exists():
        return ImageFont.truetype(str(BASKERVILLE), size, index=index)
    filename = ("DejaVuSerif.ttf", "DejaVuSerif-Bold.ttf", "DejaVuSerif-Italic.ttf")[index]
    try:
        return ImageFont.truetype(filename, size)
    except OSError:
        return ImageFont.load_default(size=size)


def register_fonts():
    if not BASKERVILLE.exists():
        return "Times-Roman", "Times-Bold", "Times-Italic"
    fonts = ("GuideBody", "GuideBold", "GuideItalic")
    for index, name in enumerate(fonts):
        pdfmetrics.registerFont(TTFont(name, str(BASKERVILLE), subfontIndex=index))
    return fonts


BODY, BOLD, ITALIC = register_fonts()


def paper(size):
    """Build a little tonal variation into the paper without affecting legibility."""
    random = Random(239)
    mottling = Image.new("L", (14, 17))
    mottling.putdata([random.randrange(62, 222) for _ in range(14 * 17)])
    mottling = mottling.resize(size, Image.Resampling.BICUBIC)
    grain = Image.frombytes("L", size, random.randbytes(size[0] * size[1]))
    texture = Image.blend(mottling, grain, 0.20)
    return ImageOps.colorize(texture, "#e8d6b6", "#faf3e4")


def studio_plate(image):
    """Warm the studio neutrals while retaining the red and blue team colors."""
    image = image.convert("RGB")
    sepia = ImageOps.colorize(ImageOps.grayscale(image), "#241c15", PARCHMENT)
    return Image.blend(ImageEnhance.Color(image).enhance(0.73), sepia, 0.32)


def stone_studio(image):
    """Tint the lavender floor, preserving its shading and soft edges."""
    h, s, v = image.convert("HSV").split()
    hue_mask = h.point(lambda value: max(0, 255 - abs(value - 181) * 27))
    sat_mask = s.point(lambda value: max(0, 255 - abs(value - 44) * 7))
    mask = ImageChops.multiply(hue_mask, sat_mask)
    return Image.composite(ImageOps.colorize(v, "#413324", "#f8e4bf"), image, mask)


def assembly_plate(image):
    stone = stone_studio(image)
    # Masks come from the original violet and cyan rails, independent of the new floor.
    hue, saturation, value = image.convert("HSV").split()
    for center, dark, light in ((183, "#27110b", "#ed8257"), (138, "#1c240d", "#bec57e")):
        hue_mask = hue.point(lambda h: max(0, 255 - abs(h - center) * 14))
        sat_mask = saturation.point(lambda s: max(0, min(255, (s - 55) * 5)))
        mask = ImageChops.multiply(hue_mask, sat_mask)
        stone = Image.composite(ImageOps.colorize(value, dark, light), stone, mask)
    return stone


def diamond(draw, x, y, size, color):
    draw.polygon(((x - size, y), (x, y - size), (x + size, y), (x, y + size)), fill=color)


def ornament(draw, left, right, y):
    middle = (left + right) // 2
    for start, end in ((left, middle - 35), (middle + 35, right)):
        draw.line((start, y - 3, end, y - 3), fill=OCHRE, width=2)
        draw.line((start, y + 3, end, y + 3), fill=RULE, width=1)
    diamond(draw, middle, y, 10, TERRACOTTA)
    for x in (middle - 22, middle + 22):
        diamond(draw, x, y, 5, OCHRE)


def make_markdown_art():
    divider = Image.new("RGBA", (900, 26))
    ornament(ImageDraw.Draw(divider), 0, 899, 13)
    divider.save(RENDERS / "roman-rows-divider.png", optimize=True)

    cover = paper((1200, 525))
    draw = ImageDraw.Draw(cover)
    draw.rectangle((15, 15, 1184, 509), outline=OCHRE, width=2)
    draw.rectangle((22, 22, 1177, 502), outline=RULE)
    with Image.open(RENDERS / "midgame.png") as source:
        image = studio_plate(source)
    cover.paste(ImageOps.fit(image, (1128, 430), Image.Resampling.LANCZOS,
                             centering=(.5, .62)), (36, 40))
    draw.rectangle((35, 39, 1164, 470), outline=OCHRE)
    ornament(draw, 160, 1040, 486)
    cover.save(RENDERS / "roman-rows-overview.jpg", quality=93, optimize=True)


def make_gif():
    title_font = pil_font(22, 1)
    caption_font = pil_font(24, 1)
    small_font = pil_font(18)
    italic_font = pil_font(18, 2)
    phases = (
        ("Red Medium occupies the center", "Blue has a Large in reserve.", TERRACOTTA),
        ("Blue Large covers Red Medium", "A larger piece can cover either color.", BLUE),
        ("Blue now controls the center", "Only the top piece counts.", BLUE),
    )
    stock = paper(GIF_SIZE)
    all_frames = []
    for frame in range(10, 47):
        phase = 0 if frame == 10 else 1 if frame < 46 else 2
        caption, note, color = phases[phase]
        canvas = stock.copy()
        draw = ImageDraw.Draw(canvas)
        draw.rectangle((7, 7, 672, 480), outline=OCHRE)
        draw.rectangle((11, 11, 668, 476), outline=RULE)
        draw.text((26, 30), "Roman Rows", fill=INK, font=title_font, anchor="lm")
        draw.text((653, 30), "Example turn", fill=MUTED, font=italic_font, anchor="rm")
        ornament(draw, 229, 451, 30)

        with Image.open(FRAMES / f"turn-{frame:03d}.png") as source:
            image = studio_plate(stone_studio(source.convert("RGB")))
        image = ImageOps.fit(image, (636, 367), Image.Resampling.LANCZOS)
        canvas.paste(image, (22, 49))
        draw.rectangle((21, 48, 658, 416), outline=OCHRE)
        draw.rectangle((22, 429, 25, 469), fill=color)
        draw.text((37, 429), caption, fill=color, font=caption_font, anchor="lt")
        draw.text((38, 462), note, fill=INK, font=small_font, anchor="lm")
        all_frames.append(canvas)

    # A shared palette keeps the team colors steady as the piece moves.
    sample = Image.new("RGB", (GIF_SIZE[0], GIF_SIZE[1] * 5))
    for i, frame in enumerate((0, 9, 19, 27, 36)):
        sample.paste(all_frames[frame], (0, GIF_SIZE[1] * i))
    palette = sample.quantize(colors=256)
    images = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in all_frames]
    durations = [1050] + [70] * (len(images) - 2) + [1750]
    images[0].save(RENDERS / "example-turn.gif", save_all=True, append_images=images[1:],
                   duration=durations, loop=0, optimize=True, disposal=1)


def label(c, x, y, value, size=11, font=BODY, color=INK, tracking=0):
    c.setFillColor(HexColor(color))
    text = c.beginText(x, H - y)
    text.setFont(font, size)
    text.setCharSpace(tracking)
    text.textOut(value)
    c.drawText(text)


def paragraph(c, x, y, text, width, size=11.5, leading=15):
    lines = []
    line = ""
    for word in text.split():
        candidate = (line + " " + word).strip()
        if pdfmetrics.stringWidth(candidate, BODY, size) > width:
            assert line, word
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    for i, value in enumerate(lines):
        label(c, x, y + i * leading, value, size)
    return y + len(lines) * leading


def rectangle(c, x, y, width, height, stroke=RULE, fill=None):
    c.setStrokeColor(HexColor(stroke))
    c.setLineWidth(0.65)
    if fill:
        c.setFillColor(HexColor(fill))
    c.rect(x, H - y - height, width, height, stroke=1, fill=int(fill is not None))


def line(c, x1, y1, x2, y2, color=RULE, thickness=0.65):
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(thickness)
    c.line(x1, H - y1, x2, H - y2)


def jpeg(image):
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=91, subsampling=0)
    buffer.seek(0)
    return ImageReader(buffer)


def illustration(c, image, x, y, width, height):
    image = ImageOps.fit(image, (round(width * 2.5), round(height * 2.5)), Image.Resampling.LANCZOS)
    c.drawImage(jpeg(image), x, H - y - height, width=width, height=height)
    rectangle(c, x, y, width, height, OCHRE)


def grid_mark(c, x, y):
    """Incised board and three playing pieces, used as a printer's mark."""
    rectangle(c, x, y, 54, 54, OCHRE)
    rectangle(c, x + 3, y + 3, 48, 48)
    for offset in (19, 35):
        line(c, x + offset, y + 3, x + offset, y + 51)
        line(c, x + 3, y + offset, x + 51, y + offset)
    for col, row, color in ((0, 1, TERRACOTTA), (1, 1, OLIVE), (2, 0, TERRACOTTA)):
        cx, cy = x + 11 + 16 * col, H - y - 11 - 16 * row
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(1.1)
        c.circle(cx, cy, 5, stroke=1, fill=0)
        c.circle(cx, cy, 1.25, stroke=1, fill=0)


def background(c):
    c.drawImage(jpeg(paper((820, 1080))), 18, 18, W - 36, H - 36)
    rectangle(c, 20, 20, W - 40, H - 40, OCHRE)
    rectangle(c, 24, 24, W - 48, H - 48)
    for x in (24, W - 24):
        for y in (24, H - 24):
            c.saveState()
            c.translate(x, H - y)
            c.rotate(45)
            c.setFillColor(HexColor(TERRACOTTA))
            c.rect(-1.7, -1.7, 3.4, 3.4, stroke=0, fill=1)
            c.restoreState()
    line(c, 39, 737, 573, 737, OCHRE)
    label(c, 39, 755, "ROMAN ROWS", 9, BOLD, MUTED, tracking=1.1)
    url = "github.com/cbankoff/pantheon"
    width = pdfmetrics.stringWidth(url, BODY, 9.5)
    label(c, 573 - width, 755, url, 9.5, BODY, MUTED)
    c.linkURL(f"https://{url}", (573 - width, H - 757, 573, H - 745), relative=0)


def print_page(c):
    background(c)
    label(c, 40, 49, "PRINT GUIDE  /  P1S", 10, BOLD, TERRACOTTA, tracking=1.8)
    label(c, 38, 94, "ROMAN ROWS", 49, BOLD, INK, tracking=1.4)
    label(c, 41, 115, "A nesting twist on tic-tac-toe.", 15, ITALIC, MUTED)
    grid_mark(c, 518, 54)
    line(c, 39, 129, 573, 129, OCHRE, 0.9)
    line(c, 39, 132, 573, 132)

    with Image.open(RENDERS / "midgame.png") as hero:
        illustration(c, studio_plate(hero), 39, 145, 351, 145)
    rectangle(c, 404, 145, 169, 145, OCHRE, PANEL)
    rectangle(c, 408, 149, 161, 137)
    label(c, 418, 168, "OPEN THE PROJECT", 9.3, BOLD, TERRACOTTA, tracking=1)
    label(c, 418, 190, "Roman Rows - P1S.3mf", 11.5, BOLD)
    line(c, 418, 198, 558, 198)
    for y, value in ((215, "P1S / 0.4 mm nozzle"), (232, "Textured PEI Plate"),
                     (249, "Bambu PLA Basic"), (272, "Supports off")):
        label(c, 418, y, value, 11, BOLD if y == 272 else BODY)

    label(c, 39, 319, "Print the three plates", 23, BOLD)
    line(c, 39, 330, 573, 330, OCHRE)
    for x, team, count, spec, color in (
        (39, "RED", "9 pieces", "0.16 mm / 4 walls", TERRACOTTA),
        (217, "BLUE", "9 pieces", "0.16 mm / 4 walls", BLUE),
        (395, "STONE", "4 rails", "0.16 mm / 3 walls", INK),
    ):
        rectangle(c, x, 330, 178, 71, fill=PANEL)
        label(c, x + 13, 348, team, 9.5, BOLD, color, tracking=1.4)
        label(c, x + 13, 374, count, 22, BOLD, color)
        label(c, x + 13, 391, spec, 10.5)
    end = paragraph(c, 39, 423,
                    "Match the saved colors to your loaded filament in Bambu Studio. Slice one plate at a time.",
                    534)
    assert end <= 440

    line(c, 39, 447, 573, 447, OCHRE)
    label(c, 39, 473, "Build the board", 23, BOLD)
    with Image.open(FRAMES / "rail-assembly.png") as source:
        illustration(c, assembly_plate(source.convert("RGB")), 39, 485, 230, 130)
    label(c, 40, 630, "Terracotta = lower", 10.5, BOLD, TERRACOTTA)
    label(c, 150, 630, "Olive = upper", 10.5, BOLD, OLIVE)
    for y, numeral, title, copy, color in (
        (495, "I", "Place the lower pair", "Lay the lower rails parallel, with their peaked joints facing up.", TERRACOTTA),
        (545, "II", "Place the upper pair", "Set the upper rails across them with their peaked slots facing down.", OLIVE),
        (595, "III", "Seat the joints", "Turn one rail of each pair end for end, then seat the four joints by hand.", INK),
    ):
        label(c, 286, y, numeral, 10, BOLD, color)
        label(c, 311, y, title, 13, BOLD, color)
        assert paragraph(c, 311, y + 16, copy, 260) <= y + 46

    rectangle(c, 39, 646, 534, 80, OCHRE, PANEL)
    label(c, 51, 669, "Test the nest", 19, BOLD)
    end = paragraph(c, 51, 686,
                    "Print one of each size open-base down. Nest Small in Medium, then both in Large. Check the fit and the opening edges.",
                    423, 11.5, 13)
    assert end <= 712
    label(c, 51, 715, "BODY 36 / 44 / 52 mm     HOLE 10 / 13 / 16 mm", 9.5, BOLD, MUTED, tracking=0.35)
    with Image.open(RENDERS / "nested-openings.png") as source:
        illustration(c, studio_plate(source), 499, 653, 66, 66)


def make_pdf():
    c = Canvas(str(GUIDE), pagesize=letter, pageCompression=1, invariant=True)
    c.setTitle("Roman Rows Print Guide")
    c.setSubject("P1S setup, half-lap board assembly, and nesting fit test")
    print_page(c)
    c.showPage()
    c.save()


if __name__ == "__main__":
    make_markdown_art()
    make_gif()
    make_pdf()
