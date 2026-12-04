from __future__ import annotations

from typing import Any

MOCK_CUSTOMERS: list[dict[str, Any]] = [
    {
        "customer_id": "CUST-101",
        "name": "Acme Corp",
        "domain": "acmecorp.io",
        "tier": "Enterprise",
        "arr_usd": 148000,
        "account_owner": "Sarah Chen",
        "health_score": 64,
        "health_status": "At Risk",
        "renewal_date": "2027-01-15",
        "primary_contact": {
            "name": "Jordan Alvarez",
            "title": "VP of Platform Engineering",
            "email": "j.alvarez@acmecorp.io",
        },
        "recent_activity": [
            {
                "date": "2026-12-03",
                "type": "Executive Email",
                "summary": "Jordan Alvarez asked for a root-cause update on recurring SSO login timeouts before QBR.",
            },
            {
                "date": "2026-12-01",
                "type": "Usage Alert",
                "summary": "Webhook error rate spiked to 4.8% during peak batch ingestion.",
            },
            {
                "date": "2026-11-24",
                "type": "CSM Check-in",
                "summary": "Discussed upcoming seat expansion (+120 seats) pending reliability improvements.",
            },
        ],
        "support_issues": [
            {
                "ticket_id": "SUP-4821",
                "title": "SAML SSO intermittent 504 timeout on Okta login",
                "severity": "P1 - High",
                "status": "Open",
                "opened_at": "2026-12-02",
                "last_updated": "2026-12-04",
                "summary": "Users experience 504 Gateway Timeout during morning peak; suspected IdP metadata cache expiry.",
            },
            {
                "ticket_id": "SUP-4799",
                "title": "Webhook delivery latency exceeding 30s SLA",
                "severity": "P2 - Medium",
                "status": "In Progress",
                "opened_at": "2026-11-29",
                "last_updated": "2026-12-03",
                "summary": "Outbound order.updated events delayed up to 90 seconds in us-east-1 worker pool.",
            },
            {
                "ticket_id": "SUP-4712",
                "title": "CSV export missing custom metadata columns",
                "severity": "P3 - Low",
                "status": "Resolved",
                "opened_at": "2026-11-12",
                "last_updated": "2026-11-18",
                "summary": "Fixed field mapping for nested custom attributes in v2.14.2.",
            },
        ],
    },
    {
        "customer_id": "CUST-102",
        "name": "Northstar Logistics",
        "domain": "northstarlogistics.com",
        "tier": "Growth",
        "arr_usd": 54000,
        "account_owner": "Marcus Vance",
        "health_score": 91,
        "health_status": "Healthy",
        "renewal_date": "2027-06-30",
        "primary_contact": {
            "name": "Priya Nair",
            "title": "Director of Operations",
            "email": "pnair@northstarlogistics.com",
        },
        "recent_activity": [
            {
                "date": "2026-12-02",
                "type": "Product Inquiry",
                "summary": "Requested pricing for Real-Time Fleet Analytics add-on.",
            },
            {
                "date": "2026-11-28",
                "type": "Onboarding Milestone",
                "summary": "Completed warehouse API integration across 4 regional hubs.",
            },
        ],
        "support_issues": [
            {
                "ticket_id": "SUP-4765",
                "title": "API rate limit 429 burst during nightly sync",
                "severity": "P3 - Low",
                "status": "Resolved",
                "opened_at": "2026-11-20",
                "last_updated": "2026-11-22",
                "summary": "Advised switching to bulk upsert endpoint; burst quota raised to 600 req/min.",
            }
        ],
    },
    {
        "customer_id": "CUST-103",
        "name": "Vanguard BioLabs",
        "domain": "vanguardbiolabs.org",
        "tier": "Enterprise",
        "arr_usd": 210000,
        "account_owner": "Elena Rostova",
        "health_score": 78,
        "health_status": "Watch",
        "renewal_date": "2027-03-01",
        "primary_contact": {
            "name": "Dr. Henrik Lindqvist",
            "title": "Head of Clinical Data Systems",
            "email": "hlindqvist@vanguardbiolabs.org",
        },
        "recent_activity": [
            {
                "date": "2026-12-01",
                "type": "Compliance Request",
                "summary": "Requested annual HIPAA & SOC2 Type II audit log export before internal audit.",
            },
            {
                "date": "2026-11-25",
                "type": "Support Escalation",
                "summary": "Flagged delayed nightly LIMS batch sync completion.",
            },
        ],
        "support_issues": [
            {
                "ticket_id": "SUP-4808",
                "title": "Encrypted HIPAA audit trail archive failing on >10GB export",
                "severity": "P2 - Medium",
                "status": "Open",
                "opened_at": "2026-11-30",
                "last_updated": "2026-12-03",
                "summary": "Multipart S3 upload times out at 85% for full-year audit log bundle.",
            }
        ],
    },
    {
        "customer_id": "CUST-104",
        "name": "Helios Fintech",
        "domain": "heliosfintech.com",
        "tier": "Scale",
        "arr_usd": 89000,
        "account_owner": "David Kim",
        "health_score": 52,
        "health_status": "Critical",
        "renewal_date": "2026-12-28",
        "primary_contact": {
            "name": "Maya Patel",
            "title": "CTO",
            "email": "maya@heliosfintech.com",
        },
        "recent_activity": [
            {
                "date": "2026-12-04",
                "type": "Renewal Risk Alert",
                "summary": "CTO requested SLA credit assessment prior to signing annual renewal.",
            },
            {
                "date": "2026-11-29",
                "type": "Incident Review",
                "summary": "Reviewed 4.5 hours of degraded settlement webhook delivery on Nov 27.",
            },
        ],
        "support_issues": [
            {
                "ticket_id": "SUP-4815",
                "title": "Repeated 502 Bad Gateway on settlement webhooks",
                "severity": "P1 - High",
                "status": "Open",
                "opened_at": "2026-11-27",
                "last_updated": "2026-12-04",
                "summary": "TLS handshake reset on downstream edge proxy caused 4.5h degraded delivery.",
            },
            {
                "ticket_id": "SUP-4823",
                "title": "November invoice overage billing discrepancy",
                "severity": "P2 - Medium",
                "status": "Open",
                "opened_at": "2026-12-02",
                "last_updated": "2026-12-03",
                "summary": "Retry storms counted toward metered webhook volume; requires billing adjustment.",
            },
        ],
    },
]

