from io import BytesIO

import qrcode
from dotenv import load_dotenv
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

from song import Song

import os

load_dotenv()


class CardGenerator:
    CARDS_PER_PAGE = 12
    COLUMNS = 3
    ROWS = 4
    PAGE_WIDTH, PAGE_HEIGHT = A4
    MARGIN = 0.1 * mm
    GAP = 0.1 * mm

    TEXT_MARGIN = 16 * mm
    ARTIST_FONT_SIZE = 14
    ARTIST_Y_RATIO = 0.78
    ARTIST_LINE_HEIGHT = 16
    DATE_FONT_SIZE = 42
    DATE_Y_RATIO = 0.47
    TITLE_FONT_SIZE = 14
    TITLE_Y_RATIO = 0.28
    TITLE_LINE_HEIGHT = 16

    #Which physical edge the printer flips the sheet along for duplex printing -
    #determines which back-page grid slot a given song's QR actually needs to be
    #drawn in for it to end up on the back of that same song's front card
    DUPLEX_NONE = "none"
    DUPLEX_LONG_EDGE = "long_edge"
    DUPLEX_SHORT_EDGE = "short_edge"
    DUPLEX_MODES = {DUPLEX_NONE, DUPLEX_LONG_EDGE, DUPLEX_SHORT_EDGE}

    def __init__(
        self,
        output_path: str = "hitcards.pdf",
        reveal_base_url: str | None = None,
        duplex_mode: str = DUPLEX_NONE
    ):
        """Constructor that generates individual card size depending on page format"""
        self.output_path = output_path

        if duplex_mode not in self.DUPLEX_MODES:
            raise ValueError(f"duplex_mode must be one of {self.DUPLEX_MODES}")
        self.duplex_mode = duplex_mode

        #The QR code must point at our own reveal service, not directly at Spotify,
        #so a real deployed URL is required - no guessed/hardcoded fallback
        self.reveal_base_url = reveal_base_url or os.getenv("REVEAL_BASE_URL")
        if not self.reveal_base_url:
            raise ValueError(
                "REVEAL_BASE_URL is not set. Pass reveal_base_url or set it in .env "
                "to the deployed reveal service's URL."
            )

        self.card_width = (
            self.PAGE_WIDTH
            - 2 * self.MARGIN
            - (self.COLUMNS - 1) * self.GAP
        ) / self.COLUMNS
        self.card_height = (
            self.PAGE_HEIGHT
            - 2 * self.MARGIN
            - (self.ROWS - 1) * self.GAP
        ) / self.ROWS

    def create_pdf(self, songs: list[Song]) -> None:
        """Creates actual pdf with desired amount of cards"""
        pdf = canvas.Canvas(self.output_path, pagesize=A4)

        for page_start in range(0, len(songs), self.CARDS_PER_PAGE):
            page_songs = songs[page_start:page_start + self.CARDS_PER_PAGE]

            self.draw_front_page(pdf, page_songs)
            pdf.showPage()

            self.draw_back_page(pdf, page_songs)
            pdf.showPage()

        pdf.save()

    def draw_front_page(self, pdf: canvas.Canvas, songs: list[Song]) -> None:
        """Draws front page of cards on canvas using border drawing and card drawing methods for CARDS_PER_PAGE songs"""
        for index, song in enumerate(songs):
            x, y = self.get_card_position(index)
            self.draw_card_border(pdf, x, y)
            self.draw_front_card(pdf, song, x, y)

    def draw_back_page(self, pdf: canvas.Canvas, songs: list[Song]) -> None:
        """Draws back page on canvas, placing each song's QR in whichever grid slot
        will physically end up behind that same song's front card after duplex
        printing (see duplex_mode)."""
        for index in range(len(songs)):
            x, y = self.get_card_position(index)
            self.draw_card_border(pdf, x, y)

            song_index = self.mirrored_index(index)
            if song_index < len(songs):
                self.draw_back_card(pdf, songs[song_index], x, y)

    def mirrored_index(self, index: int) -> int:
        """Maps a back-page grid slot to the song it should show.

        DUPLEX_NONE: no adjustment - slot N shows song N, as printed today.
        DUPLEX_LONG_EDGE: flipping the sheet along its long (vertical) edge mirrors
        columns left-right, so the back's column must be mirrored to compensate.
        DUPLEX_SHORT_EDGE: flipping along the short (horizontal) edge mirrors rows
        top-bottom instead, so the row must be mirrored.
        """
        row, col = divmod(index, self.COLUMNS)

        if self.duplex_mode == self.DUPLEX_LONG_EDGE:
            col = self.COLUMNS - 1 - col
        elif self.duplex_mode == self.DUPLEX_SHORT_EDGE:
            row = self.ROWS - 1 - row

        return row * self.COLUMNS + col

    def get_card_position(self, index: int) -> tuple[float, float]:
        """Determines card position on page as output by its index"""
        column = index % self.COLUMNS
        row = index // self.COLUMNS

        x = self.MARGIN + column * (self.card_width + self.GAP)
        y = (
            self.PAGE_HEIGHT
            - self.MARGIN
            - (row + 1) * self.card_height
            - row * self.GAP
        )

        return x, y

    def draw_card_border(self, pdf: canvas.Canvas, x: float, y: float) -> None:
        """Draws card border at position (x,y)"""
        pdf.setLineWidth(0.5)
        pdf.rect(x, y, self.card_width, self.card_height)

    def draw_front_card(
        self,
        pdf: canvas.Canvas,
        song: Song,
        x: float,
        y: float
    ) -> None:
        """Draws front card of song on canvas at position (x,y). Includes title, date and artist(s)"""
        center_x = x + self.card_width / 2
        text_width = self.card_width - self.TEXT_MARGIN

        pdf.setFont("Helvetica", self.ARTIST_FONT_SIZE)
        artist_lines = self.wrap_text(pdf, song.artists, text_width)
        self.draw_centered_lines(
            pdf,
            artist_lines,
            center_x,
            y + self.card_height * self.ARTIST_Y_RATIO,
            self.ARTIST_LINE_HEIGHT
        )

        pdf.setFont("Helvetica-Bold", self.DATE_FONT_SIZE)
        pdf.drawCentredString(
            center_x,
            y + self.card_height * self.DATE_Y_RATIO,
            song.release_date
        )

        pdf.setFont("Helvetica", self.TITLE_FONT_SIZE)
        title_lines = self.wrap_text(pdf, song.title, text_width)
        self.draw_centered_lines(
            pdf,
            title_lines,
            center_x,
            y + self.card_height * self.TITLE_Y_RATIO,
            self.TITLE_LINE_HEIGHT
        )

    def draw_back_card(
        self,
        pdf: canvas.Canvas,
        song: Song,
        x: float,
        y: float
    ) -> None:
        """Draws back card of song on canvas at position (x,y). Includes qr code"""
        qr_size = min(self.card_width, self.card_height) * 0.78
        qr_x = x + (self.card_width - qr_size) / 2
        qr_y = y + (self.card_height - qr_size) / 2

        reveal_url = f"{self.reveal_base_url}/reveal/{song.card_id}"
        qr_image = self.create_qr_image(reveal_url)
        pdf.drawImage(qr_image, qr_x, qr_y, qr_size, qr_size)


    @staticmethod
    def create_qr_image(url: str) -> ImageReader:
        """Creates QR-Code from a URL"""
        qr = qrcode.QRCode(
            version=None,
            box_size=10,
            border=2
        )
        qr.add_data(url)
        qr.make(fit=True)

        image = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        buffer.seek(0)

        return ImageReader(buffer)

    @staticmethod
    def wrap_text(pdf: canvas.Canvas, text: str, max_width: float) -> list[str]:
        """Wraps text into lines that fit the current canvas font and max width."""
        words = text.split()
        lines = []
        current_line = ""

        for word in words:
            test_line = f"{current_line} {word}".strip()

            if pdf.stringWidth(test_line) <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word

        if current_line:
            lines.append(current_line)

        return lines

    @staticmethod
    def draw_centered_lines(
        pdf: canvas.Canvas,
        lines: list[str],
        center_x: float,
        start_y: float,
        line_height: float
    ) -> None:
        """Draws multiple lines centered below each other."""
        for index, line in enumerate(lines):
            pdf.drawCentredString(
                center_x,
                start_y - index * line_height,
                line
            )
