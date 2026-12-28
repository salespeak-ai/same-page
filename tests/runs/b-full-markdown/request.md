Audit this supplier.

```json
{
  "website": "https://integrator.example",
  "run_id": "test-b",
  "mode": "headless",
  "format": "json",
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
  }
}
```

Checklist ID: integrator-checklist

- [mandatory] R1 | West Service Center, East Service Center | The service center provides onsite emergency response within 4 hours.
- [preferred] R2 | Example Integration LLC | Standard integration projects start at no more than USD 22,000.
- [preferred] R3 | Example Integration LLC | The company lists current municipal customer references.
- [mandatory] R4 | West Service Center, East Service Center | Standard project delivery is no more than 12 weeks.
- [preferred] R5 | West Service Center | The service center commits to a contractual remote-support response time.
- [preferred] R6 | Example Integration LLC | The company identifies its parent company.
- [preferred] R7 | East Service Center | The service center states that it operates under ISO 9001:2015.
