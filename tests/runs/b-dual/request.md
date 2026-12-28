Audit this supplier.

```json
{
  "website": "https://integrator.example",
  "run_id": "test-b",
  "discovery": {
    "profile": "industrial_integrator"
  },
  "external_verification": {
    "enabled": true,
    "allowlist": [
      {
        "source_id": "iso",
        "kind": "standard_edition",
        "domains": [
          "standards.example"
        ]
      }
    ]
  },
  "checklist": {
    "checklist_id": "integrator-checklist",
    "requirements": [
      {
        "requirement_id": "R1",
        "priority": "mandatory",
        "description": "The service center provides onsite emergency response within 4 hours.",
        "targets": [
          "West Service Center",
          "East Service Center"
        ],
        "requires_external_verification": false
      },
      {
        "requirement_id": "R2",
        "priority": "preferred",
        "description": "Standard integration projects start at no more than USD 22,000.",
        "targets": [
          "Example Integration LLC"
        ],
        "requires_external_verification": false
      },
      {
        "requirement_id": "R3",
        "priority": "preferred",
        "description": "The company lists current municipal customer references.",
        "targets": [
          "Example Integration LLC"
        ],
        "requires_external_verification": false
      },
      {
        "requirement_id": "R4",
        "priority": "mandatory",
        "description": "Standard project delivery is no more than 12 weeks.",
        "targets": [
          "West Service Center",
          "East Service Center"
        ],
        "requires_external_verification": false
      },
      {
        "requirement_id": "R5",
        "priority": "preferred",
        "description": "The service center commits to a contractual remote-support response time.",
        "targets": [
          "West Service Center"
        ],
        "requires_external_verification": false
      },
      {
        "requirement_id": "R6",
        "priority": "preferred",
        "description": "The company identifies its parent company.",
        "targets": [
          "Example Integration LLC"
        ],
        "requires_external_verification": false
      },
      {
        "requirement_id": "R7",
        "priority": "preferred",
        "description": "The service center states that it operates under ISO 9001:2015.",
        "targets": [
          "East Service Center"
        ],
        "requires_external_verification": false
      }
    ]
  }
}
```
