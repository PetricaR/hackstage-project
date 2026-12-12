# Gallery

Output from the app, generated end to end from a free-text Romanian brief through
`./start.sh serve` with `USE_STUB_GEMINI=false`. Nothing here was retouched.

| File | Brief | Format |
| --- | --- | --- |
| `carrefour-ro-cartofi-16x9.png` | Cartofi noi românești, sac 5 kg, −21% cu Act For Good, 22–28 iulie 2026, display digital în magazin | 16:9 |
| `carrefour-ro-coacaze-1x1.png` | Coacăze roșii, caserolă 125g, −44% cu Act For Good, 22–28 iulie 2026, social | 1:1 |
| `carrefour-ro-ceafa-iberic-1x1.png` | Ceafă de porc iberic fără os feliată Wau, 100g, 9,25 → 7,99 lei cu Act For Good, social | 1:1 |

Nobody uploaded a packshot for the Iberian pork. The app found one: `packshot_sourcing`
matched the product in Carrefour's own weekly promotions feed at 100% and pulled the
official 1440×1440 asset, which `cutout` then keyed. It is the only one of the three whose
composite pre-flight passed 10/10 with no issues at all — an official packshot on white is
simply better source material than a crop lifted out of a finished ad.

Its brief gave no validity dates and no lowest-price-in-30-days figure, so stages 6b and 7
left those out rather than inventing them; it is not publishable until both arrive. Worth
knowing: the promotions feed already holds them — 22–28 July 2026, and an old price of
**9,29** rather than the 9,25 the brief stated.

All three carry the Romanian retail compliance set their briefs supplied — dual price lockup
with the members' price labelled, unit price, validity dates, and the OUG 34/2022
lowest-price-in-30-days disclosure. Every string on them came from the stage 6b copy deck,
which is stored on the visual and shown in the workspace, so the figures can be checked
against the brief rather than read back off the image.

The products are the real packshots, keyed and composited by Pillow — no part of either
product was generated.

## Known limits in these two

Both seed packshots are crops lifted out of finished Carrefour ads rather than studio
shots, and the app says so on upload (`cutout.inspect`, shown next to the packshot in the
picker):

- The coacăze punnet is cropped through by the offer panel in its source ad, so its base
  reads as a straight cut. No amount of keying recovers a part of the product that was
  never photographed.
- Both are a few hundred pixels on the long edge and go slightly soft against 2K type.

Neither is a pipeline defect; both disappear with a proper packshot on file.

`before-packshot-keying-1x1.png` and `before-packshot-keying-early-1x1.png` predate
`services/cutout.py` and are kept as the before: the product sits in a hard-edged rectangle
of the backdrop it was photographed against, and in the earlier of the two the image model
had also drawn a second, different product underneath it.
