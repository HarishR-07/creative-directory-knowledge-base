# M21 knowledge resolution and product readiness

## Knowledge outcome

The local development database contains six pending items and two research-required items. None is approved or eligible for authoritative retrieval. The source records identify public documentation and record inspection metadata. The creation script and [packet history](REMAINING_KNOWLEDGE_REVIEW_PACKET.md) establish the preparation context. Git commit 374492c records the packet, with a commit author, but does not establish original research authorship or personal inspection of the saved wording. The original script's proposed titles differ from current titles. Item origin and rights remain unknown.

| Record | Resolution |
|---|---|
| Headings and labels describe purpose | [SC 2.4.6](https://www.w3.org/TR/WCAG22/#headings-and-labels), standard. Narrowed details to the criterion and its lack of a specified visual style. |
| Convey information without color alone | [SC 1.4.1](https://www.w3.org/TR/WCAG22/#use-of-color), standard. Details cover response and visual-element distinction. Examples of additional cues remain in [Understanding](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html). |
| Check content reflow at narrow widths | [SC 1.4.10](https://www.w3.org/TR/WCAG22/#reflow), standard. Details cover the 256 CSS px height and two-dimensional-layout exception. Testing advice is informative. |
| Support text resizing to 200 percent | [SC 1.4.4](https://www.w3.org/TR/WCAG22/#resize-text), standard. Details cover exceptions and resizing without assistive technology. [Understanding](https://www.w3.org/WAI/WCAG22/Understanding/resize-text.html) discusses controls and testing. |
| Label form controls | [WAI tutorial](https://www.w3.org/WAI/tutorials/forms/labels/), expert recommendation. Explicit association and nesting are supported examples. Retain pending and check actual accessible names. |
| Use heading ranks to reflect structure | [WAI tutorial](https://www.w3.org/WAI/tutorials/page-structure/headings/), expert recommendation. Nesting and fixed-section consistency are informative guidance. Retain pending. |

The four normative detail fields and their citations were narrowed to the normative criteria. Summaries already point to the criteria. No change was made to origin, rights, review status or editorial mappings. All six still need actual provenance and human decisions. The two tutorials' contextual mappings remain unsupported by the direct-fact gate. All six also contain contextual title, category, type and classification paths. W3C cannot establish internal taxonomy choices. Do not relabel them as facts to pass the gate.

[WAI reuse guidance](https://www.w3.org/WAI/about/using-wai-material/) identifies the [W3C Document License](https://www.w3.org/copyright/document-license-2023/) as the usual license unless otherwise noted. Copies require source URL, copyright and status where present. Modification and derivative publication are limited, with separate terms for code and explicitly licensed material. Check intended use and page notices, preserve attribution and avoid implied endorsement. Public access alone does not establish unrestricted reuse. Rights remain unknown and the retrieval gate excludes these items.

## Verification workflow

Use automated checks for URL and locator structure, source identity, schema, mapped claim coverage and criterion comparisons. Treat machine comparisons and license detection as proposed findings with links and timestamps. They cannot establish human inspection, authorship, legal permission or semantic correctness in every context.

Present changed passages and exceptions for targeted human review. The reviewer establishes actual research provenance, checks rights for the intended use, and independently confirms source inspected, claim supported, classification appropriate and limitations accurate when true. Bind the decision to the reviewed content. A separately reviewed policy design is needed to distinguish internal editorial metadata from externally evidenced assertions while keeping substantive claims, rights and approval enforcement strict. Keep unresolved material excluded.

## Product path

The existing authenticated [creative-intelligence page](/creative-intelligence) accepts a brief and calls the integrated experience endpoint. It displays motion, interaction, spatial and composition decisions, links to visual and typography previews, and shows evidence or missing selections. The dashboard remains an admin workspace. The [prior practical test](../product-validation/CREATIVE_DIRECTORY_FIRST_PRACTICAL_TEST.md) found generic draft choices and no approved integrated selections.

The legacy directions and blueprint APIs already provide direction selection and a versioned JSON blueprint. The preview page does not connect them into a complete customer journey. Legacy design-system choices include brief-derived heuristics and provisional defaults. Evidence links and approved selections require eligible records, and this development database has no approved knowledge items. Typography, layout, color and motion therefore lack a genuine approved corpus here.

For a testable MVP, extend the existing brief page with direction selection, submit the selected direction and brief to the existing blueprint endpoint, then present and export the versioned result. Clearly label provisional choices and missing evidence. Connect integrated visual and typography selections only through their existing authenticated contracts. Add a small genuinely reviewed sector corpus after resolving the policy representation. Pilot architecture, SaaS and hospitality briefs with designers using real authorized assets, rendered responsive layouts, interaction states and accessibility checks. Compare specificity and traceability against the provisional baseline.

## Verification and limits

The focused detail-repair tests passed and the full backend suite passed 286 tests. SQLite integrity returned ok. A before/after logical comparison of all tables matched only the intended four item details and their source-envelope mappings. The local database is ignored by Git, so the repair script is included for reproducibility. No human approval or attestation was performed. The product flow assessment is from code and prior practical results, with no new browser or designer acceptance test.
