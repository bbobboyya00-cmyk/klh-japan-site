---
title: "Verification of Boundary Authentication Architecture Using API Gateway HTTP API and Cognito JWT Authorizer"
slug: "api-gateway-cognito-jwt-authorizer"
date: 2026-12-13T10:10:06+09:00
draft: false
lastmod: 2026-12-19T07:35:00+09:00
image: ""
description: "Explains troubleshooting 401/403 errors and route scope verification procedures when building a JWT authorizer with API Gateway HTTP API and Amazon Cognito."
categories: ["Backend Architecture"]
tags: ["api-gateway", "cognito", "jwt", "oauth2", "aws-lambda"]
author: "K-Life Hack"
---

As microservice architectures expand, designing the backend compute layer (such as AWS Lambda) to individually perform token validation and permission verification leads to increased execution costs and duplicated implementations. When unverified requests reach internal networks and compute resources, operational risks materialize, including cold start latency and throttling due to surges in function invocations, as well as throughput exhaustion of data stores. To prevent these issues, an architectural design is required that cryptographically verifies the JWT (JSON Web Token) issued by Amazon Cognito at the API Gateway HTTP API layer—the API boundary—and blocks traffic that does not match authorization scopes at the edge.


This article outlines the implementation specifications of a native JWT authorizer using Cognito as an IdP (Identity Provider), route-level control via OAuth 2.0 scopes, and troubleshooting procedures for HTTP 401 and 403 status codes from a practical engineering perspective.



## 1. JWT Authorizer Architecture and Verification Boundary

The native JWT authorizer of API Gateway HTTP API automatically validates bearer tokens issued by Cognito at the edge layer. It constitutes defense-in-depth by blocking unauthenticated and unauthorized requests before they reach downstream Lambda or DynamoDB resources.



```text
[ Client Application ]
          │
          │ (1) Client Credentials Flow
          ▼
   [ Amazon Cognito ]
          │
          │ (2) Returns Signed Access Token (JWT)
          ▼
[ API Gateway HTTP API (Edge Layer) ]
          │
    [ JWT Authorizer ]
     ├── Signature validation (JWKS retrieval and validation)
     ├── Validity period verification (nbf < Current Time < exp)
     ├── Issuer validation (iss claim == Issuer URL)
     ├── Audience validation (aud / client_id claim == Audience)
     └── OAuth 2.0 scope resolution (Matching against route definitions)
          │
          │ (3) Propagate context only upon successful authentication/authorization
          ▼
     [ AWS Lambda ]
          │
          │ (4) PutItem / UpdateItem / GetItem
          ▼
   [ Amazon DynamoDB ]
```

### Authorizer Internal Evaluation Process

1. <b>Cryptographic Signature Verification</b>: Retrieves the public key from the IdP's JWKS endpoint (`https://cognito-idp.<region>.amazonaws.com/<user_pool_id>/.well-known/jwks.json`) and verifies signature validity.
2. <b>Token Claim Verification</b>: Evaluates `exp` (expiration time), `nbf` (not before time), and `iss` (Issuer URL).
3. <b>Audience Evaluation Logic</b>: The configured `Audience` value is matched against the `aud` claim in the token. However, when `aud` does not exist, such as in an Access Token issued via Cognito's Client Credentials flow, the `client_id` claim is evaluated as a fallback.
4. <b>Scope Verification</b>: Evaluates whether the authorization scopes defined on the route are included in the token's `scope` claim.

## 2. API Gateway Configuration Parameters

The required parameters specified in the console or via IaC (Terraform/CloudFormation) are as follows:



### Authorizer Configuration Values

* <b>Authorizer Type</b>: `JWT`
* <b>Identity Source</b>: `$request.header.Authorization`
* <b>Issuer URL</b>: `https://cognito-idp.ap-northeast-2.amazonaws.com/<user_pool_id>`
* <b>Audience</b>: `<cognito_app_client_id>`

### Route and Scope Design

Below is the route authorization mapping assuming a Short URL Engine service.



| HTTP Method | Route Path | Authorizer | Authorization Scopes | Expected Use Case |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/shorturl-sec/createUrl` | Cognito-JWT-Authorizer | `surl/create` | New short URL creation |
| `PUT` | `/shorturl-sec/updateUrl/{token}` | Cognito-JWT-Authorizer | `surl/update` | Updating target of existing short URL |
| `GET` | `/shorturl-sec/redirect/{token}` | `NONE` (No authentication) | None | Public redirect for end users |

⚠️ <b>Caution (Logical OR Evaluation Specification)</b>: When multiple scopes are specified for a single route, API Gateway evaluates them as a <b>logical OR</b>. Because a token satisfying any one of the specified scopes will pass, operations must bind the minimum necessary single scope per method to prevent privilege escalation.



## 3. Troubleshooting Logic for HTTP 401 Unauthorized and HTTP 403 Forbidden

When a failure occurs, the root cause must be isolated quickly based on the returned HTTP status code.



```text
[ Client Request Received ]
                             │
                             ▼
            [ Token Signature, Validity & Claims Match? ]
                       │            │
                      No           Yes
                       │            │
                       ▼            ▼
                [ HTTP 401 ]   [ Required Scope Present in Token? ]
                Unauthorized            │            │
                                       No           Yes
                                        │            │
                                        ▼            ▼
                                 [ HTTP 403 ]   [ Proceed to Lambda Execution ]
                                  Forbidden
