"""Generates synthetic 'scanned' contract images used as test fixtures.

These are not real legal documents - they are rendered PNGs (text on a white
page, like a scan) so the pipeline can be exercised end-to-end without real
client data. Run once with:

    python data/generate_test_contracts.py
"""
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUTPUT_DIR = Path(__file__).parent / "test_contracts"
PAGE_SIZE = (1240, 1754)  # ~A4 at 150 DPI
MARGIN = 90
FONT_PATH = "C:/Windows/Fonts/arial.ttf"
FONT_BOLD_PATH = "C:/Windows/Fonts/arialbd.ttf"
BODY_SIZE = 22
TITLE_SIZE = 30


def render_contract(title: str, body: str, out_path: Path) -> None:
    img = Image.new("RGB", PAGE_SIZE, color="white")
    draw = ImageDraw.Draw(img)
    title_font = ImageFont.truetype(FONT_BOLD_PATH, TITLE_SIZE)
    body_font = ImageFont.truetype(FONT_PATH, BODY_SIZE)

    y = MARGIN
    draw.text((MARGIN, y), title, font=title_font, fill="black")
    y += TITLE_SIZE + 30

    wrapper = textwrap.TextWrapper(width=95)
    for paragraph in body.strip("\n").split("\n"):
        if not paragraph.strip():
            y += 16
            continue
        for line in wrapper.wrap(paragraph):
            draw.text((MARGIN, y), line, font=body_font, fill="black")
            y += BODY_SIZE + 10
        y += 10

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    print(f"wrote {out_path}")


PAIR_A_ORIGINAL = """
SOFTWARE LICENSE AGREEMENT

This Software License Agreement ("Agreement") is entered into by and between LegalMove Technologies Inc. ("Licensor") and Acme Corp ("Licensee").

SECTION 1. PARTIES
Licensor: LegalMove Technologies Inc., a Delaware corporation.
Licensee: Acme Corp, a New York corporation.

SECTION 2. LICENSE GRANT
Licensor grants Licensee a non-exclusive, non-transferable license to use the Software solely for Licensee's internal business operations.

SECTION 3. FEES
Licensee shall pay Licensor a monthly license fee of $5,000, due within thirty (30) days of the invoice date.

SECTION 4. TERM
This Agreement shall remain in effect for an initial term of twelve (12) months from the Effective Date.

SECTION 5. TERMINATION
Either party may terminate this Agreement for convenience upon ninety (90) days' written notice to the other party.
"""

PAIR_A_AMENDMENT = """
AMENDMENT NO. 1 TO SOFTWARE LICENSE AGREEMENT

This Amendment No. 1 ("Amendment") modifies the Software License Agreement between LegalMove Technologies Inc. ("Licensor") and Acme Corp ("Licensee"), as follows.

SECTION 1. PARTIES
Licensor: LegalMove Technologies Inc., a Delaware corporation.
Licensee: Acme Corp, a New York corporation.

SECTION 2. LICENSE GRANT
Licensor grants Licensee a non-exclusive, non-transferable license to use the Software solely for Licensee's internal business operations.

SECTION 3. FEES
Licensee shall pay Licensor a monthly license fee of $7,500, due within fifteen (15) days of the invoice date. Late payments shall accrue interest at 1.5% per month.

SECTION 4. TERM
This Agreement shall remain in effect for an initial term of twelve (12) months from the Effective Date.

SECTION 5. TERMINATION
Either party may terminate this Agreement for convenience upon thirty (30) days' written notice to the other party.

SECTION 6. DATA PROCESSING
Licensor shall process Licensee's data solely as necessary to provide the Software, and shall implement industry-standard technical and organizational security measures.
"""

PAIR_B_ORIGINAL = """
MASTER SERVICE AGREEMENT

This Master Service Agreement ("Agreement") is entered into by and between LegalMove Technologies Inc. ("Provider") and Beta Industries LLC ("Client").

SECTION 1. SCOPE OF SERVICES
Provider shall perform the professional services described in each Statement of Work executed under this Agreement.

SECTION 2. CONFIDENTIALITY
Each party agrees to keep confidential all non-public information disclosed by the other party for a period of two (2) years following disclosure.

SECTION 3. LIABILITY
Neither party's aggregate liability under this Agreement shall exceed the total fees paid in the twelve (12) months preceding the claim.

SECTION 4. PAYMENT
Client shall pay all undisputed invoices within forty-five (45) days of receipt.

SECTION 5. GOVERNING LAW
This Agreement shall be governed by the laws of the State of New York.
"""

PAIR_B_AMENDMENT = """
AMENDMENT NO. 1 TO MASTER SERVICE AGREEMENT

This Amendment No. 1 ("Amendment") modifies the Master Service Agreement between LegalMove Technologies Inc. ("Provider") and Beta Industries LLC ("Client"), as follows.

SECTION 1. SCOPE OF SERVICES
Provider shall perform the professional services described in each Statement of Work executed under this Agreement.

SECTION 2. CONFIDENTIALITY
Each party agrees to keep confidential all non-public information disclosed by the other party for a period of five (5) years following disclosure.

SECTION 3. LIABILITY
Neither party's aggregate liability under this Agreement shall exceed two (2) times the total fees paid in the twelve (12) months preceding the claim, except in cases of gross negligence or willful misconduct.

SECTION 4. PAYMENT
Client shall pay all undisputed invoices within forty-five (45) days of receipt.

SECTION 5. GOVERNING LAW
This Agreement shall be governed by the laws of the State of Delaware.
"""


def main() -> None:
    render_contract(
        "Software License Agreement - Original",
        PAIR_A_ORIGINAL,
        OUTPUT_DIR / "pair_a_software_license_original.png",
    )
    render_contract(
        "Software License Agreement - Amendment No. 1",
        PAIR_A_AMENDMENT,
        OUTPUT_DIR / "pair_a_software_license_amendment.png",
    )
    render_contract(
        "Master Service Agreement - Original",
        PAIR_B_ORIGINAL,
        OUTPUT_DIR / "pair_b_msa_original.png",
    )
    render_contract(
        "Master Service Agreement - Amendment No. 1",
        PAIR_B_AMENDMENT,
        OUTPUT_DIR / "pair_b_msa_amendment.png",
    )


if __name__ == "__main__":
    main()
