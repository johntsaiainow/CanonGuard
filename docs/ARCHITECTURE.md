# Canon Guard Architecture

## Overview

Canon Guard provides evidence-grounded verification
for AI agents working with a Markdown knowledge base.

## Components

### Pi Extension

Source: src/canon-guard.ts

Responsibilities:

- Resolve relevant entities
- Retrieve supporting Wiki evidence
- Supply evidence to the agent before generation
- Preserve source references

### Citation Verification

Tool: tools/canon-citation-verify.py

Validates citation structure and correspondence
with source documents.

### Semantic Audit

Tool: tools/canon-semantic-audit.py

Uses a local language model to evaluate whether
claims are supported by cited evidence.

Possible classifications:

- SUPPORTED
- CONTRADICTED
- INSUFFICIENT_EVIDENCE

### Adversarial Testing

Tool: tools/canon-adversarial-test.py

Evaluates semantic verification against intentionally
incorrect or unsupported claims.

### Audit Cache

Tool: tools/canon-audit-cache.py

Caches semantic audit results to reduce repeated
local model inference.

## Data Flow

Markdown Wiki
    |
    v
Evidence Retrieval
    |
    v
Pi Agent
    |
    v
Generated Answer
    |
    v
Citation Verification
    |
    v
Semantic Audit
    |
    v
Audit Report

## Security Boundary

The Markdown Wiki is the authoritative source for
canon evidence.

AI-generated reports are not authoritative canon.

The current verification pipeline must not be treated
as automatic permission to modify Wiki documents.