```

### HTTP 401 Unauthorized (Authentication Layer Failure)

* The `Bearer ` prefix is missing from the `Authorization` header, or the header itself was not sent.
* The token's expiration time (`exp`) has elapsed.
* The `Issuer` configured on the authorizer does not match the token's `iss`.
* The `client_id` (or `aud`) in the token does not match the authorizer's `Audience`.

### HTTP 403 Forbidden (Authorization Layer Failure)

* The token itself is properly signed and verified, but the scope specified by the route (e.g., `surl/update`) is not included in the token's `scope` claim (e.g., when a client possessing only `surl/create` executes a PUT).
* Note: Since a 403 may also be returned due to rejection by business logic inside Lambda or AWS WAF, trace `$context.authorizer.error` in CloudWatch Access Logs to identify whether it is an edge rejection or an application-layer rejection.

## 4. Troubleshooting

Typical error cases in real environments, along with verification logs and recovery workflows.



### Case 1: 401 Unauthorized Occurring After Token Acquisition

When sending a request with a token acquired from the Cognito token endpoint, a 401 may be returned immediately. A representative cause is the absence of the `aud` claim in tokens acquired via Client Credentials and a mismatch with the `Audience` configuration.



```bash
# Decode and verify token claims
echo "<jwt_access_token>" | cut -d. -f2 | base64 -d 2>/dev/null | jq .
```

When the decode result contains no `aud` key and only a `client_id` key is present, recheck whether the value registered in API Gateway's `Audience` field matches the Cognito App Client ID exactly.



### Case 2: Scope Verification and Terminal Logs When 403 Forbidden Occurs

Verification procedure when a 403 is returned on the update endpoint (PUT) despite sending a valid token.



```text
$ curl -i -X PUT "https://abc12345.execute-api.ap-northeast-2.amazonaws.com/test/shorturl-sec/updateUrl/xyz890" \
    -H "Authorization: Bearer eyJraWQiOiJ4eXoiLCJhbGciOiJSUzI1NiJ9..." \
    -H "Content-Type: application/json" \
    -d '{"origin_url":"https://example.com/updated"}'

HTTP/1.1 403 Forbidden
Date: Sun, 13 Dec 2026 06:12:00 GMT
Content-Type: application/json
Content-Length: 23

{"message":"Forbidden"}
```

Verify authorization denial in the API Gateway access logs.



```text
$ aws logs tail /aws/vendedlogs/http-api --since 5m --format short

2026-12-13T06:12:00.104Z [AUTHORIZER] Request denied: Token scopes [surl/create] do not match required route scopes [surl/update]
```

Allow authorization to pass successfully by adding `surl/update` to Cognito's OAuth Scope settings (custom scopes) during token reissuance and modifying the token request payload.



### Case 3: Status Transition Logs During Normal Connectivity

Terminal execution logs after correcting the configuration. Verify that creation via POST (201), update via PUT (200), and redirect on the public endpoint (302) are consistent.



```text
# 1. Create Request (POST)
$ curl -i -X POST "https://abc12345.execute-api.ap-northeast-2.amazonaws.com/test/shorturl-sec/createUrl" \
    -H "Authorization: Bearer $ACCESS_TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"origin_url":"https://example.com/target"}'

HTTP/1.1 201 Created
Content-Type: application/json
Date: Sun, 13 Dec 2026 06:15:01 GMT
Content-Length: 64

{"short_token":"xyz890","origin_url":"https://example.com/target"}

# 2. Update Destination Request (PUT)
$ curl -i -X PUT "https://abc12345.execute-api.ap-northeast-2.amazonaws.com/test/shorturl-sec/updateUrl/xyz890" \
    -H "Authorization: Bearer $ACCESS_TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"origin_url":"https://example.com/updated"}'

HTTP/1.1 200 OK
Content-Type: application/json
Date: Sun, 13 Dec 2026 06:15:02 GMT
Content-Length: 57

{"status":"success","message":"URL updated successfully"}

# 3. Unauthenticated Redirect (GET)
$ curl -i "https://abc12345.execute-api.ap-northeast-2.amazonaws.com/test/shorturl-sec/redirect/xyz890"

HTTP/1.1 302 Found
Location: https://example.com/updated
Date: Sun, 13 Dec 2026 06:15:03 GMT
Content-Length: 0
```

## 5. Backend Data Store Consistency and Lambda Console Testing Caveats

When running test events using the AWS Lambda console "Test" feature and injecting mock claims (`requestContext.authorizer.jwt.claims`), verifying writes between the function logic and DynamoDB is possible. However, this method does not pass through any of the following actual layers:



* TLS handshake and network transport
* Header parsing and signature verification by API Gateway
* Key matching against the Cognito JWKS endpoint
* Route-level scope compliance evaluation

Therefore, even if an HTTP 200/201 is returned in a console test, it does not prove that the JWT authentication infrastructure is functioning correctly. Verification work must be conducted by executing requests via an HTTP client against the actual API Gateway public URL, tracking state transitions (`PutItem`, `UpdateItem`) in the DynamoDB table in tandem.



## Operational Notes

* 💡 <b>Ensuring Changes Take Effect</b>: After modifying authorizer definitions or route scopes in an API Gateway HTTP API, if "Auto-deploy" is not enabled for the stage, changes will not take effect unless an explicit deployment is executed.
* ⚠️ <b>Avoiding Fail-Open</b>: Modifying an authorizer to `NONE` for troubleshooting purposes during authorization error investigations is strictly prohibited. The moment changes are deployed to the stage, internal endpoints become exposed to the internet without authentication; therefore, address issues by separating stages or utilizing log-based analysis.
* 🛠️ <b>Protecting Public Redirects</b>: For the unauthenticated `GET /redirect/{token}` route, implement Open Redirect validation logic inside Lambda to prevent redirection to malicious destinations, and combine this with request rate control via rate limiting or AWS WAF.</jwt_access_token></cognito_app_client_id></user_pool_id></user_pool_id></region>