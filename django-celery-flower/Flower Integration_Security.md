# Flower Integration, Security & Open-Source Compliance Documentation

## 1. Purpose

This document explains how **Flower** can be used as source code inside a Django/Celery application, what network communications it normally performs, whether task data is uploaded to Flower project servers, and the considerations involved in customizing the Flower dashboard for enterprise use.

---

## 2. What is Flower?

[Flower](https://github.com/mher/flower) is a web-based monitoring and administration tool for **Celery**.

It provides a dashboard for monitoring:

* Celery workers
* Tasks
* Task states
* Task execution information
* Task arguments/results
* Worker status
* Runtime information
* Other Celery-related monitoring information

In this project, Flower is being incorporated from its **source code**, rather than being used only as a standard pip-installed package.

**Official repository:**
https://github.com/mher/flower

---

## 3. High-Level Architecture

Flower is designed as a **self-hosted application**.

The typical architecture is:

```text
                   ┌─────────────────┐
                   │ Django / Celery │
                   └────────┬────────┘
                            │
                            │ Celery tasks/events
                            ▼
                   ┌─────────────────┐
                   │ Redis / RabbitMQ│
                   └────────┬────────┘
                            │
                            │
                            ▼
                   ┌─────────────────┐
                   │     Flower      │
                   │   Monitoring    │
                   └────────┬────────┘
                            │
                            │ HTTP
                            ▼
                   ┌─────────────────┐
                   │    Browser      │
                   └─────────────────┘
```

The important point is that **Flower runs within your infrastructure**.

There is no requirement for the normal Flower architecture to send Celery task data to a Flower/Mher cloud server.

---

# 4. Does Flower Upload Data to Its Own Server?

## Short Answer

**Normally, no.**

Flower is a self-hosted monitoring application. Its normal operation does **not require sending your Celery task information to a Flower/Mher server, GitHub, or another Flower-owned cloud service.**

GitHub is simply where the Flower source code is hosted.

Using:

```text
https://github.com/mher/flower
```

does not mean that your running Flower instance communicates with GitHub.

The normal data flow is:

```text
Your Django/Celery Application
            │
            ▼
     Redis / RabbitMQ
            │
            ▼
         Flower
            │
            ▼
      Your Browser
```

There is normally no:

```text
Your Flower
     │
     │ Task information
     ▼
Flower/Mher Server
```

data-upload flow.

---

# 5. Network Connections Flower May Make

Although Flower does not normally upload task information to its project servers, it can communicate with other systems depending on your configuration.

## 5.1 Redis

If Redis is your Celery broker:

```text
Flower ──────────► Redis
```

For example:

```text
redis://localhost:6379/0
```

or an internal Redis server.

This is expected behavior because Flower needs access to Celery information.

The destination is **your configured Redis server**, not a Flower server.

---

## 5.2 RabbitMQ

If RabbitMQ is your Celery broker:

```text
Flower ──────────► RabbitMQ
```

Again, this is expected behavior.

Flower needs to communicate with the broker to obtain Celery worker/task information.

---

## 5.3 RabbitMQ Management API

Flower can also use the RabbitMQ Management API if it is configured.

For example:

```text
Flower ──────────► RabbitMQ Management API
```

The destination is your configured RabbitMQ server.

This is not an automatic connection to an external Flower server.

---

## 5.4 Prometheus

Flower can expose metrics through:

```text
/metrics
```

A Prometheus server can then scrape those metrics:

```text
Prometheus ──────────► Flower
```

This is primarily an **incoming request to Flower**.

Flower does not need to upload those metrics to an external Prometheus service.

---

## 5.5 OAuth / External Authentication

Flower supports authentication mechanisms such as OAuth providers.

If you explicitly configure an external authentication provider:

```text
Flower ──────────► OAuth Provider
```

then communication with that provider is expected.

However, this is an **optional configuration**.

If your application does not configure OAuth, this communication does not apply.

---

# 6. Important Security Point: Flower Can See Task Data

The fact that Flower does not normally upload data externally does **not** mean that Flower cannot access sensitive information.

Flower monitors Celery tasks, so it can potentially receive/display information such as:

```text
Task name
Task UUID
Task state
Arguments
Keyword arguments
Result
Received time
Started time
Succeeded time
Runtime
Worker
```

For example, consider:

```python
send_email.delay(
    "customer@example.com",
    "Sensitive information"
)
```

Depending on the Celery/Flower configuration, task arguments may become visible through Flower.

Therefore, there are two separate security questions:

### Question 1

> Does Flower automatically upload our data to its own server?

**Normally, no.**

### Question 2

> Can someone who has access to our Flower dashboard see task information?

**Potentially yes.**

Therefore, the Flower dashboard should be protected appropriately.

---

# 7. Recommended Security Controls

For production/enterprise environments, consider:

* Authentication
* Authorization
* VPN/internal network access
* Firewall restrictions
* Reverse proxy
* HTTPS
* Network access control
* Avoiding sensitive task arguments
* Avoiding sensitive task results
* Monitoring Flower's network connections

A recommended architecture is:

```text
                     Internet
                        X
                        │
                  ┌─────┴─────┐
                  │  Firewall  │
                  └─────┬─────┘
                        │
                Internal Network
                        │
       ┌────────────────┼────────────────┐
       │                │                │
       ▼                ▼                ▼
    Django            Redis           Flower
     /API             Broker          Dashboard
```

If company security policy requires it, outbound Internet access from the Flower process can also be blocked at the infrastructure level.

---

# 8. How to Audit Flower for Outbound Connections

Since Flower is being incorporated as source code, the source itself can be reviewed.

From the Flower source directory, searches such as the following can help identify HTTP/network-related code:

```bash
grep -R "http://" flower/
```

```bash
grep -R "https://" flower/
```

```bash
grep -R "requests\." flower/
```

```bash
grep -R "urllib" flower/
```

```bash
grep -R "httpclient" flower/
```

```bash
grep -R "AsyncHTTPClient" flower/
```

These searches can help identify potential HTTP communication.

However:

> **Source-code searching alone should not be considered a complete security audit.**

A proper enterprise review should also include:

* Dependency analysis
* Package/SBOM analysis
* Runtime network monitoring
* Firewall rules
* DNS monitoring if required
* Configuration review
* Authentication review

---

# 9. Can We Modify the Flower Dashboard?

## Yes.

Flower is open-source software, so the source code can be modified according to the applicable license terms.

The dashboard can be customized for company-specific requirements.

Possible customizations include:

### UI

* HTML/template modifications
* CSS changes
* JavaScript changes
* Branding
* Layout changes
* Custom navigation

### Task Dashboard

You can modify:

* Task columns
* Task states
* Task information
* Filtering
* Search
* Sorting
* Pagination
* Task details

### Custom Actions

For example, you can add:

```text
SUCCESS
FAILURE
STARTED
RETRY
```

and provide an application-specific:

```text
[ Retry ]
```

button for failed tasks.

### Custom APIs

You can also add application-specific APIs or integrate Flower functionality with your Django application.

---

# 10. Will Flower Developers Object to Modifications?

Generally, **modifying Flower for internal use does not require obtaining permission from the Flower developers**.

The important requirements come from the project's open-source license.

There is also no general requirement that private modifications must be contributed back to the Flower project merely because the source was modified.

For example:

```text
Official Flower Source
        │
        ▼
Company copies source
        │
        ▼
Company modifies dashboard
        │
        ▼
Internal application
```

This is different from claiming ownership of the original Flower source.

---

# 11. Flower License

The Flower project identifies its license as:

> **BSD 3-Clause License**

The BSD 3-Clause License is a permissive open-source license that allows use, modification and redistribution subject to its conditions.

Official repository:

https://github.com/mher/flower

For an enterprise environment, the organization should retain the applicable:

* Copyright notices
* License text
* Third-party attribution
* Source/version information

The organization's legal/compliance team should make the final determination for its specific distribution model.

---

# 12. What Should Happen During a Source-Code Audit?

An auditor may ask:

> "Where did this Flower code come from?"

A good answer is:

```text
Component:
Flower

Repository:
https://github.com/mher/flower

License:
BSD 3-Clause

Purpose:
Celery worker and task monitoring

Integration:
Flower source code incorporated into the application

Modification:
Dashboard/UI and application-specific functionality customized
```

You should also record the exact version or Git commit.

For example:

```text
Flower Version: <version>
Git Commit: <commit>
Repository: https://github.com/mher/flower
License: BSD 3-Clause
Modified: Yes
```

---

# 13. Recommended Project Structure

It is useful to keep Flower-derived code clearly identifiable.

For example:

```text
django-celery-project/
│
├── config/
│
├── tasks/
│
├── flower_custom/
│   ├── flower/
│   ├── templates/
│   ├── static/
│   └── LICENSE
│
├── requirements.txt
│
└── THIRD_PARTY_LICENSES
```

The exact structure can be adapted to your project.

The important thing is to make it clear which code originated from Flower and which code was developed by your organization.

---

# 14. Recommended Third-Party Software Record

Maintain an internal third-party software record similar to:

| Field                | Value                                                               |
| -------------------- | ------------------------------------------------------------------- |
| Component            | Flower                                                              |
| Repository           | https://github.com/mher/flower                                      |
| License              | BSD 3-Clause                                                        |
| Purpose              | Celery worker/task monitoring                                       |
| Integration          | Source code incorporated into application                           |
| Modification         | Dashboard/UI and application-specific functionality customized      |
| Version/Commit       | Record the exact version/commit used                                |
| External data upload | No normal requirement to upload task data to Flower project servers |

---

# 15. Recommended Enterprise Audit Evidence

The following information should be retained:

1. Exact Flower version or Git commit.
2. Original Flower license.
3. Applicable copyright notices.
4. List of modifications made to Flower.
5. Third-party dependency/SBOM information.
6. Network destinations used by the Flower process.
7. Redis/RabbitMQ configuration.
8. RabbitMQ Management API configuration, if applicable.
9. OAuth configuration, if applicable.
10. Authentication and authorization configuration.
11. Firewall/network restrictions.
12. Documentation of whether Flower is internally hosted or externally exposed.

---

# 16. Internal Use vs External Distribution

There is an important distinction between internal use and distributing software to customers.

| Scenario                             | Consideration                                                                                                     |
| ------------------------------------ | ----------------------------------------------------------------------------------------------------------------- |
| Internal company use                 | Generally straightforward under applicable BSD 3-Clause terms; retain license/notices and document the component. |
| Modified source kept private         | No general requirement to publish private modifications merely because Flower was modified.                       |
| Application distributed to customers | Preserve applicable license/copyright notices and have compliance/legal review the distribution model.            |
| Publicly exposed Flower dashboard    | Strong authentication, authorization and network protection are important.                                        |
| Sensitive task arguments/results     | Review whether sensitive information could become visible through Flower.                                         |

---

# 17. What You Should NOT Do

Avoid removing Flower's applicable license/copyright information and then presenting all Flower-derived code as if it was originally developed by your organization.

For example, avoid:

```text
Flower source
     │
     ▼
Modify source
     │
     ▼
Remove original license/copyright
     │
     ▼
Claim everything is internally developed
```

Instead:

```text
Flower source
     │
     ▼
Modify/customize
     │
     ▼
Retain applicable license/notices
     │
     ▼
Document the modifications
```

---

# 18. Recommended Compliance Documentation

A simple internal entry could be:

```text
Third-Party Component: Flower

Purpose:
Celery worker and task monitoring.

Source:
https://github.com/mher/flower

License:
BSD 3-Clause

Integration:
Flower source code is incorporated into the application.

Modification:
Dashboard UI and application-specific functionality have been customized.

Data Communication:
Flower communicates with the organization's configured Celery
broker/infrastructure. No normal requirement exists for task data to be
uploaded to Flower project servers.

Security:
Flower is protected using the application's authentication/network
security controls.

Version:
<Flower version or Git commit>

Internal Modifications:
<Brief description of modifications>
```

---

# 19. Key Findings

| Question                                                    | Answer                                                |
| ----------------------------------------------------------- | ----------------------------------------------------- |
| Can Flower be self-hosted?                                  | **Yes**                                               |
| Does normal Flower operation require a Flower cloud server? | **No**                                                |
| Does it normally upload Celery task data to GitHub?         | **No**                                                |
| Does it communicate with Redis/RabbitMQ?                    | **Yes, when configured as the Celery infrastructure** |
| Can it communicate with RabbitMQ Management API?            | **Yes, when configured**                              |
| Can it communicate with OAuth providers?                    | **Yes, when configured**                              |
| Can it expose metrics?                                      | **Yes, through `/metrics`**                           |
| Can Flower source code be modified?                         | **Yes**                                               |
| Can the dashboard UI be customized?                         | **Yes**                                               |
| Must private modifications be contributed upstream?         | **Generally no**                                      |
| Is Flower open source?                                      | **Yes**                                               |
| Flower license                                              | **BSD 3-Clause**                                      |
| Should the original license/notices be retained?            | **Yes**                                               |
| Should the exact source version/commit be recorded?         | **Yes, recommended for enterprise auditability**      |

---

# 20. Final Conclusion

Flower can be used as source code inside a Django/Celery application and its dashboard can be customized according to company requirements.

Its normal architecture is **self-hosted**. Flower does not normally require sending Celery task information to the Flower project, Mher, GitHub, or another Flower-owned cloud service.

The expected network communication is primarily with the organization's configured:

```text
Redis
RabbitMQ
RabbitMQ Management API (if configured)
OAuth provider (if configured)
```

and with the user's browser.

The major enterprise considerations are therefore:

1. **Open-source license compliance**
2. **Retention of applicable copyright/license notices**
3. **Recording the exact Flower source version/commit**
4. **Documenting modifications**
5. **Reviewing dependencies**
6. **Auditing outbound network communication**
7. **Protecting the Flower dashboard**
8. **Controlling access to task arguments/results**
9. **Applying appropriate firewall/network restrictions**
10. **Reviewing the distribution model if the application is provided to external customers**

For an internal enterprise Django/Celery application, customizing Flower's dashboard is a practical approach, provided the organization follows the applicable BSD 3-Clause requirements and its own security/compliance policies.

---

## References

* Flower GitHub repository: https://github.com/mher/flower
* Flower documentation: https://flower.readthedocs.io/
