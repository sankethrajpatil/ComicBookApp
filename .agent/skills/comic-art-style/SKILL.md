---
name: comic-art-style
description: Canonical art direction, color-script rules, and multimodal reference rules for ComicBookApp so all character sheets, world concept art, and comic panels share the exact modern DC (Dan Mora) + Nivedita.png clean-line cel-shaded graphic novel style.
---

# ComicBookApp Canonical Art Style Skill

Always enforce this visual specification when generating **any** image in ComicBookApp:

## 1. Linework & Rendering (Match `char_nivedita.png` + `style_reference.jpg`)
- **Linework**: Crisp, clean, confident modern comic ink lines (Dan Mora *World's Finest* / modern DC graphic novel style). **NO** heavy vintage crosshatching, woodcut etching, or muddy sketch textures.
- **Shading & Color**: Smooth, vibrant cel-shading combined with soft painterly atmospheric gradients and rim lighting.
- **Detail Level**: High-detail cinematic background architecture & foliage, clean facial likenesses, expressive eyes.

## 2. Spider-Verse Emotional Color Script
Background colors and lighting shift dynamically with the emotional beat:
- **Happy / Hopeful / Serene**: Warm coral-gold sunlight, glowing amber sky, bright emerald leaves, blooming flowers.
- **Romantic / Spiritual**: Warm saffron-peach sunset, luminous golden lotus glow, soft bokeh petals.
- **Tense / Anxious / Scary**: Gradually darkening forest silhouettes, deep midnight blue, stark cyan-teal and black ink shadows.

## 3. Multimodal Reference Discipline
- Always include `data/world/style_reference.jpg` when rendering panels or world art.
- For characters, pass the canonical character sheet (`char_nivedita.png`, `char_pratik.png`) + original reference photo (`Pratik and Nivedita.jpeg` for height ratio: Nivedita reaches Pratik's shoulder/chin) and never pass an outdated generated sheet when regenerating.
- Never render text boxes, labels, or speech bubbles inside generated images unless explicitly requested.
