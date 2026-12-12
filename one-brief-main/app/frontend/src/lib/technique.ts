/**
 * What a composition may inherit from a matched reference — the display half of
 * `services/matching.py`.
 *
 * Split into what makes a visual recognisably this brand's (reproduce it) and what makes it
 * this campaign's (write it fresh). The second group is off by default: a composition that
 * takes the background, the staging, the headline shape and the copy density from a past
 * visual as well is that visual again with new numbers in it. Keep in step with
 * `matching.DEFAULT_ELEMENTS`.
 */

export interface TechniqueElement {
  key: string
  label: string
  hint: string
  /** Inherited unless the marketer turns it off. */
  standard: boolean
}

export const TECHNIQUE_ELEMENTS: TechniqueElement[] = [
  {
    key: 'layout_archetype',
    label: 'Frame structure',
    hint: 'How the frame divides into header, headline, product and offer panel',
    standard: true,
  },
  {
    key: 'colour_role_distribution',
    label: 'Colour roles',
    hint: 'Which colour does the ground, the panel, the callout',
    standard: true,
  },
  {
    key: 'typographic_treatment',
    label: 'Type system',
    hint: 'Weights, scale contrast, casing, alignment',
    standard: true,
  },
  {
    key: 'price_lockup',
    label: 'Price lockup',
    hint: 'Full and member price, strike-through, decimals, currency',
    standard: true,
  },
  {
    key: 'discount_badge_handling',
    label: 'Discount badge',
    hint: 'Shape, position and scale of the discount figure',
    standard: true,
  },
  {
    key: 'date_and_legal',
    label: 'Dates & legal',
    hint: 'Where validity and the price disclosure sit, and at what size',
    standard: true,
  },
  {
    key: 'footer_treatment',
    label: 'Footer',
    hint: 'Bottom banner height, logo and URL alignment',
    standard: true,
  },
  {
    key: 'background_treatment',
    label: 'Background',
    hint: 'Off by default — the ground is composed for this campaign',
    standard: false,
  },
  {
    key: 'product_placement',
    label: 'Product staging',
    hint: 'Off by default — this product is staged and lit for itself',
    standard: false,
  },
  {
    key: 'headline_treatment',
    label: 'Headline shape',
    hint: 'Off by default — line breaks and emphasis are set for this headline',
    standard: false,
  },
  {
    key: 'visual_hierarchy',
    label: 'Visual hierarchy',
    hint: 'The order the eye is led through the frame',
    standard: false,
  },
  {
    key: 'copy_density',
    label: 'Copy density',
    hint: 'How much text the frame carries overall',
    standard: false,
  },
]

export const DEFAULT_ELEMENTS = TECHNIQUE_ELEMENTS.filter((e) => e.standard).map((e) => e.key)

export function elementLabel(key: string) {
  return TECHNIQUE_ELEMENTS.find((e) => e.key === key)?.label ?? key.replace(/_/g, ' ')
}
