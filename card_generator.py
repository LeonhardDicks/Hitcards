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
    """Lays out a list of Songs into a print-ready, duplex PDF card deck.

    Each page holds CARDS_PER_PAGE cards in a COLUMNS x ROWS grid. Every front
    page (song info) is immediately followed by a matching back page (QR code)
    for the same batch of songs, so the two can be printed double-sided.
    """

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
        """Validates configuration and precomputes the fixed per-card size for an A4 page.

        Raises ValueError immediately if duplex_mode is unrecognized, or if no
        reveal_base_url is available - both would otherwise only fail much
        later (or silently produce broken QR codes), so they're checked upfront.
        """
        self.output_path = output_path

        #Step 1: validate the duplex mode against the known set of options
        if duplex_mode not in self.DUPLEX_MODES:
            raise ValueError(f"duplex_mode must be one of {self.DUPLEX_MODES}")
        self.duplex_mode = duplex_mode

        #Step 2: resolve the reveal service's URL - explicit argument wins, then
        #.env, but never a hardcoded/guessed fallback, since a wrong URL would
        #silently print QR codes that lead nowhere
        self.reveal_base_url = reveal_base_url or os.getenv("REVEAL_BASE_URL")
        if not self.reveal_base_url:
            raise ValueError(
                "REVEAL_BASE_URL is not set. Pass reveal_base_url or set it in .env "
                "to the deployed reveal service's URL."
            )

        #Step 3: precompute the size of a single card, so it only needs to be
        #done once instead of on every draw call. Width/height account for the
        #outer margin and the gaps between cards, split evenly across the grid.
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
        """Writes the full deck to disk: one front+back page pair per CARDS_PER_PAGE songs."""
        pdf = canvas.Canvas(self.output_path, pagesize=A4)

        #Walk through the songs in page-sized batches, drawing a front page and
        #its matching back page for each batch before moving to the next one
        for page_start in range(0, len(songs), self.CARDS_PER_PAGE):
            page_songs = songs[page_start:page_start + self.CARDS_PER_PAGE]

            self.draw_front_page(pdf, page_songs)
            pdf.showPage()

            self.draw_back_page(pdf, page_songs)
            pdf.showPage()

        pdf.save()

    def draw_front_page(self, pdf: canvas.Canvas, songs: list[Song]) -> None:
        """Draws one page of card fronts (artist/date/title), one song per grid slot in order."""
        for index, song in enumerate(songs):
            x, y = self.get_card_position(index)
            self.draw_card_border(pdf, x, y)
            self.draw_front_card(pdf, song, x, y)

    def draw_back_page(self, pdf: canvas.Canvas, songs: list[Song]) -> None:
        """Draws the matching page of card backs (QR codes).

        Placing each song's QR in whichever grid slot will physically end up
        behind that same song's front card after duplex printing (see
        duplex_mode / mirrored_index) - not necessarily the same slot index
        the song used on the front page.
        """
        for index in range(len(songs)):
            x, y = self.get_card_position(index)
            self.draw_card_border(pdf, x, y)

            #Look up which song actually belongs in this slot once duplex-mirrored,
            #and skip drawing a QR if that maps outside the songs on this (possibly
            #partial, e.g. the last) page - there's simply no song for that slot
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
        #Step 1: decompose the flat slot index into its (row, column) in the grid
        row, col = divmod(index, self.COLUMNS)

        #Step 2: mirror whichever axis the chosen duplex mode requires
        if self.duplex_mode == self.DUPLEX_LONG_EDGE:
            col = self.COLUMNS - 1 - col
        elif self.duplex_mode == self.DUPLEX_SHORT_EDGE:
            row = self.ROWS - 1 - row

        #Step 3: flatten back into a single index to look the song up by
        return row * self.COLUMNS + col

    def get_card_position(self, index: int) -> tuple[float, float]:
        """Returns the (x, y) origin of the card at this grid slot, in PDF page coordinates.

        Index counts left-to-right, then top-to-bottom (row-major order), e.g.
        0 is top-left, COLUMNS-1 is top-right, COLUMNS is the start of row 2.
        """
        column = index % self.COLUMNS
        row = index // self.COLUMNS

        #x grows with each column, accounting for the margin and the gaps already passed
        x = self.MARGIN + column * (self.card_width + self.GAP)
        #y counts down from the top of the page (PDF y-axis grows upward), since
        #row 0 must be the topmost row rather than the bottommost
        y = (
            self.PAGE_HEIGHT
            - self.MARGIN
            - (row + 1) * self.card_height
            - row * self.GAP
        )

        return x, y

    def draw_card_border(self, pdf: canvas.Canvas, x: float, y: float) -> None:
        """Draws the cutting-guide rectangle for one card at position (x, y)."""
        pdf.setLineWidth(0.5)
        pdf.rect(x, y, self.card_width, self.card_height)

    def draw_front_card(
        self,
        pdf: canvas.Canvas,
        song: Song,
        x: float,
        y: float
    ) -> None:
        """Draws one card's front: artist(s) above, release date in the middle, title below."""
        center_x = x + self.card_width / 2
        #Leave room on both sides so wrapped text never touches the card border
        text_width = self.card_width - self.TEXT_MARGIN

        #Artist line(s), positioned near the top of the card
        pdf.setFont("Helvetica", self.ARTIST_FONT_SIZE)
        artist_lines = self.wrap_text(pdf, song.artists, text_width)
        self.draw_centered_lines(
            pdf,
            artist_lines,
            center_x,
            y + self.card_height * self.ARTIST_Y_RATIO,
            self.ARTIST_LINE_HEIGHT
        )

        #Release date, large and bold, roughly centered
        pdf.setFont("Helvetica-Bold", self.DATE_FONT_SIZE)
        pdf.drawCentredString(
            center_x,
            y + self.card_height * self.DATE_Y_RATIO,
            song.release_date
        )

        #Title line(s), positioned near the bottom of the card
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
        """Draws one card's back: a single centered QR code linking to the reveal service."""
        #Size the QR square relative to whichever card dimension is smaller, so
        #it always fits regardless of the card's aspect ratio, then center it
        qr_size = min(self.card_width, self.card_height) * 0.78
        qr_x = x + (self.card_width - qr_size) / 2
        qr_y = y + (self.card_height - qr_size) / 2

        reveal_url = f"{self.reveal_base_url}/reveal/{song.card_id}"
        qr_image = self.create_qr_image(reveal_url)
        pdf.drawImage(qr_image, qr_x, qr_y, qr_size, qr_size)

    @staticmethod
    def create_qr_image(url: str) -> ImageReader:
        """Renders a URL as a QR code PNG, wrapped for direct use with reportlab's drawImage."""
        #Step 1: build the QR code itself (version=None lets the library pick the
        #smallest size that fits the data)
        qr = qrcode.QRCode(
            version=None,
            box_size=10,
            border=2
        )
        qr.add_data(url)
        qr.make(fit=True)

        #Step 2: render it to an in-memory PNG rather than a temp file on disk
        image = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        buffer.seek(0)

        #Step 3: wrap it in the type reportlab's drawImage expects
        return ImageReader(buffer)

    @staticmethod
    def wrap_text(pdf: canvas.Canvas, text: str, max_width: float) -> list[str]:
        """Greedily wraps text into lines that fit max_width, using the canvas's current font.

        Must be called after pdf.setFont(...), since it measures string width
        with whatever font is currently active on the canvas.
        """
        words = text.split()
        lines = []
        current_line = ""

        for word in words:
            #Try adding the next word to the current line
            test_line = f"{current_line} {word}".strip()

            if pdf.stringWidth(test_line) <= max_width:
                #Still fits - keep building this line
                current_line = test_line
            else:
                #Doesn't fit - commit the current line as-is and start a new one with this word
                if current_line:
                    lines.append(current_line)
                current_line = word

        #Don't forget the last line being built when the loop ends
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
        """Draws each line of already-wrapped text centered horizontally, stacked downward from start_y."""
        for index, line in enumerate(lines):
            pdf.drawCentredString(
                center_x,
                start_y - index * line_height,
                line
            )
