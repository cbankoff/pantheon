"""Build the Roman Rows GIF and arcade-style PDF from the rendered Blender frames."""
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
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
AVENIR = Path("/System/Library/Fonts/Avenir Next.ttc")
MENLO = Path("/System/Library/Fonts/Menlo.ttc")
INK = "#231544"
VIOLET = "#301958"
DARK_VIOLET = "#21123F"
GRID = "#4B327B"
CREAM = "#FCF9FF"
LILAC = "#E9E0FF"
PINK = "#FF82C2"
YELLOW = "#FFDB66"
CYAN = "#68E7F5"
SOFT = "#C5B7E9"

W, H = letter


def pil_font(size, heavy=False):
    if AVENIR.exists():
        return ImageFont.truetype(str(AVENIR), size, index=8 if heavy else 5)
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if heavy else "DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default(size=size)


def make_gif():
    card_font = pil_font(15, True)
    caption_font = pil_font(23, True)
    small_font = pil_font(15)
    phases = (
        ("RED MEDIUM OCCUPIES THE CENTER", "Blue has a Large in reserve.", PINK),
        ("BLUE LARGE COVERS RED MEDIUM", "A larger piece can cover either color.", CYAN),
        ("BLUE NOW CONTROLS THE CENTER", "Only the top piece counts.", YELLOW),
    )
    all_frames = []
    for frame in range(10, 47):
        phase = 0 if frame == 10 else 1 if frame < 46 else 2
        caption, note, color = phases[phase]
        canvas = Image.new("RGB", (680, 482), DARK_VIOLET)
        draw = ImageDraw.Draw(canvas)
        for x in range(0, 681, 26):
            draw.line((x, 0, x, 482), fill=GRID)
        for y in range(0, 483, 26):
            draw.line((0, y, 680, y), fill=GRID)
        draw.rounded_rectangle((20, 13, 196, 43), radius=8, fill=VIOLET, outline=SOFT)
        draw.text((34, 28), "ROMAN ROWS", fill=CREAM, font=card_font, anchor="lm")
        draw.text((660, 28), "EXAMPLE TURN", fill=SOFT, font=card_font, anchor="rm")

        image = Image.open(FRAMES / f"turn-{frame:03d}.png").convert("RGB")
        image = image.resize((640, 350), Image.Resampling.LANCZOS)
        mask = Image.new("L", image.size)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, 639, 349), radius=13, fill=255)
        canvas.paste(image, (20, 53), mask)
        draw.rounded_rectangle((20, 414, 660, 469), radius=9, fill=VIOLET, outline=color, width=2)
        draw.text((35, 430), caption, fill=color, font=caption_font, anchor="lm")
        draw.text((36, 453), note, fill=CREAM, font=small_font, anchor="lm")
        all_frames.append(canvas)

    # A shared palette keeps the team colors steady as the piece moves.
    sample = Image.new("RGB", (680, 482 * 5))
    for i, frame in enumerate((0, 9, 19, 27, 36)):
        sample.paste(all_frames[frame], (0, 482 * i))
    palette = sample.quantize(colors=256)
    images = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in all_frames]
    durations = [1050] + [70] * (len(images) - 2) + [1750]
    images[0].save(RENDERS / "example-turn.gif", save_all=True, append_images=images[1:],
                   duration=durations, loop=0, optimize=True, disposal=1)


def register_fonts():
    if AVENIR.exists() and MENLO.exists():
        for name, path, index in (
            ("ArcBody", AVENIR, 7), ("ArcBold", AVENIR, 0), ("ArcHeavy", AVENIR, 8),
            ("ArcMono", MENLO, 1),
        ):
            pdfmetrics.registerFont(TTFont(name, str(path), subfontIndex=index))
        return "ArcBody", "ArcBold", "ArcHeavy", "ArcMono"
    return "Helvetica", "Helvetica-Bold", "Helvetica-Bold", "Courier-Bold"


BODY, BOLD, HEAVY, MONO = register_fonts()


def label(c, x, y, value, size=11, font=BODY, color=INK):
    c.setFont(font, size)
    c.setFillColor(HexColor(color))
    c.drawString(x, H - y, value)


def paragraph(c, x, y, text, width, size=11, leading=15, font=BODY, color=INK):
    lines = []
    line = ""
    for word in text.split():
        candidate = (line + " " + word).strip()
        if pdfmetrics.stringWidth(candidate, font, size) > width:
            assert line, word
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    for i, value in enumerate(lines):
        label(c, x, y + i * leading, value, size, font, color)
    return y + len(lines) * leading


def card(c, x, y, width, height, color, radius=13, stroke=None, shadow=True):
    if shadow:
        c.setFillColor(HexColor("#180B32"))
        c.roundRect(x + 3, H - y - height - 4, width, height, radius, fill=1, stroke=0)
    c.setFillColor(HexColor(color))
    if stroke:
        c.setStrokeColor(HexColor(stroke))
        c.setLineWidth(1)
    c.roundRect(x, H - y - height, width, height, radius, fill=1, stroke=int(stroke is not None))


def image_card(c, image, x, y, width, height, radius=10):
    src = ImageOps.fit(image.convert("RGB"), (round(width*2), round(height*2)), Image.Resampling.LANCZOS)
    buf = BytesIO()
    src.save(buf, format="JPEG", quality=95, subsampling=0)
    buf.seek(0)
    c.saveState()
    path = c.beginPath()
    path.roundRect(x, H-y-height, width, height, radius)
    c.clipPath(path, stroke=0, fill=0)
    c.drawImage(ImageReader(buf), x, H-y-height, width=width, height=height)
    c.restoreState()


