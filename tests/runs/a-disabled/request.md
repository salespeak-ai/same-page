Audit this supplier.

```json
{
  "website": "https://lab.example",
  "run_id": "test-a",
  "mode": "headless",
  "format": "json",
  "discovery": {
    "profile": "testing_laboratory"
  },
  "external_verification": {
    "enabled": true,
    "allowlist": [
      {
        "source_id": "fda-asca",
        "kind": "registry",
        "domains": [
          "registry.example"
        ]
      },
      {
        "source_id": "nvlap",
        "kind": "registry",
        "domains": [
          "nvlap.example"
        ]
      }
    ]
  },
  "checklist": {
    "checklist_id": "lab-checklist",
    "requirements": [
      {
        "requirement_id": "R1",
        "priority": "mandatory",
        "description": "The facility must publish an FDA ASCA accreditation identifier that matches the official registry for that facility.",
        "targets": [
          "North Lab",
          "South Lab"
        ],
        "requires_external_verification": true
      },
      {
        "requirement_id": "R2",
        "priority": "mandatory",
        "description": "The facility performs IEC 60601-1 testing with a standard turnaround of no more than 5 business days.",
        "targets": [
          "North Lab",
          "South Lab"
        ],
        "requires_external_verification": false
      },
      {
        "requirement_id": "R3",
        "priority": "preferred",
        "description": "North Lab holds current NVLAP accreditation.",
        "targets": [
          "North Lab"
        ],
        "requires_external_verification": true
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