MOCK_DOCUMENTS: list[dict[str, Any]] = [
    {
        "doc_id": "DOC-201",
        "title": "Enterprise SLA & Incident Escalation Playbook",
        "category": "Support Operations",
        "updated_at": "2026-11-15",
        "tags": ["sla", "escalation", "p1", "p2", "incident", "sre", "timeout"],
        "content": (
            "For Enterprise customers experiencing P1 (High) issues, initial engineering response SLA is 15 minutes "
            "with hourly status updates. If a P1 remains open past 4 hours or impacts authentication/SSO, "
            "the Customer Success Manager must escalate to Tier-3 SRE On-Call, schedule an executive bridge, "
            "and prepare a written Root Cause Analysis (RCA) within 24 hours of mitigation."
        ),
    },
    {
        "doc_id": "DOC-202",
        "title": "SSO & SAML 2.0 Troubleshooting Guide",
        "category": "Engineering Runbook",
        "updated_at": "2026-11-28",
        "tags": ["sso", "saml", "okta", "timeout", "504", "authentication", "certificate"],
        "content": (
            "Intermittent 504 timeouts during Okta or Azure AD SAML logins are commonly caused by stale IdP metadata "
            "caches or expired signing certificates. Remediation: (1) Flush tenant SAML metadata cache via Admin CLI, "
            "(2) Verify clock skew < 120s, (3) Confirm IdP ACS endpoint latency, and (4) Enable fallback OIDC session "
            "validation during peak morning login bursts."
        ),
    },
    {
        "doc_id": "DOC-203",
        "title": "Enterprise Renewal & At-Risk Account Playbook",
        "category": "Customer Success",
        "updated_at": "2026-10-30",
        "tags": ["renewal", "at risk", "health score", "qbr", "churn", "follow-up", "remediation"],
        "content": (
            "Accounts with Health Score below 70 or within 60 days of renewal require a 30-Day Get-Well Plan. "
            "Steps include: executive outreach from VP of CS, weekly engineering status cadence for all open P1/P2 "
            "tickets, clear remediation owners and target dates, and proactive SLA credit review before renewal sign-off."
        ),
    },
    {
        "doc_id": "DOC-204",
        "title": "Webhook Delivery & Dead-Letter Replay Policy",
        "category": "Platform Architecture",
        "updated_at": "2026-11-19",
        "tags": ["webhook", "latency", "502", "retry", "dlq", "worker", "sla"],
        "content": (
            "Standard webhook delivery SLA is < 30 seconds p95. When worker pool backlog or 502 gateway errors occur, "
            "events are retried with exponential backoff up to 12 hours before moving to the Dead-Letter Queue (DLQ). "
            "Operators can trigger tenant-scoped DLQ replay after confirming downstream endpoint health. Metered "
            "billing must exclude platform-side retry storms."
        ),
    },
    {
        "doc_id": "DOC-205",
        "title": "HIPAA & SOC2 Audit Export Standard Operating Procedure",
        "category": "Security & Compliance",
        "updated_at": "2026-11-05",
        "tags": ["hipaa", "soc2", "audit", "compliance", "export", "s3", "vanguard"],
        "content": (
            "Annual HIPAA and SOC2 audit log exports require Security Officer verification and must be fulfilled "
            "within 48 hours. For archives exceeding 10GB, generate split 2GB AES-256 encrypted parquet bundles "
            "using the async compliance-exporter job and deliver pre-signed time-limited URLs."
        ),
    },
    {
        "doc_id": "DOC-206",
        "title": "Billing Adjustment & SLA Credit Matrix",
        "category": "Finance & Billing",
        "updated_at": "2026-11-10",
        "tags": ["billing", "invoice", "sla credit", "refund", "overage", "discrepancy", "renewal"],
        "content": (
            "Verified P1 downtime or degraded delivery exceeding 4 hours qualifies Enterprise and Scale customers "
            "for a 10% monthly fee SLA credit (up to 15% for > 8 hours). Retry-storm overage charges caused by "
            "platform errors qualify for a 100% usage fee waiver upon Finance Ops + Account Owner sign-off."
        ),
    },
]
