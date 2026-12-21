---
title: Projects and episodes
group: Concepts
order: 5
---
A project groups engineering memories for one user. An episode records one submission. Graph extraction can turn a single episode into several facts.

## Project boundaries

Use a stable lowercase slug like `checkout-api` across clients. A valid first write creates the project for that user. A different signed-in user can reuse the slug without joining the original project. The agent name is a source label, never an access grant.

## Episode lifecycle

1. **Queued** means a redacted submission has been saved. The write returns an episode ID.
2. **Processing** means a consumer is extracting facts for the project.
3. **Indexed** means extraction completed. **Failed** indicates that extraction attempts ran out.

Inspect lifecycle state through [get_episode](/docs/get_episode.html). Submission status `duplicate` describes the receipt of a retried write, not a worker state.

## Entities and relationships

In “Checkout now uses PostgreSQL,” checkout and PostgreSQL are entities. The “uses” relationship connects them. Later episodes may change that relationship without deleting the original entry. An episode ID points to the evidence, while a fact ID refers to a particular claim extracted from it.

## Read progressively

Start with the compact [timeline](/docs/get_project_timeline.html) to find the relevant title. Fetch full content for only the episode you need. Treat it as historical evidence and check the current code before acting on an old recommendation.