def grid_mark(c, x, y, scale):
    for i, color in enumerate((CYAN, SOFT, PINK, SOFT, YELLOW, SOFT, PINK, SOFT, CYAN)):
        step = 8 * scale
        col, row = i % 3, i // 3
        c.setFillColor(HexColor(color))
        c.roundRect(x + col*step, H-y-row*step-6*scale, 6*scale, 6*scale, 1.1*scale, fill=1, stroke=0)


def background(c):
    c.setFillColor(HexColor(DARK_VIOLET))
    c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setLineWidth(0.45)
    c.setStrokeColor(HexColor(GRID))
    for x in range(0, 613, 22):
        c.line(x, 0, x, H)
    for y in range(0, 793, 22):
        c.line(0, y, W, y)
    c.setStrokeColor(HexColor(SOFT))
    c.setLineWidth(0.7)
    c.line(36, H-751, 576, H-751)
    label(c, 36, 772, "ROMAN ROWS", 9, MONO, SOFT)
    label(c, 208, 772, "github.com/cbankoff/pantheon", 9, MONO, SOFT)
    c.linkURL("https://github.com/cbankoff/pantheon", (206, H-776, 379, H-760), relative=0)


def headline(c, x, baseline, value, size):
    c.saveState()
    text = c.beginText(x, H-baseline)
    text.setFont(HEAVY, size)
    text.setTextRenderMode(2)
    c.setStrokeColor(HexColor(PINK))
    c.setFillColor(HexColor(CREAM))
    c.setLineWidth(1.5)
    text.textOut(value)
    c.drawText(text)
    c.restoreState()


def print_page(c):
    background(c)
    label(c, 36, 34, "PRINT GUIDE  /  P1S", 10, MONO, CYAN)
    headline(c, 34, 86, "ROMAN ROWS", 52)
    grid_mark(c, 518, 43, 2.35)
    label(c, 37, 110, "A nesting twist on tic-tac-toe.", 13.5, BOLD, SOFT)

    hero = Image.open(RENDERS / "midgame.png")
    hero = hero.crop((0, 155, hero.width, 810))
    card(c, 36, 128, 350, 153, CREAM, radius=15, stroke=PINK)
    image_card(c, hero, 42, 134, 338, 141, radius=10)
    card(c, 400, 128, 176, 153, VIOLET, radius=14, stroke=CYAN)
    label(c, 413, 152, "OPEN THE PROJECT", 10, MONO, CYAN)
    label(c, 413, 173, "Roman Rows - P1S.3mf", 9.5, MONO, CREAM)
    label(c, 413, 196, "P1S / 0.4 mm nozzle", 9.5, MONO, SOFT)
    label(c, 413, 213, "Textured PEI Plate", 9.5, MONO, SOFT)
    label(c, 413, 230, "Bambu PLA Basic", 9.5, MONO, SOFT)
    label(c, 413, 252, "Supports off", 10, MONO, YELLOW)

    label(c, 36, 314, "PRINT THE THREE PLATES", 19, HEAVY, CREAM)
    for x, team, count, spec, tint in (
        (36, "RED", "9 PIECES", "0.16 mm / 4 walls", "#9E1D48"),
        (220, "BLUE", "9 PIECES", "0.16 mm / 4 walls", "#244EAA"),
        (404, "BLACK", "4 RAILS", "0.20 mm / 2 walls", INK),
    ):
        card(c, x, 328, 172, 78, LILAC)
        label(c, x+13, 349, team, 9, MONO, tint)
        label(c, x+13, 375, count, 20, HEAVY, tint)
        label(c, x+13, 394, spec, 9.5, MONO)
    end = paragraph(c, 36, 428,
                    "Match the saved colors to your loaded filament in Bambu Studio. Slice one plate at a time.",
                    540, 11, 14, BODY, CREAM)
    assert end <= 449

    card(c, 36, 451, 540, 175, LILAC, stroke=CYAN)
    image_card(c, Image.open(FRAMES / "rail-assembly.png"), 49, 464, 235, 132)
    label(c, 50, 613, "VIOLET = UP   CYAN = DOWN", 8.5, MONO, "#53347A")
    label(c, 301, 478, "BUILD THE BOARD", 16, HEAVY)
    for y, title, copy, tint in (
        (498, "1  NOTCHES UP", "Lay two rails parallel with their notches up.", "#56339A"),
        (537, "2  NOTCHES DOWN", "Flip two rails and lower them across the first pair.", "#126276"),
        (576, "3  PRESS FLUSH", "Press by hand until the grid sits flat.", INK),
    ):
        label(c, 302, y, title, 9.5, MONO, tint)
        assert paragraph(c, 302, y+15, copy, 249, 10.2, 12.5) <= y+40

    card(c, 36, 642, 540, 96, CREAM, stroke=PINK)
    label(c, 51, 666, "TEST THE NEST", 16, HEAVY)
    end = paragraph(c, 52, 683,
                    "Print one of each size open-base down. Nest Small in Medium, then both in Large. Check the fit and the opening edges.",
                    419, 10.2, 14)
    assert end <= 724
    label(c, 52, 723, "BODY 36 / 44 / 52 mm    HOLE 10 / 13 / 16 mm", 8.7, MONO, "#53347A")
    image_card(c, Image.open(RENDERS / "nested-openings.png"), 485, 651, 77, 77, radius=8)


def make_pdf():
    c = Canvas(str(GUIDE), pagesize=letter, pageCompression=1)
    c.setTitle("Roman Rows Print Guide")
    c.setSubject("P1S setup, half-lap board assembly, and nesting fit test")
    print_page(c)
    c.showPage()
    c.save()


if __name__ == "__main__":
    make_gif()
    make_pdf()
