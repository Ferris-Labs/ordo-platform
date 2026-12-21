# Noventis design system

One look for every screen of the Ordo family and its demo company Noventis: the Streamhouse workbench, OrdoPeople (DocStudio), OrdoProof (HR IKS), the login page and ordopeople.com. The files are in `design-system/`; this page is the rule book.

## Files

| File | What it is |
|---|---|
| `design-system/tokens.json` | The source of every colour, type style, spacing step, radius, shadow and layout size, in a light and a dark theme |
| `design-system/tokens.css` | The same values as CSS custom properties and the two `@font-face` rules. Generated: `python3 scripts/design_tokens.py` |
| `design-system/components.css` | 21 components as plain CSS classes with the prefix `nv-`. No script, no build step |
| `design-system/preview.html` | Every component on one page with a light / dark switch. Open it in a browser |
| `design-system/fonts/` | Geist and Geist Mono as variable fonts (SIL Open Font License, `OFL.txt`) |
| `design-system/icons/` | 52 Lucide icons, v0.460.0 (ISC licence, `LICENSE`) |
| `design-system/logos/` | The logo family: OrdoPeople, OrdoProof, Noventis and the platform lockup `ordo` |

## How a repo takes it in

Copy the folder `design-system/` of a released platform version into the repo that needs it and write the version next to it. Do not edit the copy; change it here and release a new version. A change of a token name or a class name is a major change of this repo and is announced one minor version ahead.

```html
<html lang="de" data-theme="light">
<link rel="stylesheet" href="design-system/tokens.css">
<link rel="stylesheet" href="design-system/components.css">
```

`data-theme` is `light` or `dark`, on `<html>` or on any part of the page. Without the attribute the page follows the operating system.

A repo with its own component layer (DocStudio) takes only `tokens.css`, the fonts and the logos, and maps its own names to the tokens.

## Principles

- **Calm.** Neutral surfaces carry the screen. Petrol (`brand`) marks what is active or primary, and nothing else.
- **Lean.** Hairline borders instead of shadows, flat fills instead of gradients, one accent. If a rule or a colour does not help the reader, leave it out.
- **Exact.** Keys, counts and code are set in the mono face. Every status carries a word. Every figure shown is a real one.

## Content

- Write plain, short sentences. Say what happened and what to do next: "The record is not known. Check the personnel number and send the request again."
- Sentence case everywhere: "Open requests", "Save changes". Upper case only in `eyebrow`.
- Buttons are verbs: "Run now", "Release for SAP", "Keep it". Never "OK" or "Submit".
- Address the reader as "you" in English and "Sie" in German. Screens exist in both languages; German runs longer, so do not fix widths to the English text.
- Use a regular hyphen "-", never a long dash. No emoji, no exclamation marks.
- Show keys and counts before names: `HR-002`, `CO01`, `CTR-100234`. Person names appear only where the access policy lets the viewer see them. Never use real personal data in examples.
- Numbers: tabular figures, a unit or a label with every figure, dates as `21.12.2026` in German and `2026-12-21` in tables and code.

## Colour

- **Foundation.** Pages are `bg-canvas`; cards, tables and the rail are `bg-surface`; heads and hover rows `bg-surface-muted`; tracks `bg-surface-sunk`. `bg-inverse` is the anthracite of code blocks, toasts and one highlighted card; it stays dark in both themes.
- **Text.** `fg-default` for copy and headings, `fg-muted` for labels and secondary text, `fg-subtle` for captions and placeholders. On `bg-inverse` use `fg-on-inverse` and `fg-on-inverse-muted`.
- **Petrol.** `brand` for the logo and active marks, `primary-bg` with `primary-fg` for the one primary button of a view, `fg-link` for links, `brand-soft` behind selected rows and the active nav entry. In the dark theme the petrol lightens and its label turns dark (`primary-fg`), so never write white on `primary-bg` by hand.
- **Emphasis.** `emphasis-bg` (orange) is only for the one terminal action of a page region, such as releasing data to SAP.
- **Status.** `success`, `warning`, `danger` and `info` come as `-fg` on their own `-bg`, always with a word and usually an icon. Danger is a rose and success a green that also differ in lightness. Status colours are never series colours.
- **Categories.** `cat-1` blue is the platform, `cat-2` orange OrdoPeople, `cat-3` teal the Streamhouse, `cat-4` violet OrdoProof. They colour marks only (dot, bar, line), in this fixed order, and every mark has a text label. Do not add a fifth.
- **Borders.** `border-default`, `border-strong` and `border-subtle` are decorative hairlines. `border-control` is the visible boundary of buttons and inputs. `border-focus` is the 2px focus outline; inside `bg-inverse` use `petrol-300`.

