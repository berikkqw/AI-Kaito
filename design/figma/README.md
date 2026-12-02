# Do AI · Silver — Figma design

Canonical editable design: https://www.figma.com/design/Zs7TYo2kwz6WHUtYUii31L

Prototype entry: https://www.figma.com/proto/Zs7TYo2kwz6WHUtYUii31L?node-id=4-181&starting-point-node-id=4%3A181

## Delivered

- 44 native product frames, 640 × 640 presentation viewports.
- Three pages: Design system, Product screens, Motion.
- 223 navigation/interaction connections and three flow starting points.
- Camera dock at actual 84 × 36 and 252 × 48 sizes; light silver surfaces.
- Chat, attachments, voice, vision consent/preview/loading/result, planner, memory, reminders, history, settings, approvals and system states.
- 13 reusable base components, including a five-variant avatar family; 185 component instances in product screens.
- 14 semantic colour variables linked to 14 primitives; shared text styles.
- Native text, vector icons and geometry; no flattened screen images in the Figma deliverable.
- Idle/blink prototype cycle was successfully connected (3.8 s idle, 0.14 s blink).
- Speaking expression is included as an editable static state. An additional mouth-cycle prototype was attempted but not saved; the Figma Starter MCP limit prevented finishing it. Live audio lip-sync remains application behavior.

## Verification

Native Figma screenshots reviewed: design system, menu, chat reply, listening voice, vision preview, planner, local AI settings, appearance settings. Product screens have no text extending outside parent bounds. The one menu footer text-box intersection was corrected and visually rechecked. The Motion page was created successfully, but its final Figma screenshot was blocked by the Starter MCP call limit.

Noto Sans is an explicit Figma design font choice because Segoe UI was unavailable in the connected rendering environment. The Windows application still uses Segoe UI; application code was not changed by this task.

## Local backup

`DoAI-Figma/index.html` is an offline preview of the initial visual specification, with clickable example flows. `DoAI-Figma/screens/` contains 46 SVG boards (44 product screens, foundations, motion), and `design.json` contains the editable source scene. Native Figma is the authoritative final design; its reusable components, typography, and verified refinements may differ slightly from the initial local preview. These files are not a native `.fig` export.

`STATE-complete.json` records the file, session, pages, component IDs and screen IDs. `build_design.py` rebuilds the local preview; `figma_runtime.js` contains the native scene renderer used during creation.

Sample content is fictional. Prototype actions demonstrate navigation, not live AI, microphone access, screen capture, filesystem changes, or settings persistence.

Reference: https://developers.figma.com/docs/plugins/
