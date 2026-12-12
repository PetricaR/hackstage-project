# Brand fonts

The offer block — the red panel with the price lockup, the loyalty badge and the small
print — is typeset by the app rather than drawn by the image model (see
`services/offer_block.py` for why). That needs real font files.

Drop the Carrefour faces here as **TTF or OTF**. `woff`/`woff2` will not work: Pillow cannot
read them, and they are the only formats bundled with the frontend.

Expected filenames, all overridable in `.env`:

| Setting | Default filename | Used for |
|---|---|---|
| `BRAND_FONT_DISPLAY` | `Archivo-Black.ttf` | the price integers and the discount figure |
| `BRAND_FONT_BOLD` | `Archivo-Bold.ttf` | labels, product name, badge wording, footer |
| `BRAND_FONT_REGULAR` | `Archivo-Regular.ttf` | validity dates, unit price, legal line |

Anything missing falls back to a system face. The block still renders and the campaign still
ships — but the one element this exists to make consistent will be set in the wrong
typeface, so it is worth checking. `offer_block.brand_font_available()` reports which of the
two you are getting.
