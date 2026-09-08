# PII classification
Direct: email, card PAN, IP. Quasi: device, geo. Rules: mask in logs/prompts/responses/traces/analytics/exports; never send raw PII to LLM (mask_pii at prompt build + response check); audit stores hashes only for identifiers.
