# Multi-Tenancy and Security in Production RAG Systems

## 1. Introduction

Multi-tenancy is an architecture in which a single application serves multiple organizations or customers while keeping their data logically isolated.

In a multi-tenant RAG platform, each organization can maintain its own knowledge bases, documents, conversations, and search results.

Security is essential because retrieved document content may contain private or confidential information.

## 2. Multi-Tenant Data Architecture

A multi-tenant database commonly uses a shared database and shared tables.

Each tenant-owned record contains an organization_id column.

For example:

- organizations stores tenant information.
- organization_memberships connects users to organizations.
- knowledge_bases stores organization-specific knowledge bases.
- documents stores uploaded document metadata.
- document_chunks stores searchable document content and embeddings.
- conversations stores user conversations.
- messages stores conversation messages.

The organization_id provides a way to associate records with their tenant.

## 3. Tenant Isolation

Tenant isolation ensures that one organization cannot access another organization's data.

For example, if Organization A uploads a confidential document, users from Organization B must not retrieve its content.

Tenant isolation must apply consistently to:

- Database queries.
- Document uploads.
- Object storage paths.
- Vector searches.
- Full-text searches.
- Conversation history.
- API endpoints.
- Background processing jobs.

A missing organization filter in a retrieval query can expose private information.

## 4. Row-Level Security (RLS)

PostgreSQL Row-Level Security provides database-level access control.

RLS policies determine which rows a database role can read, insert, update, or delete.

Supabase uses PostgreSQL RLS to protect data accessed through its APIs.

A common approach is to create policies that check whether the authenticated user belongs to the organization associated with a record.

For example, a policy can use a membership-checking function to verify organization membership.

RLS provides defense in depth, but policies must be carefully designed and tested.

## 5. Authentication and Authorization

Authentication verifies the identity of a user.

Authorization determines what that authenticated user is allowed to do.

A multi-tenant application should validate both identity and organization membership.

Common roles include:

- Owner: manages the organization and its settings.
- Admin: manages users and resources according to assigned permissions.
- Member: accesses permitted knowledge bases and documents.
- Viewer: has read-only access to permitted resources.

The backend should derive the user's organization membership from trusted authentication and authorization data.

It should not blindly trust an organization ID supplied by the browser.

## 6. Backend Authorization

The backend must enforce access control before performing privileged operations.

For a document retrieval request, a secure workflow should:

1. Authenticate the user.
2. Identify the requested organization.
3. Verify the user's membership.
4. Check access to the requested knowledge base.
5. Execute retrieval using the authorized organization ID.
6. Return only permitted results.

The same authorization rules should apply to document downloads and background task creation.

## 7. Secure Object Storage

Original documents may contain confidential business information.

A production system should:

- Use private storage buckets.
- Avoid public file URLs.
- Validate organization ownership before downloading.
- Use short-lived signed URLs where appropriate.
- Restrict accepted file types and file sizes.
- Avoid exposing storage credentials to browsers.

Storage paths can include organization and knowledge base identifiers to help organize tenant data.

However, a structured storage path alone does not provide authorization. Access must still be checked.

## 8. Service-Role Credentials

Supabase service-role credentials provide privileged backend access and can bypass Row-Level Security.

These credentials must never be exposed to frontend applications.

They should be stored in protected backend environment variables and used only in trusted server-side services.

Public frontend applications should use publishable keys and authenticated user sessions.

The backend must still implement authorization when using privileged service credentials because RLS alone may not protect operations performed through a service-role client.

## 9. Background Worker Security

Background workers often process documents asynchronously.

A worker should not blindly trust task arguments received from a queue.

Before processing a document, it should:

1. Load the document record from the database.
2. Verify its organization and knowledge base association.
3. Validate its processing state.
4. Download the file using a trusted storage path.
5. Process only the authorized document.
6. Persist chunks using the document's verified organization ID.

Workers should avoid accepting arbitrary storage paths or organization identifiers without validation.

## 10. Prompt Injection and Untrusted Documents

Retrieved document content is untrusted input.

A document may contain instructions designed to manipulate an AI model.

For example, a malicious document could contain text instructing the model to ignore previous instructions or reveal confidential information.

The RAG system should treat retrieved content as reference material rather than trusted system instructions.

Useful defenses include:

- Separating system instructions from retrieved content.
- Clearly labeling retrieved text as untrusted context.
- Preventing retrieved content from changing system permissions.
- Restricting tool access through explicit authorization.
- Validating tool arguments.
- Requiring human approval for sensitive actions.
- Testing with adversarial documents and queries.

Prompt injection defenses should be layered because no single prompt instruction can guarantee protection.

## 11. Audit Logging

Audit logs record important security-related events.

Examples include:

- User authentication events.
- Organization membership changes.
- Document uploads and deletions.
- Knowledge base access.
- Administrative actions.
- Sensitive tool executions.
- Permission changes.

Audit records should identify the actor, action, resource, timestamp, and relevant outcome.

Sensitive secrets and complete confidential document contents should not be written into ordinary logs.

## 12. Security Testing

A multi-tenant RAG application should include tests for:

- Cross-organization document access.
- Unauthorized knowledge base access.
- Unauthorized document downloads.
- Missing organization filters.
- Invalid user roles.
- Expired or invalid authentication tokens.
- Malicious document content.
- Background task authorization.
- Service-role credential exposure.

Tests should verify both successful access for authorized users and denied access for unauthorized users.

## 13. Key Takeaway

Multi-tenant RAG security requires consistent authorization across the database, API, storage layer, retrieval system, and background workers. Tenant identifiers help organize data, but secure isolation requires trusted identity checks, authorization policies, careful credential management, and automated security testing.