## Type

- One family: Geist for text and headings (`font-sans`), Geist Mono for code, keys and numeric columns (`font-mono`). Both are variable fonts under the SIL Open Font License.
- App screens: `body-sm` (14px) is the default text, `label` for buttons, field labels and table heads, `title-3` for the page title, `heading` for card titles, `caption` for help text.
- Reading pages: `body` (16px), `display` once per page, `title-1` and `title-2` for sections, `subheading` for leads.
- Weights: 400 for text, 500 for labels, 600 for titles. No italics for emphasis, no underline except links.
- Keep running text within `measure` (65ch).

## Space, shape and depth

- Spacing follows `space-1` to `space-9` (4 to 96px). Inside controls `space-2` and `space-3`; card padding `space-5`; between page blocks `space-6`; marketing sections `space-8`.
- Controls are `control-height` (36px), compact ones `control-height-sm` (28px), marketing buttons `control-height-lg` (44px).
- Radii: `radius-sm` tags and checkboxes, `radius-md` buttons and inputs, `radius-lg` cards, tables and code, `radius-xl` modals. `radius-full` only for dots, avatars and confidence badges.
- Depth comes from borders. `shadow-sm` sits under cards; `shadow-md` only under things that float: modal, drawer, toast, menu.
- Layout: content up to `content-max` (1120px); app screens use the Shell with a `rail-width` (256px) rail.
- No gradients, no background images, no coloured side stripes on cards.

## Motion and states

- Transitions change colour and opacity only, 120 to 220ms with `cubic-bezier(.2,.8,.2,1)`; under reduced motion they are 0ms and the Skeleton stops pulsing.
- Hover darkens the fill one step (`bg-surface-muted`, `primary-bg-hover`); pressed one more (`bg-surface-sunk`, `primary-bg-active`).
- Focus is always the 2px `border-focus` outline with 2px offset. Never remove it.
- Disabled controls are 50% opaque and take no pointer events. Selected rows and entries use `brand-soft`.

## Iconography

- Icons are Lucide (ISC licence): 24px grid, outline, 2px stroke, round caps and joins. `design-system/icons/` holds the 52 the products use today.
- In a page, inline the SVG with `class="nv-icon"` (16px; `nv-icon--lg` is 20px) so it takes the text colour. 
- An icon supports a label; it replaces one only in icon buttons, which then carry `aria-label`.
- Agents always show `bot`. Status uses `circle-check`, `clock`, `triangle-alert`, `circle-x` and `info`.
- Need another icon: take it from Lucide at the same stroke. Do not mix in filled or two-tone sets, and do not use emoji as icons.

## Logo

- One mark for the family: an open hexagon ring, a second ring inside that opens the other way, and a small sign at the upper right. The sign tells the name: a dot for OrdoPeople, a square for OrdoProof, a small cube for Noventis.
- Use the Logo component and the files in `design-system/logos/`: `<name>.svg` on light grounds, `<name>-on-dark.svg` on dark ones, `<name>-mark.svg` where the name stands next to it already, `<name>-favicon.svg` below 20px.
- `ordo.svg` is the platform's lockup, used where no single product is meant, such as the login page.
- The ring is `petrol-600` (`petrol-300` on dark), the sign `petrol-400` (`petrol-100` on dark), the name `fg-default` with the second word in `brand`. Do not recolour, redraw or rotate it.

## Components

Logo, Button, Field, Toggle, Table, Tag, StatTile, ConfidenceBadge, Meter, Card, Callout, Modal, Toast, Shell, Tabs, Stepper, CodeBlock, Diagram, Hero, Avatar, Skeleton. `design-system/preview.html` shows each one with its markup.

## Checked and not checked

`test/test_design_system.py` checks that `tokens.css` matches `tokens.json`, that every text and control colour pair reaches its contrast floor in both themes (4.5:1 for text, 3:1 for control borders, focus rings and marks), and that every icon and logo file is well-formed.

Not checked: Firefox and Safari, keyboard and screen reader use, German text in the components, a phone layout for the Shell rail, and whether the logo is close to a registered trademark.
