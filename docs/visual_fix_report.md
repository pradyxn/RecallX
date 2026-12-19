> **Archived historical report:** This report documents the earlier \`fix/visual-polish\` branch and its scope at that time. It is retained for historical context and is not a current acceptance report for \`main\`. For the current screenshot procedure, see [Frontend guide](frontend.md#visual-capture-and-responsive-audit); for automated checks, see [Testing](testing.md).

> **Archived historical report:** This report documents the earlier \`fix/visual-polish\` branch and its scope at that time. It is retained for historical context and is not a current acceptance report for \`main\`. For the current screenshot procedure, see [Frontend guide](frontend.md#visual-capture-and-responsive-audit); for automated checks, see [Testing](testing.md).

# RecallX visual repair report

## Status

This report records code changes on `fix/visual-polish`. The supplied screenshots show the defects in the starting branch. **No after screenshots have been captured or reviewed in the remote editing environment**, so screenshot-based acceptance criteria remain unverified.

## Changes

| Item | Repair applied | Verification status |
|---|---|---|
| 1. Primary button contrast | Set primary Streamlit buttons to a pale surface with dark `#03140a` text; landing primary anchors receive the same dark text. | CSS/source inspection only; interactive state contrast sampling still required. |
| 2. Navigation overlap | Added bottom padding to the main frame and changed the dock to a more opaque glass layer. | Source inspection only; end-of-page capture still required. |
| 3. One navigation system | Removed the landing page's second nav and replaced dock glyphs with inline SVG line icons. | Source inspection only; keyboard, active state and navigation transitions still require browser review. |
| 4. Rounded frame and landing | Removed legacy product-preview mock UI and replaced it with a real three-column product moment; landing content stays transparent within Streamlit's frame. | Source inspection only; full-page frame enclosure must be visually checked. |
| 5. Single scroll | Removed explicit inner scrolling from `stMain`; made the document the scroll surface. | Source inspection only; browser scrollbar count must be checked on each page. |
| 6. GPU particle system | Improved singleton lifecycle handling and route-aware shape changes for the existing Three.js runtime. Legacy landing ring/disc canvases were removed. | Partial. No scroll-driven multi-buffer morph, stage-linked ring state or performance/memory profiling evidence. |
| 7. Workspace persistence | Added `workspace` state seeding from the `company` query parameter and query-param updates on selection. Workspace selector is not rendered on landing. | Source inspection only; switching/reload tests still required. |
| 8. Work-first pages | Reduced internal page hero sizing and removed the eyebrow label. | Source inspection only; actual first-fold visibility must be checked at 1440x900. |
| 9. Status chip | Replaced cryptic configured-state label with plain Live / Mock data labels and readable details in a popover. | Source inspection only; live / unavailable service scenarios need browser checks. |
| 10. Heading anchor | Added CSS to hide Streamlit heading anchor controls. | Source inspection only. |
| 11. Typography and tokens | Removed Oxanium as the interface font; Inter and IBM Plex Mono remain the display/body and technical fonts. | Partial. Audit all remaining hard-coded colour values and measured contrast. |
| 12. Landing content | Added product moment, principles block, compact closing CTA and footer; removed the fake skeleton dashboard. | Source inspection only. |
| 13. Copy | Updated closing actions to descriptive verbs. | Partial. Remaining labels across all pages need a copy audit. |
| 14. Micro-interactions | Preserved reduced-motion CSS and focus-visible treatment; added consistent responsive dock hit areas. | Partial. The complete interaction-state matrix remains to be exercised. |
| 15. Custom cursor | Not implemented. | Not done; deliberately deferred until accessibility and pointer behavior can be validated in a browser. |

## Browser capture procedure

Install dependencies:

```powershell
python -m pip install -r requirements.txt
python -m playwright install chromium
```

Stop any running RecallX processes, then run:

```powershell
python scripts/screenshot_pages.py
```

The runner starts FastAPI and Streamlit in mock mode and writes full-page and viewport screenshots for all five routes at 1920x1080, 1440x900, 1024x768 and 390x844 under `docs/screens/after/`. It also writes `browser-audit.json` and exits non-zero on browser console errors.

Review every captured image. In particular inspect form controls, tables, expanders, metrics, toasts, empty/error states, bottom-of-page nav clearance, frame boundaries, and mobile horizontal overflow. A successful capture run is not itself proof of AA contrast, low idle CPU, or no memory growth.

## Known trade-offs and remaining work

- The app is Streamlit-rendered; fully native animated nav state and route transitions are constrained by Streamlit's rerun lifecycle.
- The current particle runtime is a persistent ambient Three.js field with page-aware target layouts, not the full scroll-progress morph system in the design brief.
- Screenshot captures and browser console evidence must be generated on a machine that can run the local app. No screenshot is described as reviewed until it is actually opened and inspected.
- CPU usage, three-minute memory stability, axe-core contrast results and all button states remain unmeasured.
