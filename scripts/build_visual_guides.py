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


def background(c, page):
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
    label(c, 545, 772, f"{page} / 2", 9, MONO, SOFT)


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


def first_page(c):
    background(c, 1)
    label(c, 37, 44, "PRINT GUIDE  /  P1S", 11, MONO, CYAN)
    headline(c, 34, 103, "ROMAN ROWS", 55)
    grid_mark(c, 515, 60, 2.5)
    label(c, 37, 129, "A nesting twist on tic-tac-toe.", 15, BOLD, SOFT)

    hero = Image.open(RENDERS / "midgame.png")
    hero = hero.crop((0, 155, hero.width, 810))
    card(c, 36, 150, 540, 226, CREAM, radius=17, stroke=PINK)
    image_card(c, hero, 43, 157, 526, 212, radius=12)

    label(c, 37, 409, "PRINT THE THREE PLATES", 20, HEAVY, CREAM)
    for x, team, count, word, spec, tint in (
        (36, "RED", "9", "PIECES", "0.16 mm / 4 walls", "#9E1D48"),
        (220, "BLUE", "9", "PIECES", "0.16 mm / 4 walls", "#244EAA"),
        (404, "BLACK", "4", "RAILS", "0.20 mm / 2 walls", INK),
    ):
        card(c, x, 423, 172, 111, LILAC)
        label(c, x+15, 446, team, 10, MONO, tint)
        label(c, x+14, 493, count, 46, HEAVY, tint)
        label(c, x+51, 488, word, 12, HEAVY, tint)
        label(c, x+15, 518, spec, 10, MONO)

    card(c, 36, 555, 540, 175, "#F1E9FF", stroke=PINK)
    label(c, 53, 586, "OPEN THE PROJECT", 19, HEAVY)
    label(c, 53, 610, "Roman Rows - P1S.3mf", 11, MONO, "#53347A")
    paragraph(c, 53, 637, "Open the file as a project in Bambu Studio. Match red, blue, and black to your loaded filament. Select a plate and slice it.", 293, 11.5, 16)
    card(c, 370, 578, 184, 129, VIOLET, radius=10, shadow=False)
    label(c, 383, 600, "SAVED SETUP", 10, MONO, CYAN)
    for i, value in enumerate(("P1S / 0.4 mm nozzle", "Textured PEI Plate", "Bambu PLA Basic", "Supports off")):
        label(c, 383, 622+18*i, value, 10, MONO, CREAM if i < 3 else YELLOW)


def second_page(c):
    background(c, 2)
    label(c, 37, 44, "ASSEMBLY  /  FIT TEST", 11, MONO, CYAN)
    headline(c, 34, 96, "BUILD THE BOARD", 41)
    grid_mark(c, 529, 58, 1.75)
    label(c, 37, 122, "Four rails. One grid.", 15, BOLD, SOFT)
    card(c, 36, 143, 540, 251, LILAC, stroke=CYAN)
    art = Image.open(FRAMES / "rail-assembly.png")
    image_card(c, art, 52, 161, 322, 185)
    label(c, 53, 369, "VIOLET = UP    CYAN = DOWN", 9.5, MONO, "#53347A")

    for y, heading, copy, tint in (
        (174, "1  NOTCHES UP", "Lay two rails parallel, with both slots facing up.", "#56339A"),
        (244, "2  NOTCHES DOWN", "Flip the other two rails and lower them across the first pair.", "#126276"),
        (314, "3  PRESS FLUSH", "Press the four joints together by hand until the top is level.", INK),
    ):
        label(c, 388, y+1, heading, 10, MONO, tint)
        assert paragraph(c, 388, y+20, copy, 163, 10.5, 14) <= y+70

    card(c, 36, 414, 540, 191, CREAM, stroke=PINK)
    label(c, 53, 445, "TEST THE NEST", 20, HEAVY)
    end = paragraph(c, 53, 471, "Print one Small, one Medium, and one Large from the STL folder. Put each open base on the bed.", 327, 11.1, 15)
    end = paragraph(c, 53, end+7, "Drop the Small into the Medium, then both into the Large. Look through the top to see the nested pieces.", 327, 11.1, 15)
    assert paragraph(c, 53, end+7, "All three P1S plates sliced with supports off. Inspect the sharp opening and check the fit on your printer.", 327, 10.3, 14) < 595
    top = Image.open(RENDERS / "nested-openings.png")
    image_card(c, top, 404, 430, 147, 147, radius=9)
    label(c, 417, 590, "THREE NESTED", 9, MONO, "#53347A")

    card(c, 36, 624, 540, 106, VIOLET, stroke=SOFT)
    label(c, 53, 650, "PIECE DIMENSIONS", 13, MONO, YELLOW)
    for x, size, diameter, opening in (
        (53, "SMALL", 36, 10), (227, "MEDIUM", 44, 13), (401, "LARGE", 52, 16),
    ):
        label(c, x, 677, size, 10, MONO, CYAN)
        label(c, x, 702, f"{diameter} mm body", 13, HEAVY, CREAM)
        label(c, x, 718, f"{opening} mm opening", 10, BODY, SOFT)


def make_pdf():
    c = Canvas(str(GUIDE), pagesize=letter, pageCompression=1)
    c.setTitle("Roman Rows Print Guide")
    c.setSubject("P1S setup, half-lap board assembly, and nesting fit test")
    first_page(c)
    c.showPage()
    second_page(c)
    c.showPage()
    c.save()


if __name__ == "__main__":
    make_gif()
    make_pdf()
