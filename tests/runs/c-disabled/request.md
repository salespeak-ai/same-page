Audit this supplier.

```json
{
  "website": "https://environment.example",
  "run_id": "test-c",
  "mode": "headless",
  "format": "json",
  "discovery": {
    "profile": "environmental_consulting"
  },
  "external_verification": {
    "enabled": true,
    "allowlist": [
      {
        "source_id": "astm",
        "kind": "standard_edition",
        "domains": [
          "standards.example"
        ]
      }
    ]
  },
  "checklist": {
    "checklist_id": "environment-checklist",
    "requirements": [
      {
        "requirement_id": "R1",
        "priority": "mandatory",
        "description": "The office currently performs Phase I environmental site assessments under ASTM E1527-21.",
        "targets": [
          "North Office",
          "South Office"
        ],
        "requires_external_verification": true
      },
      {
        "requirement_id": "R2",
        "priority": "mandatory",
        "description": "The office provides CEQA consulting.",
        "targets": [
          "North Office",
          "South Office"
        ],
        "requires_external_verification": false
      },
      {
        "requirement_id": "R3",
        "priority": "preferred",
        "description": "The company publishes fixed-fee pricing and turnaround.",
        "targets": [
          "Example Environmental Inc"
        ],
        "requires_external_verification": false
      }
    ]
  },
  "link_checks": {
    "enabled": false
  },
  "pdf_parsing": {
    "enabled": false
  }
}
```
