# Knowledge taxonomy

## Evidence classification (Milestone 7)

Every new reviewed knowledge record should be assigned one explicit evidence class: `standard_or_regulation`, `technical_fact`, `research_finding`, `design_pattern`, `case_observation`, `expert_recommendation`, or `hypothesis`. These describe the kind of support, not a quality score. Hypotheses are ideas and cannot be retrieved as factual evidence; recommendations remain attributed opinions; observations are scoped to the examined example. Older rows remain unclassified until a human reviews them. See `KNOWLEDGE_QUALITY_AND_EVIDENCE.md` for approval gates and review criteria.

## Domains

1. Colour: fundamentals, relationships/harmony, semantic roles, themes, contrast, cultural context.
2. Typography: classifications, families/weights, pairings, hierarchy, responsive scales, readability, licensing.
3. Layout and structure: page types, sections, navigation, grids, responsive behavior.
4. UX and accessibility: information architecture, journeys, usability, interaction, forms, keyboard/screen-reader support, standards.
5. Brand and visual identity: positioning, personality, narrative, art direction, photography, illustration, differentiation.
6. Industry profiles: luxury/jewellery, fashion/apparel, beauty/skincare, food/restaurants, technology/SaaS, healthcare, education, finance/fintech, real estate, travel/hospitality.
7. Motion, animation, 3D, and graphics: patterns, implementation guidance, constraints, reduced motion, performance alternatives.
8. Implementation technologies: 20 supplied tools and sourced comparisons.
9. Design references: curated examples and original observations.

## Knowledge types

- `standard`: normative standard or specification.
- `official_guidance`: recommendation published by an authoritative organization.
- `verified_fact`: sourced factual/technical claim.
- `design_principle`: actionable guidance with applicability and limitations.
- `observation`: analysis of a particular reference, not a universal rule.
- `hypothesis`: contextual design proposition requiring validation.
- `ai_draft`: machine-assisted draft that requires review.
- `catalogue_record`: source or technology identity/metadata.

## Review statuses

`draft`, `pending_review`, `approved`, `rejected`, `archived`. AI output defaults to `pending_review`. An approved record must retain source attribution, confidence, review history, and limitations where applicable.

## Context dimensions

Use tags/relationships for industry, audience, brand characteristics, device/context, content type, technology, accessibility impact, performance impact, and implementation effort. Do not encode contextual associations as universal rules.

## Initial technology groups

- 3D and web graphics: Three.js, Spline, React Three Fiber, WebGL, Shaders, OGL, Babylon.js.
- Animation and motion: GSAP, Rive, Motion, Lenis, Lottie, Theatre.js, Anime.js.
- UI component libraries: React Bits, Aceternity UI, Magic UI, shadcn/ui.
- Creative coding and graphics: PixiJS, p5.js.

## Expansion process

1. Register source and permitted-use notes.
2. Create a draft with a precise claim, type, context, and citation.
3. Verify against primary documentation or the applicable standard.
4. Record exceptions, scope, dates, and confidence.
5. Review for duplicates/conflicts and resolve with explicit relationships.
6. Human reviewer approves or sends back for revision.
7. Embed only approved relevant content; keep model/version metadata.

## Seed files

The initial catalogue fixtures live in `data/seeds/`. Technology documentation URLs were opened and checked on 2026-12-06; this verifies the URL destination only, not every capability, compatibility statement, or licence. Technology records therefore remain `pending_research`. Industry profiles contain only owner-supplied names/slugs and are `pending_research`. The ten knowledge starters are research topics, not asserted findings, and remain pending review.
