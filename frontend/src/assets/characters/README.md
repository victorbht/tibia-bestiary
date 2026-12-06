# Character card portraits

Original artwork generated for Tibia Tracker with OpenAI image generation on 2026-12-05. These are illustrative vocation avatars, not the character's equipped outfit or official Tibia sprites.

Source: vocation-portraits.png, 2172 × 724 pixels; five equal portrait cells in this order: Knight, Paladin, Sorcerer, Druid, Monk. The SVG viewBox selects a cell without rewriting the original artwork. Promotion is applied separately in code.

Prompt: a horizontal atlas of five equally sized centered hero portraits, no text, numbers or logos, detailed retro MMORPG pixel art. Knight: silver steel plate, helmet, crimson cape, sword and shield. Paladin: golden brown armor, green cloak, bow. Sorcerer: purple robes, glowing arcane staff. Druid: emerald robes, branch staff, ice magic. Monk: amber and jade vestments, wrapped fists. Distinct dark backgrounds, consistent lighting, no crowns or frames.

Built-in image generation was used. Portraits are embedded in the lazy-loaded card so downloaded PNGs need no external artwork service.

## Gender-specific avatars

`vocation-gender-portraits.png`: new non-destructive atlas generated on 2026-12-06 using the built-in OpenAI image generator and the original atlas as a visual reference. 1536 × 1024, five columns × two rows. Columns: Knight, Paladin, Sorcerer, Druid, Monk. Top row masculine, bottom row feminine. No character's actual outfit is inferred.

Prompt: preserve the reference's crisp retro MMORPG pixel-art style, colors and practical vocation equipment; create ten centered adult hero portraits in an exact equal 5-by-2 grid, men in the top row and women in the bottom row, without text, crowns, frames or sexualized armor. Steel/crimson knight with sword and shield; golden/green paladin with bow; violet sorcerer with arcane staff; emerald/ice druid with branch staff; amber/jade monk with wrapped fists.

When gender or vocation is not informed, the UI uses the vocation symbol rather than selecting a gender by assumption. Promotion remains an independent overlay.
