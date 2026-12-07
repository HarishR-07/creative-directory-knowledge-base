# Source catalogue plan

A source entry describes where material may be found; it is not itself verified knowledge. Record source type, canonical URL, publisher/author when known, quality notes, usage restrictions, access method, retrieval and verification dates, and whether permitted automated access is known.

The initial machine-readable catalogue is [`data/seeds/source_catalogue.json`](../data/seeds/source_catalogue.json). Technology records and their current documentation URLs are in [`data/seeds/technology_catalogue.json`](../data/seeds/technology_catalogue.json). A checked documentation URL is not evidence that all technical or licence fields have been researched.

The catalogue includes five external agent-skill repositories with licence, inspected commit SHA, check date, topic tags, and use notes. The database stores these in first-class `license`, `repository_revision`, and `last_verified_date` columns plus `research_metadata`. See [external design intelligence research](EXTERNAL_DESIGN_INTELLIGENCE_RESEARCH.md) for the audit. URL matching keeps reseeding idempotent.

## Initial discovery sources

| Source | URL | Type | Intended use |
|---|---|---|---|
| Awwwards | https://www.awwwards.com/ | Design inspiration gallery | Discovery and manually written observations |
| Land-book | https://land-book.com/ | Design inspiration gallery | Discovery and manually written observations |
| Mobbin | https://mobbin.com/ | Design reference library | Discovery subject to access and use terms |
| Webflow Showcase | https://webflow.com/made-in-webflow | Showcase | Discovery and permitted metadata |
| Behance | https://www.behance.net/ | Portfolio platform | Discovery and original analysis |

## Initial standards and technical documentation

| Source | URL | Type |
|---|---|---|
| W3C WAI / WCAG | https://www.w3.org/WAI/standards-guidelines/wcag/ | Standard and guidance |
| Material Design | https://m3.material.io/ | Official design-system guidance |
| Apple Human Interface Guidelines | https://developer.apple.com/design/human-interface-guidelines/ | Official platform guidance |
| Google Fonts Knowledge | https://fonts.google.com/knowledge | Typography education |
| MDN Web Docs | https://developer.mozilla.org/ | Technical documentation |
| Three.js docs | https://threejs.org/docs/ | Official technical documentation |
| GSAP docs | https://gsap.com/docs/ | Official technical documentation |
| React docs | https://react.dev/ | Official technical documentation |
| Rive docs | https://rive.app/docs/ | Official technical documentation |
| shadcn/ui docs | https://ui.shadcn.com/docs | Official technical documentation |

The remaining technology documentation URLs must be confirmed from official project domains/repositories before catalogue claims are populated. Do not infer licences from a package name or third-party summary.

## Source handling rules

- Verify each URL and record date checked.
- Prefer primary sources for capabilities, compatibility, and licensing; standards bodies for accessibility requirements.
- Inspiration references are not evidence of accessibility, usability, or performance unless separately evaluated.
- Respect terms, copyright, licences, robots restrictions, and API limits. Avoid mass-copying screenshots, articles, or assets.
- Keep original analytical descriptions and only permitted metadata.
