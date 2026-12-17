# Lighting

Mostly from Christophe Brejon, *CG Cinematography*, chapters 2, 3, 5, 6, 7, 8 and 8.5. Brejon spent about 20 years lighting stylized animated features.

## Principles (chapter 6)

- **One leading source.** Rim and fill never match the key's intensity. To check, solo each light.
- **Contrast directs the eye.** The focal point has the frame's highest local contrast. Remove accidental tangents (edges that touch).
- **Separate depth layers** by exposure and colour temperature. A darker foreground and a brighter background let negative space read as depth.
- **Vignette with light:** blockers, spots, gobo planes. Then the frame edges fall off naturally, not only by a post-process vignette.
- **Counterchange.** Light against dark, then dark against light, along a subject.
- **Layout before lighting.** Lighting can't rescue a composition that doesn't work.

## Color and light (chapters 2 and 8)

- **One hue per light direction.** Two hues overlapping on the same side of a subject turns muddy.
- Use a complementary split: a warm key, and cool from the opposite side.
- **Cold volume against a warm sun.** Set the volume density first with the beauty lights on. Add volume-only lights only if needed (chapter 7).

## Recipes, as starting values (chapter 7)

- **Warm edge.** Duplicate the key light. Saturate it toward about (1, 0.4, 0.1), drop it 1-2 stops, soften its shadow.
- **Top light.** Soft, about (0.4, 0.7, 1), around half a stop, tilted 50-90°.
- **Falloff.** Physical, quadratic decay only.
  - To get more falloff and depth, move a light closer.
  - A bigger light gives softer shadows; adjust its power when you resize it.
  - Shadows are sharpest at the contact point.

## No ambient (chapters 5 and 8)

- Every fill has a source. There are no "ambient" lights.
- **Daylight test:** with every light on except the sun, the frame should read as an overcast day.

## Character checks (chapter 8.5; ASC on *Wallace & Gromit*)

- No harsh shadows, no flat light, no black areas.
- No multiple shadow directions, and no face split in half.
- The eyes have a highlight unless the character is beaten. It comes from the set or the key light, never from a dedicated "eye light" that breaks the logic. Exception: the stop-motion crews use tiny eye lights near the lens (LEDs inside ping-pong balls, on *Isle of Dogs*). That's acceptable when it reads as the key light's reflection.

## Per shot (chapters 6 and 8)

- Don't reuse a static rig across shots. Move the key per shot to serve the composition.
- Keep the signature element's lighting consistent.

## Stop-motion and miniature practice (Riddett, Oliver)

- Light at puppet scale with small, shaped spots (shutters, gobos), with a single motivated key for sun or moon, plus fill.
- **Practicals.** Warm tungsten that warms as it dims. Candles flicker, programmed to drift slightly.
- **Keep the light neutral** and let the dressing carry the color (the *Fox* and *Isle of Dogs* method).
- Imperfection and a little flicker are part of the look. Don't polish them out.

## Blender / EEVEE notes for this repo

- **AgX view.** Saturated lights desaturate toward white as they brighten. Judge colour on the rendered result, not the light colour swatch.
- **Volumes and soft shadows** are expensive on the 4 GB GPU. Test on low-sample stills first.
- For close-ups use `bokeh_max_size` 32, `shadow_resolution_scale` 0.5, and f/5.6 or higher. Fur close-ups with wide depth of field have crashed the GPU driver.
