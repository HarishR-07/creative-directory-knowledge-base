# Remaining knowledge review packet

Six records with `pending_review` were inspected in the development database using a read-only connection. Two records were already in `research_required` and were excluded, including Text Spacing and Contrast. No approved records were included.

The source pages were accessible during preparation. The W3C Understanding pages and tutorials are informative. The normative criteria are in [WCAG 2.2](https://www.w3.org/TR/WCAG22/). The [W3C document license](https://www.w3.org/copyright/document-license-2023/) has conditions and does not establish unrestricted reuse. Rights and human provenance remain unknown. No endorsement is implied.

Each JSON block is the provenance and rights envelope for the evidence editor. Proposed title, category, summary, details and classification are listed separately because the current evidence editor does not edit all content fields. The claim paths for proposed details assume that content is first saved through an authorized content editing process. Metadata labels are editorial judgments and are marked contextual. This prevents them from being presented as source facts. The shared eligibility policy will require a human to resolve those mappings and rights before approval.

## Describe heading purpose

- Record ID `0624755f-ef8e-4bef-a924-aba7a7ea6754`
- Original classification `expert_recommendation`; category `layout`; details empty.
- Proposed title **Headings and labels describe purpose**, category `accessibility`, classification `standard_or_regulation`.
- Source [Success Criterion 2.4.6](https://www.w3.org/WAI/WCAG22/Understanding/headings-and-labels.html) and [normative criterion](https://www.w3.org/TR/WCAG22/#headings-and-labels).

**Improved summary**

Use headings and labels that describe their topic or purpose.

**Improved details**

When headings or labels are provided, make their wording identify the topic or purpose. Check the wording in context with the content or control it describes. This criterion does not prescribe a visual style.

**Replacement provenance and rights**

```json
{
  "provenance": {
    "origin": "unknown",
    "confidence": "medium",
    "limitations": [
      "Source guidance applies to web content. Human verification of scope, claim mappings and rights remains required."
    ],
    "sources": [
      {
        "key": "guidance",
        "url": "https://www.w3.org/WAI/WCAG22/Understanding/headings-and-labels.html",
        "locator": "Success Criterion 2.4.6",
        "checked_on": "2026-12-20",
        "source_kind": "official_documentation"
      },
      {
        "key": "standard",
        "url": "https://www.w3.org/TR/WCAG22/#headings-and-labels",
        "locator": "Success Criterion 2.4.6",
        "checked_on": "2026-12-20",
        "source_kind": "official_specification"
      }
    ],
    "claims": [
      {
        "path": "summary",
        "basis": "verified_fact",
        "source_keys": [
          "standard",
          "guidance"
        ],
        "confidence": "medium"
      },
      {
        "path": "attributes.details",
        "basis": "verified_fact",
        "source_keys": [
          "standard",
          "guidance"
        ],
        "confidence": "medium"
      },
      {
        "path": "attributes.title",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.category",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.knowledge_type",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.evidence_classification",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      }
    ]
  },
  "rights": {
    "state": "unknown",
    "permissions": [],
    "source_keys": [],
    "restrictions": []
  }
}
```

**Edit rationale** The original category suggests layout, while the criterion concerns navigation and descriptive labels.

**Review rationale** Confirm the proposed classification against the normative criterion and check actual heading wording.

**Verification gaps** Human provenance, applicable reuse permissions and the editorial claim mappings remain unverified. The source inspection date records this preparation's access, not a human attestation.

**Recommended decision** Keep pending for human verification. Approve only after the reviewer confirms the exact claims and rights; otherwise request research.

**Human actions** Check the linked section and normative criterion; confirm the proposed text and classification; resolve the contextual mappings without misrepresenting editorial labels as source claims; document actual permissions and restrictions; record the review rationale and complete confirmations only after inspection.

## Label form controls

- Record ID `7c83f87a-ec96-48d8-b8a5-a45213a03419`
- Original classification `expert_recommendation`; category `accessibility`; details empty.
- Proposed title **Label form controls**, category `accessibility`, classification `expert_recommendation`.
- Source [Labeling Controls](https://www.w3.org/WAI/tutorials/forms/labels/).

**Improved summary**

Associate form controls with labels that identify their purpose.

**Improved details**

For controls that support an HTML label, associate the label using the control's unique id and the label's for attribute, or nest the control in its label where appropriate. The tutorial discusses other techniques for situations where a visible label is unsuitable. Check the accessible name in the actual interface.

**Replacement provenance and rights**

```json
{
  "provenance": {
    "origin": "unknown",
    "confidence": "medium",
    "limitations": [
      "Source guidance applies to web content. Human verification of scope, claim mappings and rights remains required."
    ],
    "sources": [
      {
        "key": "guidance",
        "url": "https://www.w3.org/WAI/tutorials/forms/labels/",
        "locator": "Labeling Controls",
        "checked_on": "2026-12-20",
        "source_kind": "official_documentation"
      }
    ],
    "claims": [
      {
        "path": "summary",
        "basis": "contextual_judgment",
        "source_keys": [
          "guidance"
        ],
        "confidence": "medium"
      },
      {
        "path": "attributes.details",
        "basis": "contextual_judgment",
        "source_keys": [
          "guidance"
        ],
        "confidence": "medium"
      },
      {
        "path": "attributes.title",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.category",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.knowledge_type",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.evidence_classification",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      }
    ]
  },
  "rights": {
    "state": "unknown",
    "permissions": [],
    "source_keys": [],
    "restrictions": []
  }
}
```

**Edit rationale** Retain the recommendation classification because the tutorial explains implementation techniques.

**Review rationale** Check the control type and accessible name; the tutorial alone does not establish full form accessibility.

**Verification gaps** Human provenance, applicable reuse permissions and the editorial claim mappings remain unverified. The source inspection date records this preparation's access, not a human attestation.

**Recommended decision** Keep pending for human verification. Approve only after the reviewer confirms the exact claims and rights; otherwise request research.

**Human actions** Check the linked section; confirm the proposed text and classification; resolve the contextual mappings without misrepresenting editorial labels as source claims; document actual permissions and restrictions; record the review rationale and complete confirmations only after inspection.

## Provide meaning beyond color

- Record ID `14a35963-2817-4b63-937a-c13ff22d7714`
- Original classification `expert_recommendation`; category `color`; details empty.
- Proposed title **Convey information without color alone**, category `color`, classification `standard_or_regulation`.
- Source [Success Criterion 1.4.1](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html) and [normative criterion](https://www.w3.org/TR/WCAG22/#use-of-color).

**Improved summary**

Do not use color as the sole visual means of conveying information or indicating an action.

**Improved details**

Where color communicates a state or prompts a response, provide another visual indication such as text or a shape. Evaluate the actual information and distinguish this criterion from text contrast requirements.

**Replacement provenance and rights**

```json
{
  "provenance": {
    "origin": "unknown",
    "confidence": "medium",
    "limitations": [
      "Source guidance applies to web content. Human verification of scope, claim mappings and rights remains required."
    ],
    "sources": [
      {
        "key": "guidance",
        "url": "https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html",
        "locator": "Success Criterion 1.4.1",
        "checked_on": "2026-12-20",
        "source_kind": "official_documentation"
      },
      {
        "key": "standard",
        "url": "https://www.w3.org/TR/WCAG22/#use-of-color",
        "locator": "Success Criterion 1.4.1",
        "checked_on": "2026-12-20",
        "source_kind": "official_specification"
      }
    ],
    "claims": [
      {
        "path": "summary",
        "basis": "verified_fact",
        "source_keys": [
          "standard",
          "guidance"
        ],
        "confidence": "medium"
      },
      {
        "path": "attributes.details",
        "basis": "verified_fact",
        "source_keys": [
          "standard",
          "guidance"
        ],
        "confidence": "medium"
      },
      {
        "path": "attributes.title",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.category",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.knowledge_type",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.evidence_classification",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      }
    ]
  },
  "rights": {
    "state": "unknown",
    "permissions": [],
    "source_keys": [],
    "restrictions": []
  }
}
```

**Edit rationale** The normative criterion supports a narrower requirement than a general color system recommendation.

**Review rationale** Check the criterion in context and confirm the additional cue communicates the same information.

**Verification gaps** Human provenance, applicable reuse permissions and the editorial claim mappings remain unverified. The source inspection date records this preparation's access, not a human attestation.

**Recommended decision** Keep pending for human verification. Approve only after the reviewer confirms the exact claims and rights; otherwise request research.

**Human actions** Check the linked section and normative criterion; confirm the proposed text and classification; resolve the contextual mappings without misrepresenting editorial labels as source claims; document actual permissions and restrictions; record the review rationale and complete confirmations only after inspection.

## Reflect page structure with headings

- Record ID `421be978-fb95-49ea-966e-60bbfcca01bd`
- Original classification `expert_recommendation`; category `visual hierarchy`; details empty.
- Proposed title **Use heading ranks to reflect structure**, category `visual hierarchy`, classification `expert_recommendation`.
- Source [Heading ranks](https://www.w3.org/WAI/tutorials/page-structure/headings/).

**Improved summary**

Choose heading ranks that reflect the organization of page content.

**Improved details**

Use heading levels to communicate the nesting of sections. Review the page outline for understandable relationships. The tutorial discusses exceptions for fixed sections; visual size alone does not determine heading rank.

**Replacement provenance and rights**

```json
{
  "provenance": {
    "origin": "unknown",
    "confidence": "medium",
    "limitations": [
      "Source guidance applies to web content. Human verification of scope, claim mappings and rights remains required."
    ],
    "sources": [
      {
        "key": "guidance",
        "url": "https://www.w3.org/WAI/tutorials/page-structure/headings/",
        "locator": "Heading ranks",
        "checked_on": "2026-12-20",
        "source_kind": "official_documentation"
      }
    ],
    "claims": [
      {
        "path": "summary",
        "basis": "contextual_judgment",
        "source_keys": [
          "guidance"
        ],
        "confidence": "medium"
      },
      {
        "path": "attributes.details",
        "basis": "contextual_judgment",
        "source_keys": [
          "guidance"
        ],
        "confidence": "medium"
      },
      {
        "path": "attributes.title",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.category",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.knowledge_type",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.evidence_classification",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      }
    ]
  },
  "rights": {
    "state": "unknown",
    "permissions": [],
    "source_keys": [],
    "restrictions": []
  }
}
```

**Edit rationale** The tutorial recommends structural practice and explains exceptions; it is not itself a normative standard.

**Review rationale** Review the actual page outline and distinguish semantic rank from visual styling.

**Verification gaps** Human provenance, applicable reuse permissions and the editorial claim mappings remain unverified. The source inspection date records this preparation's access, not a human attestation.

**Recommended decision** Keep pending for human verification. Approve only after the reviewer confirms the exact claims and rights; otherwise request research.

**Human actions** Check the linked section; confirm the proposed text and classification; resolve the contextual mappings without misrepresenting editorial labels as source claims; document actual permissions and restrictions; record the review rationale and complete confirmations only after inspection.

## Reflow narrow content

- Record ID `82d71e6f-0494-4106-aded-d0b216952588`
- Original classification `expert_recommendation`; category `responsive`; details empty.
- Proposed title **Check content reflow at narrow widths**, category `responsive`, classification `standard_or_regulation`.
- Source [Success Criterion 1.4.10](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) and [normative criterion](https://www.w3.org/TR/WCAG22/#reflow).

**Improved summary**

Check that vertically scrolling content reflows at a width equivalent to 320 CSS pixels without loss of information or functionality or two-dimensional scrolling, subject to the criterion's exception.

**Improved details**

For horizontally scrolling content the criterion uses a height equivalent to 256 CSS pixels. Parts requiring two-dimensional layout for usage or meaning have an exception. Test content and controls at the relevant size and assess any exception individually.

**Replacement provenance and rights**

```json
{
  "provenance": {
    "origin": "unknown",
    "confidence": "medium",
    "limitations": [
      "Source guidance applies to web content. Human verification of scope, claim mappings and rights remains required."
    ],
    "sources": [
      {
        "key": "guidance",
        "url": "https://www.w3.org/WAI/WCAG22/Understanding/reflow.html",
        "locator": "Success Criterion 1.4.10",
        "checked_on": "2026-12-20",
        "source_kind": "official_documentation"
      },
      {
        "key": "standard",
        "url": "https://www.w3.org/TR/WCAG22/#reflow",
        "locator": "Success Criterion 1.4.10",
        "checked_on": "2026-12-20",
        "source_kind": "official_specification"
      }
    ],
    "claims": [
      {
        "path": "summary",
        "basis": "verified_fact",
        "source_keys": [
          "standard",
          "guidance"
        ],
        "confidence": "medium"
      },
      {
        "path": "attributes.details",
        "basis": "verified_fact",
        "source_keys": [
          "standard",
          "guidance"
        ],
        "confidence": "medium"
      },
      {
        "path": "attributes.title",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.category",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.knowledge_type",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.evidence_classification",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      }
    ]
  },
  "rights": {
    "state": "unknown",
    "permissions": [],
    "source_keys": [],
    "restrictions": []
  }
}
```

**Edit rationale** Specify the two orientations and the actual exception rather than describing scrolling as universally prohibited.

**Review rationale** Check the layout orientation and document any content that genuinely requires two dimensions.

**Verification gaps** Human provenance, applicable reuse permissions and the editorial claim mappings remain unverified. The source inspection date records this preparation's access, not a human attestation.

**Recommended decision** Keep pending for human verification. Approve only after the reviewer confirms the exact claims and rights; otherwise request research.

**Human actions** Check the linked section and normative criterion; confirm the proposed text and classification; resolve the contextual mappings without misrepresenting editorial labels as source claims; document actual permissions and restrictions; record the review rationale and complete confirmations only after inspection.

## Text resizing without loss

- Record ID `84d89175-05f2-4ab5-8b0f-97a489e1f25c`
- Original classification `expert_recommendation`; category `typography`; details empty.
- Proposed title **Support text resizing to 200 percent**, category `typography`, classification `standard_or_regulation`.
- Source [Success Criterion 1.4.4](https://www.w3.org/WAI/WCAG22/Understanding/resize-text.html) and [normative criterion](https://www.w3.org/TR/WCAG22/#resize-text).

**Improved summary**

Allow text to be resized up to 200 percent without loss of content or functionality, with the criterion's exceptions.

**Improved details**

Test text and text-based controls at increased size. The criterion excepts captions and images of text. Check that content and controls remain usable when the user agent scales text.

**Replacement provenance and rights**

```json
{
  "provenance": {
    "origin": "unknown",
    "confidence": "medium",
    "limitations": [
      "Source guidance applies to web content. Human verification of scope, claim mappings and rights remains required."
    ],
    "sources": [
      {
        "key": "guidance",
        "url": "https://www.w3.org/WAI/WCAG22/Understanding/resize-text.html",
        "locator": "Success Criterion 1.4.4",
        "checked_on": "2026-12-20",
        "source_kind": "official_documentation"
      },
      {
        "key": "standard",
        "url": "https://www.w3.org/TR/WCAG22/#resize-text",
        "locator": "Success Criterion 1.4.4",
        "checked_on": "2026-12-20",
        "source_kind": "official_specification"
      }
    ],
    "claims": [
      {
        "path": "summary",
        "basis": "verified_fact",
        "source_keys": [
          "standard",
          "guidance"
        ],
        "confidence": "medium"
      },
      {
        "path": "attributes.details",
        "basis": "verified_fact",
        "source_keys": [
          "standard",
          "guidance"
        ],
        "confidence": "medium"
      },
      {
        "path": "attributes.title",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.category",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.knowledge_type",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      },
      {
        "path": "attributes.evidence_classification",
        "basis": "contextual_judgment",
        "source_keys": [],
        "confidence": "unknown"
      }
    ]
  },
  "rights": {
    "state": "unknown",
    "permissions": [],
    "source_keys": [],
    "restrictions": []
  }
}
```

**Edit rationale** Tie the numeric threshold and exceptions to the normative criterion.

**Review rationale** Check scaling behavior and whether any content falls under an exception.

**Verification gaps** Human provenance, applicable reuse permissions and the editorial claim mappings remain unverified. The source inspection date records this preparation's access, not a human attestation.

**Recommended decision** Keep pending for human verification. Approve only after the reviewer confirms the exact claims and rights; otherwise request research.

**Human actions** Check the linked section and normative criterion; confirm the proposed text and classification; resolve the contextual mappings without misrepresenting editorial labels as source claims; document actual permissions and restrictions; record the review rationale and complete confirmations only after inspection.
